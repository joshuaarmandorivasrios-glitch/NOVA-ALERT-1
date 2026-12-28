import tempfile
import unittest
from pathlib import Path

import numpy as np

from nova_g0.dialogue_data import ApprovedDialogue
from nova_g0.experiment import (
    build_dialogue_arrays, evaluate_masked_loss, split_dialogues,
    train_masked_epochs_checkpointed,
)
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam


def dialogue(name, answer):
    return ApprovedDialogue(name, (("user", "Pregunta " + name), ("assistant", answer)))


class DialogueSplitTests(unittest.TestCase):
    def setUp(self):
        self.data = [dialogue(f"id-{i}", f"respuesta-{i}") for i in range(10)]

    def test_split_is_deterministic_and_keeps_dialogues_whole(self):
        a = split_dialogues(self.data, seed=41)
        b = split_dialogues(self.data, seed=41)
        self.assertEqual([x.example_id for x in a[0]], [x.example_id for x in b[0]])
        self.assertEqual([x.example_id for x in a[1]], [x.example_id for x in b[1]])
        self.assertFalse({x.example_id for x in a[0]} & {x.example_id for x in a[1]})
        self.assertEqual(len(a[0]) + len(a[1]), len(self.data))

    def test_split_changes_with_seed(self):
        a = split_dialogues(self.data, seed=1)
        b = split_dialogues(self.data, seed=2)
        self.assertNotEqual(
            {x.example_id for x in a[1]}, {x.example_id for x in b[1]}
        )

    def test_split_rejects_one_dialogue_and_duplicate_ids(self):
        with self.assertRaises(ValueError):
            split_dialogues(self.data[:1])
        with self.assertRaisesRegex(ValueError, "duplicado"):
            split_dialogues([self.data[0], self.data[0]])


class MaskedExperimentTests(unittest.TestCase):
    def make_model(self):
        return TransformerG0(
            TransformerConfig(vocab_size=256, max_context=32, d_model=8,
                              num_heads=2, num_layers=1, d_ff=16),
            seed=23,
        )

    def make_arrays(self):
        return build_dialogue_arrays(
            [dialogue("a", "Hola NOVA"), dialogue("b", "Buenos días")],
            max_context=32, target_chunk_size=8,
        )

    def test_evaluation_counts_only_masked_targets_and_does_not_update(self):
        model = self.make_model()
        sequences, masks = self.make_arrays()
        before = {k: v.copy() for k, v in model.parameter_arrays().items()}
        result = evaluate_masked_loss(model, sequences, masks)
        self.assertEqual(result["tokens"], sum(sum(x) for x in masks))
        self.assertGreater(result["loss"], 0)
        for key, value in model.parameter_arrays().items():
            np.testing.assert_array_equal(value, before[key])

    def test_training_saves_masked_checkpoint_and_epoch_metrics(self):
        model = self.make_model()
        optimizer = Adam(learning_rate=0.001)
        sequences, masks = self.make_arrays()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "masked.npz"
            history = train_masked_epochs_checkpointed(
                model, optimizer, sequences, masks, epochs=2, batch_size=2,
                checkpoint_path=path,
            )
            self.assertTrue(path.is_file())
            self.assertEqual([x["epoch"] for x in history], [1, 2])
            self.assertTrue(all(x["train_tokens"] == sum(map(sum, masks)) for x in history))

    def test_resume_matches_uninterrupted_training(self):
        sequences, masks = self.make_arrays()
        with tempfile.TemporaryDirectory() as directory:
            full, split = Path(directory) / "full.npz", Path(directory) / "split.npz"
            model_a, opt_a = self.make_model(), Adam(learning_rate=0.001)
            train_masked_epochs_checkpointed(
                model_a, opt_a, sequences, masks, epochs=2, batch_size=2,
                checkpoint_path=full,
            )
            model_b, opt_b = self.make_model(), Adam(learning_rate=0.001)
            train_masked_epochs_checkpointed(
                model_b, opt_b, sequences, masks, epochs=1, batch_size=2,
                checkpoint_path=split,
            )
            model_c, opt_c = self.make_model(), Adam(learning_rate=0.001)
            train_masked_epochs_checkpointed(
                model_c, opt_c, sequences, masks, epochs=2, batch_size=2,
                checkpoint_path=split, resume=True,
            )
            self.assertEqual(opt_a.step_count, opt_c.step_count)
            for key, value in model_a.parameter_arrays().items():
                np.testing.assert_array_equal(value, model_c.parameter_arrays()[key])

    def test_resume_rejects_changed_mask_before_mutating_weights(self):
        sequences, masks = self.make_arrays()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "masked.npz"
            train_masked_epochs_checkpointed(
                self.make_model(), Adam(), sequences, masks, epochs=1,
                batch_size=2, checkpoint_path=path,
            )
            changed = [list(mask) for mask in masks]
            changed[0][0] = not changed[0][0]
            if not any(changed[0]):
                changed[0][-1] = True
            model = self.make_model()
            before = {k: v.copy() for k, v in model.parameter_arrays().items()}
            with self.assertRaisesRegex(ValueError, "masked_dataset_sha256"):
                train_masked_epochs_checkpointed(
                    model, Adam(), sequences, changed, epochs=2, batch_size=2,
                    checkpoint_path=path, resume=True,
                )
            for key, value in model.parameter_arrays().items():
                np.testing.assert_array_equal(value, before[key])

    def test_existing_checkpoint_is_not_overwritten_without_resume(self):
        sequences, masks = self.make_arrays()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "masked.npz"
            path.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                train_masked_epochs_checkpointed(
                    self.make_model(), Adam(), sequences, masks, epochs=1,
                    batch_size=2, checkpoint_path=path,
                )
            self.assertEqual(path.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()

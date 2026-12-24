import unittest

import numpy as np

from nova_g0.batching import train_batch_step, train_epochs
from nova_g0.byte_tokenizer import ByteTokenizer
from nova_g0.conversation_data import encode_conversation
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import train_step


class MaskedBatchTrainingTests(unittest.TestCase):
    def make_model(self, seed=73):
        return TransformerG0(
            TransformerConfig(
                vocab_size=256, max_context=256, d_model=8,
                num_heads=2, num_layers=1, d_ff=12,
            ),
            seed=seed,
        )

    def test_masked_batch_matches_single_masked_train_step(self):
        sequence = [1, 2, 3, 4, 5, 6]
        mask = [False, True, False, True, True]
        single_model = self.make_model()
        batch_model = self.make_model()
        single_optimizer = Adam(learning_rate=0.005)
        batch_optimizer = Adam(learning_rate=0.005)

        single_metrics = train_step(
            single_model, single_optimizer, sequence, target_mask=mask
        )
        batch_metrics = train_batch_step(
            batch_model, batch_optimizer, [sequence], target_masks=[mask]
        )

        self.assertEqual(batch_metrics["tokens"], 3)
        self.assertAlmostEqual(batch_metrics["loss"], single_metrics["loss"], places=7)
        for name, value in single_model.parameter_arrays().items():
            np.testing.assert_allclose(
                value, batch_model.parameter_arrays()[name], rtol=1e-6, atol=1e-7
            )

    def test_batch_counts_only_selected_targets_across_sequences(self):
        metrics = train_batch_step(
            self.make_model(), Adam(),
            [[1, 2, 3, 4], [5, 6, 7]],
            target_masks=[[True, False, True], [False, True]],
        )
        self.assertEqual(metrics["tokens"], 3)
        self.assertEqual(metrics["sequences"], 2)

    def test_rejects_all_false_mask(self):
        with self.assertRaises(ValueError):
            train_batch_step(
                self.make_model(), Adam(), [[1, 2, 3]],
                target_masks=[[False, False]],
            )

    def test_rejects_wrong_mask_count_and_shape(self):
        with self.assertRaises(ValueError):
            train_batch_step(
                self.make_model(), Adam(), [[1, 2, 3], [3, 4, 5]],
                target_masks=[[True, True]],
            )
        with self.assertRaises(ValueError):
            train_batch_step(
                self.make_model(), Adam(), [[1, 2, 3]],
                target_masks=[[True]],
            )

    def test_rejects_non_boolean_mask(self):
        with self.assertRaises(TypeError):
            train_batch_step(
                self.make_model(), Adam(), [[1, 2, 3]],
                target_masks=[[1, 0]],
            )

    def test_invalid_later_mask_does_not_partially_update_model(self):
        model = self.make_model()
        optimizer = Adam()
        before = {
            name: value.copy() for name, value in model.parameter_arrays().items()
        }
        with self.assertRaises(ValueError):
            train_batch_step(
                model, optimizer, [[1, 2, 3], [4, 5, 6]],
                target_masks=[[True, True], [False, False]],
            )
        self.assertEqual(optimizer.step_count, 0)
        for name, value in model.parameter_arrays().items():
            np.testing.assert_array_equal(value, before[name])

    def test_epochs_keep_masks_aligned_and_count_selected_targets(self):
        model = self.make_model()
        optimizer = Adam()
        history = train_epochs(
            model, optimizer,
            [[1, 2, 3], [4, 5, 6, 7], [8, 9, 10]],
            epochs=2,
            batch_size=2,
            target_masks=[
                [True, False],
                [False, True, True],
                [True, True],
            ],
        )
        self.assertEqual(len(history), 4)
        self.assertEqual([item["tokens"] for item in history], [3, 2, 3, 2])
        self.assertEqual(optimizer.step_count, 4)

    def test_epochs_validate_all_masks_before_first_update(self):
        model = self.make_model()
        optimizer = Adam()
        before = {
            name: value.copy() for name, value in model.parameter_arrays().items()
        }
        with self.assertRaises(ValueError):
            train_epochs(
                model, optimizer,
                [[1, 2, 3], [4, 5, 6]],
                epochs=2,
                batch_size=1,
                target_masks=[[True, True], [False, False]],
            )
        self.assertEqual(optimizer.step_count, 0)
        for name, value in model.parameter_arrays().items():
            np.testing.assert_array_equal(value, before[name])

    def test_conversation_serialization_feeds_masked_batch_training(self):
        encoded = encode_conversation([
            {"role": "user", "content": "¿Cuánto es 18 dividido entre 3?"},
            {"role": "assistant", "content": "Es 5.", "train_target": False},
            {"role": "assistant", "content": "Corrijo: es 6."},
        ], tokenizer=ByteTokenizer())
        ids = encoded["input_ids"]
        mask = encoded["target_mask"]
        metrics = train_batch_step(
            self.make_model(), Adam(), [ids], target_masks=[mask]
        )
        self.assertEqual(metrics["tokens"], sum(mask))
        self.assertEqual(metrics["sequences"], 1)
        self.assertTrue(np.isfinite(metrics["loss"]))


if __name__ == "__main__":
    unittest.main()

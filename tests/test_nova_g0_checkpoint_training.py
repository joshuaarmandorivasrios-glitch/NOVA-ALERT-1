import tempfile
import unittest
from pathlib import Path

import numpy as np

from nova_g0.checkpoint_training import train_epochs_checkpointed
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam


class CheckpointTrainingTests(unittest.TestCase):
    def make_model(self, seed=53):
        return TransformerG0(
            TransformerConfig(
                vocab_size=16, max_context=8, d_model=8,
                num_heads=2, num_layers=1, d_ff=12,
            ),
            seed=seed,
        )

    def make_data(self):
        return [[1, 2, 3, 4], [4, 5, 6], [6, 7, 8, 9]]

    def test_checkpoint_is_saved_after_each_completed_epoch(self):
        model = self.make_model()
        optimizer = Adam(learning_rate=0.004)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nova.npz"
            history = train_epochs_checkpointed(
                model, optimizer, self.make_data(),
                epochs=2, batch_size=2, checkpoint_path=path,
            )
            from nova_g0.checkpoint import load_checkpoint
            _, loaded_optimizer, metadata = load_checkpoint(path)

        self.assertEqual(len(history), 4)
        self.assertEqual(loaded_optimizer.step_count, 4)
        self.assertEqual(metadata["completed_epochs"], 2)
        self.assertEqual(metadata["training_format"], "nova-g0-epoch-checkpoint-v1")

    def test_resume_matches_uninterrupted_training(self):
        data = self.make_data()
        uninterrupted = self.make_model()
        uninterrupted_optimizer = Adam(learning_rate=0.004)
        train_epochs_checkpointed(
            uninterrupted, uninterrupted_optimizer, data,
            epochs=3, batch_size=2, checkpoint_path=Path(tempfile.gettempdir()) / "unused",
        )
        # Re-run with an isolated checkpoint path to avoid shared filesystem state.
        with tempfile.TemporaryDirectory() as directory:
            full_path = Path(directory) / "full.npz"
            split_path = Path(directory) / "split.npz"
            full_model = self.make_model()
            full_optimizer = Adam(learning_rate=0.004)
            train_epochs_checkpointed(
                full_model, full_optimizer, data,
                epochs=3, batch_size=2, checkpoint_path=full_path,
            )

            first_model = self.make_model()
            first_optimizer = Adam(learning_rate=0.004)
            train_epochs_checkpointed(
                first_model, first_optimizer, data,
                epochs=1, batch_size=2, checkpoint_path=split_path,
            )
            resumed_model = self.make_model()
            resumed_optimizer = Adam(learning_rate=0.004)
            resumed_history = train_epochs_checkpointed(
                resumed_model, resumed_optimizer, data,
                epochs=3, batch_size=2, checkpoint_path=split_path, resume=True,
            )

        self.assertEqual([item["epoch"] for item in resumed_history], [2, 2, 3, 3])
        self.assertEqual(resumed_optimizer.step_count, full_optimizer.step_count)
        for name, value in full_model.parameter_arrays().items():
            np.testing.assert_array_equal(value, resumed_model.parameter_arrays()[name])

    def test_resume_rejects_changed_dataset_without_mutating_model(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nova.npz"
            source_model = self.make_model()
            train_epochs_checkpointed(
                source_model, Adam(), self.make_data(),
                epochs=1, batch_size=2, checkpoint_path=path,
            )
            candidate = self.make_model()
            before = {name: value.copy() for name, value in candidate.parameter_arrays().items()}
            with self.assertRaisesRegex(ValueError, "dataset_sha256"):
                train_epochs_checkpointed(
                    candidate, Adam(), [[1, 2, 3], [4, 5, 6]],
                    epochs=2, batch_size=2, checkpoint_path=path, resume=True,
                )
            for name, value in candidate.parameter_arrays().items():
                np.testing.assert_array_equal(value, before[name])

    def test_resume_rejects_changed_batch_size(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nova.npz"
            train_epochs_checkpointed(
                self.make_model(), Adam(), self.make_data(),
                epochs=1, batch_size=2, checkpoint_path=path,
            )
            with self.assertRaisesRegex(ValueError, "batch_size"):
                train_epochs_checkpointed(
                    self.make_model(), Adam(), self.make_data(),
                    epochs=2, batch_size=1, checkpoint_path=path, resume=True,
                )

    def test_resume_rejects_missing_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.npz"
            with self.assertRaises(ValueError):
                train_epochs_checkpointed(
                    self.make_model(), Adam(), self.make_data(),
                    epochs=2, batch_size=2, checkpoint_path=path, resume=True,
                )


if __name__ == "__main__":
    unittest.main()

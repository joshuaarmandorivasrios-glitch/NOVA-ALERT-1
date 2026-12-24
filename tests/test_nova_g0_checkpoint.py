import tempfile
import unittest
from pathlib import Path

import numpy as np

from nova_g0.checkpoint import load_checkpoint, save_checkpoint
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import train_step


class CheckpointTests(unittest.TestCase):
    def make_model(self):
        return TransformerG0(
            TransformerConfig(
                vocab_size=12, max_context=8, d_model=8,
                num_heads=2, num_layers=1, d_ff=12,
            ),
            seed=37,
        )

    def test_save_load_reproduces_logits_and_configuration(self):
        model = self.make_model()
        optimizer = Adam(learning_rate=0.004, beta1=0.85)
        train_step(model, optimizer, [1, 2, 3, 4, 5])
        expected_logits = model.forward([1, 2, 3, 4])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "nova.npz"
            save_checkpoint(model, optimizer, path, metadata={"stage": "g0", "note": "prueba"})
            loaded_model, loaded_optimizer, metadata = load_checkpoint(path)

        self.assertEqual(loaded_model.config, model.config)
        self.assertEqual(loaded_model.seed, model.seed)
        self.assertEqual(loaded_optimizer.step_count, optimizer.step_count)
        self.assertEqual(loaded_optimizer.learning_rate, optimizer.learning_rate)
        self.assertEqual(loaded_optimizer.beta1, optimizer.beta1)
        self.assertEqual(metadata, {"stage": "g0", "note": "prueba"})
        np.testing.assert_array_equal(loaded_model.forward([1, 2, 3, 4]), expected_logits)

    def test_resume_matches_uninterrupted_training(self):
        uninterrupted = self.make_model()
        uninterrupted_optimizer = Adam(learning_rate=0.006)
        tokens = [1, 3, 5, 7, 9]
        train_step(uninterrupted, uninterrupted_optimizer, tokens)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "resume.npz"
            save_checkpoint(uninterrupted, uninterrupted_optimizer, path)
            train_step(uninterrupted, uninterrupted_optimizer, tokens)
            expected = {
                name: value.copy()
                for name, value in uninterrupted.parameter_arrays().items()
            }

            resumed_model, resumed_optimizer, _ = load_checkpoint(path)
            train_step(resumed_model, resumed_optimizer, tokens)

        self.assertEqual(resumed_optimizer.step_count, 2)
        for name, value in resumed_model.parameter_arrays().items():
            np.testing.assert_array_equal(value, expected[name])

    def test_checkpoint_with_fresh_optimizer_round_trips(self):
        model = self.make_model()
        optimizer = Adam()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fresh.npz"
            save_checkpoint(model, optimizer, path)
            loaded_model, loaded_optimizer, _ = load_checkpoint(path)
        self.assertEqual(loaded_optimizer.step_count, 0)
        for name, value in model.parameter_arrays().items():
            np.testing.assert_array_equal(
                loaded_model.parameter_arrays()[name], value
            )

    def test_rejects_invalid_metadata_before_writing(self):
        model = self.make_model()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.npz"
            with self.assertRaises(ValueError):
                save_checkpoint(model, Adam(), path, metadata={"bad": object()})
            self.assertFalse(path.exists())

    def test_rejects_corrupt_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.npz"
            path.write_bytes(b"not a numpy archive")
            with self.assertRaises(ValueError):
                load_checkpoint(path)


if __name__ == "__main__":
    unittest.main()

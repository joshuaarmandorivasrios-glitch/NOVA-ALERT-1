import unittest

import numpy as np

from nova_g0.batching import train_batch_step, train_epochs
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import train_step


class BatchTrainingTests(unittest.TestCase):
    def make_model(self, seed=41):
        return TransformerG0(
            TransformerConfig(
                vocab_size=12, max_context=8, d_model=8,
                num_heads=2, num_layers=1, d_ff=12,
            ),
            seed=seed,
        )

    def test_batch_performs_one_optimizer_update_for_multiple_sequences(self):
        model = self.make_model()
        optimizer = Adam(learning_rate=0.01)
        metrics = train_batch_step(
            model, optimizer, [[1, 2, 3], [4, 5, 6, 7]]
        )
        self.assertEqual(metrics["sequences"], 2)
        self.assertEqual(metrics["tokens"], 5)
        self.assertEqual(metrics["optimizer_step"], 1)
        self.assertEqual(optimizer.step_count, 1)
        self.assertTrue(np.isfinite(metrics["loss"]))
        self.assertTrue(np.isfinite(metrics["gradient_norm"]))

    def test_repeated_identical_sequences_match_single_sequence_update(self):
        single_model = self.make_model()
        batch_model = self.make_model()
        single_optimizer = Adam(learning_rate=0.01)
        batch_optimizer = Adam(learning_rate=0.01)
        sequence = [1, 2, 3, 4, 5]

        train_step(single_model, single_optimizer, sequence)
        metrics = train_batch_step(
            batch_model, batch_optimizer, [sequence, sequence]
        )

        self.assertEqual(metrics["tokens"], 8)
        self.assertEqual(batch_optimizer.step_count, 1)
        for name, value in single_model.parameter_arrays().items():
            np.testing.assert_allclose(
                value, batch_model.parameter_arrays()[name], rtol=1e-6, atol=1e-7
            )

    def test_batch_gradient_clipping_is_global_and_reported(self):
        model = self.make_model()
        optimizer = Adam(learning_rate=0.01)
        metrics = train_batch_step(
            model, optimizer, [[1, 2, 3], [4, 5, 6]], max_grad_norm=1e-12
        )
        self.assertEqual(metrics["gradient_clipped"], 1)
        self.assertGreater(metrics["gradient_norm"], 1e-12)

    def test_clipping_can_be_disabled(self):
        model = self.make_model()
        metrics = train_batch_step(
            model, Adam(), [[1, 2, 3]], max_grad_norm=None
        )
        self.assertEqual(metrics["gradient_clipped"], 0)

    def test_rejects_empty_batch(self):
        with self.assertRaises(ValueError):
            train_batch_step(self.make_model(), Adam(), [])

    def test_rejects_invalid_later_sequence_before_updating(self):
        model = self.make_model()
        optimizer = Adam()
        before = {
            name: value.copy() for name, value in model.parameter_arrays().items()
        }
        with self.assertRaises(ValueError):
            train_batch_step(model, optimizer, [[1, 2, 3], [1, 99]])
        self.assertEqual(optimizer.step_count, 0)
        for name, value in model.parameter_arrays().items():
            np.testing.assert_array_equal(value, before[name])

    def test_rejects_short_sequence(self):
        with self.assertRaises(ValueError):
            train_batch_step(self.make_model(), Adam(), [[1]])

    def test_rejects_sequence_longer_than_context(self):
        with self.assertRaises(ValueError):
            train_batch_step(self.make_model(), Adam(), [list(range(10))])

    def test_rejects_non_integer_tokens(self):
        with self.assertRaises(TypeError):
            train_batch_step(self.make_model(), Adam(), [[1, 2.5]])

    def test_rejects_wrong_component_types(self):
        with self.assertRaises(TypeError):
            train_batch_step(object(), Adam(), [[1, 2]])


    def test_epoch_runner_uses_partial_final_batches_and_counts_updates(self):
        model = self.make_model()
        optimizer = Adam()
        history = train_epochs(
            model, optimizer,
            [[1, 2, 3], [3, 4, 5], [5, 6, 7, 8]],
            epochs=2, batch_size=2,
        )
        self.assertEqual(len(history), 4)
        self.assertEqual(optimizer.step_count, 4)
        self.assertEqual(
            [(item["epoch"], item["batch_index"], item["sequences"]) for item in history],
            [(1, 1, 2), (1, 2, 1), (2, 1, 2), (2, 2, 1)],
        )
        self.assertEqual([item["optimizer_step"] for item in history], [1, 2, 3, 4])

    def test_epoch_runner_validates_entire_dataset_before_first_update(self):
        model = self.make_model()
        optimizer = Adam()
        before = {
            name: value.copy() for name, value in model.parameter_arrays().items()
        }
        with self.assertRaises(ValueError):
            train_epochs(
                model, optimizer, [[1, 2, 3], [1, 99]],
                epochs=2, batch_size=1,
            )
        self.assertEqual(optimizer.step_count, 0)
        for name, value in model.parameter_arrays().items():
            np.testing.assert_array_equal(value, before[name])

    def test_epoch_runner_rejects_invalid_epoch_and_batch_counts(self):
        model = self.make_model()
        optimizer = Adam()
        with self.assertRaises(ValueError):
            train_epochs(model, optimizer, [[1, 2]], epochs=0, batch_size=1)
        with self.assertRaises(ValueError):
            train_epochs(model, optimizer, [[1, 2]], epochs=1, batch_size=0)
        with self.assertRaises(TypeError):
            train_epochs(model, optimizer, [[1, 2]], epochs=True, batch_size=1)


if __name__ == "__main__":
    unittest.main()

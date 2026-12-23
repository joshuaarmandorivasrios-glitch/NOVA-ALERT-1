import unittest

import numpy as np

from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import evaluate_sequence_loss, train_sequence_steps, train_step


class TrainStepTests(unittest.TestCase):
    def setUp(self):
        self.model = TransformerG0(
            TransformerConfig(
                vocab_size=12, max_context=8, d_model=8,
                num_heads=2, num_layers=1, d_ff=12,
            ),
            seed=41,
        )
        self.optimizer = Adam(learning_rate=0.01)
        self.tokens = np.array([1, 2, 3, 4, 5], dtype=np.int64)

    def test_one_step_updates_model_and_returns_metrics(self):
        before = {name: value.copy() for name, value in self.model.parameter_arrays().items()}
        metrics = train_step(self.model, self.optimizer, self.tokens)
        self.assertEqual(metrics["tokens"], 4)
        self.assertEqual(metrics["optimizer_step"], 1)
        self.assertTrue(np.isfinite(metrics["loss"]))
        self.assertTrue(np.isfinite(metrics["gradient_norm"]))
        self.assertTrue(any(
            not np.array_equal(value, before[name])
            for name, value in self.model.parameter_arrays().items()
        ))

    def test_repeated_steps_increment_optimizer(self):
        for _ in range(3):
            train_step(self.model, self.optimizer, self.tokens)
        self.assertEqual(self.optimizer.step_count, 3)

    def test_global_gradient_clipping_is_reported(self):
        metrics = train_step(
            self.model, self.optimizer, self.tokens, max_grad_norm=1e-12
        )
        self.assertEqual(metrics["gradient_clipped"], 1)
        self.assertGreater(metrics["gradient_norm"], 1e-12)

    def test_clipping_can_be_disabled(self):
        metrics = train_step(
            self.model, self.optimizer, self.tokens, max_grad_norm=None
        )
        self.assertEqual(metrics["gradient_clipped"], 0)

    def test_rejects_too_short_sequence(self):
        with self.assertRaises(ValueError):
            train_step(self.model, self.optimizer, [1])

    def test_rejects_sequence_longer_than_context(self):
        with self.assertRaises(ValueError):
            train_step(self.model, self.optimizer, list(range(10)))

    def test_rejects_invalid_token_ids(self):
        with self.assertRaises(ValueError):
            train_step(self.model, self.optimizer, [1, 99])

    def test_rejects_non_integer_tokens(self):
        with self.assertRaises(TypeError):
            train_step(self.model, self.optimizer, [1, 2.5])

    def test_rejects_invalid_clipping_threshold(self):
        with self.assertRaises(ValueError):
            train_step(self.model, self.optimizer, self.tokens, max_grad_norm=0)

    def test_rejects_wrong_component_types(self):
        with self.assertRaises(TypeError):
            train_step(object(), self.optimizer, self.tokens)


    def test_sequence_runner_executes_exact_bounded_steps_cyclically(self):
        history = train_sequence_steps(
            self.model, self.optimizer,
            [[1, 2, 3], [4, 5, 6, 7]],
            steps=5,
        )
        self.assertEqual(len(history), 5)
        self.assertEqual(self.optimizer.step_count, 5)
        self.assertEqual([item["optimizer_step"] for item in history], [1, 2, 3, 4, 5])
        self.assertTrue(all(np.isfinite(item["loss"]) for item in history))

    def test_sequence_runner_rejects_empty_dataset(self):
        with self.assertRaises(ValueError):
            train_sequence_steps(self.model, self.optimizer, [], steps=1)

    def test_sequence_runner_rejects_invalid_step_count(self):
        with self.assertRaises(ValueError):
            train_sequence_steps(self.model, self.optimizer, [self.tokens], steps=0)

    def test_sequence_runner_rejects_non_integer_step_count(self):
        with self.assertRaises(TypeError):
            train_sequence_steps(self.model, self.optimizer, [self.tokens], steps=1.5)

    def test_sequence_runner_rejects_non_sequence_dataset(self):
        with self.assertRaises(TypeError):
            train_sequence_steps(self.model, self.optimizer, iter([self.tokens]), steps=1)


    def test_evaluation_returns_finite_token_weighted_loss_without_updates(self):
        sequences = [[1, 2, 3], [4, 5, 6, 7]]
        before = {name: value.copy() for name, value in self.model.parameter_arrays().items()}
        loss = evaluate_sequence_loss(self.model, sequences)
        self.assertTrue(np.isfinite(loss))
        self.assertEqual(self.optimizer.step_count, 0)
        for name, value in self.model.parameter_arrays().items():
            np.testing.assert_array_equal(value, before[name])

    def test_evaluation_is_reproducible(self):
        sequences = [[1, 2, 3], [4, 5, 6, 7]]
        first = evaluate_sequence_loss(self.model, sequences)
        second = evaluate_sequence_loss(self.model, sequences)
        self.assertEqual(first, second)

    def test_evaluation_rejects_empty_sequences(self):
        with self.assertRaises(ValueError):
            evaluate_sequence_loss(self.model, [])

    def test_evaluation_rejects_invalid_token_ids(self):
        with self.assertRaises(ValueError):
            evaluate_sequence_loss(self.model, [[1, 99]])

    def test_evaluation_rejects_short_sequences(self):
        with self.assertRaises(ValueError):
            evaluate_sequence_loss(self.model, [[1]])


if __name__ == "__main__":
    unittest.main()

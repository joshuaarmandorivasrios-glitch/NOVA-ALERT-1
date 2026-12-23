import unittest

import numpy as np

from nova_g0.loss import next_token_cross_entropy_with_gradient
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam


class AdamTests(unittest.TestCase):
    def test_first_step_matches_adam_bias_corrected_update(self):
        parameter = np.array([1.0], dtype=np.float32)
        optimizer = Adam(learning_rate=0.1)
        norm = optimizer.step({"p": parameter}, {"p": np.array([2.0], dtype=np.float32)})
        self.assertAlmostEqual(float(parameter[0]), 0.9, places=6)
        self.assertAlmostEqual(norm, 2.0, places=6)
        self.assertEqual(optimizer.step_count, 1)

    def test_repeated_steps_reduce_a_simple_quadratic_loss(self):
        parameter = np.array([0.0], dtype=np.float32)
        optimizer = Adam(learning_rate=0.05)
        initial_loss = float((parameter[0] - 3.0) ** 2)
        for _ in range(100):
            gradient = np.array([2.0 * (parameter[0] - 3.0)], dtype=np.float32)
            optimizer.step({"p": parameter}, {"p": gradient})
        final_loss = float((parameter[0] - 3.0) ** 2)
        self.assertLess(final_loss, initial_loss * 1e-3)
        self.assertEqual(optimizer.step_count, 100)

    def test_updates_multiple_named_parameters(self):
        parameters = {
            "weight": np.ones((2, 2), dtype=np.float32),
            "bias": np.ones(2, dtype=np.float32),
        }
        before = {name: value.copy() for name, value in parameters.items()}
        gradients = {name: np.full_like(value, 0.25) for name, value in parameters.items()}
        optimizer = Adam(learning_rate=0.01)
        optimizer.step(parameters, gradients)
        for name in parameters:
            self.assertFalse(np.array_equal(parameters[name], before[name]))

    def test_rejects_missing_or_extra_gradient_keys_without_mutation(self):
        parameter = np.array([1.0], dtype=np.float32)
        before = parameter.copy()
        optimizer = Adam()
        with self.assertRaises(ValueError):
            optimizer.step({"p": parameter}, {"other": np.ones(1, dtype=np.float32)})
        np.testing.assert_array_equal(parameter, before)
        self.assertEqual(optimizer.step_count, 0)

    def test_rejects_wrong_gradient_shape_without_mutation(self):
        parameter = np.ones((2,), dtype=np.float32)
        before = parameter.copy()
        optimizer = Adam()
        with self.assertRaises(ValueError):
            optimizer.step({"p": parameter}, {"p": np.ones((1, 2), dtype=np.float32)})
        np.testing.assert_array_equal(parameter, before)
        self.assertEqual(optimizer.step_count, 0)

    def test_rejects_non_finite_gradient_atomically(self):
        parameters = {
            "a": np.array([1.0], dtype=np.float32),
            "b": np.array([2.0], dtype=np.float32),
        }
        before = {name: value.copy() for name, value in parameters.items()}
        gradients = {
            "a": np.array([0.5], dtype=np.float32),
            "b": np.array([np.nan], dtype=np.float32),
        }
        optimizer = Adam()
        with self.assertRaises(ValueError):
            optimizer.step(parameters, gradients)
        for name in parameters:
            np.testing.assert_array_equal(parameters[name], before[name])
        self.assertEqual(optimizer.step_count, 0)

    def test_rejects_non_finite_parameters(self):
        parameter = np.array([np.inf], dtype=np.float32)
        with self.assertRaises(ValueError):
            Adam().step({"p": parameter}, {"p": np.ones(1, dtype=np.float32)})

    def test_rejects_changed_parameter_set_after_first_step(self):
        optimizer = Adam()
        parameter = np.ones(1, dtype=np.float32)
        optimizer.step({"p": parameter}, {"p": np.ones(1, dtype=np.float32)})
        before = parameter.copy()
        with self.assertRaises(ValueError):
            optimizer.step(
                {"different": parameter},
                {"different": np.ones(1, dtype=np.float32)},
            )
        np.testing.assert_array_equal(parameter, before)
        self.assertEqual(optimizer.step_count, 1)

    def test_validates_hyperparameters(self):
        for kwargs in (
            {"learning_rate": 0},
            {"beta1": 1},
            {"beta2": -0.1},
            {"epsilon": 0},
            {"learning_rate": np.inf},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises((TypeError, ValueError)):
                    Adam(**kwargs)

    def test_optimizer_updates_transformer_after_real_backward(self):
        model = TransformerG0(
            TransformerConfig(
                vocab_size=8, max_context=4, d_model=4,
                num_heads=2, num_layers=1, d_ff=6,
            ),
            seed=23,
        )
        token_ids = np.array([1, 2, 3], dtype=np.int64)
        targets = np.array([2, 3, 4], dtype=np.int64)
        logits, cache = model.forward_with_cache(token_ids)
        loss, logits_gradient = next_token_cross_entropy_with_gradient(logits, targets)
        gradients = model.backward(logits_gradient, cache)
        parameters = model.parameter_arrays()
        before = {name: value.copy() for name, value in parameters.items()}
        optimizer = Adam(learning_rate=1e-3)
        norm = optimizer.step(parameters, gradients)
        self.assertTrue(np.isfinite(loss))
        self.assertTrue(np.isfinite(norm))
        self.assertEqual(optimizer.step_count, 1)
        self.assertTrue(any(
            not np.array_equal(parameters[name], before[name]) for name in parameters
        ))
        self.assertTrue(all(
            np.all(np.isfinite(value)) for value in parameters.values()
        ))


if __name__ == "__main__":
    unittest.main()

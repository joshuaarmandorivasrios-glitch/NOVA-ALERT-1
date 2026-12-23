import unittest

import numpy as np

from nova_g0.ops import (
    layer_norm_backward,
    layer_norm_forward,
    linear_backward,
    linear_forward,
)


def numerical_gradient(function, values, epsilon=1e-3):
    gradient = np.zeros_like(values, dtype=np.float64)
    iterator = np.nditer(values, flags=["multi_index"], op_flags=["readwrite"])
    while not iterator.finished:
        index = iterator.multi_index
        original = float(values[index])
        values[index] = original + epsilon
        plus = function()
        values[index] = original - epsilon
        minus = function()
        values[index] = original
        gradient[index] = (plus - minus) / (2 * epsilon)
        iterator.iternext()
    return gradient


class LinearOperationTests(unittest.TestCase):
    def test_forward_and_backward_shapes(self):
        x = np.ones((2, 3, 4), dtype=np.float32)
        weight = np.ones((4, 5), dtype=np.float32)
        bias = np.zeros(5, dtype=np.float32)
        output, cache = linear_forward(x, weight, bias)
        dx, dw, db = linear_backward(np.ones_like(output), cache)
        self.assertEqual(output.shape, (2, 3, 5))
        self.assertEqual(dx.shape, x.shape)
        self.assertEqual(dw.shape, weight.shape)
        self.assertEqual(db.shape, bias.shape)

    def test_gradients_match_finite_differences(self):
        rng = np.random.default_rng(101)
        x = rng.normal(size=(2, 3)).astype(np.float32)
        weight = rng.normal(size=(3, 2)).astype(np.float32)
        bias = rng.normal(size=2).astype(np.float32)
        upstream = rng.normal(size=(2, 2)).astype(np.float32)
        output, cache = linear_forward(x, weight, bias)
        dx, dw, db = linear_backward(upstream, cache)

        def objective():
            return float(np.sum(linear_forward(x, weight, bias)[0] * upstream))

        np.testing.assert_allclose(dx, numerical_gradient(lambda: objective(), x), rtol=2e-3, atol=2e-3)
        np.testing.assert_allclose(dw, numerical_gradient(lambda: objective(), weight), rtol=2e-3, atol=2e-3)
        np.testing.assert_allclose(db, numerical_gradient(lambda: objective(), bias), rtol=2e-3, atol=2e-3)

    def test_rejects_incompatible_shapes(self):
        with self.assertRaises(ValueError):
            linear_forward(np.ones((2, 3)), np.ones((4, 2)), np.zeros(2))


class LayerNormOperationTests(unittest.TestCase):
    def test_forward_and_backward_shapes(self):
        x = np.arange(24, dtype=np.float32).reshape(2, 3, 4)
        gamma = np.ones(4, dtype=np.float32)
        beta = np.zeros(4, dtype=np.float32)
        output, cache = layer_norm_forward(x, gamma, beta)
        dx, dgamma, dbeta = layer_norm_backward(np.ones_like(output), cache)
        self.assertEqual(output.shape, x.shape)
        self.assertEqual(dx.shape, x.shape)
        self.assertEqual(dgamma.shape, gamma.shape)
        self.assertEqual(dbeta.shape, beta.shape)

    def test_gradients_match_finite_differences(self):
        rng = np.random.default_rng(202)
        x = rng.normal(size=(2, 3)).astype(np.float32)
        gamma = rng.normal(size=3).astype(np.float32)
        beta = rng.normal(size=3).astype(np.float32)
        upstream = rng.normal(size=(2, 3)).astype(np.float32)
        output, cache = layer_norm_forward(x, gamma, beta)
        dx, dgamma, dbeta = layer_norm_backward(upstream, cache)

        def objective():
            return float(np.sum(layer_norm_forward(x, gamma, beta)[0] * upstream))

        np.testing.assert_allclose(dx, numerical_gradient(objective, x), rtol=5e-3, atol=5e-3)
        np.testing.assert_allclose(dgamma, numerical_gradient(objective, gamma), rtol=3e-3, atol=3e-3)
        np.testing.assert_allclose(dbeta, numerical_gradient(objective, beta), rtol=3e-3, atol=3e-3)

    def test_rejects_invalid_scale_shape(self):
        with self.assertRaises(ValueError):
            layer_norm_forward(np.ones((2, 3)), np.ones(2), np.zeros(2))


if __name__ == "__main__":
    unittest.main()

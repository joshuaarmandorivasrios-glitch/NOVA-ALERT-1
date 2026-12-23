import unittest

import numpy as np

from nova_g0.layers import (
    layer_norm_backward,
    layer_norm_forward,
    linear_backward,
    linear_forward,
)


def finite_difference(array, objective, epsilon=1e-6):
    gradient = np.zeros_like(array, dtype=np.float64)
    for index in np.ndindex(array.shape):
        original = array[index]
        array[index] = original + epsilon
        positive = objective()
        array[index] = original - epsilon
        negative = objective()
        array[index] = original
        gradient[index] = (positive - negative) / (2.0 * epsilon)
    return gradient


class LinearLayerTests(unittest.TestCase):
    def test_forward_and_backward_shapes(self):
        x = np.ones((2, 3), dtype=np.float64)
        w = np.ones((3, 4), dtype=np.float64)
        b = np.zeros(4, dtype=np.float64)
        output, cache = linear_forward(x, w, b)
        dx, dw, db = linear_backward(np.ones_like(output), cache)
        self.assertEqual(output.shape, (2, 4))
        self.assertEqual(dx.shape, x.shape)
        self.assertEqual(dw.shape, w.shape)
        self.assertEqual(db.shape, b.shape)

    def test_backward_matches_finite_differences_for_all_parameters(self):
        rng = np.random.default_rng(101)
        x = rng.normal(size=(2, 3))
        w = rng.normal(size=(3, 2))
        b = rng.normal(size=(2,))
        upstream = rng.normal(size=(2, 2))

        output, cache = linear_forward(x, w, b)
        dx, dw, db = linear_backward(upstream, cache)
        objective = lambda: float(np.sum(linear_forward(x, w, b)[0] * upstream))

        np.testing.assert_allclose(dx, finite_difference(x, objective), rtol=1e-5, atol=1e-6)
        np.testing.assert_allclose(dw, finite_difference(w, objective), rtol=1e-5, atol=1e-6)
        np.testing.assert_allclose(db, finite_difference(b, objective), rtol=1e-5, atol=1e-6)

    def test_supports_more_than_two_input_dimensions(self):
        x = np.ones((2, 3, 4))
        w = np.ones((4, 5))
        b = np.zeros(5)
        output, cache = linear_forward(x, w, b)
        dx, dw, db = linear_backward(np.ones_like(output), cache)
        self.assertEqual(output.shape, (2, 3, 5))
        self.assertEqual(dx.shape, x.shape)
        self.assertEqual(dw.shape, w.shape)
        self.assertEqual(db.shape, b.shape)

    def test_rejects_incompatible_shapes(self):
        with self.assertRaises(ValueError):
            linear_forward(np.ones((2, 3)), np.ones((4, 2)), np.zeros(2))


class LayerNormTests(unittest.TestCase):
    def test_forward_and_backward_shapes(self):
        x = np.array([[1.0, 2.0, 4.0], [3.0, 5.0, 8.0]])
        gamma = np.ones(3)
        beta = np.zeros(3)
        output, cache = layer_norm_forward(x, gamma, beta)
        dx, dgamma, dbeta = layer_norm_backward(np.ones_like(output), cache)
        self.assertEqual(output.shape, x.shape)
        self.assertEqual(dx.shape, x.shape)
        self.assertEqual(dgamma.shape, gamma.shape)
        self.assertEqual(dbeta.shape, beta.shape)

    def test_backward_matches_finite_differences_for_all_parameters(self):
        rng = np.random.default_rng(202)
        x = rng.normal(size=(2, 3))
        gamma = rng.normal(size=3)
        beta = rng.normal(size=3)
        upstream = rng.normal(size=(2, 3))

        output, cache = layer_norm_forward(x, gamma, beta)
        dx, dgamma, dbeta = layer_norm_backward(upstream, cache)
        objective = lambda: float(np.sum(layer_norm_forward(x, gamma, beta)[0] * upstream))

        np.testing.assert_allclose(dx, finite_difference(x, objective), rtol=2e-5, atol=2e-6)
        np.testing.assert_allclose(dgamma, finite_difference(gamma, objective), rtol=1e-5, atol=1e-6)
        np.testing.assert_allclose(dbeta, finite_difference(beta, objective), rtol=1e-5, atol=1e-6)

    def test_normalized_features_have_zero_mean_and_unit_scale(self):
        x = np.array([[1.0, 2.0, 4.0], [3.0, 5.0, 8.0]])
        output, _ = layer_norm_forward(x, np.ones(3), np.zeros(3))
        np.testing.assert_allclose(np.mean(output, axis=-1), 0.0, atol=1e-6)
        np.testing.assert_allclose(np.var(output, axis=-1), 1.0, atol=2e-5)

    def test_rejects_incompatible_shapes(self):
        with self.assertRaises(ValueError):
            layer_norm_forward(np.ones((2, 3)), np.ones(4), np.zeros(4))


if __name__ == "__main__":
    unittest.main()

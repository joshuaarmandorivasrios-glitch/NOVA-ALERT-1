import unittest

import numpy as np

from nova_g0.loss import next_token_cross_entropy_with_gradient
from nova_g0.model import TransformerConfig, TransformerG0


def finite_difference_parameter(model, ids, upstream, parameter, index, epsilon=1e-3):
    original = float(parameter[index])
    parameter[index] = original + epsilon
    positive = float(np.sum(model.forward(ids) * upstream))
    parameter[index] = original - epsilon
    negative = float(np.sum(model.forward(ids) * upstream))
    parameter[index] = original
    return (positive - negative) / (2.0 * epsilon)


class TransformerBackwardTests(unittest.TestCase):
    def setUp(self):
        self.config = TransformerConfig(
            vocab_size=9, max_context=5, d_model=4,
            num_heads=2, num_layers=1, d_ff=6,
        )
        self.model = TransformerG0(self.config, seed=71)
        self.ids = np.array([1, 2, 1], dtype=np.int64)
        rng = np.random.default_rng(707)
        self.upstream = rng.normal(size=(3, 9)).astype(np.float32)

    def test_cached_forward_matches_regular_forward(self):
        regular = self.model.forward(self.ids)
        cached, cache = self.model.forward_with_cache(self.ids)
        np.testing.assert_array_equal(cached, regular)
        self.assertEqual(len(cache["layers"]), 1)

    def test_backward_returns_finite_gradient_for_every_parameter(self):
        _, cache = self.model.forward_with_cache(self.ids)
        gradients = self.model.backward(self.upstream, cache)
        parameters = self.model.parameter_arrays()
        self.assertEqual(set(gradients), set(parameters))
        for name, parameter in parameters.items():
            with self.subTest(parameter=name):
                self.assertEqual(gradients[name].shape, parameter.shape)
                self.assertTrue(np.all(np.isfinite(gradients[name])))

    def test_every_parameter_group_matches_finite_difference(self):
        _, cache = self.model.forward_with_cache(self.ids)
        gradients = self.model.backward(self.upstream, cache)
        parameters = self.model.parameter_arrays()
        for name, parameter in parameters.items():
            index = tuple(0 for _ in parameter.shape)
            with self.subTest(parameter=name, index=index):
                numerical = finite_difference_parameter(
                    self.model, self.ids, self.upstream, parameter, index
                )
                analytical = float(gradients[name][index])
                self.assertAlmostEqual(analytical, numerical, delta=1.5e-2)

    def test_loss_gradient_connects_to_full_model_backward(self):
        logits, cache = self.model.forward_with_cache(self.ids)
        targets = np.array([2, 3, 4], dtype=np.int64)
        loss, logits_gradient = next_token_cross_entropy_with_gradient(logits, targets)
        gradients = self.model.backward(logits_gradient, cache)
        self.assertTrue(np.isfinite(loss))
        self.assertEqual(set(gradients), set(self.model.parameter_arrays()))
        self.assertGreater(float(np.linalg.norm(gradients["lm_head"])), 0.0)

    def test_rejects_wrong_logits_gradient_shape(self):
        _, cache = self.model.forward_with_cache(self.ids)
        with self.assertRaises(ValueError):
            self.model.backward(np.ones((3, 8), dtype=np.float32), cache)

    def test_rejects_non_finite_logits_gradient(self):
        _, cache = self.model.forward_with_cache(self.ids)
        bad_gradient = np.ones((3, 9), dtype=np.float32)
        bad_gradient[0, 0] = np.nan
        with self.assertRaises(ValueError):
            self.model.backward(bad_gradient, cache)


if __name__ == "__main__":
    unittest.main()

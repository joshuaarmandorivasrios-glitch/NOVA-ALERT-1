import unittest

import numpy as np

from nova_g0.attention import (
    causal_attention,
    causal_attention_backward,
    causal_mask,
    stable_softmax,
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
        gradient[index] = (plus - minus) / (2.0 * epsilon)
        iterator.iternext()
    return gradient


class CausalMaskTests(unittest.TestCase):
    def test_mask_blocks_future_positions(self):
        expected = np.array(
            [[True, False, False], [True, True, False], [True, True, True]],
            dtype=np.bool_,
        )
        np.testing.assert_array_equal(causal_mask(3), expected)

    def test_mask_rejects_invalid_lengths(self):
        for value in (0, -1):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    causal_mask(value)
        with self.assertRaises(TypeError):
            causal_mask(True)


class SoftmaxTests(unittest.TestCase):
    def test_softmax_is_finite_and_sums_to_one(self):
        result = stable_softmax(np.array([[1000.0, 1001.0, 999.0]], dtype=np.float32))
        self.assertTrue(np.all(np.isfinite(result)))
        np.testing.assert_allclose(np.sum(result, axis=-1), [1.0], rtol=1e-6)

    def test_softmax_rejects_non_finite_values(self):
        with self.assertRaises(ValueError):
            stable_softmax(np.array([1.0, np.nan], dtype=np.float32))


class CausalAttentionTests(unittest.TestCase):
    def test_future_positions_receive_zero_attention(self):
        q = np.ones((2, 4, 3), dtype=np.float32)
        k = np.ones((2, 4, 3), dtype=np.float32)
        v = np.arange(24, dtype=np.float32).reshape(2, 4, 3)
        output, weights = causal_attention(q, k, v)
        self.assertEqual(output.shape, (2, 4, 3))
        self.assertEqual(weights.shape, (2, 4, 4))
        for row in range(4):
            np.testing.assert_array_equal(weights[:, row, row + 1 :], 0.0)
        np.testing.assert_allclose(weights.sum(axis=-1), 1.0, rtol=1e-6)
        self.assertTrue(np.all(np.isfinite(output)))

    def test_future_tokens_cannot_change_earlier_outputs(self):
        rng = np.random.default_rng(7)
        q = rng.normal(size=(2, 5, 4)).astype(np.float32)
        k = rng.normal(size=(2, 5, 4)).astype(np.float32)
        v = rng.normal(size=(2, 5, 6)).astype(np.float32)
        baseline, _ = causal_attention(q, k, v)
        k_changed = k.copy()
        v_changed = v.copy()
        k_changed[:, 3:, :] += 100.0
        v_changed[:, 3:, :] -= 100.0
        changed, _ = causal_attention(q, k_changed, v_changed)
        np.testing.assert_allclose(baseline[:, :3, :], changed[:, :3, :], atol=1e-6)

    def test_attention_rejects_bad_shapes(self):
        with self.assertRaises(ValueError):
            causal_attention(np.ones((3, 4)), np.ones((3, 4)), np.ones((3, 4)))

    def test_backward_matches_finite_differences(self):
        rng = np.random.default_rng(404)
        q = rng.normal(size=(1, 3, 2)).astype(np.float32)
        k = rng.normal(size=(1, 3, 2)).astype(np.float32)
        v = rng.normal(size=(1, 3, 2)).astype(np.float32)
        upstream = rng.normal(size=(1, 3, 2)).astype(np.float32)
        output, weights = causal_attention(q, k, v)
        dq, dk, dv = causal_attention_backward(upstream, q, k, v, weights)

        def objective():
            return float(np.sum(causal_attention(q, k, v)[0] * upstream))

        np.testing.assert_allclose(dq, numerical_gradient(objective, q), rtol=5e-3, atol=5e-3)
        np.testing.assert_allclose(dk, numerical_gradient(objective, k), rtol=5e-3, atol=5e-3)
        np.testing.assert_allclose(dv, numerical_gradient(objective, v), rtol=5e-3, atol=5e-3)

    def test_backward_shapes_and_future_key_gradients(self):
        q = np.ones((2, 4, 3), dtype=np.float32)
        k = np.ones((2, 4, 3), dtype=np.float32)
        v = np.ones((2, 4, 5), dtype=np.float32)
        output, weights = causal_attention(q, k, v)
        dq, dk, dv = causal_attention_backward(np.ones_like(output), q, k, v, weights)
        self.assertEqual(dq.shape, q.shape)
        self.assertEqual(dk.shape, k.shape)
        self.assertEqual(dv.shape, v.shape)
        self.assertTrue(np.all(np.isfinite(dq)))
        self.assertTrue(np.all(np.isfinite(dk)))
        self.assertTrue(np.all(np.isfinite(dv)))

    def test_backward_rejects_invalid_gradient_shape(self):
        q = np.ones((1, 2, 3), dtype=np.float32)
        k = np.ones_like(q)
        v = np.ones_like(q)
        output, weights = causal_attention(q, k, v)
        with self.assertRaises(ValueError):
            causal_attention_backward(np.ones((1, 2, 4)), q, k, v, weights)


if __name__ == "__main__":
    unittest.main()

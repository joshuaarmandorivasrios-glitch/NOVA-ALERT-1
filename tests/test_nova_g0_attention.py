import unittest

import numpy as np

from nova_g0.attention import causal_attention, causal_mask, stable_softmax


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


if __name__ == "__main__":
    unittest.main()

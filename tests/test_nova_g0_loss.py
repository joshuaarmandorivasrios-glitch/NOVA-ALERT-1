import unittest

import numpy as np

from nova_g0.loss import next_token_cross_entropy, next_token_cross_entropy_with_gradient


class NextTokenCrossEntropyTests(unittest.TestCase):
    def test_zero_loss_for_overwhelming_correct_logit(self):
        logits = np.array([[0.0, 100.0, 0.0]], dtype=np.float32)
        loss = next_token_cross_entropy(logits, [1])
        self.assertGreaterEqual(loss, 0.0)
        self.assertLess(loss, 1e-6)

    def test_uniform_logits_match_log_vocab_size(self):
        logits = np.zeros((3, 8), dtype=np.float32)
        loss = next_token_cross_entropy(logits, [0, 3, 7])
        self.assertAlmostEqual(loss, float(np.log(8.0)), places=6)

    def test_stable_for_large_logits(self):
        logits = np.array([[10000.0, 9999.0, 9998.0]], dtype=np.float64)
        loss = next_token_cross_entropy(logits, [0])
        self.assertTrue(np.isfinite(loss))
        self.assertGreaterEqual(loss, 0.0)

    def test_ignore_index_excludes_padding_targets(self):
        logits = np.zeros((3, 4), dtype=np.float32)
        loss = next_token_cross_entropy(logits, [2, -100, 1], ignore_index=-100)
        self.assertAlmostEqual(loss, float(np.log(4.0)), places=6)

    def test_rejects_shape_mismatch_and_invalid_targets(self):
        with self.assertRaises(ValueError):
            next_token_cross_entropy(np.zeros((2, 4)), [1])
        with self.assertRaises(ValueError):
            next_token_cross_entropy(np.zeros((1, 4)), [4])
        with self.assertRaises(ValueError):
            next_token_cross_entropy(np.zeros((1, 4)), [-1])

    def test_rejects_non_finite_logits_and_empty_valid_targets(self):
        with self.assertRaises(ValueError):
            next_token_cross_entropy(np.array([[np.nan, 0.0]]), [0])
        with self.assertRaises(ValueError):
            next_token_cross_entropy(np.zeros((2, 4)), [-100, -100], ignore_index=-100)

    def test_rejects_non_integer_targets(self):
        with self.assertRaises(TypeError):
            next_token_cross_entropy(np.zeros((1, 4)), [1.5])

    def test_gradient_matches_finite_differences(self):
        logits = np.array([[0.2, -0.4, 0.7], [1.1, 0.3, -0.2]], dtype=np.float64)
        targets = [2, 0]
        loss, gradient = next_token_cross_entropy_with_gradient(logits, targets)
        self.assertAlmostEqual(loss, next_token_cross_entropy(logits, targets), places=12)
        epsilon = 1e-6
        for row, column in [(0, 0), (0, 2), (1, 1), (1, 0)]:
            plus = logits.copy()
            minus = logits.copy()
            plus[row, column] += epsilon
            minus[row, column] -= epsilon
            numerical = (
                next_token_cross_entropy(plus, targets)
                - next_token_cross_entropy(minus, targets)
            ) / (2 * epsilon)
            self.assertAlmostEqual(gradient[row, column], numerical, places=7)

    def test_gradient_rows_sum_to_zero(self):
        logits = np.array([[0.1, 0.2, 0.3], [2.0, -1.0, 0.0]])
        _, gradient = next_token_cross_entropy_with_gradient(logits, [1, 2])
        np.testing.assert_allclose(gradient.sum(axis=1), [0.0, 0.0], atol=1e-12)

    def test_ignored_targets_have_zero_gradient(self):
        logits = np.zeros((3, 4), dtype=np.float64)
        _, gradient = next_token_cross_entropy_with_gradient(
            logits, [2, -100, 1], ignore_index=-100
        )
        np.testing.assert_array_equal(gradient[1], np.zeros(4))
        self.assertAlmostEqual(float(gradient[0, 2]), -0.375, places=12)
        self.assertAlmostEqual(float(gradient[2, 1]), -0.375, places=12)

    def test_gradient_does_not_modify_input_logits(self):
        logits = np.array([[0.0, 1.0, -1.0]], dtype=np.float64)
        original = logits.copy()
        next_token_cross_entropy_with_gradient(logits, [1])
        np.testing.assert_array_equal(logits, original)


if __name__ == "__main__":
    unittest.main()

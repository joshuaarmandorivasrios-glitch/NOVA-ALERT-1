import unittest

import numpy as np

from nova_g0.loss import next_token_cross_entropy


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


if __name__ == "__main__":
    unittest.main()

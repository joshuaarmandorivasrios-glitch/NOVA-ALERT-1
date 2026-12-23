import unittest

import numpy as np

from nova_g0.model import TransformerConfig, TransformerG0


class TransformerConfigTests(unittest.TestCase):
    def test_rejects_incompatible_head_dimensions(self):
        with self.assertRaises(ValueError):
            TransformerConfig(d_model=63, num_heads=4)

    def test_rejects_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            TransformerConfig(num_layers=0)


class TransformerG0Tests(unittest.TestCase):
    def test_default_model_has_expected_dimensions_and_parameter_count(self):
        model = TransformerG0(seed=11)
        logits = model.forward([65, 66, 67])
        self.assertEqual(logits.shape, (3, 256))
        self.assertEqual(logits.dtype, np.float32)
        self.assertEqual(model.parameter_count, 108_288)
        self.assertTrue(np.all(np.isfinite(logits)))

    def test_same_seed_reproduces_logits(self):
        ids = [72, 111, 108, 97]
        first = TransformerG0(seed=19).forward(ids)
        second = TransformerG0(seed=19).forward(ids)
        np.testing.assert_array_equal(first, second)

    def test_different_seed_changes_initial_logits(self):
        ids = [72, 111]
        first = TransformerG0(seed=19).forward(ids)
        second = TransformerG0(seed=20).forward(ids)
        self.assertFalse(np.allclose(first, second))

    def test_future_tokens_do_not_change_previous_logits(self):
        model = TransformerG0(seed=23)
        prefix = model.forward([10, 20, 30])
        extended = model.forward([10, 20, 30, 40, 50])
        np.testing.assert_allclose(prefix, extended[:3], rtol=1e-5, atol=1e-5)

    def test_rejects_empty_long_invalid_and_non_integer_sequences(self):
        model = TransformerG0()
        for ids in ([], [1] * 129):
            with self.subTest(ids_length=len(ids)):
                with self.assertRaises(ValueError):
                    model.forward(ids)
        with self.assertRaises(ValueError):
            model.forward([256])
        with self.assertRaises(TypeError):
            model.forward([1.5, 2.0])
        with self.assertRaises(TypeError):
            model.forward([True])

    def test_next_token_logits_returns_last_position(self):
        model = TransformerG0(seed=29)
        ids = [1, 2, 3]
        np.testing.assert_array_equal(model.next_token_logits(ids), model.forward(ids)[-1])


if __name__ == "__main__":
    unittest.main()

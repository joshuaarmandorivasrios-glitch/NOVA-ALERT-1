import unittest
from unittest.mock import patch
import numpy as np
from nova_g0.generation import generate
from nova_g0.inference import append_token, generate_cached, prefill
from nova_g0.model import TransformerConfig, TransformerG0

class KVCacheInferenceTests(unittest.TestCase):
    def make_model(self):
        return TransformerG0(TransformerConfig(vocab_size=16, max_context=6, d_model=8, num_heads=2, num_layers=2, d_ff=12), seed=31)

    def test_prefill_logits_match_full_forward(self):
        model, ids = self.make_model(), [1, 2, 3, 4]
        cache = prefill(model, ids)
        np.testing.assert_allclose(cache.logits, model.next_token_logits(ids), rtol=1e-5, atol=1e-5)
        self.assertEqual(cache.length, len(ids))

    def test_incremental_logits_match_full_forward_for_each_prefix(self):
        model, ids = self.make_model(), [2, 5, 1, 9, 3]
        cache = prefill(model, ids[:2])
        for end in range(2, len(ids)):
            append_token(model, cache, ids[end])
            np.testing.assert_allclose(cache.logits, model.next_token_logits(ids[:end + 1]), rtol=2e-5, atol=2e-5)

    def test_cache_arrays_have_expected_shapes(self):
        model = self.make_model()
        cache = prefill(model, [1, 2, 3])
        expected = (model.config.num_heads, 3, model.config.d_model // model.config.num_heads)
        for item in cache.keys + cache.values:
            self.assertEqual(item.shape, expected)
            self.assertTrue(np.all(np.isfinite(item)))

    def test_cached_greedy_matches_reference_generation(self):
        model, prompt = self.make_model(), [1, 2, 3]
        self.assertEqual(generate_cached(model, prompt, max_new_tokens=10, temperature=0), generate(model, prompt, max_new_tokens=10, temperature=0))

    def test_cached_sampling_is_reproducible(self):
        model = self.make_model()
        kwargs = dict(max_new_tokens=8, top_k=5, top_p=0.9, seed=73)
        self.assertEqual(generate_cached(model, [1, 2], **kwargs), generate_cached(model, [1, 2], **kwargs))

    def test_context_window_rebuild_matches_reference(self):
        model, prompt = self.make_model(), [1, 2, 3, 4, 5, 6, 7, 8]
        self.assertEqual(generate_cached(model, prompt, max_new_tokens=9, temperature=0), generate(model, prompt, max_new_tokens=9, temperature=0))

    def test_eos_is_included_and_stops(self):
        model = self.make_model()
        cache = prefill(model, [1])
        logits = np.zeros(model.config.vocab_size, dtype=np.float32)
        logits[7] = 20
        cache.logits = logits
        with patch("nova_g0.inference.prefill", return_value=cache):
            self.assertEqual(generate_cached(model, [1], max_new_tokens=20, temperature=0, eos_token_id=7), [7])

    def test_append_rejects_cache_from_another_model(self):
        first, second = self.make_model(), self.make_model()
        with self.assertRaises(ValueError):
            append_token(second, prefill(first, [1, 2]), 3)

    def test_append_rejects_context_overflow_without_mutation(self):
        model = self.make_model()
        cache = prefill(model, [1, 2, 3, 4, 5, 6])
        before = cache.logits.copy()
        with self.assertRaises(ValueError):
            append_token(model, cache, 7)
        self.assertEqual(cache.length, 6)
        np.testing.assert_array_equal(cache.logits, before)

    def test_invalid_token_does_not_mutate_cache(self):
        model = self.make_model()
        cache = prefill(model, [1, 2])
        before = cache.logits.copy()
        with self.assertRaises(ValueError):
            append_token(model, cache, model.config.vocab_size)
        self.assertEqual(cache.length, 2)
        np.testing.assert_array_equal(cache.logits, before)

    def test_prefill_truncates_to_context_limit(self):
        model = self.make_model()
        cache = prefill(model, [1, 2, 3, 4, 5, 6, 7, 8])
        np.testing.assert_allclose(cache.logits, model.next_token_logits([3, 4, 5, 6, 7, 8]), rtol=2e-5, atol=2e-5)
        self.assertEqual(cache.length, model.config.max_context)

    def test_prefill_accepts_numpy_integer_array(self):
        model = self.make_model()
        cache = prefill(model, np.asarray([2, 4, 6, 8], dtype=np.int64))
        np.testing.assert_allclose(cache.logits, model.next_token_logits([2, 4, 6, 8]), rtol=1e-5, atol=1e-5)

    def test_zero_generation_returns_empty(self):
        self.assertEqual(generate_cached(self.make_model(), [1], max_new_tokens=0), [])

    def test_rejects_invalid_arguments(self):
        model = self.make_model()
        with self.assertRaises(ValueError):
            generate_cached(model, [])
        with self.assertRaises(TypeError):
            generate_cached(model, [1], max_new_tokens=True)
        with self.assertRaises(ValueError):
            generate_cached(model, [1], max_new_tokens=-1)
        with self.assertRaises(TypeError):
            generate_cached(model, [1.5])
        with self.assertRaises(ValueError):
            generate_cached(model, [model.config.vocab_size])

if __name__ == "__main__":
    unittest.main()

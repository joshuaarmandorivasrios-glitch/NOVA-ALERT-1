import unittest
from unittest.mock import patch

import numpy as np

from nova_g0.generation import generate
from nova_g0.model import TransformerConfig, TransformerG0


class GenerationTests(unittest.TestCase):
    def make_model(self):
        return TransformerG0(
            TransformerConfig(
                vocab_size=8, max_context=4, d_model=8,
                num_heads=2, num_layers=1, d_ff=12,
            ),
            seed=13,
        )

    def test_greedy_generation_matches_manual_autoregressive_steps(self):
        model = self.make_model()
        prompt = [1, 2, 3]
        expected = []
        context = prompt.copy()
        for _ in range(3):
            token = int(np.argmax(model.next_token_logits(context[-4:])))
            expected.append(token)
            context.append(token)
        actual = generate(model, prompt, max_new_tokens=3, temperature=0)
        self.assertEqual(actual, expected)

    def test_sampling_is_reproducible_for_same_seed(self):
        model = self.make_model()
        first = generate(model, [1, 2], max_new_tokens=8, seed=91)
        second = generate(model, [1, 2], max_new_tokens=8, seed=91)
        self.assertEqual(first, second)

    def test_top_k_one_is_greedy(self):
        model = self.make_model()
        greedy = generate(model, [1, 2], max_new_tokens=5, temperature=0)
        restricted = generate(model, [1, 2], max_new_tokens=5, top_k=1, seed=4)
        self.assertEqual(restricted, greedy)

    def test_top_p_and_top_k_return_valid_token_ids(self):
        model = self.make_model()
        output = generate(
            model, [1, 2], max_new_tokens=12, top_k=4, top_p=0.8, seed=7
        )
        self.assertEqual(len(output), 12)
        self.assertTrue(all(0 <= token < model.config.vocab_size for token in output))

    def test_extreme_finite_logits_and_tiny_temperature_remain_stable(self):
        model = self.make_model()
        logits = np.array([1e308, -1e308, 0.0, -1.0, -2.0, -3.0, -4.0, -5.0])
        with patch.object(model, "next_token_logits", return_value=logits):
            output = generate(
                model, [1], max_new_tokens=3,
                temperature=1e-300, top_p=0.9, seed=17,
            )
        self.assertEqual(output, [0, 0, 0])

    def test_rejects_empty_or_non_finite_logits(self):
        model = self.make_model()
        for logits in (
            np.array([], dtype=np.float64),
            np.array([0.0, np.nan, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
            np.array([0.0, np.inf, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
        ):
            with self.subTest(logits=logits):
                with patch.object(model, "next_token_logits", return_value=logits):
                    with self.assertRaises(ValueError):
                        generate(model, [1], max_new_tokens=1)

    def test_eos_stops_generation_and_is_included(self):
        model = self.make_model()
        logits = np.zeros(model.config.vocab_size, dtype=np.float32)
        logits[5] = 10
        with patch.object(model, "next_token_logits", return_value=logits):
            output = generate(
                model, [1], max_new_tokens=10, temperature=0, eos_token_id=5
            )
        self.assertEqual(output, [5])

    def test_long_prompt_is_truncated_to_model_context(self):
        model = self.make_model()
        observed = []
        original = model.next_token_logits

        def capture(ids):
            observed.append(list(ids))
            return original(ids)

        with patch.object(model, "next_token_logits", side_effect=capture):
            generate(model, [1, 2, 3, 4, 5, 6], max_new_tokens=2, temperature=0)
        self.assertEqual(observed[0], [3, 4, 5, 6])
        self.assertEqual(len(observed[1]), 4)

    def test_zero_new_tokens_returns_empty_list(self):
        self.assertEqual(generate(self.make_model(), [1], max_new_tokens=0), [])

    def test_rejects_invalid_prompts_and_generation_limits(self):
        model = self.make_model()
        for prompt in ([],):
            with self.assertRaises(ValueError):
                generate(model, prompt)
        with self.assertRaises(TypeError):
            generate(model, [1.5])
        with self.assertRaises(TypeError):
            generate(model, [True])
        with self.assertRaises(ValueError):
            generate(model, [8])
        with self.assertRaises(ValueError):
            generate(model, [1], max_new_tokens=-1)
        with self.assertRaises(TypeError):
            generate(model, [1], max_new_tokens=1.5)

    def test_public_generation_api_cached_route_matches_reference(self):
        model = self.make_model()
        prompt = [1, 2, 3, 4, 5]
        for temperature, kwargs in ((0, {}), (0.8, {"top_k": 4, "top_p": 0.9, "seed": 31})):
            with self.subTest(temperature=temperature):
                plain = generate(model, prompt, max_new_tokens=7, temperature=temperature, **kwargs)
                cached = generate(model, prompt, max_new_tokens=7, temperature=temperature, use_cache=True, **kwargs)
                self.assertEqual(cached, plain)

    def test_public_generation_api_cached_route_handles_context_rollover(self):
        model = self.make_model()
        prompt = [1, 2, 3, 4]
        self.assertEqual(
            generate(model, prompt, max_new_tokens=9, temperature=0),
            generate(model, prompt, max_new_tokens=9, temperature=0, use_cache=True),
        )

    def test_public_generation_api_rejects_non_boolean_cache_flag(self):
        with self.assertRaises(TypeError):
            generate(self.make_model(), [1], use_cache=1)

    def test_rejects_invalid_sampling_parameters(self):
        model = self.make_model()
        for kwargs in (
            {"temperature": -1},
            {"temperature": float("nan")},
            {"top_k": 0},
            {"top_k": 9},
            {"top_k": True},
            {"top_p": 0},
            {"top_p": 1.1},
            {"eos_token_id": 8},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises((TypeError, ValueError)):
                    generate(model, [1], **kwargs)


    def test_no_repeat_unigram_blocks_tokens_already_in_context(self):
        model = self.make_model()
        logits = np.zeros(model.config.vocab_size, dtype=np.float32)
        logits[1] = 10
        logits[2] = 9
        with patch.object(model, "next_token_logits", return_value=logits):
            output = generate(
                model, [1, 2], max_new_tokens=1, temperature=0,
                no_repeat_ngram_size=1,
            )
        self.assertEqual(output, [0])

    def test_repetition_penalty_changes_repeated_token_preference(self):
        model = self.make_model()
        logits = np.zeros(model.config.vocab_size, dtype=np.float32)
        logits[1] = 10
        logits[2] = 9
        with patch.object(model, "next_token_logits", return_value=logits):
            output = generate(
                model, [1], max_new_tokens=1, temperature=0,
                repetition_penalty=2.0,
            )
        self.assertEqual(output, [2])

    def test_repetition_controls_are_identical_with_and_without_cache(self):
        model = self.make_model()
        kwargs = {
            "max_new_tokens": 8, "temperature": 0.8, "top_k": 6,
            "top_p": 0.95, "seed": 29029,
            "repetition_penalty": 1.25, "no_repeat_ngram_size": 2,
        }
        plain = generate(model, [1, 2, 3], **kwargs)
        cached = generate(model, [1, 2, 3], use_cache=True, **kwargs)
        self.assertEqual(cached, plain)

    def test_repetition_controls_reject_invalid_values(self):
        model = self.make_model()
        for kwargs in (
            {"repetition_penalty": 0.9},
            {"repetition_penalty": float("inf")},
            {"repetition_penalty": True},
            {"no_repeat_ngram_size": -1},
            {"no_repeat_ngram_size": 1.5},
            {"no_repeat_ngram_size": True},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises((TypeError, ValueError)):
                    generate(model, [1], **kwargs)

    def test_no_repeat_fails_clearly_if_every_token_is_banned(self):
        model = TransformerG0(
            TransformerConfig(
                vocab_size=8, max_context=8, d_model=8,
                num_heads=2, num_layers=1, d_ff=12,
            ),
            seed=13,
        )
        with self.assertRaisesRegex(ValueError, "bloqueó todo el vocabulario"):
            generate(
                model, list(range(model.config.vocab_size)),
                max_new_tokens=1, temperature=0, no_repeat_ngram_size=1,
            )


if __name__ == "__main__":
    unittest.main()

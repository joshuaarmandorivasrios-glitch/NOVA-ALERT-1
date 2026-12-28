import unittest
from scripts.run_nova_g0_4_position_ablation import build_report, evaluate_condition, make_sequences

class NovaG04PositionAblationTests(unittest.TestCase):
    def test_sequence_fixture_is_stable(self):
        self.assertEqual(make_sequences((1, 2), range(6)), make_sequences((1, 2), range(6)))
        self.assertEqual(len(make_sequences((1, 2), range(6))), 12)

    def test_zero_position_condition_keeps_embedding_exactly_zero(self):
        result = evaluate_condition(11, 2, zero_positions=True)
        self.assertEqual(result["updates"], 2)
        self.assertEqual(result["position_embedding_max_abs"], 0.0)

    def test_both_conditions_report_same_splits(self):
        expected = {"train", "known_rule_unseen_starts", "unseen_rule"}
        for zero in (False, True):
            result = evaluate_condition(11, 2, zero_positions=zero)
            self.assertEqual(set(result) - {"seed", "updates", "position_embedding_max_abs"}, expected)

    def test_report_is_reproducible(self):
        first = build_report((11, 29), 2)
        self.assertEqual(first, build_report((11, 29), 2))
        self.assertEqual(set(first["conditions"]), {"baseline", "zero_position_embeddings"})

    def test_rejects_invalid_configuration(self):
        for seeds, steps in (((), 1), ((1, 1), 1), ((True,), 1), ((1,), 0), ((1,), True)):
            with self.subTest(seeds=seeds, steps=steps):
                with self.assertRaises(ValueError):
                    build_report(seeds, steps)

if __name__ == "__main__":
    unittest.main()

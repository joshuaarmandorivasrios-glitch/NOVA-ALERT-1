import unittest

import numpy as np

from scripts.run_nova_g0_9_position_length_diagnostic import (
    build_report, build_splits, contextual_metrics, run_condition,
)


class NovaG09PositionLengthTests(unittest.TestCase):
    def test_splits_are_disjoint_and_reproducible(self):
        train, validation, heldout = build_splits(3)
        self.assertEqual(len(train), 36)
        self.assertEqual(len(validation), 12)
        self.assertEqual(len(heldout), 8)
        self.assertFalse(set(map(tuple, train)) & set(map(tuple, validation)))
        self.assertFalse(set(map(tuple, train)) & set(map(tuple, heldout)))
        self.assertEqual(build_splits(3), (train, validation, heldout))

    def test_zero_position_embedding_stays_exactly_zero_after_training(self):
        row = run_condition(3, 11, "zero_position", epochs=1)
        self.assertEqual(row["updates"], 36)
        self.assertEqual(row["position_embedding_max_abs"], 0.0)

    def test_paired_conditions_share_splits_and_budget(self):
        baseline = run_condition(3, 11, "learned_absolute", epochs=1)
        zero = run_condition(3, 11, "zero_position", epochs=1)
        self.assertEqual(baseline["train_fingerprint"], zero["train_fingerprint"])
        self.assertEqual(baseline["validation_fingerprint"], zero["validation_fingerprint"])
        self.assertEqual(baseline["heldout_fingerprint"], zero["heldout_fingerprint"])
        self.assertEqual(baseline["updates"], zero["updates"])

    def test_report_contains_length_and_position_metrics(self):
        report = build_report((11,), epochs=1, heldout_increments=(3,))
        metrics = report["folds"][0]["conditions"]["zero_position"]["summary"]
        for name in ("known_rule_same_length", "known_rule_extrapolated_length",
                     "known_rule_shifted_position", "known_rule_shifted_position_2", "heldout_rule"):
            self.assertIn(f"{name}.contextual_accuracy", metrics)
            self.assertIn(f"{name}.contextual_loss", metrics)

    def test_rejects_invalid_arguments_and_context_overflow(self):
        for seeds, epochs, rules in (((), 1, (3,)), ((11, 11), 1, (3,)),
                                     ((True,), 1, (3,)), ((11,), 0, (3,)),
                                     ((11,), True, (3,)), ((11,), 1, (3, 3)),
                                     ((11,), 1, (8,))):
            with self.subTest(seeds=seeds, epochs=epochs, rules=rules):
                with self.assertRaises((TypeError, ValueError)):
                    build_report(seeds, epochs=epochs, heldout_increments=rules)
        from nova_g0.model import TransformerConfig, TransformerG0
        model = TransformerG0(TransformerConfig(vocab_size=8, max_context=3, d_model=4,
                              num_heads=2, num_layers=1, d_ff=4), seed=1)
        with self.assertRaises(ValueError):
            contextual_metrics(model, [[1, 2, 3, 4, 5]])


if __name__ == "__main__":
    unittest.main()

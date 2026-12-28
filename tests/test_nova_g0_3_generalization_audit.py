import tempfile
import unittest
from pathlib import Path

from scripts.run_nova_g0_3_generalization_audit import (
    build_report,
    make_sequences,
    oracle_accuracy,
    overlap_audit,
    run_seed,
)


class NovaG03GeneralizationAuditTests(unittest.TestCase):
    def test_split_counts_and_disjoint_sequence_starts(self):
        train = make_sequences((1, 2), range(6))
        held = make_sequences((1, 2), range(6, 8))
        self.assertEqual(len(train), 12)
        self.assertEqual(len(held), 4)
        self.assertTrue(set(map(tuple, train)).isdisjoint(set(map(tuple, held))))

    def test_oracle_solves_contextual_rule_for_all_splits(self):
        for sequences in (
            make_sequences((1, 2), range(6)),
            make_sequences((1, 2), range(6, 8)),
            make_sequences((3,), range(8)),
        ):
            self.assertEqual(oracle_accuracy(sequences), 1.0)

    def test_overlap_audit_exposes_shared_edges(self):
        train = make_sequences((1, 2), range(6))
        held = make_sequences((1, 2), range(6, 8))
        audit = overlap_audit(train, held)
        self.assertGreater(audit["shared_transitions"], 0)
        self.assertEqual(
            audit["shared_transitions"] + audit["test_transitions_not_seen"],
            audit["test_unique_transitions"],
        )

    def test_report_is_reproducible_and_keeps_splits_explicit(self):
        first = build_report((11, 29), 3)
        second = build_report((11, 29), 3)
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "completed")
        self.assertEqual(len(first["per_seed"]), 2)
        self.assertIn("train_vs_unseen_rule", first["split_integrity"])

    def test_seed_runner_reports_all_three_splits(self):
        result = run_seed(73, 2)
        self.assertEqual(result["updates"], 2)
        self.assertEqual(
            set(result) - {"seed", "updates"},
            {"train", "known_rule_unseen_starts", "unseen_rule"},
        )
        for split in ("train", "known_rule_unseen_starts", "unseen_rule"):
            self.assertGreater(result[split]["loss"], 0)
            self.assertGreaterEqual(result[split]["contextual_accuracy"], 0)
            self.assertLessEqual(result[split]["contextual_accuracy"], 1)

    def test_rejects_invalid_seeds_and_steps(self):
        with self.assertRaises(ValueError):
            build_report((), 1)
        with self.assertRaises(ValueError):
            build_report((1, 1), 1)
        with self.assertRaises(ValueError):
            build_report((1,), 0)


if __name__ == "__main__":
    unittest.main()

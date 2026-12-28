import unittest

from scripts.run_nova_g0_8_representation_diagnostic import (
    build_report, contextual_metrics, run_fold,
)


class NovaG08RepresentationDiagnosticTests(unittest.TestCase):
    def test_fold_reports_three_distinct_splits_and_oracle(self):
        result = run_fold(3, 11, epochs=1)
        self.assertEqual(result["updates"], 36)
        self.assertEqual(result["train"]["sequences"], 36)
        self.assertEqual(result["validation"]["sequences"], 12)
        self.assertEqual(result["heldout"]["sequences"], 8)
        self.assertEqual(result["heldout_oracle_accuracy"], 1.0)
        self.assertEqual(result["train_heldout_transition_overlap"], 0)
        self.assertEqual(len(result["history"]), 1)
        for split in ("train", "validation", "heldout"):
            self.assertGreaterEqual(result[split]["contextual_accuracy"], 0.0)
            self.assertLessEqual(result[split]["contextual_accuracy"], 1.0)
            self.assertGreater(result[split]["contextual_loss"], 0.0)

    def test_report_is_reproducible_and_contains_per_seed_statistics(self):
        kwargs = {"epochs": 1, "heldout_increments": (1, 2)}
        first = build_report((11,), **kwargs)
        second = build_report((11,), **kwargs)
        self.assertEqual(first, second)
        self.assertEqual(len(first["folds"]), 2)
        for fold in first["folds"]:
            self.assertIn("train.contextual_accuracy", fold["summary"])
            self.assertIn("validation.contextual_accuracy", fold["summary"])
            self.assertIn("heldout.contextual_accuracy", fold["summary"])
            self.assertEqual(fold["summary"]["heldout_oracle_accuracy"]["mean"], 1.0)

    def test_rejects_invalid_configuration(self):
        invalid = (
            ((), {"epochs": 1}),
            ((11, 11), {"epochs": 1}),
            ((True,), {"epochs": 1}),
            ((11,), {"epochs": 0}),
            ((11,), {"epochs": True}),
            ((11,), {"epochs": 1, "heldout_increments": ()}),
            ((11,), {"epochs": 1, "heldout_increments": (8,)}),
            ((11,), {"epochs": 1, "heldout_increments": (1, 1)}),
        )
        for seeds, kwargs in invalid:
            with self.subTest(seeds=seeds, kwargs=kwargs), self.assertRaises((TypeError, ValueError)):
                build_report(seeds, **kwargs)


if __name__ == "__main__":
    unittest.main()

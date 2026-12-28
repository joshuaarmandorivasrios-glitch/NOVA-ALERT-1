import unittest

from scripts.run_nova_g0_10_training_coverage import (
    UPDATES_PER_EPOCH,
    build_report,
    build_splits,
    run_fold,
)


class NovaG010TrainingCoverageTests(unittest.TestCase):
    def test_splits_are_disjoint_and_coverage_changes_only_train(self):
        for count, expected in ((2, 12), (4, 24), (6, 36)):
            train, validation, heldout = build_splits(3, count)
            self.assertEqual(len(train), expected)
            self.assertEqual(len(validation), 12)
            self.assertEqual(len(heldout), 8)
            self.assertFalse(set(map(tuple, train)) & set(map(tuple, validation)))
            self.assertEqual(build_splits(3, count), (train, validation, heldout))

    def test_all_coverage_conditions_use_the_same_update_budget(self):
        rows = [
            run_fold(3, 11, train_start_count=count, epochs=1)
            for count in (2, 4, 6)
        ]
        self.assertEqual([row["updates"] for row in rows], [UPDATES_PER_EPOCH] * 3)
        self.assertEqual([row["train_sequence_count"] for row in rows], [12, 24, 36])
        self.assertTrue(all(row["validation_sequence_count"] == 12 for row in rows))
        self.assertTrue(all(row["heldout_sequence_count"] == 8 for row in rows))
        self.assertTrue(all(row["train_validation_exact_overlap"] == 0 for row in rows))
        self.assertTrue(all(row["train_heldout_transition_overlap"] == 0 for row in rows))
        self.assertEqual(
            len({row["validation_fingerprint"] for row in rows}), 1
        )
        self.assertEqual(
            len({row["heldout_fingerprint"] for row in rows}), 1
        )

    def test_report_is_reproducible_and_keeps_per_seed_metrics(self):
        kwargs = {
            "epochs": 1,
            "heldout_increments": (3,),
            "train_start_counts": (2, 4, 6),
        }
        first = build_report((11,), **kwargs)
        second = build_report((11,), **kwargs)
        self.assertEqual(first, second)
        conditions = first["folds"][0]["conditions"]
        self.assertEqual([item["train_start_count"] for item in conditions], [2, 4, 6])
        for item in conditions:
            self.assertIn("train.contextual_accuracy", item["summary"])
            self.assertIn("validation.contextual_accuracy", item["summary"])
            self.assertIn("heldout.contextual_accuracy", item["summary"])
            self.assertEqual(item["summary"]["updates"]["mean"], UPDATES_PER_EPOCH)

    def test_rejects_invalid_configuration(self):
        invalid = (
            ((), {"epochs": 1}),
            ((11, 11), {"epochs": 1}),
            ((True,), {"epochs": 1}),
            ((11,), {"epochs": 0}),
            ((11,), {"epochs": True}),
            ((11,), {"epochs": 1, "heldout_increments": (8,)}),
            ((11,), {"epochs": 1, "heldout_increments": (3, 3)}),
            ((11,), {"epochs": 1, "train_start_counts": ()}),
            ((11,), {"epochs": 1, "train_start_counts": (3,)}),
            ((11,), {"epochs": 1, "train_start_counts": (2, 2)}),
        )
        for seeds, kwargs in invalid:
            with self.subTest(seeds=seeds, kwargs=kwargs):
                with self.assertRaises((TypeError, ValueError)):
                    build_report(seeds, **kwargs)


if __name__ == "__main__":
    unittest.main()

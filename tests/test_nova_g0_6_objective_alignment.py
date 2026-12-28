import unittest

from scripts.run_nova_g0_6_objective_alignment import (
    RULE_INCREMENTS, build_report, build_splits, context_target_mask,
    oracle_accuracy, transition_set,
)


class NovaG06ObjectiveAlignmentTests(unittest.TestCase):
    def test_context_mask_excludes_only_unidentifiable_first_target(self):
        self.assertEqual(context_target_mask(7), (False, True, True, True, True, True))
        with self.assertRaises(ValueError):
            context_target_mask(2)

    def test_every_rule_is_held_out_without_transition_overlap(self):
        for increment in RULE_INCREMENTS:
            train, heldout = build_splits(increment)
            self.assertEqual(len(train), 48)
            self.assertEqual(len(heldout), 8)
            self.assertFalse(transition_set(train) & transition_set(heldout))
            self.assertEqual(oracle_accuracy(heldout), 1.0)

    def test_rejects_invalid_rule(self):
        for value in (0, 8, True, 1.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                build_splits(value)

    def test_report_is_reproducible_and_compares_both_objectives(self):
        first = build_report((11,), (2,))
        second = build_report((11,), (2,))
        self.assertEqual(first, second)
        self.assertEqual(len(first["conditions"]), 14)
        self.assertEqual({row["objective"] for row in first["conditions"]},
                         {"all_targets", "context_only"})
        self.assertTrue(all(row["per_seed"][0]["shared_transitions"] == 0
                            for row in first["conditions"]))

    def test_rejects_invalid_seed_and_budget_configuration(self):
        for seeds, budgets in (((11, 11), (2,)), ((True,), (2,)),
                               ((11,), (0,)), ((11,), (2, 1)), ((11,), ())):
            with self.subTest(seeds=seeds, budgets=budgets), self.assertRaises(ValueError):
                build_report(seeds, budgets)


if __name__ == "__main__":
    unittest.main()

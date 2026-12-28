import unittest

from scripts.run_nova_g0_5_rule_holdout import (
    RULE_INCREMENTS,
    build_report,
    build_splits,
    oracle_accuracy,
    transition_set,
)


class NovaG05RuleHoldoutTests(unittest.TestCase):
    def test_each_split_excludes_one_complete_increment(self):
        for heldout_increment in RULE_INCREMENTS:
            train, heldout = build_splits(heldout_increment)
            self.assertEqual(len(train), 48)
            self.assertEqual(len(heldout), 8)
            self.assertTrue(all((seq[1] - seq[0]) % 8 != heldout_increment for seq in train))
            self.assertTrue(all((seq[1] - seq[0]) % 8 == heldout_increment for seq in heldout))

    def test_heldout_transitions_are_disjoint_from_training(self):
        for heldout_increment in RULE_INCREMENTS:
            train, heldout = build_splits(heldout_increment)
            self.assertEqual(transition_set(train) & transition_set(heldout), set())
            self.assertEqual(len(transition_set(heldout) - transition_set(train)), 8)

    def test_oracle_solves_every_heldout_rule(self):
        for heldout_increment in RULE_INCREMENTS:
            _, heldout = build_splits(heldout_increment)
            self.assertEqual(oracle_accuracy(heldout), 1.0)

    def test_report_is_reproducible(self):
        first = build_report((11,), 2)
        second = build_report((11,), 2)
        self.assertEqual(first, second)
        self.assertEqual(len(first["conditions"]), 7)

    def test_rejects_invalid_configuration(self):
        with self.assertRaises(ValueError):
            build_splits(0)
        with self.assertRaises(ValueError):
            build_report((), 1)
        with self.assertRaises(ValueError):
            build_report((11, 11), 1)
        with self.assertRaises(ValueError):
            build_report((11,), 0)


if __name__ == "__main__":
    unittest.main()

import unittest

from scripts.run_nova_g0_13_learning_schedule import (
    build_report, learning_rate_for_step, run_condition,
)


class LearningRateScheduleTests(unittest.TestCase):
    def test_cosine_schedule_has_expected_endpoints_and_is_monotonic(self):
        values = [learning_rate_for_step(i, 5) for i in range(1, 6)]
        self.assertAlmostEqual(values[0], 0.01)
        self.assertAlmostEqual(values[-1], 0.001)
        self.assertTrue(all(a >= b for a, b in zip(values, values[1:])))

    def test_single_update_uses_base_learning_rate(self):
        self.assertAlmostEqual(learning_rate_for_step(1, 1), 0.01)

    def test_rejects_invalid_steps_and_rates(self):
        for args in ((0, 3), (4, 3), (1, 0)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                learning_rate_for_step(*args)
        with self.assertRaises(ValueError):
            learning_rate_for_step(1, 3, base_lr=0)
        with self.assertRaises(ValueError):
            learning_rate_for_step(1, 3, min_ratio=0)
        with self.assertRaises(TypeError):
            learning_rate_for_step(True, 3)

    def test_run_uses_exact_fixed_update_budget(self):
        row = run_condition(11, 8, 1, "cosine_decay")
        self.assertEqual(row["updates"], 42)
        self.assertTrue(row["parameters_finite"])
        self.assertEqual(row["schedule"], "cosine_decay")

    def test_report_keeps_paired_conditions_and_reserved_composition(self):
        report = build_report((11,), epochs=1, model_sizes=(8,))
        self.assertEqual(report["config"]["updates_per_condition"], 42)
        self.assertEqual(len(report["runs"]), 2)
        rows = {row["schedule"]: row for row in report["runs"]}
        self.assertEqual(rows["constant"]["updates"], rows["cosine_decay"]["updates"])
        self.assertEqual(rows["constant"]["train_fingerprint"], rows["cosine_decay"]["train_fingerprint"])
        self.assertEqual(rows["constant"]["composition_fingerprint"], rows["cosine_decay"]["composition_fingerprint"])
        self.assertFalse(report["summaries"][0]["composition_is_selection_signal"])

    def test_report_is_reproducible(self):
        a = build_report((29,), epochs=1, model_sizes=(8,))
        b = build_report((29,), epochs=1, model_sizes=(8,))
        self.assertEqual(a["config"], b["config"])
        for left, right in zip(a["runs"], b["runs"]):
            self.assertEqual(left["trained"], right["trained"])
            self.assertEqual(left["updates"], right["updates"])

    def test_unknown_schedule_is_rejected(self):
        with self.assertRaises(ValueError):
            run_condition(11, 8, 1, "random")


if __name__ == "__main__":
    unittest.main()

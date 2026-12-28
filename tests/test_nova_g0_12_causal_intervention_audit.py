"""Pruebas de contrato para la auditoría causal G0.12."""

import unittest

from scripts.run_nova_g0_12_causal_intervention_audit import (
    _accuracy_for_context,
    _apply_intervention,
    _oracle_accuracy,
    build_report,
)
from scripts.run_nova_g0_11_comprehensive_audit import build_splits, _config
from nova_g0.model import TransformerG0


class NovaG012CausalInterventionTests(unittest.TestCase):
    def test_oracle_solves_every_composition_exactly(self):
        _, _, compositions = build_splits()
        result = _oracle_accuracy(compositions)
        self.assertEqual(result["token_accuracy"], 1.0)
        self.assertEqual(result["exact_sequence_accuracy"], 1.0)
        self.assertEqual(result["tokens"], len(compositions) * 3)

    def test_oracle_does_not_leak_the_first_unidentifiable_target(self):
        row = [0, 1, 2, 3, 5, 6, 1, 3]
        result = _oracle_accuracy([row])
        self.assertEqual(result["tokens"], 3)
        self.assertAlmostEqual(result["token_accuracy"], 2 / 3)
        self.assertEqual(result["exact_sequence_accuracy"], 0.0)

    def test_interventions_operate_on_copy_without_mutating_original(self):
        original = TransformerG0(_config(8), seed=11)
        before = {name: value.copy() for name, value in original.parameter_arrays().items()}
        altered = _apply_intervention(original, "no_position")
        self.assertIsNot(altered, original)
        self.assertTrue((altered.position_embedding == 0).all())
        for name, value in original.parameter_arrays().items():
            self.assertTrue((value == before[name]).all())

    def test_unknown_intervention_is_rejected(self):
        model = TransformerG0(_config(8), seed=11)
        with self.assertRaises(ValueError):
            _apply_intervention(model, "unknown")

    def test_context_metric_is_bounded_and_reports_all_rows(self):
        _, _, compositions = build_splits()
        model = TransformerG0(_config(8), seed=11)
        result = _accuracy_for_context(model, compositions, window=2)
        self.assertGreaterEqual(result["token_accuracy"], 0.0)
        self.assertLessEqual(result["token_accuracy"], 1.0)
        self.assertEqual(result["sequences"], len(compositions))
        self.assertEqual(result["tokens"], sum(len(row) - (3 + 2) for row in compositions))

    def test_report_is_reproducible_and_keeps_all_interventions(self):
        first = build_report((11,), epochs=1, model_sizes=(8,))
        second = build_report((11,), epochs=1, model_sizes=(8,))
        self.assertEqual(first["oracle_control"], second["oracle_control"])
        self.assertEqual(first["runs"][0]["base"], second["runs"][0]["base"])
        self.assertEqual(
            set(first["runs"][0]["interventions"]),
            {"no_position", "no_attention_output", "no_mlp_output"},
        )
        self.assertEqual(first["runs"][0]["updates"], first["config"]["updates_per_condition"])

    def test_report_rejects_invalid_configuration(self):
        with self.assertRaises(ValueError):
            build_report((11, 11), epochs=1, model_sizes=(8,))
        with self.assertRaises(ValueError):
            build_report((11,), epochs=0, model_sizes=(8,))
        with self.assertRaises(ValueError):
            build_report((11,), epochs=1, model_sizes=(12,))


if __name__ == "__main__":
    unittest.main()

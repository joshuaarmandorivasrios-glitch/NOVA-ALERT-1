import copy
import unittest

from nova_g0.corpus_quality import evaluate_examples


def example(example_id, messages):
    return {"example_id": example_id, "messages": messages}


class CorpusQualityTests(unittest.TestCase):
    def test_flags_dialogue_ending_with_user(self):
        report = evaluate_examples([
            example("case-001", [{"role": "user", "content": "¿Puedes ayudarme?"}])
        ])
        self.assertEqual(report["findings_by_code"]["incomplete_final_turn"], 1)

    def test_flags_very_short_assistant_response_as_information(self):
        report = evaluate_examples([
            example("case-002", [
                {"role": "user", "content": "¿Listo?"},
                {"role": "assistant", "content": "Sí."},
            ])
        ])
        finding = next(x for x in report["findings"] if x["code"] == "very_short_assistant_response")
        self.assertEqual(finding["severity"], "info")

    def test_ignores_short_non_target_assistant_context(self):
        report = evaluate_examples([
            example("case-002b", [
                {"role": "user", "content": "¿Cuánto es 18 dividido entre 3?"},
                {"role": "assistant", "content": "Es 5.", "train_target": False},
                {"role": "user", "content": "Creo que te equivocaste."},
                {"role": "assistant", "content": "Tienes razón: es 6.", "train_target": True},
            ])
        ])
        self.assertNotIn("very_short_assistant_response", report["findings_by_code"])

    def test_flags_repeated_assistant_message(self):
        report = evaluate_examples([
            example("case-003", [
                {"role": "assistant", "content": "Puedo ayudarte con eso."},
                {"role": "user", "content": "¿Seguro?"},
                {"role": "assistant", "content": "Puedo ayudarte con eso."},
            ])
        ])
        self.assertEqual(report["findings_by_code"]["repeated_assistant_message"], 1)

    def test_flags_assistant_messages_without_training_target(self):
        report = evaluate_examples([
            example("case-004", [
                {"role": "assistant", "content": "Respuesta de contexto.", "train_target": False},
            ])
        ])
        self.assertEqual(report["findings_by_code"]["no_trainable_assistant_target"], 1)

    def test_flags_near_duplicate_dialogues(self):
        report = evaluate_examples([
            example("case-005", [
                {"role": "user", "content": "Explícame qué es la memoria RAM."},
                {"role": "assistant", "content": "La memoria RAM guarda temporalmente datos que usa el equipo."},
            ]),
            example("case-006", [
                {"role": "user", "content": "Explícame qué es la memoria RAM!"},
                {"role": "assistant", "content": "La memoria RAM guarda temporalmente datos que usa el equipo."},
            ]),
        ])
        self.assertEqual(report["findings_by_code"]["near_duplicate_examples"], 1)

    def test_does_not_mutate_examples(self):
        items = [
            example("case-007", [
                {"role": "user", "content": "Ayuda."},
                {"role": "assistant", "content": "Claro, dime qué necesitas."},
            ])
        ]
        before = copy.deepcopy(items)
        evaluate_examples(items)
        self.assertEqual(items, before)

    def test_threshold_validation(self):
        with self.assertRaises(ValueError):
            evaluate_examples([], near_duplicate_threshold=0)

    def test_empty_report_is_well_formed(self):
        report = evaluate_examples([])
        self.assertEqual(report["examples_evaluated"], 0)
        self.assertEqual(report["findings_count"], 0)
        self.assertEqual(report["findings"], [])


if __name__ == "__main__":
    unittest.main()

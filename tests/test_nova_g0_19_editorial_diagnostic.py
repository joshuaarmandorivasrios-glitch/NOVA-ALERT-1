import csv
import json
import tempfile
import unittest
from pathlib import Path

from scripts.audit_nova_g0_19_editorial_diagnostic import diagnose_corpus


def record(eid, family, user, assistant):
    return {
        "example_id": eid,
        "messages": [{"role": "user", "content": user}, {"role": "assistant", "content": assistant}],
        "metadata": {"task_family": family, "domain": "vida cotidiana"},
        "quality": {"review_status": "pending"},
        "provenance": {"license": "CC-BY-4.0", "license_review": "pending"},
    }


class G019EditorialDiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.review = self.root / "review"
        self.review.mkdir()
        self.output = self.root / "out"
        rows = [
            record("a", "plan", "Organiza un taller.", "Prioriza lo esencial antes de añadir detalles."),
            record("b", "plan", "Organiza una reunión.", "Prioriza lo esencial antes de añadir detalles."),
            record("c", "resumen", "Resume el texto: La reunión se canceló.", "La reunión se canceló el viernes."),
            record("d", "dialogo", "Discrepo sobre la interpretación de la tarea.", "Necesito más contexto para responder."),
            record("e", "matematicas", "¿Cuánto es 2 por 3?", "Son seis."),
        ]
        with (self.review / "train.pending.jsonl").open("w", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_detects_instruction_leakage_and_identical_answers(self):
        report = diagnose_corpus(review_dir=self.review, output_dir=self.output)
        self.assertEqual(report["records_analyzed"], 5)
        self.assertEqual(report["identical_answer_groups_across_distinct_prompts"], 1)
        with (self.output / "train_editorial_diagnostic.csv").open(encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        by_id = {row["example_id"]: row["diagnostic_flags"] for row in rows}
        self.assertIn("instruction_phrase_priority", by_id["a"])
        self.assertIn("identical_answer_for_different_prompts", by_id["b"])
        self.assertIn("source_fidelity_human_review_required", by_id["c"])
        self.assertIn("possible_added_specific_detail_check_source", by_id["c"])
        self.assertIn("generic_dialogue_needs_contextual_review", by_id["d"])
        self.assertIn("factual_or_reasoning_human_review_required", by_id["e"])

    def test_report_and_queue_do_not_contain_conversation_text(self):
        diagnose_corpus(review_dir=self.review, output_dir=self.output)
        for name in ("diagnostic_report.json", "train_editorial_diagnostic.csv", "manifest.json"):
            content = (self.output / name).read_text(encoding="utf-8-sig")
            self.assertNotIn("Organiza un taller", content)
            self.assertNotIn("Prioriza lo esencial", content)

    def test_rejects_non_pending_records(self):
        path = self.review / "train.pending.jsonl"
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        rows[0]["quality"]["review_status"] = "approved"
        path.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "pendientes"):
            diagnose_corpus(review_dir=self.review, output_dir=self.output)

    def test_rejects_wrong_license(self):
        path = self.review / "train.pending.jsonl"
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        rows[0]["provenance"]["license"] = "UNKNOWN"
        path.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Licencia"):
            diagnose_corpus(review_dir=self.review, output_dir=self.output)

    def test_refuses_existing_output(self):
        self.output.mkdir()
        with self.assertRaises(FileExistsError):
            diagnose_corpus(review_dir=self.review, output_dir=self.output)


if __name__ == "__main__":
    unittest.main()

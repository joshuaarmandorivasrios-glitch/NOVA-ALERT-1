import csv
import json
import tempfile
import unittest
from pathlib import Path

from scripts.audit_nova_g0_17_quality_gate import analyze_corpus


def record(eid, user="Necesito organizar un proyecto comunitario.", assistant="Podemos dividirlo en tareas y revisar avances cada semana.", status="pending"):
    return {
        "example_id": eid,
        "messages": [{"role": "user", "content": user}, {"role": "assistant", "content": assistant}],
        "metadata": {"task_family": "plan", "domain": "vida cotidiana"},
        "quality": {"review_status": status},
        "provenance": {"license_review": "pending"},
    }


class CorpusQualityG017Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.review = self.root / "review"
        self.review.mkdir()
        self.registry = self.root / "registry.json"
        self.output = self.root / "out"
        for split in ("train", "validation", "test"):
            (self.review / f"{split}.pending.jsonl").write_text("", encoding="utf-8")
        self._write("train", [record("train-1", assistant="prioridad: revisar el presupuesto local")])
        self._write("validation", [record("validation-1")])
        self._write("test", [record("test-1")])
        self.registry.write_text(json.dumps({
            "schema": "nova-g0-16-editorial-proposal-v1",
            "review_status": "propuesta_pendiente_de_aprobacion",
            "human_approval": "pending",
            "license_review": "pending",
            "training_eligible": False,
            "sample_size": 1,
            "decisions": [{"example_id": "train-1", "proposed_decision": "REVISAR", "notes": "Revisión humana requerida."}],
        }), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def _write(self, split, rows):
        with (self.review / f"{split}.pending.jsonl").open("w", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")

    def test_creates_train_only_queue_without_conversation_text(self):
        report = analyze_corpus(self.review, self.registry, self.output)
        self.assertEqual(report["records_analyzed"], 3)
        self.assertEqual(report["train_review_queue"]["records"], 1)
        self.assertFalse(report["train_review_queue"]["contains_conversation_text"])
        with (self.output / "train_review_queue.csv").open(encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(rows[0]["example_id"], "train-1")
        self.assertIn("literal_priority_label", rows[0]["quality_signals"])
        self.assertEqual(rows[0]["g0_16_proposal"], "REVISAR")
        self.assertNotIn("prioridad: revisar", (self.output / "train_review_queue.csv").read_text(encoding="utf-8-sig"))

    def test_validation_and_test_ids_never_enter_queue(self):
        analyze_corpus(self.review, self.registry, self.output)
        text = (self.output / "train_review_queue.csv").read_text(encoding="utf-8-sig")
        self.assertNotIn("validation-1", text)
        self.assertNotIn("test-1", text)

    def test_rejects_any_non_pending_record(self):
        self._write("train", [record("train-1", status="approved")])
        with self.assertRaisesRegex(ValueError, "pendientes"):
            analyze_corpus(self.review, self.registry, self.output)
        self.assertFalse(self.output.exists())

    def test_rejects_duplicate_ids_across_splits(self):
        self._write("validation", [record("train-1")])
        with self.assertRaisesRegex(ValueError, "duplicado"):
            analyze_corpus(self.review, self.registry, self.output)

    def test_rejects_missing_editorial_sample_id(self):
        self.registry.write_text(json.dumps({
            "schema": "nova-g0-16-editorial-proposal-v1",
            "review_status": "propuesta_pendiente_de_aprobacion",
            "human_approval": "pending", "license_review": "pending",
            "training_eligible": False, "sample_size": 1,
            "decisions": [{"example_id": "not-present", "proposed_decision": "REVISAR", "notes": "Revisar."}],
        }), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "ausentes"):
            analyze_corpus(self.review, self.registry, self.output)

    def test_rejects_approval_or_training_unlock(self):
        payload = json.loads(self.registry.read_text(encoding="utf-8"))
        payload["training_eligible"] = True
        self.registry.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "bloqueado"):
            analyze_corpus(self.review, self.registry, self.output)

    def test_rejects_existing_output(self):
        self.output.mkdir()
        with self.assertRaises(FileExistsError):
            analyze_corpus(self.review, self.registry, self.output)


if __name__ == "__main__":
    unittest.main()

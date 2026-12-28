import json
import tempfile
import unittest
from pathlib import Path

from scripts.prepare_nova_g0_spanish_dataset import DATASET_ID, LICENSE, FILES, prepare_dataset


def sample(example_id, split, *, messages=None, license_id=LICENSE, origin="original_synthetic_editorial"):
    if messages is None:
        messages = [
            {"role": "system", "content": "Eres un asistente útil."},
            {"role": "user", "content": f"¿Qué significa aprender en el contexto {split}?"},
            {"role": "assistant", "content": f"En {split}, aprender es adquirir conocimientos o habilidades."},
        ]
    return {
        "id": example_id,
        "messages": messages,
        "metadata": {
            "split": split, "license": license_id,
            "source_attribution": "SFT-General-Spanish-50K authors; CC BY 4.0",
            "content_origin": origin,
            "task_family": "explicacion", "domain": "aprendizaje autonomo",
        },
    }


class SpanishDatasetImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.source = self.base / "source"
        self.source.mkdir()
        self.output = self.base / "review"
        for split, filename in FILES.items():
            (self.source / filename).write_text(
                json.dumps(sample(f"{split}-001", split), ensure_ascii=False) + "\n",
                encoding="utf-8",
            )

    def tearDown(self):
        self.temp.cleanup()

    def run_import(self):
        return prepare_dataset(input_dir=self.source, output_dir=self.output, verify_release=False)

    def test_converts_splits_but_keeps_both_reviews_pending(self):
        report = self.run_import()
        self.assertEqual(report["accepted_pending_review"], 3)
        self.assertFalse(report["training_ready"])
        self.assertFalse(report["training_started"])
        for split in FILES:
            row = json.loads((self.output / f"{split}.pending.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(row["schema_version"], "nova-own-data-v1")
            self.assertEqual([m["role"] for m in row["messages"]], ["user", "assistant"])
            self.assertEqual(row["quality"]["review_status"], "pending")
            self.assertTrue(row["quality"]["synthetic"])
            self.assertEqual(row["provenance"]["license_review"], "pending")
            self.assertEqual(row["provenance"]["dataset_id"], DATASET_ID)
            self.assertEqual(row["metadata"]["task_family"], "explicacion")
            self.assertEqual(row["metadata"]["domain"], "aprendizaje autonomo")
            self.assertNotIn("system", json.dumps(row["messages"]))

    def test_rejects_license_and_origin_mismatch(self):
        rows = [
            sample("bad-license", "train", license_id="UNKNOWN"),
            sample("bad-origin", "validation", origin="third_party_unknown"),
            sample("valid", "test"),
        ]
        for split, row in zip(FILES, rows):
            (self.source / FILES[split]).write_text(json.dumps(row) + "\n", encoding="utf-8")
        report = self.run_import()
        self.assertEqual(report["accepted_pending_review"], 1)
        self.assertEqual(report["rejection_reasons"]["license_mismatch"], 1)
        self.assertEqual(report["rejection_reasons"]["unverified_content_origin"], 1)

    def test_rejects_split_mismatch_and_bad_role_order(self):
        rows = [
            sample("wrong-split", "validation"),
            sample("bad-roles", "validation", messages=[
                {"role": "system", "content": "system"},
                {"role": "user", "content": "Pregunta"},
                {"role": "user", "content": "Otra pregunta"},
            ]),
            sample("valid", "test"),
        ]
        for split, row in zip(FILES, rows):
            (self.source / FILES[split]).write_text(json.dumps(row) + "\n", encoding="utf-8")
        report = self.run_import()
        self.assertEqual(report["accepted_pending_review"], 1)
        self.assertEqual(report["rejection_reasons"]["split_mismatch"], 1)
        self.assertEqual(report["rejection_reasons"]["non_alternating_roles"], 1)

    def test_rejects_duplicate_ids_and_duplicate_dialogues_across_splits(self):
        repeated_id = sample("same-id", "train")
        repeated_dialogue = sample("different-id", "validation", messages=[
            {"role": "system", "content": "Eres un asistente útil."},
            {"role": "user", "content": "¿Qué significa aprender en el contexto train?"},
            {"role": "assistant", "content": "En train, aprender es adquirir conocimientos o habilidades."},
        ])
        unique = sample("unique", "test", messages=[
            {"role": "system", "content": "system"},
            {"role": "user", "content": "¿Cómo se organiza una biblioteca?"},
            {"role": "assistant", "content": "Se organiza por categorías y un sistema de clasificación."},
        ])
        (self.source / FILES["train"]).write_text(
            json.dumps(repeated_id) + "\n" + json.dumps(repeated_id) + "\n", encoding="utf-8"
        )
        (self.source / FILES["validation"]).write_text(json.dumps(repeated_dialogue) + "\n", encoding="utf-8")
        (self.source / FILES["test"]).write_text(json.dumps(unique) + "\n", encoding="utf-8")
        report = self.run_import()
        self.assertEqual(report["accepted_pending_review"], 2)
        self.assertEqual(report["rejection_reasons"]["duplicate_id_across_splits"], 1)
        self.assertEqual(report["rejection_reasons"]["duplicate_dialogue_across_splits"], 1)

    def test_rejects_sensitive_text_without_echoing_it(self):
        secret = "contacto persona@example.org para más información"
        row = sample("sensitive", "train", messages=[
            {"role": "system", "content": "system"},
            {"role": "user", "content": "Hola"},
            {"role": "assistant", "content": secret},
        ])
        (self.source / FILES["train"]).write_text(json.dumps(row) + "\n", encoding="utf-8")
        report = self.run_import()
        self.assertEqual(report["accepted_pending_review"], 2)
        self.assertNotIn("persona@example.org", json.dumps(report))
        self.assertIn("possible_personal_contact", json.dumps(report))

    def test_does_not_overwrite_existing_output(self):
        self.output.mkdir()
        with self.assertRaises(FileExistsError):
            self.run_import()

    def test_release_hash_mismatch_fails_before_writing_output(self):
        with self.assertRaisesRegex(ValueError, "no coincide con la release fijada"):
            prepare_dataset(input_dir=self.source, output_dir=self.output)
        self.assertFalse(self.output.exists())

    def test_run_manifest_contains_artifact_hashes(self):
        self.run_import()
        manifest = json.loads((self.output / "run_manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(manifest["deterministic"])
        self.assertEqual(set(manifest["artifacts_sha256"]), {
            "train.pending.jsonl", "validation.pending.jsonl",
            "test.pending.jsonl", "report.json",
        })


if __name__ == "__main__":
    unittest.main()

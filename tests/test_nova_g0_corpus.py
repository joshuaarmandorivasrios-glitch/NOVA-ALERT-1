import json
import tempfile
import unittest
from pathlib import Path

from nova_g0.corpus import (
    build_sequences, corpus_report, load_documents, split_documents,
)


class CorpusPipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "a.txt").write_text("Este es un documento de prueba con suficiente contenido.", encoding="utf-8")
        (self.root / "b.md").write_text("Otro documento distinto con texto suficiente para validación.", encoding="utf-8")
        self.records = [
            {"document_id": "a", "path": "a.txt", "license": "CC0-1.0",
             "collection_method": "user_provided", "is_public": True, "terms_reviewed": True,
             "source_url": "https://example.org/a", "language": "es"},
            {"document_id": "b", "path": "b.md", "license": "CC-BY-4.0",
             "collection_method": "licensed_dataset", "is_public": True, "terms_reviewed": True,
             "source_url": "https://example.org/b", "language": "es"},
        ]
        self.manifest = self.root / "manifest.jsonl"
        self.write_manifest(self.records)

    def tearDown(self):
        self.temp.cleanup()

    def write_manifest(self, records):
        self.manifest.write_text("\n".join(json.dumps(x) for x in records), encoding="utf-8")

    def test_loads_only_explicitly_licensed_utf8_documents(self):
        result = load_documents(self.root, self.manifest)
        self.assertEqual(len(result["documents"]), 2)
        self.assertEqual(result["rejected"], [])
        self.assertTrue(result["documents"][0]["sha256"])

    def test_rejects_unapproved_license_and_unreviewed_terms(self):
        bad = dict(self.records[0], document_id="bad", license="CC-BY-NC-SA-4.0")
        pending = dict(self.records[1], document_id="pending", terms_reviewed=False)
        self.write_manifest([bad, pending])
        result = load_documents(self.root, self.manifest)
        self.assertEqual([x["reason"] for x in result["rejected"]],
                         ["license_not_approved", "source_terms_not_reviewed"])

    def test_rejects_path_traversal_and_missing_file(self):
        traversal = dict(self.records[0], document_id="escape", path="../outside.txt")
        missing = dict(self.records[1], document_id="missing", path="missing.txt")
        self.write_manifest([traversal, missing])
        result = load_documents(self.root, self.manifest)
        self.assertEqual([x["reason"] for x in result["rejected"]],
                         ["unsafe_or_unsupported_path", "file_not_found"])

    def test_rejects_duplicate_text_and_contact_details(self):
        (self.root / "copy.txt").write_text((self.root / "a.txt").read_text(), encoding="utf-8")
        duplicate = dict(self.records[1], document_id="copy", path="copy.txt")
        (self.root / "contact.txt").write_text("Contacta con persona@example.com para recibir más información.", encoding="utf-8")
        contact = dict(self.records[1], document_id="contact", path="contact.txt")
        self.write_manifest([self.records[0], duplicate, contact])
        result = load_documents(self.root, self.manifest)
        self.assertEqual([x["reason"] for x in result["rejected"]],
                         ["duplicate_text", "possible_personal_contact"])

    def test_rejects_credentials_and_private_keys(self):
        secret_text = "Configuración interna: api_key=super-secret-value-12345"
        key_text = "-----BEGIN PRIVATE KEY-----\nredacted-material\n"
        (self.root / "secret.txt").write_text(secret_text, encoding="utf-8")
        (self.root / "key.txt").write_text(key_text, encoding="utf-8")
        secret = dict(self.records[0], document_id="secret", path="secret.txt")
        private_key = dict(self.records[1], document_id="private-key", path="key.txt")
        self.write_manifest([secret, private_key])
        result = load_documents(self.root, self.manifest)
        self.assertEqual(result["documents"], [])
        self.assertEqual(
            [item["reason"] for item in result["rejected"]],
            ["possible_credential", "private_key_material"],
        )
        self.assertNotIn("super-secret-value-12345", json.dumps(result))
        self.assertNotIn("redacted-material", json.dumps(result))

    def test_rejects_credentials_embedded_in_exportable_metadata(self):
        private_source = dict(
            self.records[0],
            document_id="metadata-secret",
            source_url="https://example.org/data?access_token=secret-token-value-123",
        )
        self.write_manifest([private_source])
        result = load_documents(self.root, self.manifest)
        self.assertEqual(result["documents"], [])
        self.assertEqual(
            [item["reason"] for item in result["rejected"]],
            ["possible_credential"],
        )
        self.assertNotIn("secret-token-value-123", json.dumps(result))

    def test_split_is_deterministic_and_keeps_documents_whole(self):
        docs = load_documents(self.root, self.manifest)["documents"]
        first = split_documents(docs, seed=29)
        second = split_documents(docs, seed=29)
        self.assertEqual(first, second)
        all_ids = [doc["document_id"] for group in first.values() for doc in group]
        self.assertCountEqual(all_ids, ["a", "b"])
        self.assertEqual(len(all_ids), len(set(all_ids)))

    def test_sequence_windows_and_report_are_consistent(self):
        docs = load_documents(self.root, self.manifest)["documents"]
        sequences = build_sequences(docs, max_context=8)
        self.assertTrue(sequences)
        self.assertTrue(all(2 <= len(seq) <= 9 for seq in sequences))
        splits = split_documents(docs, seed=1)
        report = corpus_report(docs, splits, max_context=8)
        self.assertEqual(report["documents"], 2)
        self.assertEqual(sum(x["documents"] for x in report["splits"].values()), 2)
        self.assertEqual(report["tokenizer"], "utf8-byte-v1")

    def test_invalid_ratios_and_context_are_rejected(self):
        with self.assertRaises(ValueError):
            split_documents([], train_ratio=0.9, validation_ratio=0.1)
        with self.assertRaises(ValueError):
            build_sequences([], max_context=0)


if __name__ == "__main__":
    unittest.main()

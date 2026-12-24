"""Pruebas de auditoría cruzada de procedencia."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from nova_g0.integrity import audit_provenance_ledger


class ProvenanceLedgerAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = sqlite3.connect(":memory:")
        self.db.execute(
            "CREATE TABLE accepted (document_id TEXT PRIMARY KEY, source_host TEXT, group_key TEXT, language TEXT)"
        )
        self.db.executemany(
            "INSERT INTO accepted(document_id, source_host, group_key, language) VALUES (?, ?, ?, ?)",
            [("doc-1", "example.org", "host:example.org", "und"),
             ("doc-2", "example.org", "host:example.org", "und")],
        )
        self.record = {
            "schema": "nova-provenance-v1",
            "document_id": "doc-1",
            "source_title": "Colección de prueba",
            "source_url": "https://example.org/doc",
            "source_host": "example.org",
            "license": "CC0-1.0",
            "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
            "collection_method": "user_provided",
            "is_public": True,
            "terms_reviewed": True,
            "terms_url": "https://example.org/terms",
            "collected_at": "2026-12-23T10:00:00Z",
            "reviewed_at": "2026-12-23T11:00:00Z",
            "reviewer_id": "reviewer:test-01",
        }

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def write_records(self, records):
        path = self.root / "provenance.jsonl"
        path.write_text(
            "".join(json.dumps(row) + "\n" for row in records),
            encoding="utf-8",
        )
        return path

    def test_accepts_exact_unique_records_for_accepted_documents(self):
        second = dict(self.record, document_id="doc-2")
        path = self.write_records([self.record, second])
        self.assertEqual(audit_provenance_ledger(path, self.db, 2), 2)

    def test_rejects_duplicate_provenance_ids(self):
        path = self.write_records([self.record, self.record])
        with self.assertRaisesRegex(ValueError, "duplicada"):
            audit_provenance_ledger(path, self.db, 2)

    def test_rejects_unknown_document_ids(self):
        unknown = dict(self.record, document_id="not-accepted")
        path = self.write_records([unknown])
        with self.assertRaisesRegex(ValueError, "desconocido"):
            audit_provenance_ledger(path, self.db, 1)

    def test_rejects_text_path_and_invalid_schema(self):
        for changed in (
            dict(self.record, text="private document"),
            dict(self.record, path="/private/source.txt"),
            dict(self.record, schema="wrong"),
        ):
            self.db.execute("DROP TABLE IF EXISTS provenance_audit")
            path = self.write_records([changed])
            with self.subTest(changed=changed):
                with self.assertRaises(ValueError):
                    audit_provenance_ledger(path, self.db, 1)

    def test_rejects_metadata_that_disagrees_with_accepted_document(self):
        for changed in (
            dict(self.record, source_host="other.example"),
            dict(self.record, license="UNAPPROVED"),
            dict(self.record, is_public=False),
            dict(self.record, source_group="../invalid"),
            dict(self.record, language=7),
        ):
            self.db.execute("DROP TABLE IF EXISTS provenance_audit")
            path = self.write_records([changed])
            with self.subTest(changed=changed):
                with self.assertRaises(ValueError):
                    audit_provenance_ledger(path, self.db, 1)

    def test_rejects_incomplete_ledger(self):
        path = self.write_records([self.record])
        with self.assertRaisesRegex(ValueError, "Conteo"):
            audit_provenance_ledger(path, self.db, 2)


if __name__ == "__main__":
    unittest.main()

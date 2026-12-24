import unittest

from nova_g0.provenance import (
    PROVENANCE_SCHEMA,
    build_provenance_record,
    validate_provenance_record,
)


class ProvenanceValidationTests(unittest.TestCase):
    def setUp(self):
        self.record = {
            "document_id": "doc-001",
            "path": "private/local/path.txt",
            "license": "CC0-1.0",
            "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
            "collection_method": "licensed_dataset",
            "is_public": True,
            "terms_reviewed": True,
            "terms_url": "https://example.org/terms",
            "source_url": "https://example.org/datasets/collection",
            "source_title": "Colección pública de ejemplo",
            "collected_at": "2026-12-20T10:30:00Z",
            "reviewed_at": "2026-12-21T12:00:00+00:00",
            "reviewer_id": "reviewer:qa-01",
            "source_group": "dataset:example-v1",
            "language": "es",
        }

    def test_accepts_complete_verifiable_provenance(self):
        self.assertIsNone(validate_provenance_record(self.record))

    def test_rejects_missing_provenance_evidence(self):
        record = dict(self.record)
        del record["license_url"]
        self.assertEqual(
            validate_provenance_record(record), "provenance_metadata_missing"
        )

    def test_rejects_non_https_evidence_urls(self):
        record = dict(self.record, terms_url="http://example.org/terms")
        self.assertEqual(validate_provenance_record(record), "invalid_terms_url")

    def test_rejects_timestamps_without_timezone(self):
        record = dict(self.record, reviewed_at="2026-12-21T12:00:00")
        self.assertEqual(validate_provenance_record(record), "invalid_reviewed_at")

    def test_rejects_reviewer_email_to_avoid_personal_contact_metadata(self):
        record = dict(self.record, reviewer_id="reviewer@example.org")
        self.assertEqual(validate_provenance_record(record), "invalid_reviewer_id")

    def test_rejects_url_credentials(self):
        record = dict(self.record, source_url="https://user:secret@example.org/data")
        self.assertEqual(validate_provenance_record(record), "invalid_source_url")

    def test_ledger_contains_source_and_review_metadata_not_local_content(self):
        ledger = build_provenance_record(self.record, "example.org")
        self.assertEqual(ledger["schema"], PROVENANCE_SCHEMA)
        self.assertEqual(ledger["source_group"], "dataset:example-v1")
        self.assertEqual(ledger["source_host"], "example.org")
        self.assertEqual(ledger["license_url"], self.record["license_url"])
        self.assertEqual(ledger["terms_url"], self.record["terms_url"])
        self.assertEqual(ledger["reviewed_at"], self.record["reviewed_at"])
        self.assertNotIn("path", ledger)
        self.assertNotIn("text", ledger)


if __name__ == "__main__":
    unittest.main()

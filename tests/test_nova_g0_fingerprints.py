"""Pruebas de integridad para las huellas SHA-256 del corpus."""
import hashlib
import unittest

from nova_g0.fingerprints import (
    FINGERPRINT_SCHEMA,
    build_fingerprint_record,
    validate_fingerprint_record,
)


class FingerprintTests(unittest.TestCase):
    def test_builds_reproducible_hashes_without_content(self):
        raw = b"Documento de prueba."
        normalized = "Documento de prueba."
        record = build_fingerprint_record(
            document_id="doc-1", source_bytes=raw, normalized_text=normalized
        )
        self.assertEqual(record["schema"], FINGERPRINT_SCHEMA)
        self.assertEqual(record["source_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(
            record["normalized_content_sha256"],
            hashlib.sha256(normalized.casefold().encode("utf-8")).hexdigest(),
        )
        self.assertNotIn("text", record)
        self.assertNotIn("path", record)
        self.assertIsNone(validate_fingerprint_record(record))

    def test_rejects_malformed_hashes_and_sizes(self):
        record = build_fingerprint_record(
            document_id="doc-1", source_bytes=b"raw", normalized_text="raw"
        )
        for key, value in (
            ("source_sha256", "not-a-hash"),
            ("normalized_content_sha256", "A" * 64),
            ("source_bytes", True),
            ("normalized_utf8_bytes", -1),
        ):
            invalid = dict(record, **{key: value})
            self.assertIsNotNone(validate_fingerprint_record(invalid))

    def test_rejects_wrong_schema_and_missing_document_id(self):
        record = build_fingerprint_record(
            document_id="doc-1", source_bytes=b"raw", normalized_text="raw"
        )
        self.assertEqual(
            validate_fingerprint_record(dict(record, schema="wrong")),
            "invalid_schema",
        )
        self.assertEqual(
            validate_fingerprint_record(dict(record, document_id=" ")),
            "invalid_document_id",
        )


if __name__ == "__main__":
    unittest.main()

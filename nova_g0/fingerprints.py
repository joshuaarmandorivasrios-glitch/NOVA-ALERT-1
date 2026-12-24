"""Huellas SHA-256 para verificar archivos fuente y texto normalizado."""
from __future__ import annotations

import hashlib
import re

FINGERPRINT_SCHEMA = "nova-fingerprint-v1"
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def build_fingerprint_record(*, document_id: str, source_bytes: bytes,
                             normalized_text: str) -> dict:
    """Devuelve hashes reproducibles sin almacenar el contenido del documento."""
    return {
        "schema": FINGERPRINT_SCHEMA,
        "document_id": document_id,
        "algorithm": "sha256",
        "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "normalized_content_sha256": hashlib.sha256(
            normalized_text.casefold().encode("utf-8")
        ).hexdigest(),
        "source_bytes": len(source_bytes),
        "normalized_utf8_bytes": len(normalized_text.encode("utf-8")),
    }


def validate_fingerprint_record(record: object) -> str | None:
    """Valida estructura y formato; la correspondencia requiere recalcular hashes."""
    if not isinstance(record, dict):
        return "invalid_record"
    if record.get("schema") != FINGERPRINT_SCHEMA:
        return "invalid_schema"
    if not isinstance(record.get("document_id"), str) or not record["document_id"].strip():
        return "invalid_document_id"
    if record.get("algorithm") != "sha256":
        return "invalid_algorithm"
    for key in ("source_sha256", "normalized_content_sha256"):
        value = record.get(key)
        if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
            return f"invalid_{key}"
    for key in ("source_bytes", "normalized_utf8_bytes"):
        value = record.get(key)
        if type(value) is not int or value < 0:
            return f"invalid_{key}"
    return None

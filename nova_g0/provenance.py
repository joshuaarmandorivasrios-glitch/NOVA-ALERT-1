"""Validación y registro mínimo de procedencia para el corpus de Nova G0.

No verifica por sí solo que una licencia sea jurídicamente aplicable: conserva
referencias y metadatos de revisión para auditoría humana.
"""
from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urlsplit

PROVENANCE_SCHEMA = "nova-provenance-v1"
_REVIEWER_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")


def _safe_https_url(value: object) -> bool:
    if not isinstance(value, str) or not value or value != value.strip() or len(value) > 2048:
        return False
    try:
        parsed = urlsplit(value)
        return (
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
            and not any(ord(char) < 32 for char in value)
        )
    except ValueError:
        return False


def _timestamp_with_timezone(value: object) -> bool:
    if not isinstance(value, str) or not value or value != value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except (TypeError, ValueError, OverflowError):
        return False


def validate_provenance_record(record: object) -> str | None:
    """Devuelve un motivo estable si faltan evidencias de procedencia."""
    if not isinstance(record, dict):
        return "invalid_record"
    required_text = ("source_title", "license_url", "terms_url", "collected_at",
                     "reviewed_at", "reviewer_id")
    if any(not isinstance(record.get(key), str) or not record[key].strip()
           for key in required_text):
        return "provenance_metadata_missing"
    if len(record["source_title"]) > 256 or any(
        ord(char) < 32 for char in record["source_title"]
    ):
        return "invalid_source_title"
    for key in ("source_url", "license_url", "terms_url"):
        if not _safe_https_url(record.get(key)):
            return f"invalid_{key}"
    for key in ("collected_at", "reviewed_at"):
        if not _timestamp_with_timezone(record.get(key)):
            return f"invalid_{key}"
    reviewer_id = record["reviewer_id"]
    if not _REVIEWER_ID_RE.fullmatch(reviewer_id) or "@" in reviewer_id:
        return "invalid_reviewer_id"
    return None


def build_provenance_record(record: dict, source_host: str) -> dict:
    """Construye un asiento de procedencia sin copiar texto ni rutas locales."""
    result = {
        "schema": PROVENANCE_SCHEMA,
        "document_id": record["document_id"],
        "source_title": record["source_title"].strip(),
        "source_url": record["source_url"],
        "source_host": source_host,
        "license": record["license"],
        "license_url": record["license_url"],
        "collection_method": record["collection_method"],
        "is_public": record["is_public"],
        "terms_reviewed": record["terms_reviewed"],
        "terms_url": record["terms_url"],
        "collected_at": record["collected_at"],
        "reviewed_at": record["reviewed_at"],
        "reviewer_id": record["reviewer_id"],
    }
    if record.get("source_group") is not None:
        result["source_group"] = record["source_group"].strip().lower()
    if record.get("language"):
        result["language"] = str(record["language"]).strip().lower()
    return result

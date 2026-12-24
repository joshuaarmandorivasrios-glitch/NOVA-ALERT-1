"""Auditorías cruzadas de integridad para artefactos del corpus Nova."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from nova_g0.provenance import PROVENANCE_SCHEMA, validate_provenance_record


def audit_provenance_ledger(
    path: str | Path, connection: sqlite3.Connection, expected_count: int
) -> int:
    """Valida estructura, unicidad y correspondencia del ledger con documentos aceptados."""
    connection.execute(
        "CREATE TEMP TABLE provenance_audit (document_id TEXT PRIMARY KEY)"
    )
    allowed_fields = {
        "schema", "document_id", "source_title", "source_url", "source_host",
        "license", "license_url", "collection_method", "is_public",
        "terms_reviewed", "terms_url", "collected_at", "reviewed_at",
        "reviewer_id", "source_group", "language",
    }
    checked = 0
    with Path(path).open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Procedencia JSON inválida en línea {line_number}"
                ) from exc
            if not isinstance(record, dict) or record.get("schema") != PROVENANCE_SCHEMA:
                raise ValueError(
                    f"Esquema de procedencia inválido en línea {line_number}"
                )
            if set(record) - allowed_fields or "text" in record or "path" in record:
                raise ValueError(
                    f"Campos no permitidos en procedencia, línea {line_number}"
                )
            reason = validate_provenance_record(record)
            if reason:
                raise ValueError(
                    f"Procedencia inválida en línea {line_number}: {reason}"
                )
            document_id = record.get("document_id")
            if not isinstance(document_id, str) or not document_id.strip():
                raise ValueError(
                    f"ID de procedencia inválido en línea {line_number}"
                )
            if connection.execute(
                "SELECT 1 FROM accepted WHERE document_id = ?", (document_id,)
            ).fetchone() is None:
                raise ValueError(
                    f"Procedencia de documento desconocido: {document_id!r}"
                )
            try:
                connection.execute(
                    "INSERT INTO provenance_audit(document_id) VALUES (?)",
                    (document_id,),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError(
                    f"Procedencia duplicada para {document_id!r}"
                ) from exc
            checked += 1

    if checked != expected_count:
        raise ValueError("Conteo de procedencia inconsistente")
    accepted_count = connection.execute("SELECT COUNT(*) FROM accepted").fetchone()[0]
    matched_count = connection.execute(
        "SELECT COUNT(*) FROM provenance_audit AS p "
        "JOIN accepted AS a USING(document_id)"
    ).fetchone()[0]
    if accepted_count != expected_count or matched_count != expected_count:
        raise ValueError("El ledger de procedencia no coincide con los documentos aceptados")
    return checked

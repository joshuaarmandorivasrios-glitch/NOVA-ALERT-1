"""Auditorías cruzadas de integridad para artefactos del corpus Nova."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from nova_g0.provenance import PROVENANCE_SCHEMA, validate_provenance_record
from nova_g0.corpus import ALLOWED_LICENSES, ALLOWED_METHODS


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
            accepted = connection.execute(
                "SELECT source_host, group_key, language FROM accepted WHERE document_id = ?",
                (document_id,),
            ).fetchone()
            if accepted is None:
                raise ValueError(
                    f"Procedencia de documento desconocido: {document_id!r}"
                )
            source_host, group_key, language = accepted
            if record.get("source_host") != source_host:
                raise ValueError(
                    f"Host de procedencia no coincide para {document_id!r}"
                )
            if record.get("license") not in ALLOWED_LICENSES:
                raise ValueError(f"Licencia no aprobada en procedencia para {document_id!r}")
            if record.get("collection_method") not in ALLOWED_METHODS:
                raise ValueError(f"Método de colección inválido para {document_id!r}")
            if record.get("is_public") is not True or record.get("terms_reviewed") is not True:
                raise ValueError(f"Revisión pública/términos inválida para {document_id!r}")
            source_group = record.get("source_group")
            if source_group is not None and (
                not isinstance(source_group, str)
                or not source_group.strip()
                or len(source_group.strip()) > 128
                or any(
                    not ((char.isascii() and char.isalnum()) or char in "._:-")
                    for char in source_group.strip()
                )
            ):
                raise ValueError(f"Grupo de procedencia inválido para {document_id!r}")
            if "language" in record and not isinstance(record["language"], str):
                raise ValueError(f"Idioma de procedencia inválido para {document_id!r}")
            expected_group = (
                f"group:{source_group.strip().lower()}"
                if isinstance(source_group, str)
                else f"host:{source_host}"
            )
            if group_key != expected_group:
                raise ValueError(f"Grupo de procedencia no coincide para {document_id!r}")
            if (record.get("language") or "und").strip().lower() != language:
                raise ValueError(f"Idioma de procedencia no coincide para {document_id!r}")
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

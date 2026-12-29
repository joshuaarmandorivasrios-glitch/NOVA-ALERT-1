"""Correcciones locales versionadas para borradores de diálogo NOVA.

Los paquetes originales permanecen inmutables. Cada evento enlaza el texto
anterior mediante SHA-256 y se reproduce en orden; cualquier ruptura falla
cerrado. El archivo de overrides debe mantenerse fuera de Git.
"""
from __future__ import annotations

import hashlib
import json
import os
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .privacy import scan_sensitive_text

OVERRIDE_SCHEMA = "nova-dialogue-override-v1"


def content_sha256(messages: list[dict[str, str]]) -> str:
    payload = json.dumps(messages, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def text_sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def load_overrides(
    path: str | Path,
    records: list[dict[str, Any]],
    source_hashes: dict[str, str],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Reproduce un log append-only de correcciones y devuelve copias efectivas."""
    source = Path(path)
    effective = deepcopy(records)
    by_id = {item["record_id"]: item for item in effective}
    versions: dict[str, int] = {}
    if not source.exists():
        return effective, versions

    with source.open("r", encoding="utf-8") as stream:
        for line_number, raw in enumerate(stream, 1):
            if not raw.strip():
                continue
            try:
                event = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Override JSON inválido en línea {line_number}.") from exc
            required = {
                "schema", "record_id", "source_pack", "source_sha256",
                "message_index", "version", "editor_id", "edited_at",
                "previous_text_sha256", "replacement", "replacement_sha256", "reason",
            }
            if not isinstance(event, dict) or set(event) != required:
                raise ValueError(f"Evento de corrección inválido en línea {line_number}.")
            if event["schema"] != OVERRIDE_SCHEMA:
                raise ValueError(f"Schema de corrección inválido en línea {line_number}.")
            record_id = event["record_id"]
            if not isinstance(record_id, str) or record_id not in by_id:
                raise ValueError(f"ID de corrección desconocido en línea {line_number}.")
            item = by_id[record_id]
            if event["source_pack"] != item["source_pack"] or event["source_sha256"] != source_hashes.get(item["source_pack"]):
                raise ValueError(f"La fuente original cambió para {record_id}; corrección no aplicable.")
            index = event["message_index"]
            if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(item["messages"]):
                raise ValueError(f"Índice de mensaje inválido para {record_id}.")
            version = event["version"]
            expected_version = versions.get(record_id, 0) + 1
            if isinstance(version, bool) or not isinstance(version, int) or version != expected_version:
                raise ValueError(f"Secuencia de versiones inválida para {record_id}.")
            previous = item["messages"][index]["content"]
            if event["previous_text_sha256"] != text_sha256(previous):
                raise ValueError(f"Cadena de correcciones rota para {record_id}, versión {version}.")
            replacement = event["replacement"]
            if not isinstance(replacement, str) or not replacement.strip() or len(replacement) > 100_000:
                raise ValueError(f"Texto corregido inválido para {record_id}.")
            replacement = replacement.strip()
            if event["replacement_sha256"] != text_sha256(replacement):
                raise ValueError(f"Hash de corrección inválido para {record_id}.")
            if scan_sensitive_text(replacement):
                raise ValueError(f"El texto corregido de {record_id} activa el filtro de privacidad.")
            if not isinstance(event["editor_id"], str) or not event["editor_id"].strip() or len(event["editor_id"]) > 80:
                raise ValueError(f"Editor inválido para {record_id}.")
            if not isinstance(event["edited_at"], str) or not event["edited_at"].strip():
                raise ValueError(f"Fecha de corrección inválida para {record_id}.")
            if not isinstance(event["reason"], str) or len(event["reason"]) > 500 or scan_sensitive_text(event["reason"]):
                raise ValueError(f"Motivo de corrección inválido para {record_id}.")
            item["messages"][index]["content"] = replacement
            versions[record_id] = version
    return effective, versions


def build_override_event(
    record: dict[str, Any],
    *,
    message_index: int,
    replacement: str,
    editor_id: str,
    version: int,
    source_sha256: str,
    reason: str = "",
) -> dict[str, Any]:
    if isinstance(message_index, bool) or not isinstance(message_index, int):
        raise TypeError("message_index debe ser entero.")
    if not 0 <= message_index < len(record["messages"]):
        raise ValueError("message_index fuera del diálogo.")
    if not isinstance(replacement, str) or not replacement.strip() or len(replacement) > 100_000:
        raise ValueError("replacement debe contener entre 1 y 100000 caracteres.")
    replacement = replacement.strip()
    if scan_sensitive_text(replacement):
        raise ValueError("El texto corregido activa el filtro de privacidad; no se guardó.")
    if not isinstance(editor_id, str) or not editor_id.strip() or len(editor_id) > 80:
        raise ValueError("editor_id debe tener entre 1 y 80 caracteres.")
    if not isinstance(reason, str) or len(reason) > 500 or scan_sensitive_text(reason):
        raise ValueError("El motivo es inválido o activa el filtro de privacidad.")
    previous = record["messages"][message_index]["content"]
    return {
        "schema": OVERRIDE_SCHEMA,
        "record_id": record["record_id"],
        "source_pack": record["source_pack"],
        "source_sha256": source_sha256,
        "message_index": message_index,
        "version": version,
        "editor_id": editor_id.strip(),
        "edited_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "previous_text_sha256": text_sha256(previous),
        "replacement": replacement,
        "replacement_sha256": text_sha256(replacement),
        "reason": reason.strip(),
    }


def append_override(path: str | Path, event: dict[str, Any]) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


__all__ = [
    "OVERRIDE_SCHEMA", "append_override", "build_override_event",
    "content_sha256", "load_overrides", "text_sha256",
]

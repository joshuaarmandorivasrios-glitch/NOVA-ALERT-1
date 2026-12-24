"""Registro independiente para ejemplos originales de NOVA OWN DATA.

No integra automáticamente estos ejemplos al entrenamiento. La exportación exige
revisión editorial aprobada y revisión de derechos marcada como cleared.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Iterable

from .privacy import scan_sensitive_text

SCHEMA_VERSION = "nova-own-data-v1"
COLLECTIONS = {
    "nova_dialogues", "nova_context", "nova_intent",
    "nova_language", "nova_quality",
}
ROLES = {"system", "user", "assistant"}
REVIEW_STATES = {"pending", "approved", "rejected", "needs_revision"}
LICENSE_STATES = {"pending", "cleared", "restricted"}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,95}$")


def _nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_example(example: object) -> str | None:
    """Devuelve un código estable de error; no devuelve texto del ejemplo."""
    if not isinstance(example, dict):
        return "invalid_record"
    if example.get("schema_version") != SCHEMA_VERSION:
        return "unsupported_schema"
    if not _nonempty(example.get("example_id")) or not ID_RE.fullmatch(example["example_id"]):
        return "invalid_example_id"
    if example.get("collection") not in COLLECTIONS:
        return "invalid_collection"
    if example.get("language") != "es" or example.get("variety") != "es-general":
        return "unsupported_language_scope"
    if not _nonempty(example.get("task")):
        return "missing_task"
    messages = example.get("messages")
    if not isinstance(messages, list) or len(messages) < 2:
        return "invalid_messages"
    for message in messages:
        if not isinstance(message, dict) or message.get("role") not in ROLES:
            return "invalid_message_role"
        if not _nonempty(message.get("content")):
            return "empty_message"
        if scan_sensitive_text(message["content"]):
            return "possible_sensitive_content"
        if "train_target" in message and not isinstance(message["train_target"], bool):
            return "invalid_train_target"
    context = example.get("context")
    if not isinstance(context, dict) or not _nonempty(context.get("scenario_id")):
        return "missing_scenario_id"
    if not ID_RE.fullmatch(context["scenario_id"]):
        return "invalid_scenario_id"
    if context.get("turn_count") != len(messages):
        return "turn_count_mismatch"
    quality = example.get("quality")
    if not isinstance(quality, dict) or quality.get("review_status") not in REVIEW_STATES:
        return "invalid_review_status"
    if quality.get("synthetic") is not True:
        return "synthetic_flag_required"
    provenance = example.get("provenance")
    if not isinstance(provenance, dict):
        return "missing_provenance"
    if provenance.get("origin") != "original_authored":
        return "invalid_origin"
    if provenance.get("source_material") != "none":
        return "external_source_material_not_allowed"
    if provenance.get("created_for") != "NOVA":
        return "invalid_project_attribution"
    if provenance.get("license_review") not in LICENSE_STATES:
        return "invalid_license_review_state"
    if provenance.get("authoring_method") not in {
        "human_authored", "ai_assisted_original", "human_and_ai_coauthored"
    }:
        return "invalid_authoring_method"
    created_at = provenance.get("created_at")
    if not _nonempty(created_at) or not re.match(
        r"^\d{4}-\d{2}-\d{2}T.*(?:Z|[+]\d{2}:\d{2})$", created_at
    ):
        return "invalid_created_at"
    return None


def load_jsonl(path: str | Path) -> dict:
    """Carga JSONL, valida esquema y detecta IDs/contenido exacto duplicados."""
    source = Path(path)
    accepted, rejected, ids, fingerprints = [], [], set(), set()
    with source.open("r", encoding="utf-8") as stream:
        for line_number, raw in enumerate(stream, 1):
            if not raw.strip():
                continue
            try:
                item = json.loads(raw)
            except json.JSONDecodeError:
                rejected.append({"line": line_number, "reason": "invalid_json"})
                continue
            reason = validate_example(item)
            if reason:
                rejected.append({"line": line_number, "reason": reason})
                continue
            example_id = item["example_id"]
            if example_id in ids:
                rejected.append({"line": line_number, "reason": "duplicate_example_id"})
                continue
            canonical = json.dumps(item["messages"], ensure_ascii=False, sort_keys=True)
            fingerprint = hashlib.sha256(canonical.casefold().encode("utf-8")).hexdigest()
            if fingerprint in fingerprints:
                rejected.append({"line": line_number, "reason": "duplicate_messages"})
                continue
            ids.add(example_id)
            fingerprints.add(fingerprint)
            accepted.append(item)
    return {"examples": accepted, "rejected": rejected}


def split_by_scenario(examples: Iterable[dict], *, seed: int = 17,
                      train_ratio: float = 0.8,
                      validation_ratio: float = 0.1) -> dict:
    """Separa familias completas de escenarios para reducir fuga entre splits."""
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise TypeError("seed debe ser int")
    if not (0 < train_ratio < 1 and 0 < validation_ratio < 1
            and train_ratio + validation_ratio < 1):
        raise ValueError("Las proporciones deben ser positivas y sumar menos de 1")
    groups = {"train": [], "validation": [], "test": []}
    for item in examples:
        scenario = item["context"]["scenario_id"]
        digest = hashlib.sha256(f"{seed}:{scenario}".encode("utf-8")).digest()
        value = int.from_bytes(digest[:8], "big") / 2**64
        target = "train" if value < train_ratio else (
            "validation" if value < train_ratio + validation_ratio else "test"
        )
        groups[target].append(item)
    return groups


def export_approved_jsonl(examples: Iterable[dict], destination: str | Path) -> int:
    """Exporta solo ejemplos aprobados editorialmente y con revisión de derechos cleared."""
    ready = []
    for item in examples:
        reason = validate_example(item)
        if reason:
            raise ValueError(f"Ejemplo inválido: {reason}")
        if item["quality"]["review_status"] != "approved":
            continue
        if item["provenance"]["license_review"] != "cleared":
            continue
        ready.append(item)
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="\n") as stream:
        for item in ready:
            stream.write(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n")
    return len(ready)

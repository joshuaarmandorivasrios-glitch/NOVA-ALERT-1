"""Preparación reproducible y conservadora de corpus local para Nova G0.

El manifiesto JSONL declara procedencia/licencia; los textos permanecen como
archivos UTF-8 locales. No descarga datos ni accede a benchmarks.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlparse

from .byte_tokenizer import ByteTokenizer
from .privacy import EMAIL_RE, PHONE_RE, scan_sensitive_metadata, scan_sensitive_text

ALLOWED_LICENSES = {"CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "PUBLIC-DOMAIN"}
ALLOWED_METHODS = {"official_api", "licensed_dataset", "user_provided"}
ALLOWED_SUFFIXES = {".txt", ".md"}
EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
PHONE_RE = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")


def normalize_text(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("El texto debe ser str.")
    return re.sub(r"\s+", " ", text).strip()


def _reject(reason: str) -> dict:
    return {"accepted": False, "reason": reason}


def _validate_record(record: object) -> tuple[dict | None, str | None]:
    if not isinstance(record, dict):
        return None, "invalid_record"
    required = ("document_id", "path", "license", "collection_method")
    if any(not isinstance(record.get(key), str) or not record[key].strip() for key in required):
        return None, "missing_required_metadata"
    if record.get("is_public") is not True:
        return None, "not_explicitly_public"
    if record.get("terms_reviewed") is not True:
        return None, "source_terms_not_reviewed"
    if record["license"] not in ALLOWED_LICENSES:
        return None, "license_not_approved"
    if record["collection_method"] not in ALLOWED_METHODS:
        return None, "collection_method_not_approved"
    source_url = record.get("source_url")
    if not isinstance(source_url, str) or not source_url.strip():
        return None, "source_url_missing"
    parsed = urlparse(source_url)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        return None, "source_url_not_safe"
    return record, None


def load_documents(root: str | Path, manifest_path: str | Path) -> dict:
    """Lee un manifiesto JSONL y carga únicamente documentos locales declarados."""
    root_path = Path(root).resolve()
    manifest = Path(manifest_path).resolve()
    if not manifest.is_file():
        raise FileNotFoundError(f"No existe el manifiesto: {manifest}")
    try:
        manifest.relative_to(root_path)
    except ValueError as exc:
        raise ValueError("El manifiesto debe estar dentro del directorio raíz.") from exc

    accepted, rejected, seen_ids, seen_hashes = [], [], set(), set()
    with manifest.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                rejected.append({"line": line_number, "reason": "invalid_json"})
                continue
            record, reason = _validate_record(record)
            if reason:
                rejected.append({"line": line_number, "reason": reason})
                continue
            metadata_findings = scan_sensitive_metadata(record)
            if metadata_findings:
                rejected.append({"line": line_number, "reason": metadata_findings[0]})
                continue
            if record["document_id"] in seen_ids:
                rejected.append({"document_id": record["document_id"], "reason": "duplicate_document_id"})
                continue
            relative = Path(record["path"])
            if relative.is_absolute() or ".." in relative.parts or relative.suffix.lower() not in ALLOWED_SUFFIXES:
                rejected.append({"document_id": record["document_id"], "reason": "unsafe_or_unsupported_path"})
                continue
            path = (root_path / relative).resolve()
            try:
                path.relative_to(root_path)
            except ValueError:
                rejected.append({"document_id": record["document_id"], "reason": "path_outside_root"})
                continue
            if not path.is_file():
                rejected.append({"document_id": record["document_id"], "reason": "file_not_found"})
                continue
            try:
                text = normalize_text(path.read_text(encoding="utf-8"))
            except UnicodeDecodeError:
                rejected.append({"document_id": record["document_id"], "reason": "invalid_utf8"})
                continue
            if len(text) < 20:
                rejected.append({"document_id": record["document_id"], "reason": "text_too_short"})
                continue
            privacy_findings = scan_sensitive_text(text)
            if privacy_findings:
                rejected.append({"document_id": record["document_id"], "reason": privacy_findings[0]})
                continue
            digest = hashlib.sha256(text.casefold().encode("utf-8")).hexdigest()
            if digest in seen_hashes:
                rejected.append({"document_id": record["document_id"], "reason": "duplicate_text"})
                continue
            seen_ids.add(record["document_id"])
            seen_hashes.add(digest)
            accepted.append({
                "document_id": record["document_id"],
                "text": text,
                "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "license": record["license"],
                "source_url": record["source_url"],
                "collection_method": record["collection_method"],
                "language": str(record.get("language") or "und"),
            })
    return {"documents": accepted, "rejected": rejected}


def split_documents(documents: list[dict], *, seed: int = 17,
                    train_ratio: float = 0.8, validation_ratio: float = 0.1) -> dict:
    """Asigna documentos completos a splits de forma estable y sin fugas."""
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise TypeError("seed debe ser int.")
    if not 0 < train_ratio < 1 or not 0 < validation_ratio < 1 or train_ratio + validation_ratio >= 1:
        raise ValueError("Las proporciones deben ser positivas y sumar menos de 1.")
    splits = {"train": [], "validation": [], "test": []}
    for doc in documents:
        key = str(doc["document_id"])
        value = int.from_bytes(hashlib.sha256(f"{seed}:{key}".encode()).digest()[:8], "big") / 2**64
        target = "train" if value < train_ratio else (
            "validation" if value < train_ratio + validation_ratio else "test"
        )
        splits[target].append(doc)
    return splits


def build_sequences(documents: list[dict], *, max_context: int,
                    tokenizer: ByteTokenizer | None = None) -> list[list[int]]:
    """Convierte cada documento en ventanas independientes de max_context+1 bytes."""
    if not isinstance(max_context, int) or isinstance(max_context, bool) or max_context < 1:
        raise ValueError("max_context debe ser un entero positivo.")
    tokenizer = tokenizer or ByteTokenizer()
    sequences = []
    for doc in documents:
        token_ids = tokenizer.encode(doc["text"])
        for start in range(0, len(token_ids) - 1, max_context):
            chunk = token_ids[start:start + max_context + 1]
            if len(chunk) >= 2:
                sequences.append(chunk)
    return sequences


def corpus_report(documents: list[dict], splits: dict, *, max_context: int) -> dict:
    """Genera métricas reproducibles sin incluir el contenido del corpus."""
    tokenizer = ByteTokenizer()
    report = {"documents": len(documents), "bytes_utf8": sum(len(d["text"].encode("utf-8")) for d in documents),
              "unique_sources": len({d["source_url"] for d in documents}), "splits": {}}
    for name, items in splits.items():
        token_count = sum(len(tokenizer.encode(d["text"])) for d in items)
        report["splits"][name] = {
            "documents": len(items),
            "tokens": token_count,
            "sequences": len(build_sequences(items, max_context=max_context)),
            "document_ids": sorted(d["document_id"] for d in items),
        }
    report["max_context"] = max_context
    report["tokenizer"] = "utf8-byte-v1"
    return report

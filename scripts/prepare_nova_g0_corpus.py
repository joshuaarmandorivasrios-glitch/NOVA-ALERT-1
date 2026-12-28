"""Prepara corpus de Nova G0 por documento, con deduplicación SQLite y salida atómica.

El uso de memoria depende principalmente del tamaño del documento actual,
no del número total de documentos del corpus. No inicia entrenamiento.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from nova_g0.byte_tokenizer import ByteTokenizer
from nova_g0.provenance import build_provenance_record, validate_provenance_record
from nova_g0.fingerprints import build_fingerprint_record, validate_fingerprint_record
from nova_g0.reproducibility import build_run_manifest
from nova_g0.integrity import audit_provenance_ledger
from nova_g0.privacy import scan_sensitive_metadata, scan_sensitive_text
from nova_g0.corpus import (
    ALLOWED_SUFFIXES,
    _validate_record,
    normalize_text,
)


def _split_for(group_key: str, seed: int, train_ratio: float,
               validation_ratio: float) -> str:
    """Asigna grupos completos de origen, no documentos individuales."""
    value = int.from_bytes(
        hashlib.sha256(f"{seed}:{group_key}".encode("utf-8")).digest()[:8],
        "big",
    ) / 2**64
    if value < train_ratio:
        return "train"
    if value < train_ratio + validation_ratio:
        return "validation"
    return "test"


def _safe_document_path(root: Path, raw_path: str) -> tuple[Path | None, str | None]:
    relative = Path(raw_path)
    if relative.is_absolute() or ".." in relative.parts or relative.suffix.lower() not in ALLOWED_SUFFIXES:
        return None, "unsafe_or_unsupported_path"
    path = (root / relative).resolve()
    try:
        path.relative_to(root)
    except ValueError:
        return None, "path_outside_root"
    if not path.is_file():
        return None, "file_not_found"
    return path, None


def _write_document(stream, document_id: str, text: str,
                    tokenizer: ByteTokenizer, max_context: int) -> tuple[int, int]:
    """Escribe ventanas de un documento; solo conserva sus bytes tokenizados."""
    token_ids = tokenizer.encode(text)
    sequences = 0
    for start in range(0, len(token_ids) - 1, max_context):
        chunk = token_ids[start:start + max_context + 1]
        if len(chunk) < 2:
            continue
        stream.write(json.dumps(
            {"document_id": document_id, "tokens": chunk},
            ensure_ascii=False, separators=(",", ":"),
        ) + "\n")
        sequences += 1
    return len(token_ids), sequences


def prepare_corpus(*, root: str | Path, manifest: str | Path,
                   output: str | Path, seed: int = 17,
                   max_context: int = 128, train_ratio: float = 0.8,
                   validation_ratio: float = 0.1) -> dict:
    """Procesa el manifiesto línea a línea y publica tres splits sin sobrescribir."""
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise TypeError("seed debe ser int.")
    if not isinstance(max_context, int) or isinstance(max_context, bool) or max_context < 1:
        raise ValueError("max_context debe ser un entero positivo.")
    if (not 0 < train_ratio < 1 or not 0 < validation_ratio < 1
            or train_ratio + validation_ratio >= 1):
        raise ValueError("Las proporciones deben ser positivas y sumar menos de 1.")

    root_path = Path(root).resolve()
    manifest_path = Path(manifest).resolve()
    output_path = Path(output).resolve()
    if not root_path.is_dir():
        raise FileNotFoundError(f"No existe la raíz del corpus: {root_path}")
    try:
        manifest_path.relative_to(root_path)
    except ValueError as exc:
        raise ValueError("El manifiesto debe estar dentro del directorio raíz.") from exc
    if not manifest_path.is_file():
        raise FileNotFoundError(f"No existe el manifiesto: {manifest_path}")
    if output_path == root_path or root_path in output_path.parents:
        raise ValueError("La salida debe estar fuera de la carpeta del corpus.")
    if output_path.exists():
        raise FileExistsError(f"La salida ya existe; no se sobrescribirá: {output_path}")
    if not output_path.parent.is_dir():
        raise FileNotFoundError(f"No existe la carpeta padre de salida: {output_path.parent}")

    temporary = Path(tempfile.mkdtemp(
        prefix=f".{output_path.name}.tmp-", dir=str(output_path.parent)
    ))
    streams = {}
    connection = None
    try:
        database_path = temporary / ".dedupe.sqlite3"
        connection = sqlite3.connect(database_path)
        connection.execute("PRAGMA journal_mode=DELETE")
        connection.execute("PRAGMA synchronous=FULL")
        connection.execute(
            "CREATE TABLE accepted (document_id TEXT PRIMARY KEY, "
            "content_hash TEXT UNIQUE, source_sha256 TEXT NOT NULL, source_host TEXT NOT NULL, "
            "language TEXT NOT NULL, group_key TEXT NOT NULL, split_name TEXT NOT NULL)"
        )
        connection.commit()

        for name in ("train", "validation", "test"):
            streams[name] = (temporary / f"{name}.jsonl").open(
                "w", encoding="utf-8", newline="\n"
            )

        streams["provenance"] = (temporary / "provenance.jsonl").open(
            "w", encoding="utf-8", newline="\n"
        )
        streams["fingerprints"] = (temporary / "fingerprints.jsonl").open(
            "w", encoding="utf-8", newline="\n"
        )
        rejected = Counter()
        licenses = Counter()
        methods = Counter()
        metrics = {
            name: {"documents": 0, "tokens": 0, "sequences": 0, "bytes_utf8": 0}
            for name in ("train", "validation", "test")
        }
        accepted_count = 0
        total_bytes = 0
        tokenizer = ByteTokenizer()

        with manifest_path.open("r", encoding="utf-8") as manifest_stream:
            for line_number, line in enumerate(manifest_stream, 1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    rejected["invalid_json"] += 1
                    continue

                record, reason = _validate_record(record)
                if reason:
                    rejected[reason] += 1
                    continue
                reason = validate_provenance_record(record)
                if reason:
                    rejected[reason] += 1
                    continue
                metadata_findings = scan_sensitive_metadata(record)
                if metadata_findings:
                    rejected[metadata_findings[0]] += 1
                    continue

                document_id = record["document_id"]
                path, reason = _safe_document_path(root_path, record["path"])
                if reason:
                    rejected[reason] += 1
                    continue

                try:
                    source_bytes = path.read_bytes()
                    raw_text = source_bytes.decode("utf-8")
                    text = normalize_text(raw_text)
                except UnicodeDecodeError:
                    rejected["invalid_utf8"] += 1
                    continue
                if len(text) < 20:
                    rejected["text_too_short"] += 1
                    continue
                privacy_findings = scan_sensitive_text(text)
                if privacy_findings:
                    rejected[privacy_findings[0]] += 1
                    continue

                content_hash = hashlib.sha256(
                    text.casefold().encode("utf-8")
                ).hexdigest()
                source_sha256 = hashlib.sha256(source_bytes).hexdigest()
                source_host = (urlparse(record["source_url"]).hostname or "").lower()
                language = str(record.get("language") or "und").strip().lower() or "und"
                raw_group = record.get("source_group")
                if raw_group is not None and (
                    not isinstance(raw_group, str)
                    or not raw_group.strip()
                    or len(raw_group.strip()) > 128
                    or any(not ((char.isascii() and char.isalnum()) or char in "._:-") for char in raw_group.strip())
                ):
                    rejected["invalid_source_group"] += 1
                    continue
                group_key = (
                    f"group:{raw_group.strip().lower()}"
                    if isinstance(raw_group, str) and raw_group.strip()
                    else f"host:{source_host}"
                )
                split_name = _split_for(
                    group_key, seed, train_ratio, validation_ratio
                )
                try:
                    connection.execute(
                        "INSERT INTO accepted(document_id, content_hash, source_sha256, source_host, language, group_key, split_name) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (document_id, content_hash, source_sha256, source_host, language, group_key, split_name),
                    )
                except sqlite3.IntegrityError:
                    exists_id = connection.execute(
                        "SELECT 1 FROM accepted WHERE document_id = ?",
                        (document_id,),
                    ).fetchone()
                    rejected["duplicate_document_id" if exists_id else "duplicate_text"] += 1
                    continue

                token_count, sequence_count = _write_document(
                    streams[split_name], document_id, text, tokenizer, max_context
                )
                provenance_record = build_provenance_record(record, source_host)
                streams["provenance"].write(
                    json.dumps(provenance_record, ensure_ascii=False, separators=(",", ":")) + "\n"
                )
                fingerprint_record = build_fingerprint_record(
                    document_id=document_id,
                    source_bytes=source_bytes,
                    normalized_text=text,
                )
                streams["fingerprints"].write(
                    json.dumps(fingerprint_record, ensure_ascii=False, separators=(",", ":")) + "\n"
                )
                byte_count = len(text.encode("utf-8"))
                item = metrics[split_name]
                item["documents"] += 1
                item["tokens"] += token_count
                item["sequences"] += sequence_count
                item["bytes_utf8"] += byte_count
                total_bytes += byte_count
                accepted_count += 1
                licenses[record["license"]] += 1
                methods[record["collection_method"]] += 1

                # Mantiene transacciones pequeñas y reduce el journal pendiente.
                if accepted_count % 500 == 0:
                    connection.commit()

        connection.commit()
        unique_sources = connection.execute(
            "SELECT COUNT(DISTINCT source_host) FROM accepted"
        ).fetchone()[0]
        language_distribution = {
            split: dict(connection.execute(
                "SELECT language, COUNT(*) FROM accepted "
                "WHERE split_name = ? GROUP BY language ORDER BY language",
                (split,),
            ).fetchall())
            for split in ("train", "validation", "test")
        }
        source_distribution = {
            split: {
                "unique_hosts": connection.execute(
                    "SELECT COUNT(DISTINCT source_host) FROM accepted WHERE split_name = ?",
                    (split,),
                ).fetchone()[0],
                "top_hosts": [
                    {"host": host, "documents": count}
                    for host, count in connection.execute(
                        "SELECT source_host, COUNT(*) AS n FROM accepted "
                        "WHERE split_name = ? GROUP BY source_host "
                        "ORDER BY n DESC, source_host LIMIT 20",
                        (split,),
                    ).fetchall()
                ],
            }
            for split in ("train", "validation", "test")
        }
        unique_groups = connection.execute(
            "SELECT COUNT(DISTINCT group_key) FROM accepted"
        ).fetchone()[0]
        groups_by_split = {
            split: connection.execute(
                "SELECT COUNT(DISTINCT group_key) FROM accepted WHERE split_name = ?",
                (split,),
            ).fetchone()[0]
            for split in ("train", "validation", "test")
        }
        cross_split_groups = connection.execute(
            "SELECT COUNT(*) FROM ("
            "SELECT group_key FROM accepted GROUP BY group_key "
            "HAVING COUNT(DISTINCT split_name) > 1)"
        ).fetchone()[0]
        cross_split_sources = connection.execute(
            "SELECT COUNT(*) FROM ("
            "SELECT source_host FROM accepted GROUP BY source_host "
            "HAVING COUNT(DISTINCT split_name) > 1)"
        ).fetchone()[0]
        source_overlap_examples = [
            {"host": host, "splits": split_names.split(",")}
            for host, split_names in connection.execute(
                "SELECT source_host, GROUP_CONCAT(DISTINCT split_name) "
                "FROM accepted GROUP BY source_host "
                "HAVING COUNT(DISTINCT split_name) > 1 "
                "ORDER BY source_host LIMIT 20"
            ).fetchall()
        ]
        for stream in streams.values():
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
        streams.clear()

        report = {
            "documents": accepted_count,
            "bytes_utf8": total_bytes,
            "unique_sources": unique_sources,
            "language_distribution": language_distribution,
            "source_distribution": source_distribution,
            "source_overlap": {
                "hosts_in_multiple_splits": cross_split_sources,
                "examples": source_overlap_examples,
                "warning": (
                    "Compartir un host entre splits requiere revisión; "
                    "no demuestra por sí solo una fuga de contenido."
                ),
            },
            "grouping": {
                "strategy": "explicit_source_group_else_source_host",
                "unique_groups": unique_groups,
                "groups_by_split": groups_by_split,
                "groups_in_multiple_splits": cross_split_groups,
                "warning": (
                    "Declara source_group para reunir un dataset o sus espejos "
                    "cuando abarque varios hosts. Sin ese campo se agrupa por host."
                ),
            },
            "integrity": {
                "document_ids_unique_across_splits": True,
                "documents_kept_whole": True,
                "source_groups_kept_whole": cross_split_groups == 0,
                "group_assignment_audit": "not_yet_run",
                "sequence_audit": "not_yet_run",
            },
            "splits": {
                name: {
                    "documents": values["documents"],
                    "tokens": values["tokens"],
                    "sequences": values["sequences"],
                }
                for name, values in metrics.items()
            },
            "max_context": max_context,
            "tokenizer": "utf8-byte-v1",
            "seed": seed,
            "ratios": {
                "train": train_ratio,
                "validation": validation_ratio,
                "test": 1.0 - train_ratio - validation_ratio,
            },
            "rejected_documents": sum(rejected.values()),
            "rejection_reasons": dict(sorted(rejected.items())),
            "licenses": dict(sorted(licenses.items())),
            "collection_methods": dict(sorted(methods.items())),
            "outputs": {
                f"{name}.jsonl": {"sequences": values["sequences"]}
                for name, values in metrics.items()
            },
            "provenance": {
                "schema": "nova-provenance-v1",
                "file": "provenance.jsonl",
                "records": accepted_count,
                "complete_for_accepted_documents": True,
                "contains_document_text": False,
                "contains_local_paths": False,
            },
            "fingerprints": {
                "schema": "nova-fingerprint-v1",
                "file": "fingerprints.jsonl",
                "records": accepted_count,
                "algorithm": "sha256",
                "covers_original_file_bytes": True,
                "covers_normalized_text": True,
                "contains_document_text": False,
                "contains_local_paths": False,
            },
            "processing": {
                "mode": "document_streaming",
                "deduplication": "sqlite",
                "document_ids_in_report": False,
            },
            "reproducibility": {
                "schema": "nova-reproducibility-v1",
                "manifest_file": "run_manifest.json",
                "algorithm": "sha256",
                "records_input_manifest_hash": True,
                "records_configuration": True,
                "records_output_hashes": True,
            },
        }
        # Audita el ledger de huellas: formato, unicidad y correspondencia de registros.
        fingerprint_count = 0
        connection.execute(
            "CREATE TEMP TABLE fingerprint_audit (document_id TEXT PRIMARY KEY)"
        )
        with (temporary / "fingerprints.jsonl").open("r", encoding="utf-8") as fingerprint_file:
            for line_number, line in enumerate(fingerprint_file, 1):
                try:
                    fingerprint = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Fingerprint JSON inválido en línea {line_number}") from exc
                reason = validate_fingerprint_record(fingerprint)
                if reason:
                    raise ValueError(f"Fingerprint inválido en línea {line_number}: {reason}")
                fingerprint_id = fingerprint["document_id"]
                try:
                    connection.execute(
                        "INSERT INTO fingerprint_audit(document_id) VALUES (?)",
                        (fingerprint_id,),
                    )
                except sqlite3.IntegrityError as exc:
                    raise ValueError(f"Fingerprint duplicado para {fingerprint_id!r}") from exc
                stored = connection.execute(
                    "SELECT content_hash, source_sha256 FROM accepted WHERE document_id = ?",
                    (fingerprint_id,),
                ).fetchone()
                if stored is None or stored != (
                    fingerprint["normalized_content_sha256"], fingerprint["source_sha256"]
                ):
                    raise ValueError(f"Fingerprint no coincide con SQLite para {fingerprint_id!r}")
                fingerprint_count += 1
        if fingerprint_count != accepted_count:
            raise ValueError("Conteo de fingerprints inconsistente")
        report["fingerprints"]["audit"] = "passed"
        report["fingerprints"]["records_checked"] = fingerprint_count

        provenance_count = audit_provenance_ledger(
            temporary / "provenance.jsonl", connection, accepted_count
        )
        report["provenance"]["audit"] = "passed"
        report["provenance"]["records_checked"] = provenance_count
        report["integrity"]["provenance_audit"] = "passed"

        # Audita los JSONL ya escritos sin cargar el corpus ni las secuencias completas.
        sequence_counts = {name: 0 for name in ("train", "validation", "test")}
        sequence_document_counts = {name: 0 for name in ("train", "validation", "test")}
        connection.execute(
            "CREATE TEMP TABLE sequence_document_audit ("
            "document_id TEXT PRIMARY KEY, split_name TEXT NOT NULL)"
        )
        for split_name in ("train", "validation", "test"):
            with (temporary / f"{split_name}.jsonl").open("r", encoding="utf-8") as sequence_file:
                for line_number, line in enumerate(sequence_file, 1):
                    try:
                        row = json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise ValueError(
                            f"JSONL inválido en {split_name}.jsonl línea {line_number}"
                        ) from exc
                    tokens = row.get("tokens") if isinstance(row, dict) else None
                    document_id = row.get("document_id") if isinstance(row, dict) else None
                    if (not isinstance(row, dict) or set(row) != {"document_id", "tokens"}
                            or not isinstance(document_id, str) or not isinstance(tokens, list)
                            or not 2 <= len(tokens) <= max_context + 1
                            or any(type(token) is not int or not 0 <= token <= 255 for token in tokens)):
                        raise ValueError(
                            f"Secuencia inválida en {split_name}.jsonl línea {line_number}"
                        )
                    # Comprueba el grupo persistido en SQLite, no solo el ID del documento.
                    assignment = connection.execute(
                        "SELECT group_key, split_name FROM accepted WHERE document_id = ?",
                        (document_id,),
                    ).fetchone()
                    if assignment is None:
                        raise ValueError(
                            f"Documento desconocido en {split_name}.jsonl línea {line_number}"
                        )
                    group_key, stored_split = assignment
                    assigned = _split_for(group_key, seed, train_ratio, validation_ratio)
                    if stored_split != split_name or assigned != split_name:
                        raise ValueError(
                            f"Grupo de origen de {document_id!r} aparece en split incorrecto: {split_name}"
                        )
                    try:
                        inserted = connection.execute(
                            "INSERT OR IGNORE INTO sequence_document_audit(document_id, split_name) "
                            "VALUES (?, ?)",
                            (document_id, split_name),
                        ).rowcount
                    except sqlite3.Error as exc:
                        raise ValueError("No se pudo auditar la asignación de secuencias") from exc
                    if inserted:
                        sequence_document_counts[split_name] += 1
                    else:
                        previous = connection.execute(
                            "SELECT split_name FROM sequence_document_audit WHERE document_id = ?",
                            (document_id,),
                        ).fetchone()
                        if previous is None or previous[0] != split_name:
                            raise ValueError(
                                f"Documento {document_id!r} aparece en más de un split"
                            )
                    sequence_counts[split_name] += 1

        for split_name, count in sequence_counts.items():
            if count != metrics[split_name]["sequences"]:
                raise ValueError(f"Conteo de secuencias inconsistente en {split_name}")
            if sequence_document_counts[split_name] != metrics[split_name]["documents"]:
                raise ValueError(f"Conteo de documentos inconsistente en {split_name}")
        if cross_split_groups != 0:
            raise ValueError("Un grupo de origen aparece en más de un split")
        report["integrity"]["group_assignment_audit"] = "passed"
        report["integrity"]["sequence_audit"] = "passed"
        report["integrity"]["document_membership_audit"] = "passed"
        report["integrity"]["documents_checked"] = sum(sequence_document_counts.values())
        report["integrity"]["sequences_checked"] = sum(sequence_counts.values())
        connection.close()
        database_path.unlink()

        report_path = temporary / "report.json"
        with report_path.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())

        run_manifest = build_run_manifest(
            input_manifest=manifest_path,
            output_dir=temporary,
            config={
                "seed": seed,
                "max_context": max_context,
                "train_ratio": train_ratio,
                "validation_ratio": validation_ratio,
                "test_ratio": 1.0 - train_ratio - validation_ratio,
                "tokenizer": "utf8-byte-v1",
                "provenance_schema": "nova-provenance-v1",
                "fingerprint_schema": "nova-fingerprint-v1",
            },
        )
        run_manifest_path = temporary / "run_manifest.json"
        with run_manifest_path.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(run_manifest, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())

        # mkdir/rename atómico: nunca reemplaza un destino existente.
        os.rename(temporary, output_path)
        return report
    except Exception:
        if connection is not None:
            try:
                connection.close()
            except sqlite3.Error:
                pass
        for stream in streams.values():
            try:
                stream.close()
            except OSError:
                pass
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, help="raíz de documentos y manifiesto")
    parser.add_argument("--manifest", required=True, help="ruta JSONL dentro de --root")
    parser.add_argument("--output", required=True, help="directorio nuevo fuera de --root")
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--max-context", type=int, default=128)
    parser.add_argument("--train-ratio", type=float, default=0.8)
    parser.add_argument("--validation-ratio", type=float, default=0.1)
    args = parser.parse_args()
    try:
        report = prepare_corpus(
            root=args.root, manifest=args.manifest, output=args.output,
            seed=args.seed, max_context=args.max_context,
            train_ratio=args.train_ratio,
            validation_ratio=args.validation_ratio,
        )
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        parser.exit(2, f"Error: {exc}\n")
    print("NOVA G0 — PREPARACIÓN DE CORPUS COMPLETADA")
    print(f"Documentos aceptados: {report['documents']}")
    print(f"Documentos rechazados: {report['rejected_documents']}")
    print(f"Bytes UTF-8: {report['bytes_utf8']}")
    for name, metrics in report["splits"].items():
        print(f"{name}: {metrics['documents']} documentos, "
              f"{metrics['tokens']} tokens, {metrics['sequences']} secuencias")
    print(f"Informe: {Path(args.output).resolve() / 'report.json'}")
    print(f"Procedencia: {Path(args.output).resolve() / 'provenance.jsonl'}")
    print(f"Huellas SHA-256: {Path(args.output).resolve() / 'fingerprints.jsonl'}")
    print("Modo: procesamiento por documento; deduplicación SQLite.")
    print("Revisar licencias, procedencia y rechazos antes de entrenar.")


if __name__ == "__main__":
    main()

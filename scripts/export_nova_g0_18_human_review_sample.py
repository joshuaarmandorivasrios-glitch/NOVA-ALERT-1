"""G0.18: exporta una muestra local, equilibrada y train-only para revisión humana."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from nova_g0.privacy import scan_sensitive_text

QUEUE_FIELDS = {"example_id", "task_family", "domain", "quality_signals", "g0_16_proposal"}
SPLIT = "train"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_json(path: Path, label: str) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"No se pudo leer {label}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} debe ser un objeto JSON")
    return value


def _validate_quality_artifacts(quality_dir: Path) -> tuple[dict, Path]:
    report_path = quality_dir / "quality_report.json"
    queue_path = quality_dir / "train_review_queue.csv"
    manifest_path = quality_dir / "manifest.json"
    if not all(path.is_file() for path in (report_path, queue_path, manifest_path)):
        raise FileNotFoundError("Faltan artefactos de calidad G0.17")
    report = _read_json(report_path, "informe G0.17")
    manifest = _read_json(manifest_path, "manifiesto G0.17")
    if report.get("schema") != "nova-g0-17-corpus-quality-v1":
        raise ValueError("Schema de informe G0.17 no reconocido")
    status = report.get("status", {})
    if status.get("editorial_approval") != "pending" or status.get("license_approval") != "pending":
        raise ValueError("G0.17 debe permanecer pendiente de aprobación editorial y licencia")
    if status.get("training_eligible") is not False or status.get("training_started") is not False:
        raise ValueError("El entrenamiento debe continuar bloqueado")
    queue_info = report.get("train_review_queue", {})
    if queue_info.get("file") != queue_path.name or queue_info.get("contains_conversation_text") is not False:
        raise ValueError("La cola G0.17 no tiene el formato esperado")
    if queue_info.get("validation_or_test_ids_exported") is not False:
        raise ValueError("G0.17 no garantiza aislamiento de validation/test")
    if manifest.get("schema") != "nova-g0-17-manifest-v1":
        raise ValueError("Manifiesto G0.17 no reconocido")
    if manifest.get("quality_report_sha256") != _sha256(report_path):
        raise ValueError("El hash del informe G0.17 no coincide")
    if manifest.get("train_review_queue_sha256") != _sha256(queue_path):
        raise ValueError("El hash de la cola G0.17 no coincide")
    return report, queue_path


def _load_queue(path: Path) -> dict[str, dict]:
    candidates = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not QUEUE_FIELDS.issubset(set(reader.fieldnames)):
            raise ValueError("La cola G0.17 no contiene las columnas requeridas")
        for row in reader:
            eid = row.get("example_id", "")
            if not eid or eid in candidates:
                raise ValueError("ID vacío o duplicado en la cola G0.17")
            flags = sorted({part.strip() for part in row.get("quality_signals", "").split(";") if part.strip()})
            if not flags:
                raise ValueError("Cada candidato debe tener al menos una señal")
            if not row.get("task_family") or not row.get("domain"):
                raise ValueError("Falta familia o dominio en la cola G0.17")
            candidates[eid] = {
                "task_family": row["task_family"],
                "domain": row["domain"],
                "quality_signals": flags,
                "g0_16_proposal": row.get("g0_16_proposal", ""),
            }
    if not candidates:
        raise ValueError("La cola G0.17 no contiene candidatos")
    return candidates


def _validate_messages(record: dict) -> list[dict]:
    messages = record.get("messages")
    if not isinstance(messages, list) or len(messages) < 2 or len(messages) % 2:
        raise ValueError("Diálogo train inválido")
    expected = "user"
    clean = []
    for message in messages:
        if not isinstance(message, dict) or message.get("role") != expected:
            raise ValueError("Los turnos deben alternar user/assistant")
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Mensaje vacío o inválido")
        if scan_sensitive_text(content):
            raise ValueError("Se detectaron señales de privacidad; muestra no exportada")
        clean.append({"role": expected, "content": content})
        expected = "assistant" if expected == "user" else "user"
    if clean[-1]["role"] != "assistant":
        raise ValueError("El diálogo debe terminar con assistant")
    return clean


def _select_balanced(candidates: dict[str, dict], sample_size: int, seed: int) -> list[str]:
    if sample_size < 1 or sample_size > len(candidates):
        raise ValueError("sample-size debe estar entre 1 y el total de candidatos")
    ranked = []
    for eid, meta in candidates.items():
        rank = hashlib.sha256(f"{seed}:{eid}".encode("utf-8")).hexdigest()
        primary_flag = meta["quality_signals"][0]
        ranked.append((eid, meta, rank, primary_flag))
    family_counts, domain_counts, flag_counts = Counter(), Counter(), Counter()
    selected = []
    remaining = ranked[:]
    while remaining and len(selected) < sample_size:
        remaining.sort(key=lambda item: (
            family_counts[item[1]["task_family"]],
            domain_counts[item[1]["domain"]],
            flag_counts[item[3]],
            item[2],
            item[0],
        ))
        eid, meta, _, primary_flag = remaining.pop(0)
        selected.append(eid)
        family_counts[meta["task_family"]] += 1
        domain_counts[meta["domain"]] += 1
        flag_counts[primary_flag] += 1
    return selected


def export_review_sample(*, review_dir: str | Path, quality_dir: str | Path,
                         output_dir: str | Path, sample_size: int = 60,
                         seed: int = 18018) -> dict:
    review = Path(review_dir).resolve()
    quality = Path(quality_dir).resolve()
    output = Path(output_dir).resolve()
    if not review.is_dir() or review == ROOT or ROOT in review.parents:
        raise ValueError("review-dir debe existir y estar fuera del repositorio")
    if not quality.is_dir() or quality == ROOT or ROOT in quality.parents:
        raise ValueError("quality-dir debe existir y estar fuera del repositorio")
    if output.exists():
        raise FileExistsError(f"La salida ya existe: {output}")
    if output == ROOT or ROOT in output.parents:
        raise ValueError("La salida debe estar fuera del repositorio")
    if not output.parent.is_dir():
        raise FileNotFoundError("El directorio padre de salida no existe")
    if isinstance(sample_size, bool) or not isinstance(sample_size, int):
        raise ValueError("sample-size debe ser entero")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed debe ser entero")

    report, queue_path = _validate_quality_artifacts(quality)
    candidates = _load_queue(queue_path)
    if report.get("train_review_queue", {}).get("records") != len(candidates):
        raise ValueError("El conteo de candidatos no coincide con el informe G0.17")
    wanted = set(candidates)
    found = {}
    train_path = review / "train.pending.jsonl"
    if not train_path.is_file():
        raise FileNotFoundError("Falta train.pending.jsonl")
    seen_ids = set()
    with train_path.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"JSON train inválido en línea {line_no}") from exc
            if not isinstance(record, dict):
                raise ValueError("Cada registro train debe ser un objeto")
            eid = record.get("example_id")
            if not isinstance(eid, str) or not eid.strip() or eid in seen_ids:
                raise ValueError("ID train vacío o duplicado")
            seen_ids.add(eid)
            if eid not in wanted:
                continue
            if record.get("quality", {}).get("review_status") != "pending":
                raise ValueError("Todos los candidatos deben seguir pendientes")
            provenance = record.get("provenance", {})
            if provenance.get("license_review") != "pending":
                raise ValueError("La revisión de licencia debe seguir pendiente")
            if provenance.get("license") != "CC-BY-4.0":
                raise ValueError("La licencia de origen no coincide con la release revisada")
            metadata = record.get("metadata", {})
            candidate = candidates[eid]
            family = str(metadata.get("task_family") or "unspecified")
            domain = str(metadata.get("domain") or "unspecified")
            if family != candidate["task_family"] or domain != candidate["domain"]:
                raise ValueError("Los metadatos train no coinciden con la cola G0.17")
            messages = _validate_messages(record)
            found[eid] = {
                "schema_version": "nova-g0-18-human-review-item-v1",
                "example_id": eid,
                "split": SPLIT,
                "messages": messages,
                "metadata": {"task_family": family, "domain": domain},
                "quality_signals": candidate["quality_signals"],
                "g0_16_proposal": candidate["g0_16_proposal"],
                "provenance": {
                    "dataset_id": provenance.get("dataset_id", ""),
                    "dataset_version": provenance.get("dataset_version", ""),
                    "license": provenance.get("license", ""),
                    "attribution": provenance.get("attribution", ""),
                    "source_record_id": provenance.get("source_record_id", eid),
                },
                "review_status": "pending",
            }
    missing = wanted - set(found)
    if missing:
        raise ValueError("Hay IDs de la cola G0.17 ausentes del train pendiente")
    selected_ids = _select_balanced(candidates, sample_size, seed)
    family_counts, domain_counts, flag_counts = Counter(), Counter(), Counter()
    temp = Path(tempfile.mkdtemp(prefix=f".{output.name}.tmp-", dir=str(output.parent)))
    try:
        sample_path = temp / "human_review_sample.jsonl"
        with sample_path.open("w", encoding="utf-8", newline="\n") as stream:
            for eid in selected_ids:
                item = found[eid]
                stream.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
                family_counts[item["metadata"]["task_family"]] += 1
                domain_counts[item["metadata"]["domain"]] += 1
                flag_counts.update(item["quality_signals"])
        summary = {
            "schema": "nova-g0-18-review-summary-v1",
            "sample_size": len(selected_ids),
            "candidate_count": len(candidates),
            "seed": seed,
            "selection": "round-robin greedy balance by task_family, domain, primary quality signal; SHA-256 deterministic tie-break",
            "splits_included": ["train"],
            "validation_or_test_included": False,
            "contains_conversation_text": False,
            "task_families": dict(sorted(family_counts.items())),
            "domains": dict(sorted(domain_counts.items())),
            "quality_signals": dict(sorted(flag_counts.items())),
            "editorial_approval": "pending",
            "license_approval": "pending",
            "training_eligible": False,
            "training_started": False,
        }
        summary_path = temp / "summary.json"
        summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        manifest = {
            "schema": "nova-g0-18-review-manifest-v1",
            "sample_sha256": _sha256(sample_path),
            "summary_sha256": _sha256(summary_path),
            "g0_17_quality_report_sha256": _sha256(quality / "quality_report.json"),
            "g0_17_queue_sha256": _sha256(queue_path),
            "selected_train_ids": selected_ids,
            "sample_size": len(selected_ids),
            "seed": seed,
            "contains_conversation_text": True,
            "validation_or_test_included": False,
            "editorial_approval": "pending",
            "license_approval": "pending",
            "training_eligible": False,
        }
        manifest_path = temp / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(temp, output)
    except Exception:
        shutil.rmtree(temp, ignore_errors=True)
        raise
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-dir", required=True)
    parser.add_argument("--quality-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--sample-size", type=int, default=60)
    parser.add_argument("--seed", type=int, default=18018)
    args = parser.parse_args()
    summary = export_review_sample(
        review_dir=args.review_dir, quality_dir=args.quality_dir,
        output_dir=args.output_dir, sample_size=args.sample_size, seed=args.seed,
    )
    print("NOVA G0.18 — MUESTRA HUMANA LOCAL")
    print(f"Candidatos train: {summary['candidate_count']}")
    print(f"Muestra exportada: {summary['sample_size']}")
    print(f"Semilla: {summary['seed']}")
    print("Solo train | Textos incluidos en archivo local | Validation/test excluidos")
    print("APROBACIÓN EDITORIAL: PENDIENTE | LICENCIA: PENDIENTE | ENTRENAMIENTO: BLOQUEADO")


if __name__ == "__main__":
    main()

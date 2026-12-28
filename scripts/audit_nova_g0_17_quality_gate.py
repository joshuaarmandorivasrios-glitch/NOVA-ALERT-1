"""G0.17: señales reproducibles para priorizar revisión humana; nunca aprueba ni entrena."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from nova_g0.privacy import scan_sensitive_text

SPLITS = ("train", "validation", "test")
DECISIONS = {"ACEPTAR", "REVISAR", "RECHAZAR"}
PLACEHOLDER = re.compile(r"\[(?:nombre|name|dato|fecha|url|email|correo|telefono|phone)[^\]]*\]", re.I)
LITERAL_PRIORITY = re.compile(r"\bprioridad\s*:", re.I)
MIN_ASSISTANT_CHARS = 40
MAX_MESSAGE_CHARS = 5000
REPEATED_ASSISTANT_THRESHOLD = 5


def _norm(value: str) -> str:
    return " ".join(value.casefold().split())


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _load_registry(path: Path) -> dict:
    try:
        registry = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("No se pudo leer el registro editorial") from exc
    if not isinstance(registry, dict):
        raise ValueError("Registro editorial inválido")
    if registry.get("schema") != "nova-g0-16-editorial-proposal-v1":
        raise ValueError("Schema G0.16 no reconocido")
    if registry.get("review_status") != "propuesta_pendiente_de_aprobacion":
        raise ValueError("La propuesta G0.16 debe seguir pendiente")
    if registry.get("human_approval") != "pending" or registry.get("license_review") != "pending":
        raise ValueError("La aprobación humana y la licencia deben seguir pendientes")
    if registry.get("training_eligible") is not False:
        raise ValueError("El entrenamiento debe permanecer bloqueado")
    decisions = registry.get("decisions")
    if not isinstance(decisions, list):
        raise ValueError("Decisiones editoriales inválidas")
    result = {}
    for item in decisions:
        if not isinstance(item, dict):
            raise ValueError("Entrada editorial inválida")
        eid, decision = item.get("example_id"), item.get("proposed_decision")
        if not isinstance(eid, str) or not eid.strip() or eid in result:
            raise ValueError("ID editorial vacío o duplicado")
        if decision not in DECISIONS:
            raise ValueError("Decisión editorial desconocida")
        if not isinstance(item.get("notes"), str) or not item["notes"].strip():
            raise ValueError("Nota editorial vacía")
        result[eid] = decision
    if len(result) != registry.get("sample_size"):
        raise ValueError("sample_size no coincide con las decisiones")
    return result


def analyze_corpus(review_dir: str | Path, registry_path: str | Path, output_dir: str | Path) -> dict:
    review = Path(review_dir).resolve()
    registry_file = Path(registry_path).resolve()
    output = Path(output_dir).resolve()
    if not review.is_dir() or review == ROOT or ROOT in review.parents:
        raise ValueError("review-dir debe existir y estar fuera del repositorio")
    if output.exists():
        raise FileExistsError(f"La salida ya existe: {output}")
    if output == ROOT or ROOT in output.parents:
        raise ValueError("La salida debe estar fuera del repositorio")
    if not output.parent.is_dir():
        raise FileNotFoundError("El directorio padre de salida no existe")

    proposals = _load_registry(registry_file)
    records = []
    split_stats = {}
    privacy_counts = Counter()
    dialogue_seen = {}
    assistant_counts = {split: Counter() for split in SPLITS}
    seen_ids = set()

    for split in SPLITS:
        source = review / f"{split}.pending.jsonl"
        if not source.is_file():
            raise FileNotFoundError(f"Falta {source.name}")
        count = 0
        with source.open(encoding="utf-8") as stream:
            for line_no, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"JSON inválido en {source.name}, línea {line_no}") from exc
                if not isinstance(record, dict):
                    raise ValueError("Cada registro debe ser un objeto")
                eid = record.get("example_id")
                if not isinstance(eid, str) or not eid.strip() or eid in seen_ids:
                    raise ValueError("ID vacío o duplicado entre particiones")
                seen_ids.add(eid)
                if record.get("quality", {}).get("review_status") != "pending":
                    raise ValueError("Todos los registros deben seguir pendientes")
                if record.get("provenance", {}).get("license_review") != "pending":
                    raise ValueError("Todas las licencias deben seguir pendientes")
                messages = record.get("messages")
                if not isinstance(messages, list) or len(messages) < 2:
                    raise ValueError("Diálogo pendiente inválido")
                users, assistants, normalized = [], [], []
                flags = set()
                expected = "user"
                for message in messages:
                    if not isinstance(message, dict) or message.get("role") != expected:
                        raise ValueError("Los turnos deben alternar user/assistant")
                    content = message.get("content")
                    if not isinstance(content, str) or not content.strip():
                        raise ValueError("Mensaje vacío o inválido")
                    role = message["role"]
                    normalized.append({"role": role, "content": _norm(content)})
                    privacy_counts.update(scan_sensitive_text(content))
                    if PLACEHOLDER.search(content):
                        flags.add("placeholder")
                    if len(content) > MAX_MESSAGE_CHARS:
                        flags.add("message_over_5000_chars")
                    if role == "user":
                        users.append(content)
                        expected = "assistant"
                    else:
                        assistants.append(content)
                        if len(content.strip()) < MIN_ASSISTANT_CHARS:
                            flags.add("assistant_under_40_chars")
                        if LITERAL_PRIORITY.search(content):
                            flags.add("literal_priority_label")
                        assistant_counts[split][_digest(_norm(content))] += 1
                        expected = "user"
                if not assistants or messages[-1].get("role") != "assistant":
                    raise ValueError("El diálogo debe terminar con assistant")
                dialogue_hash = _digest(json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
                dialogue_seen.setdefault(dialogue_hash, []).append((split, eid))
                family = str(record.get("metadata", {}).get("task_family") or "unspecified")
                domain = str(record.get("metadata", {}).get("domain") or "unspecified")
                records.append({
                    "split": split, "id": eid, "family": family, "domain": domain,
                    "flags": flags, "assistant_hashes": [_digest(_norm(x)) for x in assistants],
                    "dialogue_hash": dialogue_hash,
                })
                count += 1
        split_stats[split] = {"records": count, "flagged_records": 0, "flags": {}}

    missing_proposals = set(proposals) - {r["id"] for r in records}
    if missing_proposals:
        raise ValueError("Hay IDs de la muestra G0.16 ausentes del corpus pendiente")

    duplicate_dialogue_ids = {
        eid for occurrences in dialogue_seen.values() if len(occurrences) > 1
        for _, eid in occurrences
    }
    for record in records:
        if record["id"] in duplicate_dialogue_ids:
            record["flags"].add("exact_dialogue_duplicate")
        counts = assistant_counts[record["split"]]
        if any(counts[h] >= REPEATED_ASSISTANT_THRESHOLD for h in record["assistant_hashes"]):
            record["flags"].add("assistant_text_repeated_5plus")
        if record["id"] in proposals:
            record["flags"].add("human_sample_reviewed")
        if record["flags"]:
            stats = split_stats[record["split"]]
            stats["flagged_records"] += 1
            for flag in record["flags"]:
                stats["flags"][flag] = stats["flags"].get(flag, 0) + 1

    queue = [
        r for r in records
        if r["split"] == "train" and r["flags"]
    ]
    queue.sort(key=lambda r: (0 if r["id"] in proposals else 1, r["family"], r["id"]))
    output.mkdir()
    try:
        queue_path = output / "train_review_queue.csv"
        with queue_path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=[
                "example_id", "task_family", "domain", "quality_signals", "g0_16_proposal"
            ])
            writer.writeheader()
            for record in queue:
                writer.writerow({
                    "example_id": record["id"],
                    "task_family": record["family"],
                    "domain": record["domain"],
                    "quality_signals": ";".join(sorted(record["flags"])),
                    "g0_16_proposal": proposals.get(record["id"], ""),
                })

        report = {
            "schema": "nova-g0-17-corpus-quality-v1",
            "records_analyzed": len(records),
            "splits": split_stats,
            "privacy_signals_by_category": dict(sorted(privacy_counts.items())),
            "editorial_proposals": dict(Counter(proposals.values())),
            "train_review_queue": {
                "file": queue_path.name, "records": len(queue),
                "contains_conversation_text": False,
                "validation_or_test_ids_exported": False,
            },
            "thresholds": {
                "assistant_under_chars": MIN_ASSISTANT_CHARS,
                "message_over_chars": MAX_MESSAGE_CHARS,
                "repeated_assistant_occurrences": REPEATED_ASSISTANT_THRESHOLD,
            },
            "status": {
                "editorial_approval": "pending",
                "license_approval": "pending",
                "training_eligible": False,
                "training_started": False,
            },
            "limitations": [
                "Las señales son heurísticas para priorizar revisión, no decisiones editoriales.",
                "Una respuesta corta o repetida puede ser correcta según el contexto.",
                "No se detectan de forma fiable paráfrasis, errores factuales, inferencias inventadas ni fidelidad semántica.",
                "El escáner de privacidad es heurístico y no garantiza ausencia de datos sensibles.",
                "Validation y test solo producen agregados; sus IDs y textos no se exportan.",
            ],
        }
        report_path = output / "quality_report.json"
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        manifest = {
            "schema": "nova-g0-17-manifest-v1",
            "quality_report_sha256": hashlib.sha256(report_path.read_bytes()).hexdigest(),
            "train_review_queue_sha256": hashlib.sha256(queue_path.read_bytes()).hexdigest(),
            "registry_sha256": hashlib.sha256(registry_file.read_bytes()).hexdigest(),
        }
        (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return report
    except Exception:
        shutil.rmtree(output, ignore_errors=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-dir", required=True)
    parser.add_argument("--registry", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    report = analyze_corpus(args.review_dir, args.registry, args.output_dir)
    print("NOVA G0.17 — PRIORIZACIÓN DE CALIDAD")
    print(f"Registros analizados: {report['records_analyzed']}")
    for split, stats in report["splits"].items():
        print(f"{split}: {stats['records']} | con señales: {stats['flagged_records']}")
    print(f"Cola train: {report['train_review_queue']['records']}")
    print("APROBACIÓN EDITORIAL: PENDIENTE | LICENCIA: PENDIENTE | ENTRENAMIENTO: BLOQUEADO")


if __name__ == "__main__":
    main()

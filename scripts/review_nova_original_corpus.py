"""Revisión humana local de borradores originales de NOVA; no aprueba ni entrena automáticamente."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nova_g0.review_overlays import (
    append_override, build_override_event, content_sha256, load_overrides,
)

PACKS = {
    "G0.24": ROOT / "data/own_data/drafts/nova_g0_24_original_dialogue_draft_pack.json",
    "G0.25": ROOT / "data/own_data/drafts/nova_g0_25_four_turn_original_dialogue_pack.json",
    "G0.26": ROOT / "data/own_data/drafts/nova_g0_26_six_turn_original_dialogue_pack.json",
}
POLICY = ROOT / "data/own_data/policy/nova_original_corpus_policy.json"
DECISION_SCHEMA = "nova-human-review-decision-v1"
GATES = ("editorial", "semantic", "similarity", "privacy", "rights")
STATES = {"pending", "approved", "rejected"}
DEFAULT_DECISIONS = Path.home() / ".nova/reviews/original-corpus-decisions.jsonl"
DEFAULT_HISTORY = Path.home() / ".nova/reviews/original-corpus-history.jsonl"
DEFAULT_OVERRIDES = Path.home() / ".nova/reviews/original-corpus-overrides.jsonl"
DEFAULT_EXPORT = Path.home() / ".nova/corpora/original-reviewed"
REVIEW_HELP = {
    "editorial": "claridad, gramática, naturalidad y utilidad",
    "semantic": "exactitud, razonamiento y coherencia de todos los turnos",
    "similarity": "originalidad y posibles coincidencias con fuentes conocidas",
    "privacy": "ausencia de datos personales, secretos o información privada",
    "rights": "procedencia y permiso interno de uso; no equivale a dictamen jurídico",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _outside_repo(path: Path, label: str) -> Path:
    resolved = path.expanduser().resolve()
    if resolved == ROOT or ROOT in resolved.parents:
        raise ValueError(f"{label} debe permanecer fuera del repositorio: {resolved}")
    return resolved


def _load_json(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"No se pudo leer {label}: {path.name}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} debe ser un objeto JSON.")
    return value


def _normalise_record(phase: str, row: dict[str, Any], pack_name: str) -> dict[str, Any]:
    if phase == "G0.24":
        record_id = row.get("record_id")
        messages = [
            {"role": "user", "content": row.get("prompt")},
            {"role": "assistant", "content": row.get("response")},
        ]
        provenance = row
        family = row.get("task_family")
        domain = row.get("topic")
    else:
        record_id = row.get("example_id")
        messages = row.get("messages")
        provenance = row.get("provenance")
        family = row.get("task_family")
        domain = row.get("domain")

    if not isinstance(record_id, str) or not record_id.strip():
        raise ValueError(f"ID inválido en {pack_name}.")
    if not isinstance(messages, list) or len(messages) < 2 or len(messages) % 2:
        raise ValueError(f"Mensajes inválidos para {record_id}.")
    clean = []
    for index, message in enumerate(messages):
        role = "user" if index % 2 == 0 else "assistant"
        if not isinstance(message, dict) or message.get("role") != role:
            raise ValueError(f"Roles inválidos para {record_id}.")
        text = message.get("content")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Contenido vacío para {record_id}.")
        clean.append({"role": role, "content": text.strip()})
    if clean[-1]["role"] != "assistant":
        raise ValueError(f"El diálogo {record_id} debe terminar con assistant.")
    if not isinstance(provenance, dict):
        raise ValueError(f"Falta procedencia para {record_id}.")
    return {
        "record_id": record_id,
        "phase": phase,
        "source_pack": pack_name,
        "task_family": str(family or "unspecified"),
        "domain": str(domain or "unspecified"),
        "content_origin": str(provenance.get("content_origin") or ""),
        "creation_method": str(provenance.get("creation_method") or ""),
        "language_variant": str(provenance.get("language_variant") or "español_general_neutro"),
        "messages": clean,
    }


def load_source_records(pack_paths: dict[str, Path] | None = None) -> tuple[list[dict], dict[str, str]]:
    """Valida los tres paquetes originales y devuelve registros sin modificar sus fuentes."""
    from scripts.validate_nova_g0_23_original_corpus_policy import validate_policy
    from scripts.validate_nova_g0_24_original_dialogue_draft_pack import validate_pack as validate_24
    from scripts.validate_nova_g0_25_four_turn_original_dialogue_pack import validate_pack as validate_25
    from scripts.validate_nova_g0_26_six_turn_original_dialogue_pack import validate_pack as validate_26
    from scripts.audit_nova_g0_26_cross_pack import audit

    validate_policy(POLICY)
    paths = pack_paths or PACKS
    validators = {"G0.24": validate_24, "G0.25": validate_25, "G0.26": validate_26}
    loaded, hashes, records, seen = {}, {}, [], set()
    for phase in ("G0.24", "G0.25", "G0.26"):
        path = Path(paths[phase]).resolve()
        validators[phase](path)
        pack = _load_json(path, phase)
        loaded[phase] = pack
        hashes[path.name] = _sha256(path)
        for row in pack["records"]:
            item = _normalise_record(phase, row, path.name)
            if item["record_id"] in seen:
                raise ValueError(f"ID repetido entre paquetes: {item['record_id']}")
            seen.add(item["record_id"])
            records.append(item)
    audit([Path(paths[p]) for p in ("G0.24", "G0.25", "G0.26")], POLICY)
    records.sort(key=lambda item: (item["phase"], item["record_id"]))
    return records, hashes


def _load_decisions(path: Path, records: list[dict], source_hashes: dict[str, str]) -> dict[str, dict]:
    by_id = {item["record_id"]: item for item in records}
    decisions: dict[str, dict] = {}
    if not path.exists():
        return decisions
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Decisión JSON inválida en línea {line_number}.") from exc
            if not isinstance(row, dict) or row.get("schema") != DECISION_SCHEMA:
                raise ValueError(f"Schema de decisión inválido en línea {line_number}.")
            record_id = row.get("record_id")
            if record_id not in by_id or record_id in decisions:
                raise ValueError(f"ID desconocido o duplicado en decisiones: {record_id}.")
            if row.get("source_sha256") != source_hashes.get(row.get("source_pack")):
                raise ValueError(f"La fuente cambió desde la revisión de {record_id}; revisa de nuevo.")
            expected_version = by_id[record_id].get("override_version", 0)
            if row.get("override_version", 0) != expected_version:
                raise ValueError(f"La versión del contenido cambió para {record_id}; vuelve a revisarlo.")
            if expected_version and row.get("content_sha256") is None:
                raise ValueError(f"Falta el hash del contenido corregido para {record_id}; vuelve a revisarlo.")
            if row.get("content_sha256") is not None:
                expected_content = content_sha256(by_id[record_id]["messages"])
                if row["content_sha256"] != expected_content:
                    raise ValueError(f"El contenido revisado cambió para {record_id}; vuelve a revisarlo.")
            gates = row.get("gates")
            if not isinstance(gates, dict) or set(gates) != set(GATES) or any(gates[g] not in STATES for g in GATES):
                raise ValueError(f"Estados de revisión inválidos para {record_id}.")
            if not isinstance(row.get("reviewer_id"), str) or not row["reviewer_id"].strip():
                raise ValueError(f"Falta reviewer_id para {record_id}.")
            decisions[record_id] = row
    return decisions


def _write_decisions(path: Path, decisions: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    data = "".join(json.dumps(decisions[key], ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
                   for key in sorted(decisions))
    temporary.write_text(data, encoding="utf-8")
    os.replace(temporary, path)


def _append_history(path: Path, event: dict) -> None:
    """Añade un evento de auditoría local sin sobrescribir eventos anteriores."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def load_effective_records(overrides_path: Path = DEFAULT_OVERRIDES) -> tuple[list[dict], dict[str, str], dict[str, int]]:
    """Carga copias corregidas localmente; nunca escribe en los paquetes originales."""
    override_file = _outside_repo(overrides_path, "El archivo de correcciones")
    records, hashes = load_source_records()
    effective, versions = load_overrides(override_file, records, hashes)
    for item in effective:
        item["override_version"] = versions.get(item["record_id"], 0)
    return effective, hashes, versions


def _fully_approved(row: dict) -> bool:
    return all(row["gates"].get(gate) == "approved" for gate in GATES)


def _show_record(item: dict) -> None:
    print("\n" + "=" * 72)
    print(f"{item['record_id']} | {item['phase']} | {item['task_family']} | {item['domain']}")
    print(f"Idioma: {item['language_variant']} | Origen: {item['content_origin']}")
    print("-" * 72)
    for message in item["messages"]:
        label = "USUARIO" if message["role"] == "user" else "NOVA"
        print(f"\n{label}:\n{message['content']}")
    print("=" * 72)


def _ask_state(gate: str, current: str) -> str | None:
    while True:
        answer = input(f"{gate} ({REVIEW_HELP[gate]}) [a=aprobar/r=rechazar/p=pendiente, s=saltar registro, Enter={current}]: ").strip().lower()
        if not answer:
            return current
        if answer in {"a", "aprobar", "approved"}:
            return "approved"
        if answer in {"r", "rechazar", "rejected"}:
            return "rejected"
        if answer in {"p", "pendiente", "pending"}:
            return "pending"
        if answer in {"s", "saltar", "skip"}:
            return None
        print("Opción no válida. No se cambió el estado.")


def review_records(*, decisions_path: Path, reviewer_id: str, limit: int = 1,
                   record_id: str | None = None, history_path: Path = DEFAULT_HISTORY,
                   overrides_path: Path = DEFAULT_OVERRIDES) -> dict:
    if not reviewer_id.strip() or len(reviewer_id) > 80:
        raise ValueError("reviewer-id debe tener entre 1 y 80 caracteres.")
    if isinstance(limit, bool) or limit < 1 or limit > 64:
        raise ValueError("limit debe estar entre 1 y 64.")
    path = _outside_repo(decisions_path, "El archivo de decisiones")
    history = _outside_repo(history_path, "El historial de revisión")
    records, hashes, override_versions = load_effective_records(overrides_path)
    decisions = _load_decisions(path, records, hashes)
    if record_id is not None:
        selected = [item for item in records if item["record_id"] == record_id]
        if not selected:
            raise ValueError(f"No existe el registro solicitado: {record_id}")
    else:
        selected = [item for item in records if item["record_id"] not in decisions or
                    not _fully_approved(decisions[item["record_id"]]) and
                    not any(v == "rejected" for v in decisions[item["record_id"]]["gates"].values())]
    reviewed = 0
    skipped = 0
    for item in selected[:limit]:
        _show_record(item)
        old = decisions.get(item["record_id"], {})
        old_gates = old.get("gates", {gate: "pending" for gate in GATES})
        gates = {}
        skip_record = False
        for gate in GATES:
            state = _ask_state(gate, old_gates[gate])
            if state is None:
                skip_record = True
                break
            gates[gate] = state
        if skip_record:
            skipped += 1
            print("Registro omitido; no se guardó ningún cambio.")
            continue
        note = input("Nota breve de revisión (opcional; no incluyas datos personales): ").strip()
        from nova_g0.privacy import scan_sensitive_text
        if scan_sensitive_text(note):
            raise ValueError("La nota contiene una posible señal de privacidad; no se guardó.")
        if any(value == "rejected" for value in gates.values()) and not note:
            note = "Rechazado durante revisión humana; sin detalle adicional."
        decision = {
            "schema": DECISION_SCHEMA,
            "record_id": item["record_id"],
            "source_pack": item["source_pack"],
            "source_sha256": hashes[item["source_pack"]],
            "content_sha256": content_sha256(item["messages"]),
            "override_version": override_versions.get(item["record_id"], 0),
            "reviewer_id": reviewer_id.strip(),
            "reviewed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "gates": gates,
            "note": note[:500],
        }
        previous_gates = dict(old_gates)
        decisions[item["record_id"]] = decision
        _write_decisions(path, decisions)
        _append_history(history, {
            "schema": "nova-human-review-history-event-v1",
            "record_id": item["record_id"],
            "reviewer_id": reviewer_id.strip(),
            "reviewed_at": decision["reviewed_at"],
            "previous_gates": previous_gates,
            "gates": dict(gates),
            "note": decision["note"],
            "source_sha256": decision["source_sha256"],
        })
        reviewed += 1
        print("Decisión guardada localmente. Elegible para entrenamiento:", _fully_approved(decision))
    return {"reviewed_now": reviewed, "records_skipped": skipped, "decisions_saved": len(decisions), "training_started": False}


def edit_record_message(*, record_id: str, message_index: int, replacement: str,
                        editor_id: str, reason: str, overrides_path: Path = DEFAULT_OVERRIDES,
                        decisions_path: Path = DEFAULT_DECISIONS,
                        history_path: Path = DEFAULT_HISTORY) -> dict:
    """Registra una corrección versionada y retira cualquier aprobación previa."""
    override_file = _outside_repo(overrides_path, "El archivo de correcciones")
    decisions_file = _outside_repo(decisions_path, "El archivo de decisiones")
    history_file = _outside_repo(history_path, "El historial de revisión")
    records, hashes = load_source_records()
    effective, versions = load_overrides(override_file, records, hashes)
    for row in effective:
        row["override_version"] = versions.get(row["record_id"], 0)
    item = next((row for row in effective if row["record_id"] == record_id), None)
    if item is None:
        raise ValueError(f"No existe el registro solicitado: {record_id}")
    decisions = _load_decisions(decisions_file, effective, hashes)
    event = build_override_event(
        item, message_index=message_index, replacement=replacement,
        editor_id=editor_id, version=versions.get(record_id, 0) + 1,
        source_sha256=hashes[item["source_pack"]], reason=reason,
    )
    previous_decision = decisions.pop(record_id, None)
    if previous_decision is not None:
        _write_decisions(decisions_file, decisions)
    append_override(override_file, event)
    _append_history(history_file, {
        "schema": "nova-human-review-history-event-v1",
        "event_type": "dialogue_content_corrected",
        "record_id": record_id,
        "editor_id": editor_id.strip(),
        "edited_at": event["edited_at"],
        "message_index": message_index,
        "override_version": event["version"],
        "previous_text_sha256": event["previous_text_sha256"],
        "replacement_sha256": event["replacement_sha256"],
        "previous_gates": previous_decision.get("gates") if previous_decision else None,
        "approval_invalidated": previous_decision is not None,
        "source_sha256": event["source_sha256"],
    })
    return {
        "record_id": record_id,
        "message_index": message_index,
        "override_version": event["version"],
        "approval_invalidated": previous_decision is not None,
        "training_started": False,
    }


def build_report(records: list[dict], decisions: dict[str, dict]) -> dict:
    counts = Counter()
    gate_counts = {gate: Counter() for gate in GATES}
    for item in records:
        decision = decisions.get(item["record_id"])
        if not decision:
            counts["not_reviewed"] += 1
            continue
        for gate in GATES:
            gate_counts[gate][decision["gates"][gate]] += 1
        if _fully_approved(decision):
            counts["fully_approved"] += 1
        elif any(value == "rejected" for value in decision["gates"].values()):
            counts["rejected"] += 1
        else:
            counts["incomplete"] += 1
    return {
        "schema": "nova-original-human-review-report-v1",
        "records_total": len(records),
        "decisions_saved": len(decisions),
        "status_counts": {key: counts.get(key, 0) for key in ("not_reviewed", "incomplete", "rejected", "fully_approved")},
        "gate_counts": {gate: {state: gate_counts[gate].get(state, 0) for state in sorted(STATES)} for gate in GATES},
        "training_enabled": False,
        "training_started": False,
    }


def _split_by_family(records: list[dict], seed: int) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = {}
    for item in records:
        key = f"{item['phase']}:{item['task_family']}"
        groups.setdefault(key, []).append(item)
    ordered = sorted(groups, key=lambda key: hashlib.sha256(f"{seed}:{key}".encode()).hexdigest())
    if len(ordered) < 3:
        raise ValueError("Se necesitan al menos tres familias revisadas para separar train/validation/test.")
    result = {"train": [], "validation": [], "test": []}
    for index, key in enumerate(ordered):
        split = "validation" if index % 10 == 0 else "test" if index % 10 == 1 else "train"
        result[split].extend(groups[key])
    if any(not result[name] for name in result):
        raise ValueError("La asignación por familias dejó una partición vacía; revisa más familias.")
    return result


def export_approved(*, decisions_path: Path, output_dir: Path, seed: int, confirm: bool,
                    overrides_path: Path = DEFAULT_OVERRIDES) -> dict:
    if not confirm:
        raise ValueError("La exportación requiere --confirm-export.")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed debe ser entero.")
    decisions_file = _outside_repo(decisions_path, "El archivo de decisiones")
    output = _outside_repo(output_dir, "La carpeta de salida")
    if output.exists():
        raise FileExistsError(f"La salida ya existe; no se sobrescribirá: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    overrides_file = _outside_repo(overrides_path, "El archivo de correcciones")
    overrides_sha256 = _sha256(overrides_file) if overrides_file.is_file() else None
    records, hashes, override_versions = load_effective_records(overrides_path)
    decisions = _load_decisions(decisions_file, records, hashes)
    approved = [item for item in records if item["record_id"] in decisions and _fully_approved(decisions[item["record_id"]])]
    if len(approved) < 6:
        raise ValueError("Se requieren al menos seis registros totalmente aprobados; no se exportó nada.")
    splits = _split_by_family(approved, seed)
    temp = Path(tempfile.mkdtemp(prefix=f".{output.name}.tmp-", dir=str(output.parent)))
    try:
        artifact_hashes = {}
        for split, items in splits.items():
            target = temp / f"{split}.approved.jsonl"
            with target.open("w", encoding="utf-8", newline="\n") as stream:
                for item in sorted(items, key=lambda x: x["record_id"]):
                    decision = decisions[item["record_id"]]
                    row = {
                        "schema_version": "nova-own-data-v1",
                        "example_id": item["record_id"],
                        "messages": item["messages"],
                        "metadata": {"task_family": item["task_family"], "domain": item["domain"],
                                     "phase": item["phase"], "language_variant": item["language_variant"]},
                        "quality": {"review_status": "approved", "semantic_review": "approved",
                                    "similarity_review": "approved", "privacy_status": "approved", "synthetic": True},
                        "provenance": {"license_review": "approved", "rights_review": "approved",
                                       "content_origin": item["content_origin"], "creation_method": item["creation_method"],
                                       "source_pack": item["source_pack"], "source_pack_sha256": hashes[item["source_pack"]],
                                       "source_record_id": item["record_id"], "reviewer_id": decision["reviewer_id"],
                                       "content_sha256": content_sha256(item["messages"]),
                                       "override_version": override_versions.get(item["record_id"], 0),
                                       "reviewed_at": decision["reviewed_at"],
                                       "review_gates": dict(decision["gates"]),
                                       "rights_review_is_internal_not_legal_opinion": True},
                    }
                    stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
            artifact_hashes[target.name] = _sha256(target)
        ids = {name: [item["record_id"] for item in items] for name, items in splits.items()}
        if set(ids["train"]) & set(ids["validation"]) or set(ids["train"]) & set(ids["test"]) or set(ids["validation"]) & set(ids["test"]):
            raise AssertionError("Un ID apareció en más de una partición.")
        report = {
            "schema": "nova-original-reviewed-export-v1",
            "source_pack_sha256": hashes,
            "overrides_sha256": overrides_sha256,
            "records_with_overrides": sum(1 for value in override_versions.values() if value),
            "override_versions_total": sum(override_versions.values()),
            "seed": seed,
            "records_approved": len(approved),
            "splits": {name: len(items) for name, items in splits.items()},
            "family_groups_kept_together": True,
            "training_started": False,
            "note": "Exportar no inicia entrenamiento. El uso de train requiere confirmación separada en nova_private.py.",
        }
        report_path = temp / "report.json"
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        manifest = {"schema": "nova-original-reviewed-run-v1", "seed": seed,
                    "source_pack_sha256": hashes, "overrides_sha256": overrides_sha256,
                    "artifacts_sha256": {**artifact_hashes, "report.json": _sha256(report_path)}}
        (temp / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(temp, output)
        return report
    except Exception:
        shutil.rmtree(temp, ignore_errors=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    review = sub.add_parser("review", help="Revisar diálogos uno por uno de forma interactiva.")
    review.add_argument("--reviewer-id", required=True)
    review.add_argument("--limit", type=int, default=1)
    review.add_argument("--record-id", help="Reabrir un registro concreto, incluso si fue rechazado o aprobado.")
    review.add_argument("--decisions", type=Path, default=DEFAULT_DECISIONS)
    review.add_argument("--history", type=Path, default=DEFAULT_HISTORY)
    review.add_argument("--overrides", type=Path, default=DEFAULT_OVERRIDES)
    report = sub.add_parser("report", help="Ver el estado de revisión sin mostrar contenido.")
    report.add_argument("--decisions", type=Path, default=DEFAULT_DECISIONS)
    report.add_argument("--overrides", type=Path, default=DEFAULT_OVERRIDES)
    export = sub.add_parser("export", help="Exportar solo registros con las cinco puertas aprobadas.")
    export.add_argument("--decisions", type=Path, default=DEFAULT_DECISIONS)
    export.add_argument("--overrides", type=Path, default=DEFAULT_OVERRIDES)
    export.add_argument("--output-dir", type=Path, default=DEFAULT_EXPORT)
    export.add_argument("--seed", type=int, default=20261229)
    export.add_argument("--confirm-export", action="store_true")
    edit = sub.add_parser("edit", help="Corregir un mensaje sin modificar los paquetes originales.")
    edit.add_argument("--record-id", required=True)
    edit.add_argument("--message-index", type=int, required=True, help="Índice del mensaje empezando en 0.")
    edit.add_argument("--editor-id", required=True)
    edit.add_argument("--replacement", help="Texto completo corregido; si se omite se solicitará por consola.")
    edit.add_argument("--reason", default="")
    edit.add_argument("--overrides", type=Path, default=DEFAULT_OVERRIDES)
    edit.add_argument("--decisions", type=Path, default=DEFAULT_DECISIONS)
    edit.add_argument("--history", type=Path, default=DEFAULT_HISTORY)
    args = parser.parse_args()

    if args.command == "edit":
        replacement = args.replacement if args.replacement is not None else input("Texto corregido completo: ")
        result = edit_record_message(
            record_id=args.record_id, message_index=args.message_index,
            replacement=replacement, editor_id=args.editor_id, reason=args.reason,
            overrides_path=args.overrides, decisions_path=args.decisions, history_path=args.history,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print("PAQUETES ORIGINALES: INTACTOS | ENTRENAMIENTO: NO INICIADO")
    elif args.command == "review":
        result = review_records(decisions_path=args.decisions, reviewer_id=args.reviewer_id, limit=args.limit,
                                record_id=args.record_id, history_path=args.history,
                                overrides_path=args.overrides)
        print(f"Revisados ahora: {result['reviewed_now']} | omitidos: {result['records_skipped']} | "
              f"decisiones guardadas: {result['decisions_saved']}")
        print("ENTRENAMIENTO: NO INICIADO")
    elif args.command == "report":
        path = _outside_repo(args.decisions, "El archivo de decisiones")
        records, hashes, versions = load_effective_records(args.overrides)
        decisions = _load_decisions(path, records, hashes)
        report_data = build_report(records, decisions)
        report_data["records_with_overrides"] = sum(1 for value in versions.values() if value)
        report_data["override_versions_total"] = sum(versions.values())
        print(json.dumps(report_data, ensure_ascii=False, indent=2))
    else:
        result = export_approved(decisions_path=args.decisions, output_dir=args.output_dir,
                                 seed=args.seed, confirm=args.confirm_export,
                                 overrides_path=args.overrides)
        print("NOVA — EXPORTACIÓN DE REGISTROS REVISADOS")
        print(f"Aprobados: {result['records_approved']} | train: {result['splits']['train']} | "
              f"validation: {result['splits']['validation']} | test: {result['splits']['test']}")
        print(f"Salida local: {args.output_dir.expanduser().resolve()}")
        print("ENTRENAMIENTO: NO INICIADO")


if __name__ == "__main__":
    main()

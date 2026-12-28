"""G0.19: diagnóstico de defectos editoriales del corpus; solo train, sin aprobar ni entrenar."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from nova_g0.privacy import scan_sensitive_text

SPLIT = "train"
LEAKAGE_PATTERNS = {
    "instruction_phrase_alternative": re.compile(r"\bda una alternativa sencilla\b", re.I),
    "instruction_phrase_priority": re.compile(r"\bprioriza lo esencial antes de añadir detalles\b", re.I),
    "instruction_phrase_inclusion": re.compile(r"\bcomprueba que el lenguaje sea inclusivo y respetuoso\b", re.I),
    "instruction_phrase_facts_preferences": re.compile(r"\bsepara hechos de preferencias\b", re.I),
    "instruction_phrase_questions": re.compile(r"\bdeja espacio para hacer preguntas\b", re.I),
    "instruction_phrase_observable": re.compile(r"\busa criterios observables\b", re.I),
    "instruction_phrase_unverified": re.compile(r"\bevita prometer resultados que no puedes verificar\b", re.I),
    "literal_priority_label": re.compile(r"\bprioridad\s*:", re.I),
}
GENERIC_DIALOGUE = re.compile(
    r"(necesito más contexto|necesito mas contexto|dame más información|dame mas informacion|"
    r"cuéntame más|cuentame mas|depende de la situación|depende de la situacion)", re.I
)
SPECIFIC_DETAIL = re.compile(r"\b(?:viernes|lunes|martes|miércoles|miercoles|jueves|sábado|sabado|domingo|"
                             r"\d{1,2}:\d{2}|\d{1,2}/\d{1,2}|\b\d+\s*(?:días|dias|semanas|meses))\b", re.I)


def _norm(text: str) -> str:
    return " ".join(text.casefold().split())


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_record(line: str, line_no: int) -> dict:
    try:
        value = json.loads(line)
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON inválido en train, línea {line_no}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Registro inválido en train, línea {line_no}")
    return value


def diagnose_corpus(*, review_dir: str | Path, output_dir: str | Path) -> dict:
    review = Path(review_dir).resolve()
    output = Path(output_dir).resolve()
    if not review.is_dir() or review == ROOT or ROOT in review.parents:
        raise ValueError("review-dir debe existir y estar fuera del repositorio")
    if output.exists():
        raise FileExistsError(f"La salida ya existe: {output}")
    if output == ROOT or ROOT in output.parents:
        raise ValueError("La salida debe estar fuera del repositorio")
    if not output.parent.is_dir():
        raise FileNotFoundError("El directorio padre de salida no existe")

    source = review / "train.pending.jsonl"
    if not source.is_file():
        raise FileNotFoundError("Falta train.pending.jsonl")
    records = []
    response_groups = defaultdict(list)
    family_counts, flag_counts = Counter(), Counter()
    seen_ids = set()

    with source.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            record = _load_record(line, line_no)
            eid = record.get("example_id")
            if not isinstance(eid, str) or not eid.strip() or eid in seen_ids:
                raise ValueError("ID train vacío o duplicado")
            seen_ids.add(eid)
            if record.get("quality", {}).get("review_status") != "pending":
                raise ValueError("Todos los registros deben seguir pendientes")
            provenance = record.get("provenance", {})
            if provenance.get("license_review") != "pending":
                raise ValueError("La revisión de licencia debe seguir pendiente")
            if provenance.get("license") != "CC-BY-4.0":
                raise ValueError("Licencia de origen distinta de CC-BY-4.0")
            messages = record.get("messages")
            if not isinstance(messages, list) or len(messages) < 2 or len(messages) % 2:
                raise ValueError("Diálogo train inválido")
            if not isinstance(messages[0], dict) or not isinstance(messages[-1], dict) or messages[0].get("role") != "user" or messages[-1].get("role") != "assistant":
                raise ValueError("El diálogo debe iniciar en user y terminar en assistant")
            expected = "user"
            clean = []
            for msg in messages:
                if not isinstance(msg, dict) or msg.get("role") != expected:
                    raise ValueError("Los turnos deben alternar user/assistant")
                content = msg.get("content")
                if not isinstance(content, str) or not content.strip():
                    raise ValueError("Mensaje vacío o inválido")
                if scan_sensitive_text(content):
                    raise ValueError("Se detectaron señales de privacidad")
                clean.append(content.strip())
                expected = "assistant" if expected == "user" else "user"
            users = clean[0::2]
            assistants = clean[1::2]
            family = str(record.get("metadata", {}).get("task_family") or "unspecified")
            domain = str(record.get("metadata", {}).get("domain") or "unspecified")
            flags = set()
            for answer in assistants:
                normalized = _norm(answer)
                response_groups[_hash(normalized)].append((eid, family, _hash(_norm(users[-1]))))
                for name, pattern in LEAKAGE_PATTERNS.items():
                    if pattern.search(answer):
                        flags.add(name)
            if family == "dialogo" and any(GENERIC_DIALOGUE.search(a) for a in assistants):
                flags.add("generic_dialogue_needs_contextual_review")
            if family in {"resumen", "reescritura"}:
                flags.add("source_fidelity_human_review_required")
                if any(SPECIFIC_DETAIL.search(a) for a in assistants):
                    flags.add("possible_added_specific_detail_check_source")
            if family in {"explicacion", "gramatica", "logica", "matematicas"}:
                flags.add("factual_or_reasoning_human_review_required")
            if family == "creatividad":
                flags.add("scenario_relevance_and_diversity_review_required")
            item = {"id": eid, "family": family, "domain": domain, "flags": flags}
            records.append(item)
            family_counts[family] += 1

    repeated_groups = []
    repeated_ids = set()
    for digest, entries in response_groups.items():
        distinct_prompts = {prompt_hash for _, _, prompt_hash in entries}
        if len(entries) > 1 and len(distinct_prompts) > 1:
            ids = sorted({eid for eid, _, _ in entries})
            repeated_ids.update(ids)
            repeated_groups.append({"response_sha256": digest, "records": len(entries),
                                    "distinct_prompts": len(distinct_prompts), "example_ids": ids})
    for item in records:
        if item["id"] in repeated_ids:
            item["flags"].add("identical_answer_for_different_prompts")

    flagged = [item for item in records if item["flags"]]
    for item in flagged:
        flag_counts.update(item["flags"])
    if not records:
        raise ValueError("train.pending.jsonl no contiene registros")

    temp = Path(tempfile.mkdtemp(prefix=f".{output.name}.tmp-", dir=str(output.parent)))
    try:
        queue_path = temp / "train_editorial_diagnostic.csv"
        with queue_path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["example_id", "task_family", "domain", "diagnostic_flags"])
            writer.writeheader()
            for item in sorted(flagged, key=lambda x: x["id"]):
                writer.writerow({"example_id": item["id"], "task_family": item["family"],
                                 "domain": item["domain"], "diagnostic_flags": ";".join(sorted(item["flags"]))})
        report = {
            "schema": "nova-g0-19-editorial-diagnostic-v1",
            "split_analyzed": SPLIT,
            "records_analyzed": len(records),
            "records_with_diagnostic_flags": len(flagged),
            "records_without_diagnostic_flags": len(records) - len(flagged),
            "task_families": dict(sorted(family_counts.items())),
            "diagnostic_flags": dict(sorted(flag_counts.items())),
            "identical_answer_groups_across_distinct_prompts": len(repeated_groups),
            "records_in_identical_answer_groups": len(repeated_ids),
            "repeated_answer_groups": repeated_groups,
            "queue_file": queue_path.name,
            "queue_contains_conversation_text": False,
            "validation_or_test_read": False,
            "editorial_approval": "pending",
            "license_approval": "pending",
            "training_eligible": False,
            "training_started": False,
            "limitations": [
                "Las señales son heurísticas para priorizar revisión; no son decisiones editoriales.",
                "Una respuesta idéntica puede ser válida en algunos contextos; se marca para revisión, no se rechaza automáticamente.",
                "La fidelidad de resúmenes/reescrituras, exactitud factual y relevancia requieren comparar y leer el contexto original.",
                "No se modifica el corpus ni se generan respuestas corregidas."
            ]
        }
        report_path = temp / "diagnostic_report.json"
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        manifest = {
            "schema": "nova-g0-19-manifest-v1",
            "source_train_sha256": _file_hash(source),
            "report_sha256": _hash(report_path.read_text(encoding="utf-8")),
            "queue_sha256": _hash(queue_path.read_text(encoding="utf-8-sig")),
            "records_analyzed": len(records),
            "records_flagged": len(flagged),
            "contains_conversation_text": False,
            "training_eligible": False
        }
        (temp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        import os
        os.replace(temp, output)
    except Exception:
        shutil.rmtree(temp, ignore_errors=True)
        raise
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    report = diagnose_corpus(review_dir=args.review_dir, output_dir=args.output_dir)
    print("NOVA G0.19 — DIAGNÓSTICO EDITORIAL")
    print(f"Registros train analizados: {report['records_analyzed']}")
    print(f"Con señales: {report['records_with_diagnostic_flags']}")
    print(f"Grupos de respuestas idénticas ante prompts distintos: {report['identical_answer_groups_across_distinct_prompts']}")
    print("VALIDACIÓN/TEST: NO LEÍDOS | APROBACIÓN: PENDIENTE | ENTRENAMIENTO: BLOQUEADO")


if __name__ == "__main__":
    main()

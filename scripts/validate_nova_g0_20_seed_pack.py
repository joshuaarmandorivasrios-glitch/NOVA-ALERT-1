"""Valida el paquete original G0.20 sin aprobarlo ni habilitar entrenamiento."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nova_g0.privacy import scan_sensitive_text

SCHEMA = "nova-g0-20-original-seed-pack-v1"
FAMILIES = {"matematicas", "explicacion", "dialogo", "resumen", "reescritura", "programacion"}


def _norm(value: str) -> str:
    return " ".join(value.casefold().split())


def _contains(text: str, phrase: str) -> bool:
    return _norm(phrase) in _norm(text)


def _validate_arithmetic(check: dict, answer: str) -> None:
    a, b, expected = check.get("a"), check.get("b"), check.get("expected")
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in (a, b, expected)):
        raise ValueError("operands_invalid")
    operator = check.get("operator")
    if operator == "+":
        result = a + b
    elif operator == "-":
        result = a - b
    elif operator == "*":
        result = a * b
    elif operator == "/":
        if b == 0:
            raise ValueError("division_by_zero")
        result = a / b
    else:
        raise ValueError("operator_invalid")
    if check.get("then_operator") is not None:
        if check.get("then_operator") != "-" or isinstance(check.get("then_value"), bool) or not isinstance(check.get("then_value"), (int, float)):
            raise ValueError("secondary_operation_invalid")
        result -= check["then_value"]
    if result != expected:
        raise ValueError("expected_result_does_not_match_expression")
    if not _contains(answer, str(expected)):
        raise ValueError("answer_missing_expected_numeric_result")


def validate_pack(path: str | Path) -> dict:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    try:
        pack = json.loads(source.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("El paquete no es JSON UTF-8 válido.") from exc
    if not isinstance(pack, dict) or pack.get("schema") != SCHEMA:
        raise ValueError("schema del paquete no compatible.")
    if pack.get("training_enabled") is not False:
        raise ValueError("El paquete no puede habilitar entrenamiento.")
    policy = pack.get("policy")
    if not isinstance(policy, dict):
        raise ValueError("policy inválida.")
    if policy.get("editorial_review") != "pending" or policy.get("license_review") != "pending":
        raise ValueError("Las revisiones deben permanecer pendientes.")
    if policy.get("approved_records_created") != 0 or policy.get("training_eligible") is not False or policy.get("training_started") is not False:
        raise ValueError("El paquete no puede crear aprobados ni habilitar entrenamiento.")

    records = pack.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("records debe ser una lista no vacía.")
    seen_ids: set[str] = set()
    seen_answers: dict[str, str] = {}
    counts: Counter[str] = Counter()
    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            raise ValueError(f"registro {index}: objeto inválido.")
        example_id = record.get("example_id")
        if not isinstance(example_id, str) or not example_id.strip() or example_id in seen_ids:
            raise ValueError(f"registro {index}: example_id inválido o duplicado.")
        seen_ids.add(example_id)
        family = record.get("task_family")
        if family not in FAMILIES:
            raise ValueError(f"{example_id}: task_family no permitida.")
        counts[family] += 1
        messages = record.get("messages")
        if not isinstance(messages, list) or len(messages) != 2:
            raise ValueError(f"{example_id}: se requieren exactamente dos mensajes.")
        if [m.get("role") if isinstance(m, dict) else None for m in messages] != ["user", "assistant"]:
            raise ValueError(f"{example_id}: los roles deben ser user y assistant.")
        user, answer = messages[0].get("content"), messages[1].get("content")
        if not isinstance(user, str) or not user.strip() or not isinstance(answer, str) or not answer.strip():
            raise ValueError(f"{example_id}: contenido vacío.")
        for content in (user, answer, record.get("source_text", "")):
            if not isinstance(content, str):
                raise ValueError(f"{example_id}: source_text debe ser texto.")
            if scan_sensitive_text(content):
                raise ValueError(f"{example_id}: señal de privacidad; contenido no exportado.")
        quality = record.get("quality")
        provenance = record.get("provenance")
        if not isinstance(quality, dict) or quality.get("review_status") != "pending":
            raise ValueError(f"{example_id}: revisión editorial debe quedar pending.")
        if not isinstance(provenance, dict) or provenance.get("license_review") != "pending" or provenance.get("license") != "TBD":
            raise ValueError(f"{example_id}: licencia debe permanecer TBD/pending.")
        if provenance.get("content_origin") != "original_synthetic_authored":
            raise ValueError(f"{example_id}: origen no compatible.")
        normalized_answer = _norm(answer)
        previous = seen_answers.get(normalized_answer)
        if previous is not None and previous != _norm(user):
            raise ValueError(f"{example_id}: respuesta idéntica a otro prompt ({previous[:24]}).")
        seen_answers[normalized_answer] = _norm(user)

        check = record.get("validation")
        if not isinstance(check, dict):
            raise ValueError(f"{example_id}: falta validación específica.")
        kind = check.get("kind")
        if family == "matematicas":
            if kind != "arithmetic":
                raise ValueError(f"{example_id}: validador matemático ausente.")
            _validate_arithmetic(check, answer)
        elif family in {"dialogo", "explicacion"}:
            expected_kind = "context_terms" if family == "dialogo" else "required_terms"
            terms = check.get("terms")
            if kind != expected_kind or not isinstance(terms, list) or not terms:
                raise ValueError(f"{example_id}: criterios de contenido incompletos.")
            if any(not isinstance(term, str) or not _contains(answer, term) for term in terms):
                raise ValueError(f"{example_id}: faltan elementos contextuales/conceptuales.")
        elif family in {"resumen", "reescritura"}:
            preserve, forbidden = check.get("must_preserve"), check.get("must_not_add")
            source_text = record.get("source_text")
            if kind != "source_fidelity" or not isinstance(source_text, str) or not source_text.strip():
                raise ValueError(f"{example_id}: falta texto fuente para fidelidad.")
            if not isinstance(preserve, list) or not preserve or not isinstance(forbidden, list):
                raise ValueError(f"{example_id}: criterios de fidelidad incompletos.")
            if any(not _contains(source_text, term) or not _contains(answer, term) for term in preserve):
                raise ValueError(f"{example_id}: falta preservar un dato de la fuente.")
            if any(_contains(answer, term) for term in forbidden):
                raise ValueError(f"{example_id}: aparece un detalle expresamente prohibido.")
        elif family == "programacion":
            tokens = check.get("tokens")
            if kind != "code_tokens" or not isinstance(tokens, list) or not tokens:
                raise ValueError(f"{example_id}: criterios de código incompletos.")
            if any(not isinstance(token, str) or token not in answer for token in tokens):
                raise ValueError(f"{example_id}: faltan elementos de código requeridos.")

    expected_families = set(FAMILIES)
    if set(counts) != expected_families:
        raise ValueError("El paquete debe cubrir las seis familias previstas.")
    return {
        "schema": "nova-g0-20-validation-report-v1",
        "pack_id": pack.get("pack_id"),
        "records_validated": len(records),
        "families": dict(sorted(counts.items())),
        "duplicate_assistant_answers": 0,
        "privacy_signals": 0,
        "editorial_review": "pending",
        "license_review": "pending",
        "approved_records_created": 0,
        "training_eligible": False,
        "training_started": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", default=str(ROOT / "data/own_data/drafts/nova_g0_20_original_seed_pack.json"))
    args = parser.parse_args()
    report = validate_pack(args.pack)
    print("NOVA G0.20 — VALIDACIÓN DEL PAQUETE ORIGINAL")
    print(f"Registros: {report['records_validated']}")
    for family, count in report["families"].items():
        print(f"  {family}: {count}")
    print("Respuestas duplicadas entre prompts: 0")
    print("Señales de privacidad: 0")
    print("REVISIÓN EDITORIAL: PENDIENTE | LICENCIA: PENDIENTE | ENTRENAMIENTO: BLOQUEADO")


if __name__ == "__main__":
    main()

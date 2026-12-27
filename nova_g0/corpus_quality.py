"""Evaluación heurística y no destructiva de calidad conversacional para NOVA OWN DATA.

Las señales son advertencias para revisión humana, no decisiones de aprobación.
No modifica ejemplos, no exporta datos y no inicia entrenamiento.
"""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher
from typing import Iterable, Mapping

DEFAULT_NEAR_DUPLICATE_THRESHOLD = 0.94


def _normalize(text: str) -> str:
    value = unicodedata.normalize("NFKC", text).casefold()
    value = re.sub(r"\s+", " ", value)
    value = re.sub(r"[^\wáéíóúüñ ]", "", value, flags=re.UNICODE)
    return value.strip()


def _messages_signature(messages: list[Mapping[str, object]]) -> str:
    parts = []
    for message in messages:
        role = str(message.get("role", ""))
        content = message.get("content", "")
        parts.append(role + ":" + _normalize(content) if isinstance(content, str) else role)
    return " | ".join(parts)


def evaluate_examples(
    examples: Iterable[Mapping[str, object]],
    *,
    near_duplicate_threshold: float = DEFAULT_NEAR_DUPLICATE_THRESHOLD,
) -> dict:
    """Devuelve un informe determinista de señales de calidad.

    Códigos: incomplete_final_turn, very_short_assistant_response,
    repeated_assistant_message, no_trainable_assistant_target y
    near_duplicate_examples. Los pares similares se comparan por diálogo
    completo; el umbral solo detecta candidatos y puede producir falsos positivos.
    """
    if not isinstance(near_duplicate_threshold, (int, float)) or isinstance(
        near_duplicate_threshold, bool
    ):
        raise TypeError("near_duplicate_threshold debe ser numérico")
    if not 0.0 < near_duplicate_threshold <= 1.0:
        raise ValueError("near_duplicate_threshold debe estar entre 0 y 1")

    items = list(examples)
    findings: list[dict] = []
    signatures: list[tuple[str, str]] = []

    for index, item in enumerate(items):
        if not isinstance(item, Mapping):
            findings.append({
                "code": "invalid_example_input",
                "severity": "error",
                "example_index": index,
                "message": "El elemento no es un objeto de ejemplo.",
            })
            continue

        example_id = item.get("example_id", f"index-{index}")
        messages = item.get("messages")
        if not isinstance(messages, list) or not messages:
            findings.append({
                "code": "missing_messages",
                "severity": "error",
                "example_id": example_id,
                "message": "No hay una lista de mensajes para evaluar.",
            })
            continue

        assistant_messages = [
            message for message in messages
            if isinstance(message, Mapping)
            and message.get("role") == "assistant"
            and isinstance(message.get("content"), str)
        ]
        last_message = messages[-1]
        if isinstance(last_message, Mapping) and last_message.get("role") == "user":
            findings.append({
                "code": "incomplete_final_turn",
                "severity": "warning",
                "example_id": example_id,
                "message": "El diálogo termina con un mensaje del usuario sin respuesta posterior.",
            })

        targeted = [
            message for message in assistant_messages
            if message.get("train_target", True) is True
        ]
        if assistant_messages and not targeted:
            findings.append({
                "code": "no_trainable_assistant_target",
                "severity": "warning",
                "example_id": example_id,
                "message": "Hay mensajes del asistente, pero ninguno está seleccionado como objetivo.",
            })

        # Las señales de calidad de respuesta se aplican solo a mensajes
        # seleccionados como objetivos de entrenamiento. Los mensajes con
        # train_target=False pueden conservar errores deliberados como contexto.
        seen_assistant: set[str] = set()
        for message in targeted:
            normalized = _normalize(message["content"])
            if len(normalized) <= 8:
                findings.append({
                    "code": "very_short_assistant_response",
                    "severity": "info",
                    "example_id": example_id,
                    "message": "Una respuesta del asistente tiene ocho caracteres normalizados o menos; comprobar si es suficiente en contexto.",
                })
            if normalized and normalized in seen_assistant:
                findings.append({
                    "code": "repeated_assistant_message",
                    "severity": "warning",
                    "example_id": example_id,
                    "message": "El mismo contenido del asistente aparece más de una vez en el diálogo.",
                })
                break
            if normalized:
                seen_assistant.add(normalized)

        signature = _messages_signature(messages)
        if signature:
            signatures.append((str(example_id), signature))

    for left in range(len(signatures)):
        left_id, left_signature = signatures[left]
        for right in range(left + 1, len(signatures)):
            right_id, right_signature = signatures[right]
            similarity = SequenceMatcher(
                None, left_signature, right_signature, autojunk=False
            ).ratio()
            if similarity >= near_duplicate_threshold:
                findings.append({
                    "code": "near_duplicate_examples",
                    "severity": "warning",
                    "example_ids": [left_id, right_id],
                    "similarity": round(similarity, 4),
                    "message": "Dos diálogos son muy similares; revisar si enseñan la misma habilidad.",
                })

    counts: dict[str, int] = {}
    for finding in findings:
        counts[finding["code"]] = counts.get(finding["code"], 0) + 1

    return {
        "schema_version": "nova-corpus-quality-report-v1",
        "examples_evaluated": len(items),
        "findings_count": len(findings),
        "findings_by_code": dict(sorted(counts.items())),
        "findings": findings,
        "limitations": [
            "Las señales son heurísticas y requieren revisión humana.",
            "La similitud textual no demuestra que dos ejemplos sean redundantes.",
            "Esta versión no detecta contradicciones semánticas ni verifica hechos.",
            "No aprueba, rechaza, modifica, exporta ni entrena ejemplos.",
        ],
    }


__all__ = ["DEFAULT_NEAR_DUPLICATE_THRESHOLD", "evaluate_examples"]

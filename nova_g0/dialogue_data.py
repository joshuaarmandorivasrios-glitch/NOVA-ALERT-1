"""Puente seguro de diálogos aprobados hacia ejemplos supervisados para G0.

No entrena el modelo ni aprueba datos. Solo admite JSONL con revisión editorial, licencia y privacidad explícitamente aprobadas,
y construye objetivos next-token sobre
bytes de respuestas del asistente.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from .byte_tokenizer import ByteTokenizer


@dataclass(frozen=True)
class ApprovedDialogue:
    example_id: str
    messages: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class DialogueTrainingExample:
    example_id: str
    token_ids: tuple[int, ...]
    target_mask: tuple[bool, ...]

    @property
    def supervised_tokens(self) -> int:
        return sum(self.target_mask)


def load_approved_dialogues(path: str | Path) -> tuple[ApprovedDialogue, ...]:
    """Carga JSONL solo si cada registro tiene revisión y licencia aprobadas.

    El cargador falla cerrado: no omite silenciosamente registros pendientes,
    rechazados o malformados. Los archivos originales no se modifican.
    """
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"no existe el archivo JSONL: {source}")

    dialogues: list[ApprovedDialogue] = []
    seen_ids: set[str] = set()
    with source.open("r", encoding="utf-8") as stream:
        for line_number, raw_line in enumerate(stream, start=1):
            if not raw_line.strip():
                continue
            try:
                record = json.loads(raw_line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"JSON inválido en línea {line_number}") from exc
            if not isinstance(record, dict):
                raise ValueError(f"el registro de línea {line_number} debe ser objeto")
            if record.get("schema_version") != "nova-own-data-v1":
                raise ValueError(f"schema_version no compatible en línea {line_number}")

            example_id = record.get("example_id")
            if not isinstance(example_id, str) or not example_id.strip():
                raise ValueError(f"example_id inválido en línea {line_number}")
            if example_id in seen_ids:
                raise ValueError(f"example_id duplicado en línea {line_number}")
            seen_ids.add(example_id)

            quality = record.get("quality")
            provenance = record.get("provenance")
            if not isinstance(quality, dict) or quality.get("review_status") != "approved":
                raise ValueError(f"registro no aprobado editorialmente en línea {line_number}")
            if not isinstance(provenance, dict) or provenance.get("license_review") != "approved":
                raise ValueError(f"licencia no aprobada en línea {line_number}")
            if quality.get("privacy_status") != "approved":
                raise ValueError(f"revisión de privacidad no aprobada en línea {line_number}")

            messages = record.get("messages")
            if not isinstance(messages, list) or len(messages) < 2:
                raise ValueError(f"messages inválidos en línea {line_number}")
            normalized: list[tuple[str, str]] = []
            expected_role = "user"
            for index, message in enumerate(messages):
                if not isinstance(message, dict) or set(message) != {"role", "content"}:
                    raise ValueError(
                        f"mensaje {index} inválido en línea {line_number}"
                    )
                role = message["role"]
                content = message["content"]
                if role != expected_role:
                    raise ValueError(
                        f"se esperaba role={expected_role} en línea {line_number}"
                    )
                if not isinstance(content, str) or not content.strip():
                    raise ValueError(f"contenido vacío o inválido en línea {line_number}")
                if len(content) > 100_000:
                    raise ValueError(f"mensaje demasiado largo en línea {line_number}")
                normalized.append((role, content))
                expected_role = "assistant" if expected_role == "user" else "user"

            if normalized[-1][0] != "assistant":
                raise ValueError(f"el diálogo debe terminar con assistant en línea {line_number}")
            dialogues.append(ApprovedDialogue(example_id, tuple(normalized)))

    if not dialogues:
        raise ValueError("el JSONL no contiene diálogos aprobados")
    return tuple(dialogues)


def _utf8_safe_suffix(tokens: list[int], limit: int) -> list[int]:
    """Recorta un contexto sin empezar en medio de un carácter UTF-8."""
    suffix = tokens[-limit:] if limit > 0 else []
    while suffix and 0x80 <= suffix[0] <= 0xBF:
        suffix.pop(0)
    return suffix


def build_dialogue_training_examples(
    dialogues: Iterable[ApprovedDialogue],
    tokenizer: ByteTokenizer,
    *,
    max_context: int,
    target_chunk_size: int | None = None,
) -> tuple[DialogueTrainingExample, ...]:
    """Crea secuencias con pérdida solo sobre bytes escritos por assistant.

    Cada secuencia tiene como máximo max_context + 1 IDs, por lo que los inputs
    caben en el contexto del Transformer. Los diálogos largos se dividen en
    bloques de respuesta; cada bloque conserva el sufijo de contexto disponible.
    """
    if not isinstance(tokenizer, ByteTokenizer):
        raise TypeError("tokenizer debe ser ByteTokenizer")
    if isinstance(max_context, bool) or not isinstance(max_context, int):
        raise TypeError("max_context debe ser int")
    if max_context < 2:
        raise ValueError("max_context debe ser >= 2")
    if target_chunk_size is None:
        target_chunk_size = max(1, max_context // 2)
    if isinstance(target_chunk_size, bool) or not isinstance(target_chunk_size, int):
        raise TypeError("target_chunk_size debe ser int")
    if not 1 <= target_chunk_size < max_context:
        raise ValueError("target_chunk_size debe estar entre 1 y max_context-1")

    examples: list[DialogueTrainingExample] = []
    seen_ids: set[str] = set()
    for dialogue in dialogues:
        if not isinstance(dialogue, ApprovedDialogue):
            raise TypeError("todos los elementos deben ser ApprovedDialogue")
        if dialogue.example_id in seen_ids:
            raise ValueError("example_id duplicado entre diálogos")
        seen_ids.add(dialogue.example_id)

        history: list[int] = []
        for role, content in dialogue.messages:
            if role == "user":
                history.extend(tokenizer.encode("\nUsuario: "))
                history.extend(tokenizer.encode(content))
                history.extend(tokenizer.encode("\n"))
                continue
            if role != "assistant":
                raise ValueError("solo se admiten roles user y assistant")

            history.extend(tokenizer.encode("\nNOVA: "))
            response_tokens = tokenizer.encode(content)
            if not response_tokens:
                raise ValueError("una respuesta assistant no puede estar vacía")

            for start in range(0, len(response_tokens), target_chunk_size):
                target = response_tokens[start:start + target_chunk_size]
                context_limit = max_context + 1 - len(target)
                context = _utf8_safe_suffix(history, context_limit)
                if not context:
                    raise ValueError("no hay contexto suficiente para supervisar la respuesta")
                token_ids = context + target
                mask = [False] * (len(token_ids) - 1)
                first_target_index = len(context) - 1
                for index in range(first_target_index, len(mask)):
                    mask[index] = True
                if len(token_ids) - 1 > max_context:
                    raise AssertionError("se excedió max_context")
                examples.append(DialogueTrainingExample(
                    example_id=dialogue.example_id,
                    token_ids=tuple(token_ids),
                    target_mask=tuple(mask),
                ))
                history.extend(target)

            history.extend(tokenizer.encode("\n"))

    if not examples:
        raise ValueError("no se generaron ejemplos supervisados")
    return tuple(examples)


def to_training_arrays(
    examples: Iterable[DialogueTrainingExample],
) -> tuple[list[list[int]], list[list[bool]]]:
    """Convierte ejemplos a las listas aceptadas por nova_g0.batching."""
    sequences: list[list[int]] = []
    masks: list[list[bool]] = []
    for example in examples:
        if not isinstance(example, DialogueTrainingExample):
            raise TypeError("todos los elementos deben ser DialogueTrainingExample")
        if len(example.target_mask) != len(example.token_ids) - 1:
            raise ValueError("target_mask no coincide con token_ids")
        if not any(example.target_mask):
            raise ValueError("cada ejemplo debe supervisar al menos un token")
        sequences.append(list(example.token_ids))
        masks.append(list(example.target_mask))
    if not sequences:
        raise ValueError("examples no puede estar vacío")
    return sequences, masks


__all__ = [
    "ApprovedDialogue",
    "DialogueTrainingExample",
    "build_dialogue_training_examples",
    "load_approved_dialogues",
    "to_training_arrays",
]

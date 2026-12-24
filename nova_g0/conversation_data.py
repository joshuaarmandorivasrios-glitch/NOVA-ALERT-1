"""Serialización de conversaciones y máscaras de objetivos para NOVA G0.

Los roles y separadores permanecen en el contexto causal. Por defecto solo
el contenido de mensajes assistant contribuye a la pérdida. Un mensaje puede
marcar train_target=False para conservarlo como contexto sin entrenarlo como
respuesta objetivo (por ejemplo, una respuesta incorrecta que luego se corrige).
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from .byte_tokenizer import ByteTokenizer

ROLES = {"system", "user", "assistant"}


def encode_conversation(
    messages: Sequence[Mapping[str, object]],
    *,
    tokenizer: ByteTokenizer | None = None,
) -> dict[str, list[int] | list[bool]]:
    """Devuelve input_ids y target_mask alineados para next-token training.

    target_mask[i] corresponde al token objetivo input_ids[i + 1].
    El texto de system/user se conserva como contexto, pero solo los bytes
    del contenido assistant con train_target=True se seleccionan para loss.
    """
    if not isinstance(messages, Sequence) or isinstance(messages, (str, bytes)):
        raise TypeError("messages debe ser una secuencia de mensajes")
    if not messages:
        raise ValueError("messages no puede estar vacío")
    codec = tokenizer if tokenizer is not None else ByteTokenizer()
    if not isinstance(codec, ByteTokenizer):
        raise TypeError("tokenizer debe ser ByteTokenizer")

    chunks: list[bytes] = []
    target_spans: list[tuple[int, int]] = []
    offset = 0

    for index, message in enumerate(messages):
        if not isinstance(message, Mapping):
            raise TypeError(f"message {index} debe ser un objeto")
        role = message.get("role")
        content = message.get("content")
        train_target = message.get("train_target", role == "assistant")
        if role not in ROLES:
            raise ValueError(f"role inválido en message {index}")
        if not isinstance(content, str) or not content.strip():
            raise ValueError(f"content vacío o inválido en message {index}")
        if not isinstance(train_target, bool):
            raise TypeError(f"train_target debe ser booleano en message {index}")
        if role != "assistant" and train_target:
            raise ValueError("solo mensajes assistant pueden ser objetivos de entrenamiento")

        header = f"<|{role}|>\n".encode("utf-8")
        body = content.encode("utf-8")
        suffix = b"\n"
        chunks.extend((header, body, suffix))
        body_start = offset + len(header)
        body_end = body_start + len(body)
        if role == "assistant" and train_target:
            target_spans.append((body_start, body_end))
        offset += len(header) + len(body) + len(suffix)

    if not target_spans:
        raise ValueError("la conversación no contiene objetivos assistant seleccionados")

    serialized = b"".join(chunks)
    input_ids = list(serialized)
    target_mask = [False] * max(0, len(input_ids) - 1)
    for start, end in target_spans:
        for token_position in range(max(start, 1), end):
            target_mask[token_position - 1] = True

    if not any(target_mask):
        raise ValueError("no hay tokens objetivo seleccionables después del desplazamiento causal")
    return {"input_ids": input_ids, "target_mask": target_mask}


__all__ = ["encode_conversation"]

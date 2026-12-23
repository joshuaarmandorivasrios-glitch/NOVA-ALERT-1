"""Funciones de pérdida y gradientes para el entrenamiento causal G0."""
from __future__ import annotations

import numpy as np


def next_token_cross_entropy(
    logits: np.ndarray,
    targets: list[int] | tuple[int, ...] | np.ndarray,
    *,
    ignore_index: int | None = None,
) -> float:
    """Cross-entropy media estable para logits [T, vocab] y objetivos [T].

    Cada fila predice el objetivo de la misma posición. El llamador debe
    desplazar la secuencia para que logits[t] se compare con token[t+1].
    """
    scores = np.asarray(logits)
    target_ids = np.asarray(targets)

    if scores.ndim != 2:
        raise ValueError("logits debe tener forma [sequence, vocab]")
    if scores.shape[0] < 1 or scores.shape[1] < 2:
        raise ValueError("logits requiere al menos una posición y dos clases")
    if target_ids.ndim != 1 or target_ids.shape[0] != scores.shape[0]:
        raise ValueError("targets debe tener forma [sequence] y coincidir con logits")
    if not np.issubdtype(scores.dtype, np.number):
        raise TypeError("logits debe ser numérico")
    if not np.all(np.isfinite(scores)):
        raise ValueError("logits contiene valores no finitos")
    if not np.issubdtype(target_ids.dtype, np.integer) or np.issubdtype(target_ids.dtype, np.bool_):
        raise TypeError("targets debe contener IDs enteros")
    if ignore_index is not None and (isinstance(ignore_index, bool) or not isinstance(ignore_index, int)):
        raise TypeError("ignore_index debe ser int o None")

    vocab_size = scores.shape[1]
    valid = np.ones(target_ids.shape, dtype=bool)
    if ignore_index is not None:
        valid = target_ids != ignore_index
    if not np.any(valid):
        raise ValueError("no hay objetivos válidos para calcular la pérdida")
    if np.any(target_ids[valid] < 0) or np.any(target_ids[valid] >= vocab_size):
        raise ValueError("target ID fuera del vocabulario")

    selected = scores[valid].astype(np.float64, copy=False)
    selected_targets = target_ids[valid].astype(np.int64, copy=False)
    row_max = np.max(selected, axis=1, keepdims=True)
    shifted = selected - row_max
    log_partition = np.log(np.sum(np.exp(shifted), axis=1))
    target_scores = shifted[np.arange(selected.shape[0]), selected_targets]
    loss = np.mean(log_partition - target_scores)
    if not np.isfinite(loss):
        raise FloatingPointError("la pérdida no es finita")
    return float(loss)


def next_token_cross_entropy_with_gradient(
    logits: np.ndarray,
    targets: list[int] | tuple[int, ...] | np.ndarray,
    *,
    ignore_index: int | None = None,
) -> tuple[float, np.ndarray]:
    """Devuelve la pérdida media y d(loss)/d(logits), sin modificar entradas.

    Las posiciones ignoradas reciben gradiente cero. El gradiente se devuelve
    en float64 para conservar estabilidad numérica; aún no retropropaga al
    interior del Transformer ni actualiza sus pesos.
    """
    loss = next_token_cross_entropy(logits, targets, ignore_index=ignore_index)
    scores = np.asarray(logits).astype(np.float64, copy=False)
    target_ids = np.asarray(targets)
    valid = np.ones(target_ids.shape, dtype=bool)
    if ignore_index is not None:
        valid = target_ids != ignore_index

    selected = scores[valid]
    selected_targets = target_ids[valid].astype(np.int64, copy=False)
    shifted = selected - np.max(selected, axis=1, keepdims=True)
    probabilities = np.exp(shifted)
    probabilities /= np.sum(probabilities, axis=1, keepdims=True)

    gradient = np.zeros(scores.shape, dtype=np.float64)
    valid_rows = np.flatnonzero(valid)
    gradient[valid] = probabilities
    gradient[valid_rows, selected_targets] -= 1.0
    gradient /= valid_rows.size
    return loss, gradient


__all__ = ["next_token_cross_entropy", "next_token_cross_entropy_with_gradient"]

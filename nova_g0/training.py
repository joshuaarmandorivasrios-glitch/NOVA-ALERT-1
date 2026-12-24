"""Ciclo mínimo de entrenamiento causal para Nova G0."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from .loss import next_token_cross_entropy_with_gradient
from .model import TransformerG0
from .optimizer import Adam


IGNORE_INDEX = -100


def train_step(
    model: TransformerG0,
    optimizer: Adam,
    token_ids: Sequence[int] | np.ndarray,
    *,
    target_mask: Sequence[bool] | np.ndarray | None = None,
    max_grad_norm: float | None = 1.0,
) -> dict[str, float | int]:
    """Entrena un paso causal; target_mask selecciona objetivos, no contexto.

    token_ids contiene la secuencia completa. El modelo recibe token_ids[:-1]
    y predice token_ids[1:]. Si target_mask se proporciona, debe ser un vector
    booleano de longitud len(token_ids)-1; True incluye ese objetivo en la
    pérdida y False lo ignora. Los tokens ignorados siguen disponibles como
    contexto causal, pero no reciben señal directa como objetivo.

    Esta máscara permite prototipar entrenamiento solo sobre respuestas del
    asistente. La construcción/alineación de máscaras desde conversaciones
    serializadas debe realizarse y probarse en una capa de datos separada.
    """
    if not isinstance(model, TransformerG0):
        raise TypeError("model debe ser TransformerG0")
    if not isinstance(optimizer, Adam):
        raise TypeError("optimizer debe ser Adam")
    if max_grad_norm is not None:
        if isinstance(max_grad_norm, bool) or not isinstance(max_grad_norm, (int, float)):
            raise TypeError("max_grad_norm debe ser numérico o None")
        if not np.isfinite(max_grad_norm) or max_grad_norm <= 0:
            raise ValueError("max_grad_norm debe ser finito y > 0")

    ids = np.asarray(token_ids)
    if ids.ndim != 1:
        raise ValueError("token_ids debe tener forma [sequence]")
    if not np.issubdtype(ids.dtype, np.integer) or np.issubdtype(ids.dtype, np.bool_):
        raise TypeError("token_ids debe contener enteros")
    if ids.size < 2:
        raise ValueError("se necesitan al menos dos tokens para next-token prediction")
    if ids.size - 1 > model.config.max_context:
        raise ValueError("la secuencia supera el contexto máximo del modelo")
    if np.any(ids < 0) or np.any(ids >= model.config.vocab_size):
        raise ValueError("token_id fuera del vocabulario")

    inputs = ids[:-1].astype(np.int64, copy=False)
    targets = ids[1:].astype(np.int64, copy=True)
    if target_mask is None:
        valid_targets = int(targets.size)
    else:
        mask = np.asarray(target_mask)
        if mask.ndim != 1 or mask.shape[0] != targets.size:
            raise ValueError("target_mask debe tener forma [len(token_ids)-1]")
        if not np.issubdtype(mask.dtype, np.bool_):
            raise TypeError("target_mask debe contener valores booleanos")
        if not np.any(mask):
            raise ValueError("target_mask debe seleccionar al menos un objetivo")
        valid_targets = int(np.count_nonzero(mask))
        targets[~mask] = IGNORE_INDEX

    logits, cache = model.forward_with_cache(inputs)
    loss, logits_gradient = next_token_cross_entropy_with_gradient(
        logits, targets, ignore_index=IGNORE_INDEX
    )
    gradients = model.backward(logits_gradient, cache)

    squared_norm = sum(
        float(np.sum(np.asarray(gradient, dtype=np.float64) ** 2, dtype=np.float64))
        for gradient in gradients.values()
    )
    gradient_norm = float(np.sqrt(squared_norm))
    if not np.isfinite(gradient_norm):
        raise FloatingPointError("la norma global del gradiente no es finita")

    clipped = False
    if max_grad_norm is not None and gradient_norm > max_grad_norm:
        scale = float(max_grad_norm) / (gradient_norm + 1e-12)
        gradients = {name: gradient * scale for name, gradient in gradients.items()}
        clipped = True

    optimizer.step(model.parameter_arrays(), gradients)
    return {
        "loss": float(loss),
        "gradient_norm": gradient_norm,
        "tokens": valid_targets,
        "optimizer_step": int(optimizer.step_count),
        "gradient_clipped": int(clipped),
    }


def train_sequence_steps(
    model: TransformerG0,
    optimizer: Adam,
    sequences: Sequence[Sequence[int] | np.ndarray],
    *,
    steps: int,
    max_grad_norm: float | None = 1.0,
) -> list[dict[str, float | int]]:
    """Ejecuta pasos SGD secuenciales sobre un conjunto pequeño y fijo."""
    if isinstance(steps, bool) or not isinstance(steps, int):
        raise TypeError("steps debe ser un entero")
    if steps <= 0:
        raise ValueError("steps debe ser > 0")
    if not isinstance(sequences, Sequence) or isinstance(sequences, (str, bytes)):
        raise TypeError("sequences debe ser una secuencia no vacía de secuencias de tokens")
    if len(sequences) == 0:
        raise ValueError("sequences no puede estar vacío")

    history: list[dict[str, float | int]] = []
    for index in range(steps):
        metrics = train_step(
            model,
            optimizer,
            sequences[index % len(sequences)],
            max_grad_norm=max_grad_norm,
        )
        history.append(metrics)
    return history


def evaluate_sequence_loss(
    model: TransformerG0,
    sequences: Sequence[Sequence[int] | np.ndarray],
) -> float:
    """Evalúa pérdida next-token media ponderada por token sin actualizar pesos."""
    if not isinstance(model, TransformerG0):
        raise TypeError("model debe ser TransformerG0")
    if not isinstance(sequences, Sequence) or isinstance(sequences, (str, bytes)):
        raise TypeError("sequences debe ser una secuencia no vacía de secuencias de tokens")
    if len(sequences) == 0:
        raise ValueError("sequences no puede estar vacío")

    total_loss = 0.0
    total_tokens = 0
    for token_ids in sequences:
        ids = np.asarray(token_ids)
        if ids.ndim != 1:
            raise ValueError("cada secuencia debe tener forma [sequence]")
        if not np.issubdtype(ids.dtype, np.integer) or np.issubdtype(ids.dtype, np.bool_):
            raise TypeError("cada secuencia debe contener IDs enteros")
        if ids.size < 2:
            raise ValueError("cada secuencia necesita al menos dos tokens")
        if ids.size - 1 > model.config.max_context:
            raise ValueError("una secuencia supera el contexto máximo del modelo")
        if np.any(ids < 0) or np.any(ids >= model.config.vocab_size):
            raise ValueError("una secuencia contiene token_id fuera del vocabulario")

        inputs = ids[:-1].astype(np.int64, copy=False)
        targets = ids[1:].astype(np.int64, copy=False)
        logits = model.forward(inputs)
        loss, _ = next_token_cross_entropy_with_gradient(logits, targets)
        count = int(targets.size)
        total_loss += loss * count
        total_tokens += count

    result = total_loss / total_tokens
    if not np.isfinite(result):
        raise FloatingPointError("la pérdida de evaluación no es finita")
    return float(result)


__all__ = [
    "IGNORE_INDEX", "train_step", "train_sequence_steps", "evaluate_sequence_loss"
]

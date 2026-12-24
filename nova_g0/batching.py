"""Entrenamiento por lotes con acumulación de gradientes para Nova G0."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from .loss import next_token_cross_entropy_with_gradient
from .model import TransformerG0
from .optimizer import Adam


def train_batch_step(
    model: TransformerG0,
    optimizer: Adam,
    sequences: Sequence[Sequence[int] | np.ndarray],
    *,
    max_grad_norm: float | None = 1.0,
) -> dict[str, float | int]:
    """Actualiza una vez usando el gradiente medio ponderado por token del lote.

    Cada secuencia se procesa por separado para admitir longitudes distintas.
    Los gradientes de cada secuencia (que ya son medias por token) se ponderan
    por su número de objetivos y se dividen entre el total de tokens del lote.
    Adam recibe una única actualización después de acumular todo el lote.
    Todas las secuencias se validan antes de ejecutar el primer forward.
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
    if not isinstance(sequences, Sequence) or isinstance(sequences, (str, bytes)):
        raise TypeError("sequences debe ser una secuencia no vacía de secuencias de tokens")
    if len(sequences) == 0:
        raise ValueError("sequences no puede estar vacío")

    prepared: list[np.ndarray] = []
    for index, token_ids in enumerate(sequences):
        ids = np.asarray(token_ids)
        if ids.ndim != 1:
            raise ValueError(f"secuencia {index} debe tener forma [sequence]")
        if not np.issubdtype(ids.dtype, np.integer) or np.issubdtype(ids.dtype, np.bool_):
            raise TypeError(f"secuencia {index} debe contener enteros")
        if ids.size < 2:
            raise ValueError(f"secuencia {index} necesita al menos dos tokens")
        if ids.size - 1 > model.config.max_context:
            raise ValueError(f"secuencia {index} supera el contexto máximo del modelo")
        if np.any(ids < 0) or np.any(ids >= model.config.vocab_size):
            raise ValueError(f"secuencia {index} contiene token_id fuera del vocabulario")
        prepared.append(ids.astype(np.int64, copy=False))

    accumulated: dict[str, np.ndarray] | None = None
    total_loss = 0.0
    total_tokens = 0

    for ids in prepared:
        inputs = ids[:-1]
        targets = ids[1:]
        logits, cache = model.forward_with_cache(inputs)
        loss, logits_gradient = next_token_cross_entropy_with_gradient(logits, targets)
        gradients = model.backward(logits_gradient, cache)
        count = int(targets.size)

        if accumulated is None:
            accumulated = {
                name: np.asarray(gradient, dtype=np.float64) * count
                for name, gradient in gradients.items()
            }
        else:
            if set(gradients) != set(accumulated):
                raise ValueError("el conjunto de gradientes cambió dentro del lote")
            for name, gradient in gradients.items():
                if gradient.shape != accumulated[name].shape:
                    raise ValueError(f"forma de gradiente incompatible para {name}")
                accumulated[name] += np.asarray(gradient, dtype=np.float64) * count

        total_loss += float(loss) * count
        total_tokens += count

    assert accumulated is not None and total_tokens > 0
    gradients = {
        name: (gradient / total_tokens).astype(np.float32)
        for name, gradient in accumulated.items()
    }

    squared_norm = sum(
        float(np.sum(np.asarray(gradient, dtype=np.float64) ** 2, dtype=np.float64))
        for gradient in gradients.values()
    )
    gradient_norm = float(np.sqrt(squared_norm))
    if not np.isfinite(gradient_norm):
        raise FloatingPointError("la norma global del gradiente del lote no es finita")

    clipped = False
    if max_grad_norm is not None and gradient_norm > max_grad_norm:
        scale = float(max_grad_norm) / (gradient_norm + 1e-12)
        gradients = {name: gradient * scale for name, gradient in gradients.items()}
        clipped = True

    optimizer.step(model.parameter_arrays(), gradients)
    return {
        "loss": float(total_loss / total_tokens),
        "gradient_norm": gradient_norm,
        "tokens": total_tokens,
        "sequences": len(prepared),
        "optimizer_step": int(optimizer.step_count),
        "gradient_clipped": int(clipped),
    }


def train_epochs(
    model: TransformerG0,
    optimizer: Adam,
    sequences: Sequence[Sequence[int] | np.ndarray],
    *,
    epochs: int,
    batch_size: int,
    max_grad_norm: float | None = 1.0,
) -> list[dict[str, float | int]]:
    """Recorre un dataset en lotes deterministas y devuelve métricas por lote.

    No baraja los ejemplos. El último lote de cada época puede ser menor que
    batch_size. Todo el dataset se valida antes de la primera actualización,
    evitando entrenamientos parciales por un ejemplo inválido al final.
    """
    if not isinstance(model, TransformerG0):
        raise TypeError("model debe ser TransformerG0")
    if not isinstance(optimizer, Adam):
        raise TypeError("optimizer debe ser Adam")
    if not isinstance(sequences, Sequence) or isinstance(sequences, (str, bytes)):
        raise TypeError("sequences debe ser una secuencia no vacía de secuencias de tokens")
    if len(sequences) == 0:
        raise ValueError("sequences no puede estar vacío")
    if isinstance(epochs, bool) or not isinstance(epochs, int):
        raise TypeError("epochs debe ser un entero")
    if epochs <= 0:
        raise ValueError("epochs debe ser > 0")
    if isinstance(batch_size, bool) or not isinstance(batch_size, int):
        raise TypeError("batch_size debe ser un entero")
    if batch_size <= 0:
        raise ValueError("batch_size debe ser > 0")

    prepared: list[np.ndarray] = []
    for index, token_ids in enumerate(sequences):
        ids = np.asarray(token_ids)
        if ids.ndim != 1:
            raise ValueError(f"secuencia {index} debe tener forma [sequence]")
        if not np.issubdtype(ids.dtype, np.integer) or np.issubdtype(ids.dtype, np.bool_):
            raise TypeError(f"secuencia {index} debe contener enteros")
        if ids.size < 2:
            raise ValueError(f"secuencia {index} necesita al menos dos tokens")
        if ids.size - 1 > model.config.max_context:
            raise ValueError(f"secuencia {index} supera el contexto máximo del modelo")
        if np.any(ids < 0) or np.any(ids >= model.config.vocab_size):
            raise ValueError(f"secuencia {index} contiene token_id fuera del vocabulario")
        prepared.append(ids.astype(np.int64, copy=False))

    history: list[dict[str, float | int]] = []
    for epoch in range(1, epochs + 1):
        for start in range(0, len(prepared), batch_size):
            batch_index = (start // batch_size) + 1
            metrics = train_batch_step(
                model,
                optimizer,
                prepared[start:start + batch_size],
                max_grad_norm=max_grad_norm,
            )
            metrics["epoch"] = epoch
            metrics["batch_index"] = batch_index
            history.append(metrics)
    return history


__all__ = ["train_batch_step", "train_epochs"]

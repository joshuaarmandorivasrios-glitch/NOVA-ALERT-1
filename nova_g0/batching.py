"""Entrenamiento por lotes con acumulación de gradientes para Nova G0."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from .loss import next_token_cross_entropy_with_gradient
from .model import TransformerG0
from .optimizer import Adam
from .training import IGNORE_INDEX


def _prepare_dataset(
    model: TransformerG0,
    sequences: Sequence[Sequence[int] | np.ndarray],
    target_masks: Sequence[Sequence[bool] | np.ndarray] | None = None,
) -> tuple[list[np.ndarray], list[np.ndarray] | None]:
    """Valida todo el dataset antes de cualquier forward o actualización."""
    if not isinstance(sequences, Sequence) or isinstance(sequences, (str, bytes)):
        raise TypeError("sequences debe ser una secuencia no vacía de secuencias de tokens")
    if len(sequences) == 0:
        raise ValueError("sequences no puede estar vacío")
    if target_masks is not None:
        if not isinstance(target_masks, Sequence) or isinstance(target_masks, (str, bytes)):
            raise TypeError("target_masks debe ser una secuencia de máscaras")
        if len(target_masks) != len(sequences):
            raise ValueError("target_masks debe contener una máscara por secuencia")

    prepared: list[np.ndarray] = []
    prepared_masks: list[np.ndarray] | None = [] if target_masks is not None else None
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

        if target_masks is not None:
            mask = np.asarray(target_masks[index])
            if mask.ndim != 1 or mask.shape[0] != ids.size - 1:
                raise ValueError(
                    f"target_mask {index} debe tener longitud len(secuencia)-1"
                )
            if not np.issubdtype(mask.dtype, np.bool_):
                raise TypeError(f"target_mask {index} debe contener valores booleanos")
            if not np.any(mask):
                raise ValueError(f"target_mask {index} debe seleccionar al menos un objetivo")
            assert prepared_masks is not None
            prepared_masks.append(mask.astype(bool, copy=False))

    return prepared, prepared_masks


def train_batch_step(
    model: TransformerG0,
    optimizer: Adam,
    sequences: Sequence[Sequence[int] | np.ndarray],
    *,
    target_masks: Sequence[Sequence[bool] | np.ndarray] | None = None,
    max_grad_norm: float | None = 1.0,
) -> dict[str, float | int]:
    """Actualiza una vez usando el gradiente medio ponderado por objetivo válido.

    Cada secuencia se procesa por separado para admitir longitudes distintas.
    Las máscaras seleccionan posiciones objetivo, no eliminan tokens del
    contexto causal. Todas las secuencias y máscaras se validan antes del
    primer forward, y Adam recibe una única actualización por lote.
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

    prepared, prepared_masks = _prepare_dataset(model, sequences, target_masks)
    accumulated: dict[str, np.ndarray] | None = None
    total_loss = 0.0
    total_tokens = 0

    for index, ids in enumerate(prepared):
        inputs = ids[:-1]
        targets = ids[1:].copy()
        if prepared_masks is not None:
            mask = prepared_masks[index]
            targets[~mask] = IGNORE_INDEX
            count = int(np.count_nonzero(mask))
        else:
            count = int(targets.size)

        logits, cache = model.forward_with_cache(inputs)
        loss, logits_gradient = next_token_cross_entropy_with_gradient(
            logits, targets, ignore_index=IGNORE_INDEX
        )
        gradients = model.backward(logits_gradient, cache)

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
    target_masks: Sequence[Sequence[bool] | np.ndarray] | None = None,
    max_grad_norm: float | None = 1.0,
) -> list[dict[str, float | int]]:
    """Recorre un dataset en lotes deterministas y devuelve métricas por lote.

    Las máscaras opcionales se mantienen alineadas con sus secuencias durante
    todas las épocas. No se barajan ejemplos. Todo el dataset y sus máscaras
    se validan antes de la primera actualización.
    """
    if not isinstance(model, TransformerG0):
        raise TypeError("model debe ser TransformerG0")
    if not isinstance(optimizer, Adam):
        raise TypeError("optimizer debe ser Adam")
    if isinstance(epochs, bool) or not isinstance(epochs, int):
        raise TypeError("epochs debe ser un entero")
    if epochs <= 0:
        raise ValueError("epochs debe ser > 0")
    if isinstance(batch_size, bool) or not isinstance(batch_size, int):
        raise TypeError("batch_size debe ser un entero")
    if batch_size <= 0:
        raise ValueError("batch_size debe ser > 0")

    prepared, prepared_masks = _prepare_dataset(model, sequences, target_masks)
    history: list[dict[str, float | int]] = []
    for epoch in range(1, epochs + 1):
        for start in range(0, len(prepared), batch_size):
            end = start + batch_size
            batch_index = (start // batch_size) + 1
            batch_masks = None if prepared_masks is None else prepared_masks[start:end]
            metrics = train_batch_step(
                model,
                optimizer,
                prepared[start:end],
                target_masks=batch_masks,
                max_grad_norm=max_grad_norm,
            )
            metrics["epoch"] = epoch
            metrics["batch_index"] = batch_index
            history.append(metrics)
    return history


__all__ = ["train_batch_step", "train_epochs"]

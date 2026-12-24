"""Entrenamiento por épocas con checkpoints y reanudación determinista."""

from __future__ import annotations

import hashlib
import struct
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from .batching import train_epochs
from .checkpoint import load_checkpoint, save_checkpoint
from .model import TransformerG0
from .optimizer import Adam


def _dataset_fingerprint(
    model: TransformerG0,
    sequences: Sequence[Sequence[int] | np.ndarray],
) -> str:
    if not isinstance(sequences, Sequence) or isinstance(sequences, (str, bytes)):
        raise TypeError("sequences debe ser una secuencia no vacía de secuencias de tokens")
    if not sequences:
        raise ValueError("sequences no puede estar vacío")

    digest = hashlib.sha256()
    for index, sequence in enumerate(sequences):
        ids = np.asarray(sequence)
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
        encoded = ids.astype("<i8", copy=False)
        digest.update(struct.pack(">Q", int(encoded.size)))
        digest.update(encoded.tobytes())
    return digest.hexdigest()


def train_epochs_checkpointed(
    model: TransformerG0,
    optimizer: Adam,
    sequences: Sequence[Sequence[int] | np.ndarray],
    *,
    epochs: int,
    batch_size: int,
    checkpoint_path: str | Path,
    resume: bool = False,
    max_grad_norm: float | None = 1.0,
) -> list[dict[str, float | int]]:
    """Entrena hasta la época total solicitada y guarda después de cada época.

    Si resume=True, restaura pesos y estado Adam del checkpoint y continúa
    desde completed_epochs. El checkpoint se acepta solo si coinciden modelo,
    semilla, dataset, batch_size y umbral de clipping.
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
    if max_grad_norm is not None:
        if isinstance(max_grad_norm, bool) or not isinstance(max_grad_norm, (int, float)):
            raise TypeError("max_grad_norm debe ser numérico o None")
        if not np.isfinite(max_grad_norm) or max_grad_norm <= 0:
            raise ValueError("max_grad_norm debe ser finito y > 0")

    fingerprint = _dataset_fingerprint(model, sequences)
    destination = Path(checkpoint_path)
    if not str(destination):
        raise ValueError("checkpoint_path no puede estar vacío")

    completed_epochs = 0
    if resume:
        restored_model, restored_optimizer, metadata = load_checkpoint(destination)
        expected = {
            "training_format": "nova-g0-epoch-checkpoint-v1",
            "dataset_sha256": fingerprint,
            "batch_size": batch_size,
            "max_grad_norm": None if max_grad_norm is None else float(max_grad_norm),
        }
        for key, value in expected.items():
            if metadata.get(key) != value:
                raise ValueError(f"checkpoint incompatible: {key}")
        if restored_model.config != model.config or restored_model.seed != model.seed:
            raise ValueError("checkpoint incompatible: configuración o semilla del modelo")
        completed_epochs = metadata.get("completed_epochs")
        if isinstance(completed_epochs, bool) or not isinstance(completed_epochs, int):
            raise ValueError("checkpoint incompatible: completed_epochs")
        if completed_epochs < 1 or completed_epochs > epochs:
            raise ValueError("completed_epochs fuera del rango de épocas solicitado")

        for name, parameter in model.parameter_arrays().items():
            parameter[...] = restored_model.parameter_arrays()[name]
        optimizer.load_state_dict(restored_optimizer.state_dict(), model.parameter_arrays())

    history: list[dict[str, float | int]] = []
    for epoch in range(completed_epochs + 1, epochs + 1):
        epoch_history = train_epochs(
            model,
            optimizer,
            sequences,
            epochs=1,
            batch_size=batch_size,
            max_grad_norm=max_grad_norm,
        )
        for metrics in epoch_history:
            metrics["epoch"] = epoch
            history.append(metrics)

        save_checkpoint(
            model,
            optimizer,
            destination,
            metadata={
                "training_format": "nova-g0-epoch-checkpoint-v1",
                "completed_epochs": epoch,
                "dataset_sha256": fingerprint,
                "batch_size": batch_size,
                "max_grad_norm": None if max_grad_norm is None else float(max_grad_norm),
            },
        )
    return history


__all__ = ["train_epochs_checkpointed"]

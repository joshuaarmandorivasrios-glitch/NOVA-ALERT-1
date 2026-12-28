"""Experimentos conversacionales G0 con split por diálogo y checkpoints enmascarados.

Este módulo no aprueba datos. Solo recibe ApprovedDialogue ya validados por
load_approved_dialogues y conserva cada conversación completa en un único split.
"""
from __future__ import annotations

import hashlib
import json
import struct
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from .batching import _prepare_dataset, train_epochs
from .checkpoint import load_checkpoint, save_checkpoint
from .dialogue_data import ApprovedDialogue, build_dialogue_training_examples, to_training_arrays
from .model import TransformerG0
from .optimizer import Adam


def split_dialogues(
    dialogues: Sequence[ApprovedDialogue], *, seed: int = 17,
    validation_ratio: float = 0.2,
) -> tuple[tuple[ApprovedDialogue, ...], tuple[ApprovedDialogue, ...]]:
    """Split determinista por ID; nunca divide chunks de una misma conversación."""
    if not isinstance(dialogues, Sequence) or isinstance(dialogues, (str, bytes)) or not dialogues:
        raise ValueError("dialogues debe ser una secuencia no vacía")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed debe ser int")
    if isinstance(validation_ratio, bool) or not isinstance(validation_ratio, (int, float)):
        raise TypeError("validation_ratio debe ser numérico")
    if not 0 < validation_ratio < 1:
        raise ValueError("validation_ratio debe estar entre 0 y 1")
    ids = [item.example_id for item in dialogues]
    if len(set(ids)) != len(ids):
        raise ValueError("example_id duplicado")
    if len(dialogues) < 2:
        raise ValueError("se necesitan al menos dos diálogos para train/validation")
    ranked = sorted(
        dialogues,
        key=lambda item: hashlib.sha256(f"{seed}:{item.example_id}".encode("utf-8")).digest(),
    )
    validation_count = max(1, min(len(ranked) - 1, round(len(ranked) * validation_ratio)))
    validation_ids = {item.example_id for item in ranked[:validation_count]}
    train = tuple(item for item in dialogues if item.example_id not in validation_ids)
    validation = tuple(item for item in dialogues if item.example_id in validation_ids)
    if {x.example_id for x in train} & {x.example_id for x in validation}:
        raise AssertionError("hay fuga de diálogos entre splits")
    return train, validation


def _mask_fingerprint(
    model: TransformerG0,
    sequences: Sequence[Sequence[int] | np.ndarray],
    masks: Sequence[Sequence[bool] | np.ndarray],
) -> tuple[str, int]:
    prepared, prepared_masks = _prepare_dataset(model, sequences, masks)
    assert prepared_masks is not None
    digest = hashlib.sha256()
    supervised = 0
    for ids, mask in zip(prepared, prepared_masks):
        digest.update(struct.pack(">Q", int(ids.size)))
        digest.update(ids.astype("<i8", copy=False).tobytes())
        digest.update(np.packbits(mask, bitorder="little").tobytes())
        supervised += int(np.count_nonzero(mask))
    return digest.hexdigest(), supervised


def evaluate_masked_loss(
    model: TransformerG0,
    sequences: Sequence[Sequence[int] | np.ndarray],
    target_masks: Sequence[Sequence[bool] | np.ndarray],
) -> dict[str, float | int]:
    """Pérdida ponderada solo por objetivos True; no calcula gradientes ni actualiza."""
    prepared, masks = _prepare_dataset(model, sequences, target_masks)
    assert masks is not None
    total_loss = 0.0
    total_tokens = 0
    for ids, mask in zip(prepared, masks):
        logits = model.forward(ids[:-1])
        shifted = logits.astype(np.float64)
        shifted -= np.max(shifted, axis=-1, keepdims=True)
        log_probs = shifted - np.log(np.exp(shifted).sum(axis=-1, keepdims=True))
        targets = ids[1:]
        rows = np.flatnonzero(mask)
        total_loss += float(-log_probs[rows, targets[rows]].sum())
        total_tokens += int(rows.size)
    if total_tokens <= 0:
        raise ValueError("no hay tokens supervisados")
    loss = total_loss / total_tokens
    if not np.isfinite(loss):
        raise FloatingPointError("la pérdida enmascarada no es finita")
    return {"loss": float(loss), "tokens": total_tokens, "sequences": len(prepared)}


def train_masked_epochs_checkpointed(
    model: TransformerG0,
    optimizer: Adam,
    sequences: Sequence[Sequence[int] | np.ndarray],
    target_masks: Sequence[Sequence[bool] | np.ndarray],
    *,
    epochs: int,
    batch_size: int,
    checkpoint_path: str | Path,
    resume: bool = False,
    max_grad_norm: float | None = 1.0,
) -> list[dict[str, float | int]]:
    """Entrena con objetivos enmascarados y fingerprint conjunto de IDs + máscaras."""
    if isinstance(epochs, bool) or not isinstance(epochs, int) or epochs < 1:
        raise ValueError("epochs debe ser un entero >= 1")
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
        raise ValueError("batch_size debe ser un entero >= 1")
    if max_grad_norm is not None and (
        isinstance(max_grad_norm, bool) or not isinstance(max_grad_norm, (int, float))
        or not np.isfinite(max_grad_norm) or max_grad_norm <= 0
    ):
        raise ValueError("max_grad_norm debe ser finito y > 0 o None")
    fingerprint, supervised_tokens = _mask_fingerprint(model, sequences, target_masks)
    destination = Path(checkpoint_path)
    if destination.exists() and not resume:
        raise FileExistsError(f"el checkpoint ya existe; usa resume=True: {destination}")

    completed = 0
    if resume:
        restored_model, restored_optimizer, metadata = load_checkpoint(destination)
        expected = {
            "training_format": "nova-g0-masked-epoch-checkpoint-v1",
            "masked_dataset_sha256": fingerprint,
            "batch_size": batch_size,
            "max_grad_norm": None if max_grad_norm is None else float(max_grad_norm),
        }
        for key, value in expected.items():
            if metadata.get(key) != value:
                raise ValueError(f"checkpoint incompatible: {key}")
        if restored_model.config != model.config or restored_model.seed != model.seed:
            raise ValueError("checkpoint incompatible: configuración o semilla del modelo")
        completed = metadata.get("completed_epochs")
        if isinstance(completed, bool) or not isinstance(completed, int) or not 1 <= completed <= epochs:
            raise ValueError("checkpoint incompatible: completed_epochs")
        for name, parameter in model.parameter_arrays().items():
            parameter[...] = restored_model.parameter_arrays()[name]
        optimizer.load_state_dict(restored_optimizer.state_dict(), model.parameter_arrays())

    history: list[dict[str, float | int]] = []
    for epoch in range(completed + 1, epochs + 1):
        batches = train_epochs(
            model, optimizer, sequences, epochs=1, batch_size=batch_size,
            target_masks=target_masks, max_grad_norm=max_grad_norm,
        )
        epoch_loss = sum(float(x["loss"]) * int(x["tokens"]) for x in batches)
        epoch_tokens = sum(int(x["tokens"]) for x in batches)
        metrics = {
            "epoch": epoch,
            "train_loss": epoch_loss / epoch_tokens,
            "train_tokens": epoch_tokens,
            "batches": len(batches),
            "optimizer_step": optimizer.step_count,
        }
        history.append(metrics)
        save_checkpoint(
            model, optimizer, destination,
            metadata={
                "training_format": "nova-g0-masked-epoch-checkpoint-v1",
                "completed_epochs": epoch,
                "masked_dataset_sha256": fingerprint,
                "supervised_tokens": supervised_tokens,
                "batch_size": batch_size,
                "max_grad_norm": None if max_grad_norm is None else float(max_grad_norm),
            },
        )
    return history


def build_dialogue_arrays(
    dialogues: Sequence[ApprovedDialogue], *, max_context: int = 64,
    target_chunk_size: int | None = None,
) -> tuple[list[list[int]], list[list[bool]]]:
    """Convierte diálogos aprobados a arrays alineados, sin perder su procedencia."""
    from .byte_tokenizer import ByteTokenizer
    examples = build_dialogue_training_examples(
        dialogues, ByteTokenizer(), max_context=max_context,
        target_chunk_size=target_chunk_size,
    )
    return to_training_arrays(examples)


__all__ = [
    "split_dialogues", "evaluate_masked_loss",
    "train_masked_epochs_checkpointed", "build_dialogue_arrays",
]

"""Entrenamiento supervisado, revisado y reanudable para la NOVA privada.

Solo consume JSONL cuyos registros hayan sido aprobados editorialmente,
por licencia y por privacidad. Los splits de entrenamiento y validación
son independientes. No importa conversaciones del historial del usuario.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Sequence

import numpy as np

from .batching import train_epochs
from .byte_tokenizer import ByteTokenizer
from .checkpoint import load_checkpoint, save_checkpoint
from .dialogue_data import (
    build_dialogue_training_examples,
    load_approved_dialogues,
    to_training_arrays,
)
from .loss import next_token_cross_entropy
from .model import TransformerConfig, TransformerG0
from .optimizer import Adam
from .training import IGNORE_INDEX

TRAINING_FORMAT = "nova-g0-supervised-dialogue-v1"


def _fingerprint(sequences: Sequence[Sequence[int]], masks: Sequence[Sequence[bool]]) -> str:
    digest = hashlib.sha256()
    for ids, mask in zip(sequences, masks):
        if len(mask) != len(ids) - 1:
            raise ValueError("máscara incompatible con secuencia")
        digest.update(len(ids).to_bytes(8, "big"))
        digest.update(np.asarray(ids, dtype="<i8").tobytes())
        digest.update(np.asarray(mask, dtype=np.uint8).tobytes())
    return digest.hexdigest()


def _masked_loss(model: TransformerG0, sequences, masks) -> float:
    total, count = 0.0, 0
    for ids, mask in zip(sequences, masks):
        targets = np.asarray(ids[1:], dtype=np.int64).copy()
        valid = np.asarray(mask, dtype=bool)
        targets[~valid] = IGNORE_INDEX
        logits = model.forward(np.asarray(ids[:-1], dtype=np.int64))
        loss = next_token_cross_entropy(logits, targets, ignore_index=IGNORE_INDEX)
        n = int(valid.sum())
        total += loss * n
        count += n
    if count == 0:
        raise ValueError("el split no contiene objetivos supervisados")
    return float(total / count)


def train_private_dialogues(
    train_jsonl: str | Path,
    validation_jsonl: str | Path,
    checkpoint_path: str | Path,
    *,
    confirm_training: bool = False,
    epochs: int = 10,
    batch_size: int = 4,
    learning_rate: float = 1e-3,
    seed: int = 17,
    max_context: int = 128,
    d_model: int = 32,
    num_layers: int = 2,
    d_ff: int = 64,
    target_chunk_size: int = 32,
    resume: bool = False,
    overwrite: bool = False,
) -> list[dict[str, float | int]]:
    """Entrena el Transformer propio usando únicamente respuestas aprobadas.

    confirm_training debe activarse explícitamente. Si resume=True, se exige
    coincidencia exacta de arquitectura, datos, hiperparámetros y tokenizer.
    El checkpoint principal guarda el último epoch; .best guarda el menor
    validation loss observado. Nunca se usan validation targets para entrenar.
    """
    if confirm_training is not True:
        raise PermissionError("entrenamiento bloqueado: confirma explícitamente confirm_training=True")
    for name, value in (("epochs", epochs), ("batch_size", batch_size),
                        ("seed", seed), ("max_context", max_context),
                        ("d_model", d_model), ("num_layers", num_layers),
                        ("d_ff", d_ff), ("target_chunk_size", target_chunk_size)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} debe ser int")
    if epochs < 1 or batch_size < 1 or max_context < 8:
        raise ValueError("epochs/batch_size deben ser positivos y max_context >= 8")
    if d_model < 8 or num_layers < 1 or d_ff < d_model or d_model % 4:
        raise ValueError("configuración pequeña inválida: d_model múltiplo de 4 y d_ff >= d_model")
    if not np.isfinite(learning_rate) or learning_rate <= 0:
        raise ValueError("learning_rate debe ser finito y > 0")

    train_dialogues = load_approved_dialogues(train_jsonl)
    validation_dialogues = load_approved_dialogues(validation_jsonl)
    train_ids = {item.example_id for item in train_dialogues}
    validation_ids = {item.example_id for item in validation_dialogues}
    overlap = train_ids.intersection(validation_ids)
    if overlap:
        raise ValueError("hay example_id compartidos entre train y validation")

    tokenizer = ByteTokenizer()
    train_examples = build_dialogue_training_examples(
        train_dialogues, tokenizer, max_context=max_context,
        target_chunk_size=min(target_chunk_size, max_context - 1),
    )
    validation_examples = build_dialogue_training_examples(
        validation_dialogues, tokenizer, max_context=max_context,
        target_chunk_size=min(target_chunk_size, max_context - 1),
    )
    train_sequences, train_masks = to_training_arrays(train_examples)
    validation_sequences, validation_masks = to_training_arrays(validation_examples)
    train_fingerprint = _fingerprint(train_sequences, train_masks)
    validation_fingerprint = _fingerprint(validation_sequences, validation_masks)

    config = TransformerConfig(
        vocab_size=ByteTokenizer.vocab_size, max_context=max_context,
        d_model=d_model, num_heads=4, num_layers=num_layers, d_ff=d_ff,
    )
    destination = Path(checkpoint_path)
    best_path = destination.with_name(destination.stem + ".best" + destination.suffix)
    if not resume and (destination.exists() or best_path.exists()) and not overwrite:
        raise FileExistsError("ya existe un checkpoint; usa resume=True o overwrite=True")
    model = TransformerG0(config, seed=seed)
    optimizer = Adam(learning_rate=learning_rate)
    completed_epochs = 0
    best_validation_loss = float("inf")

    expected = {
        "training_format": TRAINING_FORMAT,
        "train_sha256": train_fingerprint,
        "validation_sha256": validation_fingerprint,
        "tokenizer": "byte-utf8-v1",
        "batch_size": batch_size,
        "learning_rate": float(learning_rate),
        "target_chunk_size": min(target_chunk_size, max_context - 1),
    }
    if resume:
        restored_model, restored_optimizer, metadata = load_checkpoint(destination)
        if restored_model.config != config or restored_model.seed != seed:
            raise ValueError("checkpoint incompatible: arquitectura o semilla")
        for key, value in expected.items():
            if metadata.get(key) != value:
                raise ValueError(f"checkpoint incompatible: {key}")
        completed_epochs = metadata.get("completed_epochs")
        if isinstance(completed_epochs, bool) or not isinstance(completed_epochs, int):
            raise ValueError("checkpoint incompatible: completed_epochs")
        if not 0 <= completed_epochs <= epochs:
            raise ValueError("completed_epochs fuera del rango solicitado")
        best_validation_loss = float(metadata.get("best_validation_loss", float("inf")))
        for name, parameter in model.parameter_arrays().items():
            parameter[...] = restored_model.parameter_arrays()[name]
        optimizer.load_state_dict(restored_optimizer.state_dict(), model.parameter_arrays())

    history: list[dict[str, float | int]] = []
    for epoch in range(completed_epochs + 1, epochs + 1):
        before = optimizer.step_count
        batch_history = train_epochs(
            model, optimizer, train_sequences, epochs=1, batch_size=batch_size,
            target_masks=train_masks, max_grad_norm=1.0,
        )
        train_loss = _masked_loss(model, train_sequences, train_masks)
        validation_loss = _masked_loss(model, validation_sequences, validation_masks)
        improved = validation_loss < best_validation_loss
        if improved:
            best_validation_loss = validation_loss
        metadata = {
            **expected,
            "completed_epochs": epoch,
            "best_validation_loss": best_validation_loss,
            "training_enabled": True,
            "human_review_required": False,
            "training_eligible_records": len(train_dialogues),
            "validation_records": len(validation_dialogues),
            "trainable_assistant_tokens": sum(sum(mask) for mask in train_masks),
            "optimizer_steps_this_epoch": optimizer.step_count - before,
            "seed": seed,
        }
        save_checkpoint(model, optimizer, destination, metadata=metadata)
        if improved:
            save_checkpoint(model, optimizer, best_path, metadata={**metadata, "best_checkpoint": True})
        history.append({
            "epoch": epoch,
            "train_loss": train_loss,
            "validation_loss": validation_loss,
            "best_validation_loss": best_validation_loss,
            "optimizer_step": optimizer.step_count,
            "batches": len(batch_history),
            "best": int(improved),
        })
    return history


__all__ = ["TRAINING_FORMAT", "train_private_dialogues"]

"""G0.8: separa memorización, transferencia a nuevos inicios y reglas reservadas."""
from __future__ import annotations

import argparse
import math
import statistics
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import train_step
from scripts.run_nova_g0_7_regularization import (
    RULE_INCREMENTS, SEQUENCE_LENGTH, VOCAB_SIZE, build_splits,
    oracle_accuracy, transition_set,
)

DEFAULT_SEEDS = (11, 29, 41)
DEFAULT_EPOCHS = 40
LEARNING_RATE = 0.01


def contextual_metrics(model: TransformerG0, sequences: list[list[int]]) -> dict[str, float | int]:
    """Mide solo objetivos con al menos dos tokens previos de contexto."""
    total_loss = 0.0
    correct = 0
    total = 0
    for sequence in sequences:
        logits = model.forward(sequence[:-1])[1:].astype(np.float64)
        targets = np.asarray(sequence[2:], dtype=np.int64)
        shifted = logits - np.max(logits, axis=-1, keepdims=True)
        log_probs = shifted - np.log(np.exp(shifted).sum(axis=-1, keepdims=True))
        total_loss += float(-log_probs[np.arange(len(targets)), targets].sum())
        correct += int(np.sum(np.argmax(logits, axis=-1) == targets))
        total += int(targets.size)
    if total == 0:
        raise ValueError("sequences no contiene objetivos contextuales")
    return {
        "contextual_loss": total_loss / total,
        "contextual_accuracy": correct / total,
        "tokens": total,
        "sequences": len(sequences),
    }


def run_fold(heldout_increment: int, seed: int, *, epochs: int = DEFAULT_EPOCHS) -> dict[str, Any]:
    """Entrena una única condición fija; held-out no interviene en decisiones."""
    train, validation, heldout = build_splits(heldout_increment)
    model = TransformerG0(
        TransformerConfig(
            vocab_size=VOCAB_SIZE, max_context=8, d_model=8,
            num_heads=2, num_layers=1, d_ff=12,
        ),
        seed=seed,
    )
    optimizer = Adam(learning_rate=LEARNING_RATE)
    target_mask = (False,) + (True,) * (SEQUENCE_LENGTH - 2)
    history: list[dict[str, float | int]] = []

    for epoch in range(1, epochs + 1):
        for sequence in train:
            train_step(
                model, optimizer, sequence,
                target_mask=target_mask, max_grad_norm=1.0,
            )
        train_metrics = contextual_metrics(model, train)
        validation_metrics = contextual_metrics(model, validation)
        history.append({
            "epoch": epoch,
            "train_loss": float(train_metrics["contextual_loss"]),
            "train_accuracy": float(train_metrics["contextual_accuracy"]),
            "validation_loss": float(validation_metrics["contextual_loss"]),
            "validation_accuracy": float(validation_metrics["contextual_accuracy"]),
        })

    # Las reglas reservadas se consultan una sola vez al terminar el entrenamiento.
    return {
        "heldout_increment": heldout_increment,
        "seed": seed,
        "epochs": epochs,
        "updates": optimizer.step_count,
        "train": contextual_metrics(model, train),
        "validation": contextual_metrics(model, validation),
        "heldout": contextual_metrics(model, heldout),
        "heldout_oracle_accuracy": oracle_accuracy(heldout),
        "train_heldout_transition_overlap": len(transition_set(train) & transition_set(heldout)),
        "history": history,
    }


def _mean_stdev(values: list[float]) -> dict[str, float]:
    return {
        "mean": float(statistics.mean(values)),
        "stdev": float(statistics.stdev(values)) if len(values) > 1 else 0.0,
    }


def build_report(
    seeds: tuple[int, ...] = DEFAULT_SEEDS,
    *,
    epochs: int = DEFAULT_EPOCHS,
    heldout_increments: tuple[int, ...] = RULE_INCREMENTS,
) -> dict[str, Any]:
    if not isinstance(seeds, tuple) or not seeds:
        raise ValueError("seeds debe ser una tupla no vacía")
    if any(isinstance(seed, bool) or not isinstance(seed, int) for seed in seeds):
        raise TypeError("cada seed debe ser int")
    if len(set(seeds)) != len(seeds):
        raise ValueError("seeds debe contener valores únicos")
    if isinstance(epochs, bool) or not isinstance(epochs, int):
        raise TypeError("epochs debe ser int")
    if epochs < 1:
        raise ValueError("epochs debe ser >= 1")
    if not isinstance(heldout_increments, tuple) or not heldout_increments:
        raise ValueError("heldout_increments debe ser una tupla no vacía")
    if any(
        isinstance(rule, bool) or not isinstance(rule, int) or rule not in RULE_INCREMENTS
        for rule in heldout_increments
    ):
        raise ValueError("cada regla reservada debe estar entre 1 y 7")
    if len(set(heldout_increments)) != len(heldout_increments):
        raise ValueError("heldout_increments debe contener reglas únicas")

    folds = []
    for heldout in heldout_increments:
        rows = [run_fold(heldout, seed, epochs=epochs) for seed in seeds]
        summary: dict[str, Any] = {}
        for split in ("train", "validation", "heldout"):
            for metric in ("contextual_loss", "contextual_accuracy"):
                summary[f"{split}.{metric}"] = _mean_stdev(
                    [float(row[split][metric]) for row in rows]
                )
        summary["updates"] = _mean_stdev([float(row["updates"]) for row in rows])
        summary["heldout_oracle_accuracy"] = _mean_stdev(
            [float(row["heldout_oracle_accuracy"]) for row in rows]
        )
        folds.append({
            "heldout_increment": heldout,
            "per_seed": rows,
            "summary": summary,
        })

    return {
        "experiment": "NOVA G0.8 capacity and representation diagnostic",
        "status": "completed",
        "data_notice": "Synthetic modular sequences only; this is not Spanish or natural-language evaluation.",
        "config": {
            "seeds": list(seeds),
            "epochs": epochs,
            "learning_rate": LEARNING_RATE,
            "vocab_size": VOCAB_SIZE,
            "sequence_length": SEQUENCE_LENGTH,
            "train_starts": list(range(6)),
            "validation_starts": [6, 7],
            "heldout_starts": list(range(VOCAB_SIZE)),
            "model": {"d_model": 8, "num_heads": 2, "num_layers": 1, "d_ff": 12},
            "conditions": ["single_fixed_baseline"],
        },
        "folds": folds,
        "methodology": [
            "Memorization control: train metrics evaluate the exact same fixed sequences used for updates.",
            "Known-rule transfer: validation uses disjoint start values for the same known increments.",
            "Rule transfer: each complete increment is excluded from train and validation, then evaluated once after training.",
            "Only contextual next-token targets with at least two preceding tokens are scored or supervised.",
            "The held-out set is never used for optimization, checkpoint selection, or hyperparameter choice.",
            "The arithmetic oracle is a deterministic reference ceiling, not a learned model.",
            "Train and held-out directed transitions must have zero overlap.",
            "Architecture, default configuration, production weights, and natural-language corpora are unchanged.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", default=",".join(map(str, DEFAULT_SEEDS)))
    parser.add_argument("--epochs", type=int, default=DEFAULT_EPOCHS)
    args = parser.parse_args()
    try:
        seeds = tuple(int(value.strip()) for value in args.seeds.split(",") if value.strip())
        report = build_report(seeds, epochs=args.epochs)
    except (TypeError, ValueError) as exc:
        parser.error(str(exc))

    print("NOVA G0.8 — DIAGNÓSTICO DE CAPACIDAD Y REPRESENTACIÓN")
    print("Datos modulares sintéticos; no miden comprensión del español.")
    print(f"Semillas: {seeds} | épocas: {args.epochs} | LR: {LEARNING_RATE}")
    print(f"{'REGLA':>5} {'TRAIN ACC':>11} {'VAL ACC':>10} {'VAL LOSS':>10} {'HELD-OUT':>10} {'ORÁCULO':>9}")
    for fold in report["folds"]:
        summary = fold["summary"]
        print(
            f"{fold['heldout_increment']:>5} "
            f"{summary['train.contextual_accuracy']['mean']:>10.2%} "
            f"{summary['validation.contextual_accuracy']['mean']:>9.2%} "
            f"{summary['validation.contextual_loss']['mean']:>10.4f} "
            f"{summary['heldout.contextual_accuracy']['mean']:>9.2%} "
            f"{summary['heldout_oracle_accuracy']['mean']:>8.2%}"
        )
        for row in fold["per_seed"]:
            if row["train_heldout_transition_overlap"] != 0:
                raise RuntimeError("se detectó solapamiento train/held-out")
    print("Memorización = exactitud sobre las mismas secuencias de entrenamiento.")
    print("Validación = nuevos inicios de reglas conocidas; held-out = regla completa no vista.")
    print("No modifica arquitectura predeterminada ni pesos de producción.")


if __name__ == "__main__":
    main()

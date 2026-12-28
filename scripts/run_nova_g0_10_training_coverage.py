"""G0.10: mide el efecto de la cobertura de inicios con presupuesto fijo."""
from __future__ import annotations

import argparse
import hashlib
import statistics
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import train_step
from scripts.run_nova_g0_7_regularization import RULE_INCREMENTS, SEQUENCE_LENGTH, VOCAB_SIZE
from scripts.run_nova_g0_8_representation_diagnostic import contextual_metrics

TRAIN_START_COUNTS = (2, 4, 6)
VALIDATION_STARTS = (6, 7)
DEFAULT_SEEDS = (11, 29, 41)
DEFAULT_EPOCHS = 12
LEARNING_RATE = 0.01
UPDATES_PER_EPOCH = 36
TARGET_MASK = (False, True, True, True)


def make_sequences(increment: int, starts: tuple[int, ...]) -> list[list[int]]:
    return [
        [(start + offset * increment) % VOCAB_SIZE for offset in range(SEQUENCE_LENGTH)]
        for start in starts
    ]


def _transition_set(sequences: list[list[int]]) -> set[tuple[int, int]]:
    return {
        (left, right)
        for sequence in sequences
        for left, right in zip(sequence, sequence[1:])
    }


def _fingerprint(sequences: list[list[int]]) -> str:
    payload = "|".join(",".join(map(str, row)) for row in sequences)
    return hashlib.sha256(payload.encode("ascii")).hexdigest()


def build_splits(
    heldout_increment: int, train_start_count: int
) -> tuple[list[list[int]], list[list[int]], list[list[int]]]:
    if isinstance(heldout_increment, bool) or not isinstance(heldout_increment, int):
        raise TypeError("heldout_increment debe ser int")
    if heldout_increment not in RULE_INCREMENTS:
        raise ValueError("heldout_increment debe estar entre 1 y 7")
    if isinstance(train_start_count, bool) or not isinstance(train_start_count, int):
        raise TypeError("train_start_count debe ser int")
    if train_start_count not in TRAIN_START_COUNTS:
        raise ValueError("train_start_count debe ser 2, 4 o 6")

    train: list[list[int]] = []
    validation: list[list[int]] = []
    for increment in RULE_INCREMENTS:
        if increment == heldout_increment:
            continue
        train.extend(make_sequences(increment, tuple(range(train_start_count))))
        validation.extend(make_sequences(increment, VALIDATION_STARTS))
    heldout = make_sequences(heldout_increment, tuple(range(VOCAB_SIZE)))

    if set(map(tuple, train)) & set(map(tuple, validation)):
        raise AssertionError("hay secuencias exactas compartidas entre train y validation")
    if _transition_set(train) & _transition_set(heldout):
        raise AssertionError("hay transiciones dirigidas compartidas entre train y held-out")
    return train, validation, heldout


def _fixed_budget_schedule(
    train_count: int, *, seed: int
) -> np.ndarray:
    """Crea exactamente 36 índices por época, equilibrando repeticiones."""
    indices = np.resize(np.arange(train_count, dtype=np.int64), UPDATES_PER_EPOCH)
    rng = np.random.default_rng(seed)
    rng.shuffle(indices)
    return indices


def run_fold(
    heldout_increment: int,
    seed: int,
    *,
    train_start_count: int,
    epochs: int = DEFAULT_EPOCHS,
) -> dict[str, Any]:
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed debe ser int")
    if isinstance(epochs, bool) or not isinstance(epochs, int) or epochs < 1:
        raise ValueError("epochs debe ser un entero >= 1")

    train, validation, heldout = build_splits(heldout_increment, train_start_count)
    model = TransformerG0(
        TransformerConfig(
            vocab_size=VOCAB_SIZE,
            max_context=8,
            d_model=8,
            num_heads=2,
            num_layers=1,
            d_ff=12,
        ),
        seed=seed,
    )
    optimizer = Adam(learning_rate=LEARNING_RATE)
    schedule_seed = seed + heldout_increment * 1009 + train_start_count * 31
    schedule = _fixed_budget_schedule(len(train), seed=schedule_seed)

    for _ in range(epochs):
        epoch_indices = schedule.copy()
        np.random.default_rng(schedule_seed + optimizer.step_count).shuffle(epoch_indices)
        for index in epoch_indices:
            train_step(
                model,
                optimizer,
                train[int(index)],
                target_mask=TARGET_MASK,
                max_grad_norm=1.0,
            )

    train_transitions = _transition_set(train)
    heldout_transitions = _transition_set(heldout)
    return {
        "heldout_increment": heldout_increment,
        "train_start_count": train_start_count,
        "seed": seed,
        "epochs": epochs,
        "updates": optimizer.step_count,
        "train": contextual_metrics(model, train),
        "validation": contextual_metrics(model, validation),
        "heldout": contextual_metrics(model, heldout),
        "train_sequence_count": len(train),
        "validation_sequence_count": len(validation),
        "heldout_sequence_count": len(heldout),
        "train_fingerprint": _fingerprint(train),
        "validation_fingerprint": _fingerprint(validation),
        "heldout_fingerprint": _fingerprint(heldout),
        "train_validation_exact_overlap": len(set(map(tuple, train)) & set(map(tuple, validation))),
        "train_heldout_transition_overlap": len(train_transitions & heldout_transitions),
    }


def _summary(values: list[float]) -> dict[str, float]:
    return {
        "mean": float(statistics.mean(values)),
        "stdev": float(statistics.stdev(values)) if len(values) > 1 else 0.0,
    }


def build_report(
    seeds: tuple[int, ...] = DEFAULT_SEEDS,
    *,
    epochs: int = DEFAULT_EPOCHS,
    heldout_increments: tuple[int, ...] = RULE_INCREMENTS,
    train_start_counts: tuple[int, ...] = TRAIN_START_COUNTS,
) -> dict[str, Any]:
    if not isinstance(seeds, tuple) or not seeds:
        raise ValueError("seeds debe ser una tupla no vacía")
    if any(isinstance(value, bool) or not isinstance(value, int) for value in seeds):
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
        isinstance(value, bool) or not isinstance(value, int) or value not in RULE_INCREMENTS
        for value in heldout_increments
    ):
        raise ValueError("cada regla reservada debe estar entre 1 y 7")
    if len(set(heldout_increments)) != len(heldout_increments):
        raise ValueError("heldout_increments debe contener reglas únicas")
    if not isinstance(train_start_counts, tuple) or not train_start_counts:
        raise ValueError("train_start_counts debe ser una tupla no vacía")
    if any(
        isinstance(value, bool) or not isinstance(value, int) or value not in TRAIN_START_COUNTS
        for value in train_start_counts
    ):
        raise ValueError("train_start_counts solo admite 2, 4 o 6")
    if len(set(train_start_counts)) != len(train_start_counts):
        raise ValueError("train_start_counts debe contener valores únicos")

    folds = []
    for rule in heldout_increments:
        conditions = []
        for coverage in train_start_counts:
            rows = [
                run_fold(rule, seed, train_start_count=coverage, epochs=epochs)
                for seed in seeds
            ]
            summary = {}
            for split in ("train", "validation", "heldout"):
                for metric in ("contextual_loss", "contextual_accuracy"):
                    summary[f"{split}.{metric}"] = _summary(
                        [float(row[split][metric]) for row in rows]
                    )
            summary["updates"] = _summary([float(row["updates"]) for row in rows])
            for row in rows:
                if row["updates"] != UPDATES_PER_EPOCH * epochs:
                    raise AssertionError("el presupuesto de actualizaciones no coincide")
                if row["train_validation_exact_overlap"] != 0:
                    raise AssertionError("se detectó solapamiento train/validation")
                if row["train_heldout_transition_overlap"] != 0:
                    raise AssertionError("se detectó solapamiento train/held-out")
            conditions.append({
                "train_start_count": coverage,
                "per_seed": rows,
                "summary": summary,
            })

        reference_validation = conditions[0]["per_seed"]
        reference_heldout = conditions[0]["per_seed"]
        for condition in conditions[1:]:
            for base, candidate in zip(reference_validation, condition["per_seed"]):
                if (
                    base["seed"] != candidate["seed"]
                    or base["validation_fingerprint"] != candidate["validation_fingerprint"]
                    or base["heldout_fingerprint"] != candidate["heldout_fingerprint"]
                    or base["updates"] != candidate["updates"]
                ):
                    raise AssertionError("las coberturas no comparten evaluación/presupuesto")
        folds.append({
            "heldout_increment": rule,
            "conditions": conditions,
        })

    return {
        "experiment": "NOVA G0.10 training-start coverage under fixed update budget",
        "status": "completed",
        "data_notice": "Synthetic modular sequences only; this is not Spanish or natural-language evaluation.",
        "config": {
            "seeds": list(seeds),
            "epochs": epochs,
            "learning_rate": LEARNING_RATE,
            "updates_per_epoch": UPDATES_PER_EPOCH,
            "total_updates_per_condition": UPDATES_PER_EPOCH * epochs,
            "train_start_counts": list(train_start_counts),
            "validation_starts": list(VALIDATION_STARTS),
            "sequence_length": SEQUENCE_LENGTH,
            "vocab_size": VOCAB_SIZE,
            "model": {"d_model": 8, "num_heads": 2, "num_layers": 1, "d_ff": 12},
        },
        "folds": folds,
        "methodology": [
            "Each fold excludes one complete modular increment from training and validation.",
            "Coverage conditions use 2, 4, or 6 distinct training starts per known rule.",
            "All conditions receive exactly 36 optimizer updates per epoch; smaller datasets repeat examples to match the budget.",
            "Validation always uses starts 6 and 7 for known rules; held-out evaluates all starts for the excluded rule.",
            "The validation and held-out fingerprints and optimizer update counts are identical across coverage conditions.",
            "Only targets with at least two preceding tokens are supervised and scored.",
            "Held-out rules are reported separately and never used for model or hyperparameter selection.",
            "Only synthetic fixtures are used; default model configuration, production weights, and natural-language corpora are unchanged.",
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

    print("NOVA G0.10 — COBERTURA DE ENTRENAMIENTO CON PRESUPUESTO FIJO")
    print("Datos modulares sintéticos; no miden comprensión del español.")
    print(
        f"Semillas: {seeds} | épocas: {args.epochs} | "
        f"actualizaciones por condición: {UPDATES_PER_EPOCH * args.epochs}"
    )
    print(f"{'REGLA':>5} {'INICIOS':>7} {'TRAIN':>10} {'VALIDACIÓN':>12} {'HELD-OUT':>10}")
    for fold in report["folds"]:
        for condition in fold["conditions"]:
            summary = condition["summary"]
            print(
                f"{fold['heldout_increment']:>5} "
                f"{condition['train_start_count']:>7} "
                f"{summary['train.contextual_accuracy']['mean']:>9.2%} "
                f"{summary['validation.contextual_accuracy']['mean']:>11.2%} "
                f"{summary['heldout.contextual_accuracy']['mean']:>9.2%}"
            )
    print("Mismo presupuesto de actualizaciones; los ejemplos se repiten cuando hay menos inicios.")
    print("La regla reservada no se usa para seleccionar condiciones.")


if __name__ == "__main__":
    main()

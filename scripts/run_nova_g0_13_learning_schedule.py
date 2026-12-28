"""G0.13: comparación controlada de tasa de aprendizaje constante frente a decay cosenoidal.

Usa exclusivamente el fixture modular sintético G0.11. Las composiciones permanecen
fuera del entrenamiento y se informan solo como evaluación secundaria.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova_g0.model import TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import train_step
from scripts.run_nova_g0_11_comprehensive_audit import (
    DEFAULT_EPOCHS,
    DEFAULT_MODEL_SIZES,
    DEFAULT_SEEDS,
    LEARNING_RATE,
    _composition_metrics,
    _config,
    _fingerprint,
    _free_run,
    _score,
    build_splits,
)

SCHEDULES = ("constant", "cosine_decay")
MIN_LR_RATIO = 0.1


def learning_rate_for_step(
    step: int, total_steps: int, *, base_lr: float = LEARNING_RATE,
    min_ratio: float = MIN_LR_RATIO,
) -> float:
    """Tasa cosenoidal reproducible; step es 1-based."""
    if isinstance(step, bool) or not isinstance(step, int):
        raise TypeError("step debe ser int")
    if isinstance(total_steps, bool) or not isinstance(total_steps, int):
        raise TypeError("total_steps debe ser int")
    if total_steps < 1 or not 1 <= step <= total_steps:
        raise ValueError("step debe estar entre 1 y total_steps")
    if isinstance(base_lr, bool) or not isinstance(base_lr, (int, float)):
        raise TypeError("base_lr debe ser numérico")
    if isinstance(min_ratio, bool) or not isinstance(min_ratio, (int, float)):
        raise TypeError("min_ratio debe ser numérico")
    if not math.isfinite(base_lr) or base_lr <= 0:
        raise ValueError("base_lr debe ser finito y > 0")
    if not math.isfinite(min_ratio) or not 0 < min_ratio <= 1:
        raise ValueError("min_ratio debe estar en (0, 1]")
    if total_steps == 1:
        return float(base_lr)
    progress = (step - 1) / (total_steps - 1)
    multiplier = min_ratio + (1.0 - min_ratio) * 0.5 * (
        1.0 + math.cos(math.pi * progress)
    )
    return float(base_lr * multiplier)


def run_condition(seed: int, size: int, epochs: int, schedule: str) -> dict[str, Any]:
    if schedule not in SCHEDULES:
        raise ValueError(f"schedule desconocido: {schedule}")
    train, validation, compositions = build_splits()
    total_updates = epochs * len(train)
    model = TransformerG0(_config(size), seed=seed)
    optimizer = Adam(learning_rate=LEARNING_RATE)
    learning_rates: list[float] = []
    started = time.perf_counter()
    for epoch in range(epochs):
        for sequence in train:
            next_step = optimizer.step_count + 1
            rate = (
                LEARNING_RATE if schedule == "constant"
                else learning_rate_for_step(next_step, total_updates)
            )
            optimizer.learning_rate = rate
            learning_rates.append(rate)
            train_step(model, optimizer, sequence, max_grad_norm=1.0)
    training_seconds = time.perf_counter() - started
    if optimizer.step_count != total_updates:
        raise AssertionError("presupuesto de actualizaciones incorrecto")
    finite = all(bool(np.all(np.isfinite(value))) for value in model.parameter_arrays().values())
    if not finite:
        raise FloatingPointError("parámetros no finitos")
    return {
        "seed": seed,
        "d_model": size,
        "schedule": schedule,
        "epochs": epochs,
        "parameter_count": model.parameter_count,
        "updates": optimizer.step_count,
        "learning_rate": {
            "initial": learning_rates[0],
            "final": learning_rates[-1],
            "minimum": min(learning_rates),
            "maximum": max(learning_rates),
        },
        "trained": {
            "train": _score(model, train),
            "validation": _score(model, validation),
            "composition": _composition_metrics(model, compositions),
            "free_run": _free_run(model, compositions),
        },
        "training_seconds": training_seconds,
        "parameters_finite": finite,
        "train_fingerprint": _fingerprint(train),
        "validation_fingerprint": _fingerprint(validation),
        "composition_fingerprint": _fingerprint(compositions),
    }


def _mean(values: list[float]) -> float:
    return float(statistics.mean(values))


def build_report(
    seeds: tuple[int, ...] = DEFAULT_SEEDS, *, epochs: int = DEFAULT_EPOCHS,
    model_sizes: tuple[int, ...] = DEFAULT_MODEL_SIZES,
) -> dict[str, Any]:
    if not isinstance(seeds, tuple) or not seeds or any(
        isinstance(value, bool) or not isinstance(value, int) for value in seeds
    ) or len(set(seeds)) != len(seeds):
        raise ValueError("seeds debe ser tupla no vacía de enteros únicos")
    if isinstance(epochs, bool) or not isinstance(epochs, int) or epochs < 1:
        raise ValueError("epochs debe ser entero >= 1")
    if not isinstance(model_sizes, tuple) or not model_sizes or len(set(model_sizes)) != len(model_sizes):
        raise ValueError("model_sizes debe ser tupla no vacía sin duplicados")
    for size in model_sizes:
        _config(size)

    train, validation, compositions = build_splits()
    runs: list[dict[str, Any]] = []
    summaries: list[dict[str, Any]] = []
    for size in model_sizes:
        paired = {
            schedule: [run_condition(seed, size, epochs, schedule) for seed in seeds]
            for schedule in SCHEDULES
        }
        expected_updates = epochs * len(train)
        all_rows = paired["constant"] + paired["cosine_decay"]
        if any(row["updates"] != expected_updates for row in all_rows):
            raise AssertionError("las condiciones no comparten presupuesto")
        for field, expected in (
            ("train_fingerprint", _fingerprint(train)),
            ("validation_fingerprint", _fingerprint(validation)),
            ("composition_fingerprint", _fingerprint(compositions)),
        ):
            if any(row[field] != expected for row in all_rows):
                raise AssertionError(f"split inconsistente: {field}")
        for seed in seeds:
            baseline = next(row for row in paired["constant"] if row["seed"] == seed)
            candidate = next(row for row in paired["cosine_decay"] if row["seed"] == seed)
            if baseline["parameter_count"] != candidate["parameter_count"]:
                raise AssertionError("capacidad distinta entre condiciones")
        condition_summaries = {}
        for schedule, rows in paired.items():
            condition_summaries[schedule] = {
                "train_accuracy": _mean([r["trained"]["train"]["accuracy"] for r in rows]),
                "validation_accuracy": _mean([r["trained"]["validation"]["accuracy"] for r in rows]),
                "validation_loss": _mean([r["trained"]["validation"]["loss"] for r in rows]),
                "composition_accuracy": _mean([r["trained"]["composition"]["accuracy"] for r in rows]),
                "free_run_token_accuracy": _mean([r["trained"]["free_run"]["token_accuracy"] for r in rows]),
                "free_run_exact_sequence_accuracy": _mean([r["trained"]["free_run"]["exact_sequence_accuracy"] for r in rows]),
            }
        # La selección potencial se basa solo en validation loss, nunca en composition.
        baseline_loss = condition_summaries["constant"]["validation_loss"]
        candidate_loss = condition_summaries["cosine_decay"]["validation_loss"]
        selected_by_validation = (
            "cosine_decay" if candidate_loss < baseline_loss else "constant"
        )
        summaries.append({
            "d_model": size,
            "parameter_count": all_rows[0]["parameter_count"],
            "conditions": condition_summaries,
            "validation_loss_delta_cosine_minus_constant": candidate_loss - baseline_loss,
            "selected_by_validation_loss": selected_by_validation,
            "composition_is_selection_signal": False,
        })
        runs.extend(all_rows)

    return {
        "experiment": "NOVA G0.13 controlled learning-rate schedule comparison",
        "status": "completed",
        "notice": (
            "Solo reglas modulares sintéticas. No mide comprensión del español. "
            "Composiciones reservadas no se entrenan ni se usan para seleccionar."
        ),
        "config": {
            "seeds": list(seeds),
            "epochs": epochs,
            "model_sizes": list(model_sizes),
            "schedules": list(SCHEDULES),
            "base_learning_rate": LEARNING_RATE,
            "cosine_minimum_ratio": MIN_LR_RATIO,
            "train_sequences": len(train),
            "validation_sequences": len(validation),
            "composition_sequences": len(compositions),
            "updates_per_condition": epochs * len(train),
            "same_initialization_per_seed_and_size": True,
            "same_order_and_examples": True,
        },
        "summaries": summaries,
        "runs": runs,
        "methodology": [
            "Baseline: Adam con learning rate constante 0.01.",
            "Candidato: decay cosenoidal desde 0.01 hasta 0.001.",
            "Ambas condiciones reinician pesos con la misma semilla y usan exactamente el mismo orden de ejemplos.",
            "Cada condición recibe el mismo número de actualizaciones y los mismos ejemplos.",
            "Train y validation son los splits elementales fijos de G0.11.",
            "Composición permanece reservada y solo se informa como evaluación secundaria.",
            "La selección exploratoria usa únicamente pérdida de validation.",
            "No se modifican arquitectura, corpus ni pesos de producción.",
        ],
        "interpretation_limits": [
            "Una mejora en reglas sintéticas no demuestra comprensión ni generación útil en español.",
            "Una única política de decay no agota el espacio de hiperparámetros.",
            "El resultado depende del fixture, semillas y presupuesto especificados.",
            "No promover pesos ni ajustar hiperparámetros con composición reservada.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", default=",".join(map(str, DEFAULT_SEEDS)))
    parser.add_argument("--epochs", type=int, default=DEFAULT_EPOCHS)
    parser.add_argument("--model-sizes", default=",".join(map(str, DEFAULT_MODEL_SIZES)))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        seeds = tuple(int(value.strip()) for value in args.seeds.split(",") if value.strip())
        sizes = tuple(int(value.strip()) for value in args.model_sizes.split(",") if value.strip())
        report = build_report(seeds, epochs=args.epochs, model_sizes=sizes)
    except (TypeError, ValueError) as exc:
        parser.error(str(exc))
    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if args.output.exists():
            raise FileExistsError(f"no se sobrescribe un informe existente: {args.output}")
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print("NOVA G0.13 — COMPARACIÓN DE ESTRATEGIAS DE APRENDIZAJE")
    print(report["notice"])
    print(f"Semillas={seeds} | épocas={args.epochs} | tamaños={sizes}")
    print("D_MODEL  SCHEDULE       TRAIN     VAL_ACC   VAL_LOSS     COMP   FREE_RUN")
    for item in report["summaries"]:
        for name in SCHEDULES:
            metric = item["conditions"][name]
            print(
                f'{item["d_model"]:>7}  {name:<13} '
                f'{metric["train_accuracy"]:>8.2%} '
                f'{metric["validation_accuracy"]:>9.2%} '
                f'{metric["validation_loss"]:>10.4f} '
                f'{metric["composition_accuracy"]:>8.2%} '
                f'{metric["free_run_token_accuracy"]:>8.2%}'
            )
        print("  Selección exploratoria solo por validation loss:", item["selected_by_validation_loss"])
    print("Se conservaron splits, semillas, parámetros y presupuesto idénticos.")
    if args.output:
        print("Informe JSON:", args.output)


if __name__ == "__main__":
    main()

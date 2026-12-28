"""G0.12: auditoría causal por intervenciones de componentes y contexto."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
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
    SEQUENCE_LENGTH,
    SWITCH_AFTER,
    TARGET_MASK,
    _composition_metrics,
    _config,
    _fingerprint,
    _score,
    build_splits,
    make_composition,
)


def _accuracy_for_context(model: TransformerG0, rows: list[list[int]], *, window: int | None) -> dict[str, Any]:
    correct = total = exact = 0
    per_sequence = []
    for row in rows:
        expected = row[SWITCH_AFTER + 1 :]
        predicted = []
        for target_index in range(SWITCH_AFTER + 1, len(row)):
            prefix = row[:target_index]
            if window is not None:
                prefix = prefix[-window:]
            logits = model.forward(prefix)[-1]
            predicted.append(int(np.argmax(logits)))
        matches = sum(a == b for a, b in zip(predicted, expected))
        correct += matches
        total += len(expected)
        exact += int(predicted == expected)
        per_sequence.append(matches / len(expected))
    return {
        "token_accuracy": correct / total,
        "exact_sequence_accuracy": exact / len(rows),
        "sequences": len(rows),
        "tokens": total,
        "mean_sequence_accuracy": statistics.mean(per_sequence),
    }


def _apply_intervention(model: TransformerG0, name: str) -> TransformerG0:
    candidate = copy.deepcopy(model)
    if name == "no_position":
        candidate.position_embedding[...] = 0.0
    elif name == "no_attention_output":
        for layer in candidate.layers:
            layer["wo"][...] = 0.0
            layer["bo"][...] = 0.0
    elif name == "no_mlp_output":
        for layer in candidate.layers:
            layer["w2"][...] = 0.0
            layer["b2"][...] = 0.0
    else:
        raise ValueError(f"intervención desconocida: {name}")
    return candidate


def _oracle_accuracy(rows: list[list[int]]) -> dict[str, Any]:
    correct = total = exact = 0
    for row in rows:
        expected = row[SWITCH_AFTER + 1 :]
        predicted = []
        first_increment = (row[1] - row[0]) % 8
        second_increment = (row[SWITCH_AFTER + 1] - row[SWITCH_AFTER]) % 8
        for transition in range(SWITCH_AFTER + 1, len(row)):
            increment = second_increment if transition > SWITCH_AFTER else first_increment
            predicted.append((row[transition - 1] + increment) % 8)
        matches = sum(a == b for a, b in zip(predicted, expected))
        correct += matches
        total += len(expected)
        exact += int(predicted == expected)
    return {
        "token_accuracy": correct / total,
        "exact_sequence_accuracy": exact / len(rows),
        "sequences": len(rows),
        "tokens": total,
    }


def run_condition(seed: int, size: int, epochs: int) -> dict[str, Any]:
    train, validation, compositions = build_splits()
    model = TransformerG0(_config(size), seed=seed)
    optimizer = Adam(learning_rate=LEARNING_RATE)
    started = time.perf_counter()
    for _ in range(epochs):
        for sequence in train:
            train_step(model, optimizer, sequence, target_mask=TARGET_MASK, max_grad_norm=1.0)
    training_seconds = time.perf_counter() - started

    base = {
        "train": _score(model, train),
        "validation": _score(model, validation),
        "composition": _composition_metrics(model, compositions),
        "composition_free_context": _accuracy_for_context(model, compositions, window=None),
        "composition_last_two_tokens": _accuracy_for_context(model, compositions, window=2),
    }
    interventions = {}
    for name in ("no_position", "no_attention_output", "no_mlp_output"):
        altered = _apply_intervention(model, name)
        interventions[name] = {
            "train": _score(altered, train)["accuracy"],
            "validation": _score(altered, validation)["accuracy"],
            "composition": _composition_metrics(altered, compositions)["accuracy"],
        }
    free_run = _accuracy_for_context(model, compositions, window=None)
    finite = all(bool(np.all(np.isfinite(array))) for array in model.parameter_arrays().values())
    if not finite:
        raise FloatingPointError("parámetros no finitos")
    return {
        "seed": seed,
        "d_model": size,
        "parameter_count": model.parameter_count,
        "epochs": epochs,
        "updates": optimizer.step_count,
        "base": base,
        "interventions": interventions,
        "free_run": free_run,
        "training_seconds": training_seconds,
        "parameters_finite": finite,
        "train_fingerprint": _fingerprint(train),
        "validation_fingerprint": _fingerprint(validation),
        "composition_fingerprint": _fingerprint(compositions),
    }


def build_report(
    seeds: tuple[int, ...] = DEFAULT_SEEDS,
    *,
    epochs: int = DEFAULT_EPOCHS,
    model_sizes: tuple[int, ...] = DEFAULT_MODEL_SIZES,
) -> dict[str, Any]:
    if not isinstance(seeds, tuple) or not seeds or any(
        isinstance(value, bool) or not isinstance(value, int) for value in seeds
    ) or len(set(seeds)) != len(seeds):
        raise ValueError("seeds debe ser una tupla no vacía de enteros únicos")
    if isinstance(epochs, bool) or not isinstance(epochs, int) or epochs < 1:
        raise ValueError("epochs debe ser un entero >= 1")
    if not isinstance(model_sizes, tuple) or not model_sizes or len(set(model_sizes)) != len(model_sizes):
        raise ValueError("model_sizes debe ser una tupla no vacía sin duplicados")
    for size in model_sizes:
        _config(size)

    train, validation, compositions = build_splits()
    if set(map(tuple, train)) & set(map(tuple, validation)):
        raise AssertionError("train y validation se solapan")
    if set(map(tuple, train)) & set(map(tuple, compositions)):
        raise AssertionError("train y composición se solapan")

    runs = []
    summaries = []
    for size in model_sizes:
        rows = [run_condition(seed, size, epochs) for seed in seeds]
        expected_updates = epochs * len(train)
        if any(row["updates"] != expected_updates for row in rows):
            raise AssertionError("el presupuesto de actualizaciones no coincide")
        if len({row["validation_fingerprint"] for row in rows}) != 1:
            raise AssertionError("validation cambió entre semillas")
        if len({row["composition_fingerprint"] for row in rows}) != 1:
            raise AssertionError("composición cambió entre semillas")

        metrics = {}
        for name in ("no_position", "no_attention_output", "no_mlp_output"):
            metrics[name] = {
                key: statistics.mean(run["interventions"][name][key] for run in rows)
                for key in ("train", "validation", "composition")
            }
        summaries.append({
            "d_model": size,
            "parameter_count": rows[0]["parameter_count"],
            "baseline_composition_accuracy": statistics.mean(
                run["base"]["composition"]["accuracy"] for run in rows
            ),
            "baseline_validation_accuracy": statistics.mean(
                run["base"]["validation"]["accuracy"] for run in rows
            ),
            "full_context_composition_accuracy": statistics.mean(
                run["base"]["composition_free_context"]["token_accuracy"] for run in rows
            ),
            "last_two_tokens_composition_accuracy": statistics.mean(
                run["base"]["composition_last_two_tokens"]["token_accuracy"] for run in rows
            ),
            "interventions": metrics,
        })
        runs.extend(rows)

    oracle = _oracle_accuracy(compositions)
    if oracle["token_accuracy"] != 1.0 or oracle["exact_sequence_accuracy"] != 1.0:
        raise AssertionError("el control algorítmico debe resolver todas las composiciones")
    return {
        "experiment": "NOVA G0.12 causal component and context intervention audit",
        "status": "completed",
        "notice": "Reglas modulares sintéticas; no mide comprensión del español ni valida un asistente conversacional.",
        "config": {
            "seeds": list(seeds),
            "epochs": epochs,
            "model_sizes": list(model_sizes),
            "learning_rate": LEARNING_RATE,
            "train_sequences": len(train),
            "validation_sequences": len(validation),
            "composition_sequences": len(compositions),
            "updates_per_condition": epochs * len(train),
            "context_window_ablation": 2,
            "interventions": ["no_position", "no_attention_output", "no_mlp_output"],
        },
        "oracle_control": oracle,
        "summaries": summaries,
        "runs": runs,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epochs", type=int, default=DEFAULT_EPOCHS)
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--model-sizes", type=int, nargs="+", default=list(DEFAULT_MODEL_SIZES))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = build_report(tuple(args.seeds), epochs=args.epochs, model_sizes=tuple(args.model_sizes))
    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if args.output.exists():
            raise FileExistsError(f"no se sobrescribe un informe existente: {args.output}")
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print("NOVA G0.12 — AUDITORÍA CAUSAL POR INTERVENCIONES")
    print(report["notice"])
    print("CONTROL ORÁCULO:", report["oracle_control"]["token_accuracy"], "token /", report["oracle_control"]["exact_sequence_accuracy"], "secuencia")
    print("D_MODEL  BASE_COMP  FULL_CTX  LAST_2  NO_POS  NO_ATTN  NO_MLP")
    for item in report["summaries"]:
        intervention = item["interventions"]
        print(
            f'{item["d_model"]:>7}  {item["baseline_composition_accuracy"]:>8.2%}  '
            f'{item["full_context_composition_accuracy"]:>7.2%}  '
            f'{item["last_two_tokens_composition_accuracy"]:>6.2%}  '
            f'{intervention["no_position"]["composition"]:>6.2%}  '
            f'{intervention["no_attention_output"]["composition"]:>7.2%}  '
            f'{intervention["no_mlp_output"]["composition"]:>6.2%}'
        )
    for run in report["runs"]:
        print(
            f'SEED {run["seed"]:>3} WIDTH {run["d_model"]:>2} '
            f'VAL {run["base"]["validation"]["accuracy"]:.2%} '
            f'COMP {run["base"]["composition"]["accuracy"]:.2%} '
            f'FULL {run["base"]["composition_free_context"]["token_accuracy"]:.2%} '
            f'LAST2 {run["base"]["composition_last_two_tokens"]["token_accuracy"]:.2%}'
        )
    if args.output:
        print("Informe JSON:", args.output)


if __name__ == "__main__":
    main()

"""G0.5: prueba leave-one-rule-out para generalizacion de reglas modulares."""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import evaluate_sequence_loss, train_sequence_steps

VOCAB_SIZE = 8
SEQUENCE_LENGTH = 7
RULE_INCREMENTS = tuple(range(1, VOCAB_SIZE))
DEFAULT_SEEDS = (11, 29, 41, 73, 101)


def make_sequences(increment: int, starts: range = range(VOCAB_SIZE)) -> list[list[int]]:
    return [
        [(start + offset * increment) % VOCAB_SIZE for offset in range(SEQUENCE_LENGTH)]
        for start in starts
    ]


def build_splits(heldout_increment: int) -> tuple[list[list[int]], list[list[int]]]:
    if isinstance(heldout_increment, bool) or heldout_increment not in RULE_INCREMENTS:
        raise ValueError("heldout_increment debe estar entre 1 y 7")
    train = [
        sequence
        for increment in RULE_INCREMENTS
        if increment != heldout_increment
        for sequence in make_sequences(increment)
    ]
    heldout = make_sequences(heldout_increment)
    return train, heldout


def contextual_accuracy(model: TransformerG0, sequences: list[list[int]]) -> float:
    correct = total = 0
    for sequence in sequences:
        predictions = np.argmax(model.forward(sequence[:-1]), axis=-1)
        targets = np.asarray(sequence[1:], dtype=np.int64)
        correct += int(np.sum(predictions[1:] == targets[1:]))
        total += int(targets[1:].size)
    return correct / total


def oracle_accuracy(sequences: list[list[int]]) -> float:
    correct = total = 0
    for sequence in sequences:
        increment = (sequence[1] - sequence[0]) % VOCAB_SIZE
        for position in range(2, len(sequence)):
            prediction = (sequence[position - 1] + increment) % VOCAB_SIZE
            correct += int(prediction == sequence[position])
            total += 1
    return correct / total


def transition_set(sequences: list[list[int]]) -> set[tuple[int, int]]:
    return {
        (left, right)
        for sequence in sequences
        for left, right in zip(sequence, sequence[1:])
    }


def run_condition(heldout_increment: int, seed: int, steps: int) -> dict[str, Any]:
    train, heldout = build_splits(heldout_increment)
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
    optimizer = Adam(learning_rate=0.01)
    train_sequence_steps(model, optimizer, train, steps=steps, max_grad_norm=1.0)
    train_transitions = transition_set(train)
    heldout_transitions = transition_set(heldout)
    return {
        "heldout_increment": heldout_increment,
        "seed": seed,
        "updates": optimizer.step_count,
        "train": {
            "loss": evaluate_sequence_loss(model, train),
            "contextual_accuracy": contextual_accuracy(model, train),
        },
        "heldout": {
            "loss": evaluate_sequence_loss(model, heldout),
            "contextual_accuracy": contextual_accuracy(model, heldout),
            "oracle_accuracy": oracle_accuracy(heldout),
        },
        "split_integrity": {
            "train_sequences": len(train),
            "heldout_sequences": len(heldout),
            "train_unique_transitions": len(train_transitions),
            "heldout_unique_transitions": len(heldout_transitions),
            "shared_transitions": len(train_transitions & heldout_transitions),
            "heldout_transitions_not_seen": len(heldout_transitions - train_transitions),
        },
    }


def mean_stdev(values: list[float]) -> tuple[float, float]:
    if len(values) == 1:
        return values[0], 0.0
    return statistics.mean(values), statistics.stdev(values)


def build_report(seeds: tuple[int, ...], steps: int) -> dict[str, Any]:
    if not seeds or any(isinstance(seed, bool) or not isinstance(seed, int) for seed in seeds):
        raise ValueError("seeds debe contener enteros y al menos uno")
    if len(set(seeds)) != len(seeds):
        raise ValueError("seeds debe contener valores únicos")
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 1:
        raise ValueError("steps debe ser un entero positivo")

    conditions = []
    for heldout_increment in RULE_INCREMENTS:
        rows = [
            run_condition(heldout_increment, seed, steps)
            for seed in seeds
        ]
        summary: dict[str, dict[str, float]] = {}
        for split, metrics in (
            ("train", ("loss", "contextual_accuracy")),
            ("heldout", ("loss", "contextual_accuracy", "oracle_accuracy")),
        ):
            for metric in metrics:
                mean, stdev = mean_stdev([float(row[split][metric]) for row in rows])
                summary[f"{split}.{metric}"] = {"mean": mean, "stdev": stdev}
        conditions.append({
            "heldout_increment": heldout_increment,
            "per_seed": rows,
            "summary": summary,
        })

    return {
        "experiment": "NOVA G0.5 leave-one-rule-out generalization",
        "status": "completed",
        "data_notice": "Synthetic modular sequences only; not Spanish or natural-language evaluation.",
        "config": {
            "vocab_size": VOCAB_SIZE,
            "sequence_length": SEQUENCE_LENGTH,
            "rule_increments": list(RULE_INCREMENTS),
            "starts_per_increment": list(range(VOCAB_SIZE)),
            "heldout_protocol": "One complete increment is excluded from training; all starts for that increment are held out.",
            "seeds": list(seeds),
            "updates_per_seed_and_heldout_rule": steps,
            "learning_rate": 0.01,
            "model": {"d_model": 8, "num_heads": 2, "num_layers": 1, "d_ff": 12},
        },
        "conditions": conditions,
        "methodology": [
            "Each of the seven modular increments is held out once.",
            "Training uses all eight starts for each of the other six increments.",
            "Held-out sequences and directed transitions are audited for overlap.",
            "Contextual accuracy excludes the first next-token target because one token cannot identify the increment.",
            "The oracle is an explicit arithmetic control, not a neural model.",
            "The default Transformer architecture is unchanged; this experiment does not train production weights.",
            "Results do not measure Spanish understanding or conversational ability.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=240)
    parser.add_argument("--seeds", default="11,29,41,73,101")
    parser.add_argument("--json-output", type=Path, default=None)
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps debe ser positivo")
    try:
        seeds = tuple(int(item.strip()) for item in args.seeds.split(",") if item.strip())
    except ValueError:
        parser.error("--seeds debe contener enteros separados por comas")
    if not seeds or len(set(seeds)) != len(seeds):
        parser.error("--seeds debe contener semillas únicas")

    report = build_report(seeds, args.steps)
    print("NOVA G0.5 — GENERALIZACION LEAVE-ONE-RULE-OUT")
    print("Datos modulares sinteticos; no miden comprension del lenguaje.")
    print(f"Semillas: {', '.join(map(str, seeds))} | actualizaciones por condicion: {args.steps}")
    print("Cada fila excluye por completo una regla del entrenamiento.\n")
    print(f"{'REGLA RESERVADA':<18} {'TRAIN ACC':>12} {'HELD-OUT ACC':>14} {'ORACULO':>12} {'SOLAPAMIENTO':>14}")
    for condition in report["conditions"]:
        summary = condition["summary"]
        overlap = condition["per_seed"][0]["split_integrity"]["shared_transitions"]
        print(
            f"{condition['heldout_increment']:<18} "
            f"{summary['train.contextual_accuracy']['mean']:>11.2%} "
            f"{summary['heldout.contextual_accuracy']['mean']:>13.2%} "
            f"{summary['heldout.oracle_accuracy']['mean']:>11.2%} "
            f"{overlap:>14}"
        )
    print("\nEl oraculo es un control algoritmico, no una red neuronal.")
    print("El experimento mide generalizacion modular; no modifica la arquitectura predeterminada.")
    if args.json_output is not None:
        destination = args.json_output.expanduser()
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        print(f"Informe JSON guardado en: {destination}")


if __name__ == "__main__":
    main()

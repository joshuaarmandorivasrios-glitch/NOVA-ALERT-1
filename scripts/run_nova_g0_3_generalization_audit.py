"""Auditoria G0.3: separa transferencia a secuencias nuevas y extrapolacion de reglas.

Todos los datos son secuencias modulares sinteticas; no son lenguaje natural.
No cambia la arquitectura ni usa corpus externos o conversaciones privadas.
"""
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
DEFAULT_SEEDS = (11, 29, 41, 73, 101)


def make_sequences(increments: tuple[int, ...], starts: range) -> list[list[int]]:
    """Genera secuencias en orden estable."""
    return [
        [(start + offset * increment) % VOCAB_SIZE for offset in range(SEQUENCE_LENGTH)]
        for increment in increments
        for start in starts
    ]


def contextual_accuracy(model: TransformerG0, sequences: list[list[int]]) -> float:
    """Exactitud desde el tercer token: ya hay dos IDs para inferir el incremento."""
    correct = total = 0
    for sequence in sequences:
        logits = model.forward(sequence[:-1])
        predictions = np.argmax(logits, axis=-1)
        targets = np.asarray(sequence[1:], dtype=np.int64)
        correct += int(np.sum(predictions[1:] == targets[1:]))
        total += int(targets[1:].size)
    return correct / total


def oracle_accuracy(sequences: list[list[int]]) -> float:
    """Control algorítmico transparente; no es un modelo neuronal."""
    correct = total = 0
    for sequence in sequences:
        increment = (sequence[1] - sequence[0]) % VOCAB_SIZE
        for position in range(2, len(sequence)):
            prediction = (sequence[position - 1] + increment) % VOCAB_SIZE
            correct += int(prediction == sequence[position])
            total += 1
    return correct / total


def transition_set(sequences: list[list[int]]) -> set[tuple[int, int]]:
    return {(left, right) for seq in sequences for left, right in zip(seq, seq[1:])}


def overlap_audit(train: list[list[int]], test: list[list[int]]) -> dict[str, int]:
    train_edges, test_edges = transition_set(train), transition_set(test)
    shared = train_edges & test_edges
    return {
        "train_unique_transitions": len(train_edges),
        "test_unique_transitions": len(test_edges),
        "shared_transitions": len(shared),
        "test_transitions_not_seen": len(test_edges - train_edges),
    }


def mean_std(values: list[float]) -> tuple[float, float]:
    if len(values) == 1:
        return values[0], 0.0
    return statistics.mean(values), statistics.stdev(values)


def run_seed(seed: int, steps: int) -> dict[str, Any]:
    train = make_sequences((1, 2), range(6))
    known_rule_unseen_starts = make_sequences((1, 2), range(6, 8))
    unseen_rule = make_sequences((3,), range(8))

    model = TransformerG0(
        TransformerConfig(
            vocab_size=VOCAB_SIZE, max_context=8, d_model=8,
            num_heads=2, num_layers=1, d_ff=12,
        ),
        seed=seed,
    )
    optimizer = Adam(learning_rate=0.01)
    train_sequence_steps(model, optimizer, train, steps=steps, max_grad_norm=1.0)

    datasets = {
        "train": train,
        "known_rule_unseen_starts": known_rule_unseen_starts,
        "unseen_rule": unseen_rule,
    }
    metrics: dict[str, Any] = {"seed": seed, "updates": optimizer.step_count}
    for name, sequences in datasets.items():
        metrics[name] = {
            "loss": evaluate_sequence_loss(model, sequences),
            "contextual_accuracy": contextual_accuracy(model, sequences),
            "oracle_accuracy": oracle_accuracy(sequences),
        }
    return metrics


def build_report(seeds: tuple[int, ...], steps: int) -> dict[str, Any]:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds debe contener enteros únicos y al menos uno")
    if steps < 1:
        raise ValueError("steps debe ser positivo")

    train = make_sequences((1, 2), range(6))
    known = make_sequences((1, 2), range(6, 8))
    unseen = make_sequences((3,), range(8))
    results = [run_seed(seed, steps) for seed in seeds]

    summaries: dict[str, dict[str, float]] = {}
    for split in ("train", "known_rule_unseen_starts", "unseen_rule"):
        for metric in ("loss", "contextual_accuracy", "oracle_accuracy"):
            values = [float(row[split][metric]) for row in results]
            average, spread = mean_std(values)
            summaries[f"{split}.{metric}"] = {"mean": average, "stdev": spread}

    return {
        "experiment": "NOVA G0.3 generalization audit",
        "status": "completed",
        "data_notice": "Synthetic modular sequences only; not natural-language evaluation.",
        "config": {
            "vocab_size": VOCAB_SIZE,
            "sequence_length": SEQUENCE_LENGTH,
            "train_increments": [1, 2],
            "train_starts": list(range(6)),
            "known_rule_unseen_starts": [6, 7],
            "unseen_increment": 3,
            "seeds": list(seeds),
            "updates_per_seed": steps,
            "learning_rate": 0.01,
            "model": {"d_model": 8, "num_heads": 2, "num_layers": 1, "d_ff": 12},
        },
        "split_integrity": {
            "train_vs_known_rule_unseen_starts": {
                "sequence_count_train": len(train),
                "sequence_count_test": len(known),
                **overlap_audit(train, known),
                "interpretation": "Same increments; reserved starts. Shared transitions are explicitly reported.",
            },
            "train_vs_unseen_rule": {
                "sequence_count_train": len(train),
                "sequence_count_test": len(unseen),
                **overlap_audit(train, unseen),
                "interpretation": "Increment 3 is absent from training; this is rule extrapolation.",
            },
        },
        "per_seed": results,
        "summary_mean_stdev": summaries,
        "methodology": [
            "Contextual accuracy excludes the first next-token target because one ID cannot identify the increment.",
            "Oracle is an explicit algorithmic upper-control, not a learned baseline.",
            "The 12.5% uniform next-token reference is not a trained comparator.",
            "Seed variation measures initialization sensitivity, not language ability.",
            "No model architecture or training implementation is modified by this audit.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=240)
    parser.add_argument("--seeds", type=str, default="11,29,41,73,101")
    parser.add_argument("--json-output", type=Path, default=None)
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps debe ser positivo")
    try:
        seeds = tuple(int(value.strip()) for value in args.seeds.split(",") if value.strip())
    except ValueError:
        parser.error("--seeds debe contener enteros separados por comas")
    if not seeds or len(set(seeds)) != len(seeds):
        parser.error("--seeds debe contener semillas únicas")

    report = build_report(seeds, args.steps)
    print("NOVA G0.3 — AUDITORIA DE GENERALIZACION")
    print("Datos modulares sinteticos; no miden comprension del lenguaje.")
    print("Semillas: {} | actualizaciones por semilla: {}".format(", ".join(map(str, seeds)), args.steps))
    print()
    print("{:<30} {:>12} {:>12} {:>12}".format("CONJUNTO", "LOSS", "G0 CONTEXTO", "ORACULO"))
    for split, label in (
        ("train", "Entrenamiento"),
        ("known_rule_unseen_starts", "Regla vista / inicios nuevos"),
        ("unseen_rule", "Regla nueva"),
    ):
        values = report["summary_mean_stdev"]
        loss = values[f"{split}.loss"]["mean"]
        accuracy = values[f"{split}.contextual_accuracy"]["mean"]
        oracle = values[f"{split}.oracle_accuracy"]["mean"]
        print("{:<30} {:>12.5f} {:>11.2%} {:>11.2%}".format(label, loss, accuracy, oracle))
    print()
    for label, key in (
        ("Regla vista / inicios nuevos", "train_vs_known_rule_unseen_starts"),
        ("Regla nueva", "train_vs_unseen_rule"),
    ):
        audit = report["split_integrity"][key]
        print("{}: {} transiciones únicas en prueba; {} compartidas con train; {} no vistas.".format(
            label, audit["test_unique_transitions"], audit["shared_transitions"],
            audit["test_transitions_not_seen"],
        ))
    print()
    print("El oraculo es un control algoritmico, no una red neuronal.")
    print("La extrapolacion de reglas y la transferencia a secuencias nuevas son tareas distintas.")

    if args.json_output is not None:
        destination = args.json_output.expanduser()
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        print("Informe JSON guardado en: {}".format(destination))


if __name__ == "__main__":
    main()

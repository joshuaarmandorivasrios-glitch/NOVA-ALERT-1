"""Barrido multi-semilla de la generalizacion separada de Nova G0.

Compara transferencia a inicios reservados con extrapolacion a una regla nueva.
Los datos son secuencias modulares sinteticas, no lenguaje natural.
"""
from __future__ import annotations

import argparse
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import evaluate_sequence_loss, train_sequence_steps


def make_sequences(increments: tuple[int, ...], starts: range, *, vocab_size: int = 8, length: int = 7) -> list[list[int]]:
    return [
        [(start + offset * increment) % vocab_size for offset in range(length)]
        for increment in increments
        for start in starts
    ]


def contextual_accuracy(model: TransformerG0, sequences: list[list[int]]) -> float:
    correct = total = 0
    for sequence in sequences:
        predictions = np.argmax(model.forward(sequence[:-1]), axis=-1)
        targets = np.asarray(sequence[1:], dtype=np.int64)
        correct += int(np.sum(predictions[1:] == targets[1:]))
        total += int(targets[1:].size)
    return correct / total


def oracle_accuracy(sequences: list[list[int]], vocab_size: int = 8) -> float:
    correct = total = 0
    for sequence in sequences:
        delta = (sequence[1] - sequence[0]) % vocab_size
        for position in range(2, len(sequence)):
            prediction = (sequence[position - 1] + delta) % vocab_size
            correct += int(prediction == sequence[position])
            total += 1
    return correct / total


def run_seed(seed: int, steps: int) -> dict[str, float | int]:
    train = make_sequences((1, 2), range(6))
    known_rule = make_sequences((1, 2), range(6, 8))
    new_rule = make_sequences((3,), range(8))
    model = TransformerG0(
        TransformerConfig(
            vocab_size=8, max_context=8, d_model=8,
            num_heads=2, num_layers=1, d_ff=12,
        ),
        seed=seed,
    )
    optimizer = Adam(learning_rate=0.01)
    train_sequence_steps(model, optimizer, train, steps=steps, max_grad_norm=1.0)
    datasets = (train, known_rule, new_rule)
    result: dict[str, float | int] = {"seed": seed, "updates": optimizer.step_count}
    for key, sequences in zip(("train", "known_rule", "new_rule"), datasets):
        result[key + "_loss"] = evaluate_sequence_loss(model, sequences)
        result[key + "_accuracy"] = contextual_accuracy(model, sequences)
        result[key + "_oracle"] = oracle_accuracy(sequences)
    return result


def mean_std(values: list[float]) -> tuple[float, float]:
    if len(values) == 1:
        return values[0], 0.0
    return statistics.mean(values), statistics.stdev(values)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=240)
    parser.add_argument("--seeds", type=str, default="11,29,41,73,101")
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps debe ser positivo")
    try:
        seeds = [int(value.strip()) for value in args.seeds.split(",") if value.strip()]
    except ValueError:
        parser.error("--seeds debe contener enteros separados por comas")
    if not seeds or len(set(seeds)) != len(seeds):
        parser.error("--seeds debe contener semillas únicas")

    results = [run_seed(seed, args.steps) for seed in seeds]
    print("NOVA G0 — BARRIDO MULTI-SEMILLA DE GENERALIZACION SEPARADA")
    print("Datos modulares sinteticos de 8 IDs; no son lenguaje natural.")
    print("Semillas: {} | actualizaciones por semilla: {}".format(", ".join(map(str, seeds)), args.steps))
    print()
    print("SEMILLA  TRAIN ACC  REGLA VISTA  REGLA NUEVA  LOSS NUEVA")
    for row in results:
        print("{:>6}  {:>9.2%}  {:>11.2%}  {:>11.2%}  {:>10.5f}".format(
            row["seed"], row["train_accuracy"], row["known_rule_accuracy"],
            row["new_rule_accuracy"], row["new_rule_loss"],
        ))
    print()
    print("MEDIA ± DESVIACION ESTANDAR")
    for label, key in (
        ("Entrenamiento contextual", "train_accuracy"),
        ("Transferencia regla vista", "known_rule_accuracy"),
        ("Extrapolacion regla nueva", "new_rule_accuracy"),
        ("Perdida regla nueva", "new_rule_loss"),
    ):
        avg, spread = mean_std([float(row[key]) for row in results])
        if "Perdida" in label:
            print("{:<30} {:>9.5f} ± {:.5f}".format(label, avg, spread))
        else:
            print("{:<30} {:>8.2%} ± {:.2%}".format(label, avg, spread))
    print()
    print("CONTROL: oraculo algoritmico")
    for label, key in (
        ("Entrenamiento", "train_oracle"),
        ("Regla vista", "known_rule_oracle"),
        ("Regla nueva", "new_rule_oracle"),
    ):
        avg, spread = mean_std([float(row[key]) for row in results])
        print("{:<30} {:>8.2%} ± {:.2%}".format(label, avg, spread))
    print()
    print("Las semillas miden sensibilidad a inicializacion, no capacidad linguistica.")
    print("La prueba de regla vista reserva inicios, no IDs/transiciones independientes.")


if __name__ == "__main__":
    main()

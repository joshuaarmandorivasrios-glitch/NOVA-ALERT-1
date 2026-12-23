"""Barrido multi-semilla para diagnosticar generalizacion modular de G0.

No usa lenguaje natural. El incremento 3 queda fuera del entrenamiento.
Los resultados describen solo este microbenchmark artificial.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import evaluate_sequence_loss, train_sequence_steps


def make_sequences(increment: int, *, vocab_size: int = 8, length: int = 7) -> list[list[int]]:
    return [
        [(start + offset * increment) % vocab_size for offset in range(length)]
        for start in range(vocab_size)
    ]


def accuracy(model: TransformerG0, sequences: list[list[int]]) -> float:
    correct = total = 0
    for sequence in sequences:
        logits = model.forward(sequence[:-1])
        predictions = np.argmax(logits, axis=-1)
        targets = np.asarray(sequence[1:], dtype=np.int64)
        correct += int(np.sum(predictions == targets))
        total += int(targets.size)
    return correct / total


def run_seed(seed: int, steps: int) -> dict[str, float | int]:
    train = make_sequences(1) + make_sequences(2)
    held_out = make_sequences(3)
    model = TransformerG0(
        TransformerConfig(
            vocab_size=8, max_context=8, d_model=8,
            num_heads=2, num_layers=1, d_ff=12,
        ),
        seed=seed,
    )
    optimizer = Adam(learning_rate=0.01)
    before_train_loss = evaluate_sequence_loss(model, train)
    before_test_loss = evaluate_sequence_loss(model, held_out)
    before_train_acc = accuracy(model, train)
    before_test_acc = accuracy(model, held_out)

    train_sequence_steps(model, optimizer, train, steps=steps, max_grad_norm=1.0)

    return {
        "seed": seed,
        "train_loss_before": before_train_loss,
        "train_loss_after": evaluate_sequence_loss(model, train),
        "test_loss_before": before_test_loss,
        "test_loss_after": evaluate_sequence_loss(model, held_out),
        "train_acc_before": before_train_acc,
        "train_acc_after": accuracy(model, train),
        "test_acc_before": before_test_acc,
        "test_acc_after": accuracy(model, held_out),
        "updates": optimizer.step_count,
    }


def mean_std(rows: list[dict[str, float | int]], key: str) -> tuple[float, float]:
    values = np.asarray([float(row[key]) for row in rows], dtype=np.float64)
    return float(np.mean(values)), float(np.std(values))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=240, help="actualizaciones por semilla (default: 240)")
    parser.add_argument(
        "--seeds", type=int, nargs="+", default=[11, 29, 41, 73, 101],
        help="semillas reproducibles (default: 11 29 41 73 101)",
    )
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps debe ser positivo")
    if not args.seeds or len(set(args.seeds)) != len(args.seeds):
        parser.error("--seeds debe contener semillas únicas")

    rows = [run_seed(seed, args.steps) for seed in args.seeds]
    print("NOVA G0 — BARRIDO DE GENERALIZACION MULTI-SEMILLA")
    print("Tarea artificial: incrementos 1 y 2 para entrenamiento; incremento 3 reservado.")
    print("Vocabulario: 8 IDs | secuencias: 16 entrenamiento + 8 evaluación")
    print("Pasos por semilla: {} | semillas: {}".format(args.steps, ", ".join(map(str, args.seeds))))
    print("Referencia de exactitud aleatoria uniforme: 12.50% (no es un modelo de comparación entrenado).")
    print()
    print("SEMILLA  ACC. TRAIN  ACC. RESERVA  LOSS TRAIN  LOSS RESERVA")
    for row in rows:
        print("{:<7}  {:>9.2%}  {:>12.2%}  {:>10.4f}  {:>12.4f}".format(
            row["seed"], row["train_acc_after"], row["test_acc_after"],
            row["train_loss_after"], row["test_loss_after"],
        ))
    print()
    print("PROMEDIO ± DESVIACIÓN ESTÁNDAR ENTRE SEMILLAS")
    for label, key in (
        ("Exactitud entrenamiento", "train_acc_after"),
        ("Exactitud reservada", "test_acc_after"),
        ("Pérdida entrenamiento", "train_loss_after"),
        ("Pérdida reservada", "test_loss_after"),
    ):
        mean, std = mean_std(rows, key)
        if "Exactitud" in label:
            print("{}: {:.2%} ± {:.2%}".format(label, mean, std))
        else:
            print("{}: {:.5f} ± {:.5f}".format(label, mean, std))
    print()
    print("Nota: el primer token de cada secuencia no identifica por sí solo el incremento.")
    print("El entrenamiento contiene dos continuaciones posibles para cada inicio; la reserva exige")
    print("extrapolar una tercera regla modular. No es una prueba de comprensión del lenguaje.")
    print("Una media baja o variable indica que este modelo/protocolo aún no demuestra generalización.")


if __name__ == "__main__":
    main()

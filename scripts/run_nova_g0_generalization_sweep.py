"""Barrido multi-semilla del experimento de generalizacion sintetica de G0.

Usa incrementos modulares 1 y 2 para entrenamiento y reserva el incremento 3.
Los datos son artificiales: este diagnostico no mide comprension del lenguaje.
"""

from __future__ import annotations

import argparse
import statistics
import sys
from pathlib import Path

import numpy as np

# Permite ejecutar el archivo directamente desde scripts/ en Termux y CI.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import evaluate_sequence_loss, train_sequence_steps


def make_sequences(increment: int, *, vocab_size: int = 8, length: int = 7) -> list[list[int]]:
    """Crea recorridos modulares con todos los puntos de inicio."""
    return [
        [(start + offset * increment) % vocab_size for offset in range(length)]
        for start in range(vocab_size)
    ]


def next_token_accuracy(model: TransformerG0, sequences: list[list[int]]) -> float:
    """Calcula exactitud next-token agregada por token."""
    correct = 0
    total = 0
    for sequence in sequences:
        logits = model.forward(sequence[:-1])
        predictions = np.argmax(logits, axis=-1)
        targets = np.asarray(sequence[1:], dtype=np.int64)
        correct += int(np.sum(predictions == targets))
        total += int(targets.size)
    return correct / total


def run_seed(seed: int, steps: int) -> dict[str, float | int]:
    """Entrena una inicializacion y devuelve metricas antes/despues."""
    train_sequences = make_sequences(1) + make_sequences(2)
    held_out_sequences = make_sequences(3)

    model = TransformerG0(
        TransformerConfig(
            vocab_size=8,
            max_context=8,
            d_model=8,
            num_heads=2,
            num_layers=1,
            d_ff=12,
        ),
        seed=seed,
    )
    optimizer = Adam(learning_rate=0.01)

    train_loss_before = evaluate_sequence_loss(model, train_sequences)
    held_loss_before = evaluate_sequence_loss(model, held_out_sequences)
    train_acc_before = next_token_accuracy(model, train_sequences)
    held_acc_before = next_token_accuracy(model, held_out_sequences)

    history = train_sequence_steps(
        model, optimizer, train_sequences, steps=steps, max_grad_norm=1.0,
    )

    return {
        "seed": seed,
        "updates": len(history),
        "train_loss_before": train_loss_before,
        "train_loss_after": evaluate_sequence_loss(model, train_sequences),
        "held_loss_before": held_loss_before,
        "held_loss_after": evaluate_sequence_loss(model, held_out_sequences),
        "train_acc_before": train_acc_before,
        "train_acc_after": next_token_accuracy(model, train_sequences),
        "held_acc_before": held_acc_before,
        "held_acc_after": next_token_accuracy(model, held_out_sequences),
    }


def mean_std(values: list[float]) -> tuple[float, float]:
    """Media y desviacion estandar muestral (0 para una sola semilla)."""
    if len(values) == 1:
        return values[0], 0.0
    return statistics.mean(values), statistics.stdev(values)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=240, help="actualizaciones por semilla (default: 240)")
    parser.add_argument(
        "--seeds",
        type=str,
        default="11,29,41,73,101",
        help="lista de semillas separadas por comas (default: 11,29,41,73,101)",
    )
    args = parser.parse_args()

    if args.steps < 1:
        parser.error("--steps debe ser un entero positivo")
    try:
        seeds = [int(item.strip()) for item in args.seeds.split(",") if item.strip()]
    except ValueError:
        parser.error("--seeds debe contener enteros separados por comas")
    if not seeds or len(set(seeds)) != len(seeds):
        parser.error("--seeds debe contener al menos una semilla y no repetir valores")

    results = [run_seed(seed, args.steps) for seed in seeds]

    print("NOVA G0 — BARRIDO MULTI-SEMILLA DE GENERALIZACION")
    print("Datos: secuencias modulares sinteticas de 8 IDs; no son lenguaje natural.")
    print("Entrenamiento: incrementos 1 y 2 (16 secuencias).")
    print("Evaluacion reservada: incremento 3 (8 secuencias), nunca actualizado.")
    print("Semillas: {}".format(", ".join(map(str, seeds))))
    print("Actualizaciones Adam por semilla: {}".format(args.steps))
    print("Referencia uniforme teorica de exactitud: 12.50% (1 de 8 IDs).")
    print()
    print("SEMILLA  LOSS TRAIN  LOSS RESERVA  ACC TRAIN  ACC RESERVA")
    for row in results:
        print(
            "{:>6}  {:>10.6f}  {:>12.6f}  {:>9.2%}  {:>12.2%}".format(
                row["seed"], row["train_loss_after"], row["held_loss_after"],
                row["train_acc_after"], row["held_acc_after"],
            )
        )

    print()
    print("RESUMEN DESPUES DEL ENTRENAMIENTO (media ± desviacion estandar)")
    metrics = [
        ("Perdida entrenamiento", "train_loss_after"),
        ("Perdida reservada", "held_loss_after"),
        ("Exactitud entrenamiento", "train_acc_after"),
        ("Exactitud reservada", "held_acc_after"),
    ]
    for label, key in metrics:
        avg, spread = mean_std([float(row[key]) for row in results])
        if "Exactitud" in label:
            print("{:<25} {:>7.2%} ± {:.2%}".format(label, avg, spread))
        else:
            print("{:<25} {:>9.6f} ± {:.6f}".format(label, avg, spread))

    print()
    print("NOTA METODOLOGICA")
    print("- La exactitud uniforme de 12.50% es una referencia matematica, no un modelo comparador entrenado.")
    print("- El primer token por si solo no identifica si la secuencia sigue incremento 1 o 2.")
    print("- El incremento 3 exige extrapolar una regla no vista durante el entrenamiento.")
    print("- Varias semillas ayudan a detectar sensibilidad a la inicializacion; no prueban capacidad linguistica.")


if __name__ == "__main__":
    main()

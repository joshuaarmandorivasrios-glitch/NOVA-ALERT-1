"""Prueba separada de generalizacion a nuevos inicios y nuevas reglas.

Los datos son secuencias modulares sinteticas, no lenguaje natural. La prueba
distingue transferir incrementos ya vistos a estados iniciales reservados de
extrapolar un incremento que nunca se uso durante el entrenamiento.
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


def make_sequences(
    increments: tuple[int, ...],
    starts: range,
    *,
    vocab_size: int = 8,
    length: int = 7,
) -> list[list[int]]:
    return [
        [(start + offset * increment) % vocab_size for offset in range(length)]
        for increment in increments
        for start in starts
    ]


def contextual_accuracy(model: TransformerG0, sequences: list[list[int]]) -> float:
    """Mide objetivos desde el tercero, cuando ya hay dos IDs de contexto."""
    correct = 0
    total = 0
    for sequence in sequences:
        logits = model.forward(sequence[:-1])
        predictions = np.argmax(logits, axis=-1)
        targets = np.asarray(sequence[1:], dtype=np.int64)
        correct += int(np.sum(predictions[1:] == targets[1:]))
        total += int(targets[1:].size)
    return correct / total


def oracle_accuracy(sequences: list[list[int]], vocab_size: int = 8) -> float:
    correct = 0
    total = 0
    for sequence in sequences:
        increment = (sequence[1] - sequence[0]) % vocab_size
        for position in range(2, len(sequence)):
            prediction = (sequence[position - 1] + increment) % vocab_size
            correct += int(prediction == sequence[position])
            total += 1
    return correct / total


def evaluate(model: TransformerG0, label: str, sequences: list[list[int]]) -> None:
    print(
        "{:<34} {:>10.6f} {:>10.2%} {:>10.2%}".format(
            label,
            evaluate_sequence_loss(model, sequences),
            contextual_accuracy(model, sequences),
            oracle_accuracy(sequences),
        )
    )


def run(seed: int, steps: int) -> None:
    # Mismos incrementos en train y prueba A, pero dos estados iniciales
    # quedan reservados. La prueba B reserva un incremento completo.
    train = make_sequences((1, 2), range(6))
    seen_rule_unseen_starts = make_sequences((1, 2), range(6, 8))
    unseen_rule = make_sequences((3,), range(8))

    model = TransformerG0(
        TransformerConfig(
            vocab_size=8, max_context=8, d_model=8,
            num_heads=2, num_layers=1, d_ff=12,
        ),
        seed=seed,
    )
    optimizer = Adam(learning_rate=0.01)
    train_sequence_steps(model, optimizer, train, steps=steps, max_grad_norm=1.0)

    print("NOVA G0 — GENERALIZACION POR TIPO DE RESERVA")
    print("Datos sinteticos modulares de 8 IDs; no son lenguaje natural.")
    print("Semilla: {} | actualizaciones Adam: {}".format(seed, optimizer.step_count))
    print("Entrenamiento: incrementos 1 y 2, inicios 0 a 5.")
    print()
    print("{:<34} {:>10} {:>10} {:>10}".format(
        "CONJUNTO", "LOSS", "G0 CONTEXTO", "ORACULO"
    ))
    evaluate(model, "Entrenamiento", train)
    evaluate(model, "A: regla vista, inicios 6-7", seen_rule_unseen_starts)
    evaluate(model, "B: incremento 3 no visto", unseen_rule)
    print()
    print("LECTURA")
    print("- A mide transferencia a inicios reservados con incrementos ya entrenados.")
    print("- B mide extrapolacion a un incremento que no aparece en entrenamiento.")
    print("- El oraculo usa los dos primeros IDs; es un control algoritmico, no neuronal.")
    print("- Los inicios reservados pueden compartir IDs y transiciones con train;")
    print("  A no es una prueba de vocabulario nuevo ni de independencia por documento.")
    print("- Ningun resultado mide comprension del lenguaje o razonamiento general.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=240)
    parser.add_argument("--seed", type=int, default=73)
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps debe ser positivo")
    run(args.seed, args.steps)


if __name__ == "__main__":
    main()

"""Experimento G0: separacion explicita entre patrones de entrenamiento y prueba.

Los datos son secuencias modulares artificiales, no lenguaje natural.
El incremento 3 queda completamente fuera del entrenamiento.
"""

from __future__ import annotations

import argparse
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
    """Exactitud agregada por token sobre objetivos next-token."""
    correct = 0
    total = 0
    for sequence in sequences:
        logits = model.forward(sequence[:-1])
        predictions = np.argmax(logits, axis=-1)
        targets = np.asarray(sequence[1:], dtype=np.int64)
        correct += int(np.sum(predictions == targets))
        total += int(targets.size)
    return correct / total


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=240, help="actualizaciones secuenciales (default: 240)")
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps debe ser un entero positivo")

    # Entrenamiento: incrementos 1 y 2. Evaluacion: incremento 3, no entrenado.
    train_sequences = make_sequences(1) + make_sequences(2)
    held_out_sequences = make_sequences(3)

    model = TransformerG0(
        TransformerConfig(
            vocab_size=8, max_context=8, d_model=8,
            num_heads=2, num_layers=1, d_ff=12,
        ),
        seed=73,
    )
    optimizer = Adam(learning_rate=0.01)

    train_loss_before = evaluate_sequence_loss(model, train_sequences)
    held_out_loss_before = evaluate_sequence_loss(model, held_out_sequences)
    train_accuracy_before = next_token_accuracy(model, train_sequences)
    held_out_accuracy_before = next_token_accuracy(model, held_out_sequences)

    history = train_sequence_steps(
        model, optimizer, train_sequences, steps=args.steps, max_grad_norm=1.0,
    )

    train_loss_after = evaluate_sequence_loss(model, train_sequences)
    held_out_loss_after = evaluate_sequence_loss(model, held_out_sequences)
    train_accuracy_after = next_token_accuracy(model, train_sequences)
    held_out_accuracy_after = next_token_accuracy(model, held_out_sequences)

    print("NOVA G0 — EXPERIMENTO DE GENERALIZACION SINTETICA")
    print("Datos: secuencias modulares de 8 IDs; no son lenguaje natural.")
    print("Entrenamiento: incrementos 1 y 2; 16 secuencias.")
    print("Evaluacion reservada: incremento 3; 8 secuencias no usadas para actualizar pesos.")
    print("Semilla: {}".format(model.seed))
    print("Pasos / actualizaciones Adam: {} / {}".format(len(history), optimizer.step_count))
    print()
    print("METRICAS                         ANTES       DESPUES")
    print("Perdida entrenamiento          {:.6f}    {:.6f}".format(train_loss_before, train_loss_after))
    print("Exactitud entrenamiento        {:.2%}      {:.2%}".format(train_accuracy_before, train_accuracy_after))
    print("Perdida patron reservado       {:.6f}    {:.6f}".format(held_out_loss_before, held_out_loss_after))
    print("Exactitud patron reservado     {:.2%}      {:.2%}".format(held_out_accuracy_before, held_out_accuracy_after))
    print()
    print("Lectura: comparar entrenamiento con el incremento reservado.")
    print("Una mejora en entrenamiento no implica generalizacion.")
    print("Este experimento solo mide patrones modulares artificiales; no demuestra comprension del lenguaje.")


if __name__ == "__main__":
    main()

"""Diagnostico de contexto para la tarea modular sintetica de G0.

Compara la exactitud del Transformer con y sin la primera prediccion ambigua.
Incluye un oraculo algoritmico transparente que infiere el incremento desde
los dos primeros IDs. El oraculo valida que la tarea sea resoluble con contexto;
no es un modelo neuronal ni una comparacion de capacidad general.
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


def model_accuracy(
    model: TransformerG0,
    sequences: list[list[int]],
    *,
    skip_first_target: bool,
) -> float:
    """Exactitud next-token; opcionalmente excluye el objetivo sin contexto."""
    correct = 0
    total = 0
    for sequence in sequences:
        logits = model.forward(sequence[:-1])
        predictions = np.argmax(logits, axis=-1)
        targets = np.asarray(sequence[1:], dtype=np.int64)
        start = 1 if skip_first_target else 0
        correct += int(np.sum(predictions[start:] == targets[start:]))
        total += int(targets[start:].size)
    return correct / total


def contextual_rule_accuracy(sequences: list[list[int]]) -> float:
    """Oraculo: infiere delta modular de los dos primeros IDs y lo extrapola."""
    correct = 0
    total = 0
    for sequence in sequences:
        delta = (sequence[1] - sequence[0]) % 8
        for position in range(2, len(sequence)):
            prediction = (sequence[position - 1] + delta) % 8
            correct += int(prediction == sequence[position])
            total += 1
    return correct / total


def run(seed: int, steps: int) -> None:
    train_sequences = make_sequences(1) + make_sequences(2)
    held_out_sequences = make_sequences(3)
    model = TransformerG0(
        TransformerConfig(
            vocab_size=8, max_context=8, d_model=8,
            num_heads=2, num_layers=1, d_ff=12,
        ),
        seed=seed,
    )
    optimizer = Adam(learning_rate=0.01)

    train_loss_before = evaluate_sequence_loss(model, train_sequences)
    held_loss_before = evaluate_sequence_loss(model, held_out_sequences)
    train_sequence_steps(
        model, optimizer, train_sequences, steps=steps, max_grad_norm=1.0,
    )
    train_loss_after = evaluate_sequence_loss(model, train_sequences)
    held_loss_after = evaluate_sequence_loss(model, held_out_sequences)

    print("NOVA G0 — DIAGNOSTICO DE CONTEXTO")
    print("Datos: secuencias modulares sinteticas de 8 IDs; no son lenguaje natural.")
    print("Semilla: {} | actualizaciones Adam: {}".format(seed, optimizer.step_count))
    print()
    print("METRICA                                      ANTES       DESPUES")
    print("Perdida entrenamiento                    {:>9.6f}  {:>9.6f}".format(
        train_loss_before, train_loss_after))
    print("Perdida incremento reservado             {:>9.6f}  {:>9.6f}".format(
        held_loss_before, held_loss_after))
    print()
    print("EXACTITUD NEXT-TOKEN DEL TRANSFORMER")
    print("                                  Completa   Sin primer objetivo")
    for label, sequences in (
        ("Entrenamiento", train_sequences),
        ("Incremento reservado", held_out_sequences),
    ):
        full = model_accuracy(model, sequences, skip_first_target=False)
        contextual = model_accuracy(model, sequences, skip_first_target=True)
        print("{:<28} {:>8.2%}       {:>8.2%}".format(label, full, contextual))

    print()
    print("ORACULO ALGORITMICO CON CONTEXTO (no neuronal)")
    print("Entrenamiento:          {:.2%}".format(contextual_rule_accuracy(train_sequences)))
    print("Incremento reservado:   {:.2%}".format(contextual_rule_accuracy(held_out_sequences)))
    print()
    print("INTERPRETACION")
    print("- La primera prediccion no se puede determinar con un unico ID: el entrenamiento mezcla incrementos 1 y 2.")
    print("- La metrica sin primer objetivo mide predicciones despues de observar contexto suficiente.")
    print("- El oraculo confirma si la regla puede recuperarse usando los dos primeros IDs.")
    print("- Un oraculo perfecto no implica que el Transformer haya aprendido esa regla.")
    print("- Este diagnostico no mide comprension del lenguaje ni razonamiento general.")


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

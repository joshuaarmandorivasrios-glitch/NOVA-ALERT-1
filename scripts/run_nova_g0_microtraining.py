"""Experimento sintético, pequeño y reproducible para Nova G0.

No descarga datos, no usa conversaciones privadas y no guarda checkpoints.
Ejecutar desde la raíz del repositorio:
    python scripts/run_nova_g0_microtraining.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Al ejecutar un archivo dentro de scripts/, Python añade esa carpeta a
# sys.path. Añadimos la raíz del repositorio para resolver nova_g0/.
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import evaluate_sequence_loss, train_sequence_steps


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=60, help="pasos secuenciales (default: 60)")
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps debe ser un entero positivo")

    # Secuencia artificial sin contenido lingüístico: solo IDs de tokens.
    synthetic_sequences = [[1, 2, 3, 4, 5]]
    model = TransformerG0(
        TransformerConfig(
            vocab_size=8, max_context=8, d_model=8,
            num_heads=2, num_layers=1, d_ff=12,
        ),
        seed=41,
    )
    optimizer = Adam(learning_rate=0.01)

    initial_loss = evaluate_sequence_loss(model, synthetic_sequences)
    history = train_sequence_steps(
        model, optimizer, synthetic_sequences, steps=args.steps, max_grad_norm=1.0,
    )
    final_loss = evaluate_sequence_loss(model, synthetic_sequences)
    difference = initial_loss - final_loss
    relative = (difference / initial_loss) * 100.0

    print("NOVA G0 — MICROENTRENAMIENTO SINTÉTICO")
    print("Datos: una secuencia artificial de cinco IDs; no es lenguaje natural.")
    print("Semilla: {}".format(model.seed))
    print("Pasos ejecutados: {}".format(len(history)))
    print("Actualizaciones Adam: {}".format(optimizer.step_count))
    print("Pérdida inicial: {:.8f}".format(initial_loss))
    print("Pérdida final:   {:.8f}".format(final_loss))
    print("Reducción absoluta: {:.8f}".format(difference))
    print("Reducción relativa: {:.2f}%".format(relative))
    print("¿La pérdida bajó?: {}".format("SÍ" if final_loss < initial_loss else "NO"))
    print("Interpretación: solo mide ajuste a esta secuencia sintética; no demuestra comprensión.")


if __name__ == "__main__":
    main()

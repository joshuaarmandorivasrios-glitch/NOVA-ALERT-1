#!/usr/bin/env python3
"""CLI local de NOVA privada: entrenamiento aprobado y chat offline."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nova_g0.private_runtime import NovaPrivateAssistant
from nova_g0.private_training import train_private_dialogues


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="NOVA privada — entrenamiento propio y chat offline")
    commands = parser.add_subparsers(dest="command", required=True)

    train = commands.add_parser("train", help="entrenar con diálogos revisados y aprobados")
    train.add_argument("--train", required=True, help="JSONL aprobado de entrenamiento")
    train.add_argument("--validation", required=True, help="JSONL aprobado reservado para validación")
    train.add_argument("--checkpoint", default="models/nova-private.npz")
    train.add_argument("--epochs", type=int, default=10)
    train.add_argument("--batch-size", type=int, default=4)
    train.add_argument("--learning-rate", type=float, default=0.001)
    train.add_argument("--seed", type=int, default=17)
    train.add_argument("--context", type=int, default=128)
    train.add_argument("--d-model", type=int, default=32)
    train.add_argument("--layers", type=int, default=2)
    train.add_argument("--d-ff", type=int, default=64)
    train.add_argument("--target-chunk-size", type=int, default=32)
    train.add_argument("--resume", action="store_true")
    train.add_argument("--overwrite", action="store_true")
    train.add_argument("--confirm-training", action="store_true",
                       help="confirma que revisaste y aprobaste cada registro y sus derechos")

    chat = commands.add_parser("chat", help="conversar offline con un checkpoint entrenado")
    chat.add_argument("--checkpoint", default="models/nova-private.best.npz")
    chat.add_argument("--session", default=str(Path.home() / ".nova" / "private-session.json"))
    chat.add_argument("--tokens", type=int, default=96)
    chat.add_argument("--temperature", type=float, default=0.75)
    chat.add_argument("--seed", type=int, default=None)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "train":
        history = train_private_dialogues(
            args.train, args.validation, args.checkpoint,
            confirm_training=args.confirm_training,
            epochs=args.epochs, batch_size=args.batch_size,
            learning_rate=args.learning_rate, seed=args.seed,
            max_context=args.context, d_model=args.d_model,
            num_layers=args.layers, d_ff=args.d_ff,
            target_chunk_size=args.target_chunk_size,
            resume=args.resume, overwrite=args.overwrite,
        )
        print(json.dumps(history, ensure_ascii=False, indent=2))
        print(f"\nCheckpoint más reciente: {args.checkpoint}")
        best = Path(args.checkpoint)
        best = best.with_name(best.stem + ".best" + best.suffix)
        print(f"Mejor checkpoint de validación: {best}")
        return 0

    assistant = NovaPrivateAssistant.from_checkpoint(args.checkpoint)
    session = Path(args.session)
    if session.is_file():
        assistant.load_session(session)
        print(f"Conversación restaurada: {session}")
    print("NOVA privada — modo local. Escribe /salir, /guardar o /limpiar.")
    while True:
        try:
            message = input("\nTú: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nCerrando NOVA.")
            break
        if not message:
            continue
        if message == "/salir":
            break
        if message == "/guardar":
            assistant.save_session(session)
            print(f"Conversación guardada: {session}")
            continue
        if message == "/limpiar":
            assistant.clear_history()
            print("Historial de esta conversación limpiado.")
            continue
        try:
            answer = assistant.reply(
                message, max_new_tokens=args.tokens,
                temperature=args.temperature, seed=args.seed,
            )
            print(f"\nNOVA: {answer}")
            assistant.save_session(session)
        except Exception as exc:
            print(f"\nNo pude completar ese turno: {type(exc).__name__}: {exc}")
    assistant.save_session(session)
    print(f"Sesión guardada: {session}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

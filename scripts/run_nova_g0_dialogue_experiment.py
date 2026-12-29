"""Ejecuta un experimento G0 reproducible con diálogos aprobados.

Los datos, checkpoints e informes se escriben en una carpeta local fuera del
repositorio. --self-test crea únicamente datos sintéticos temporales.
"""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, sys, tempfile
from pathlib import Path
from typing import Any

# Al ejecutar este archivo directamente, Python coloca scripts/ en sys.path.
# Añadimos la raíz del repositorio para que nova_g0/ sea importable en Termux.
_REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(_REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPOSITORY_ROOT))

from nova_g0.byte_tokenizer import ByteTokenizer
from nova_g0.dialogue_data import load_approved_dialogues
from nova_g0.experiment import build_dialogue_arrays, evaluate_masked_loss, split_dialogues, train_masked_epochs_checkpointed
from nova_g0.generation import generate
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam


def _write_json(path: Path, value: dict[str, Any]) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def _dialogue_prompt(messages) -> str:
    parts = []
    for role, content in messages:
        label = "Usuario" if role == "user" else "NOVA"
        parts.append(f"\n{label}: {content}")
    return "".join(parts) + "\nNOVA: "


def run_experiment(*, dataset_path, output_dir, seed=17, epochs=3, batch_size=2,
                   learning_rate=0.001, max_new_tokens=32):
    for name, value, minimum, maximum in (
        ("epochs", epochs, 1, 20), ("batch_size", batch_size, 1, 16),
        ("max_new_tokens", max_new_tokens, 1, 64),
    ):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} debe ser int")
        if not minimum <= value <= maximum:
            raise ValueError(f"{name} debe estar entre {minimum} y {maximum}")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed debe ser int")
    if isinstance(learning_rate, bool) or not isinstance(learning_rate, (int, float)):
        raise TypeError("learning_rate debe ser numérico")
    if not 0 < learning_rate <= 0.01:
        raise ValueError("learning_rate debe estar en (0, 0.01]")

    source = Path(dataset_path).resolve()
    destination = Path(output_dir).resolve()
    repository_root = Path(__file__).resolve().parents[1]
    if not source.is_file():
        raise FileNotFoundError(f"No existe el JSONL aprobado: {source}")
    if destination.exists():
        raise FileExistsError(f"La salida ya existe; no se sobrescribe: {destination}")
    if not destination.parent.is_dir():
        raise FileNotFoundError(f"No existe la carpeta padre: {destination.parent}")
    if destination == repository_root or repository_root in destination.parents:
        raise ValueError("Los resultados deben guardarse fuera del repositorio")

    dataset_sha256 = hashlib.sha256(source.read_bytes()).hexdigest()
    dialogues = load_approved_dialogues(source)
    train_dialogues, validation_dialogues = split_dialogues(dialogues, seed=seed, validation_ratio=0.2)
    max_context = 64
    train_x, train_masks = build_dialogue_arrays(train_dialogues, max_context=max_context)
    validation_x, validation_masks = build_dialogue_arrays(validation_dialogues, max_context=max_context)

    config = TransformerConfig(vocab_size=256, max_context=max_context, d_model=16,
                               num_heads=2, num_layers=1, d_ff=32)
    model = TransformerG0(config, seed=seed)
    optimizer = Adam(learning_rate=float(learning_rate))
    tokenizer = ByteTokenizer()
    held_out = validation_dialogues[0]
    prompt_text = _dialogue_prompt(held_out.messages[:-1])
    prompt_ids = tokenizer.encode(prompt_text)[-max_context:]
    if not prompt_ids:
        raise ValueError("el prompt de validación quedó vacío")

    temporary = Path(tempfile.mkdtemp(prefix=f".{destination.name}.nova-g0-", dir=str(destination.parent)))
    try:
        checkpoint_path = temporary / "checkpoint.npz"
        report = {
            "schema_version": "nova-g0-dialogue-experiment-v1", "status": "running",
            "seed": seed, "dataset_sha256": dataset_sha256, "dataset_dialogues": len(dialogues),
            "train_dialogue_ids": [item.example_id for item in train_dialogues],
            "validation_dialogue_ids": [item.example_id for item in validation_dialogues],
            "model": {"vocab_size": 256, "max_context": max_context, "d_model": 16,
                      "num_heads": 2, "num_layers": 1, "d_ff": 32},
            "hyperparameters": {"epochs": epochs, "batch_size": batch_size,
                                "learning_rate": float(learning_rate), "max_grad_norm": 1.0},
            "metrics": [], "generation": None,
            "limitations": [
                "Tokenizador byte-level sin vocabulario subword aprendido.",
                "Transformer experimental pequeño, inicializado desde cero.",
                "Validation no participa en actualizaciones del optimizador.",
                "Una pérdida menor no demuestra calidad, verdad ni comprensión.",
            ],
        }
        _write_json(temporary / "report.json", report)
        for epoch in range(1, epochs + 1):
            train_masked_epochs_checkpointed(
                model, optimizer, train_x, train_masks, epochs=epoch,
                batch_size=batch_size, checkpoint_path=checkpoint_path,
                resume=epoch > 1, max_grad_norm=1.0,
            )
            train_metrics = evaluate_masked_loss(model, train_x, train_masks)
            validation_metrics = evaluate_masked_loss(model, validation_x, validation_masks)
            report["metrics"].append({
                "epoch": epoch, "train_loss": train_metrics["loss"],
                "train_supervised_tokens": train_metrics["tokens"],
                "validation_loss": validation_metrics["loss"],
                "validation_supervised_tokens": validation_metrics["tokens"],
                "optimizer_steps": optimizer.step_count,
            })
            _write_json(temporary / "report.json", report)

        generated_ids = generate(model, prompt_ids, max_new_tokens=max_new_tokens,
                                 temperature=0.7, top_k=20, seed=seed + 1)
        report["generation"] = {
            "source": "held_out_validation_dialogue", "dialogue_id": held_out.example_id,
            "prompt": prompt_text, "generated_text": tokenizer.decode(generated_ids),
            "generated_token_count": len(generated_ids), "used_for_training": False,
        }
        report["status"] = "completed"
        _write_json(temporary / "report.json", report)
        os.rename(temporary, destination)
        return report
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def _create_synthetic_fixture(path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for index in range(8):
            row = {
                "schema_version": "nova-own-data-v1", "example_id": f"synthetic-{index:02d}",
                "quality": {"review_status": "approved", "privacy_status": "approved"},
                "provenance": {"license_review": "approved"},
                "messages": [
                    {"role": "user", "content": f"¿Qué significa nube, ejemplo {index}?"},
                    {"role": "assistant", "content": f"Una nube es una acumulación visible de gotas de agua, caso {index}."},
                ],
            }
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset")
    parser.add_argument("--output")
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--learning-rate", type=float, default=0.001)
    parser.add_argument("--max-new-tokens", type=int, default=32)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        if args.dataset or args.output:
            parser.error("--self-test no se combina con --dataset ni --output")
        with tempfile.TemporaryDirectory(prefix="nova-g0-selftest-") as directory:
            root = Path(directory)
            dataset = root / "synthetic.approved.jsonl"
            _create_synthetic_fixture(dataset)
            report = run_experiment(dataset_path=dataset, output_dir=root / "result",
                                    seed=args.seed, epochs=min(args.epochs, 3),
                                    batch_size=args.batch_size, learning_rate=args.learning_rate,
                                    max_new_tokens=min(args.max_new_tokens, 16))
            print("NOVA G0.2 SELF-TEST COMPLETADO")
            print(f"Diálogos: {report['dataset_dialogues']}")
            print(f"Épocas: {len(report['metrics'])}")
            print(f"Train loss final: {report['metrics'][-1]['train_loss']:.6f}")
            print(f"Validation loss final: {report['metrics'][-1]['validation_loss']:.6f}")
            print(f"Generación held-out: {report['generation']['dialogue_id']}")
        return
    if not args.dataset or not args.output:
        parser.error("se requieren --dataset y --output, o --self-test")
    report = run_experiment(dataset_path=args.dataset, output_dir=args.output, seed=args.seed,
                            epochs=args.epochs, batch_size=args.batch_size,
                            learning_rate=args.learning_rate, max_new_tokens=args.max_new_tokens)
    print("NOVA G0.2 EXPERIMENTO COMPLETADO")
    print(f"Diálogos: {report['dataset_dialogues']}")
    print(f"Train loss final: {report['metrics'][-1]['train_loss']:.6f}")
    print(f"Validation loss final: {report['metrics'][-1]['validation_loss']:.6f}")
    print(f"Informe local: {Path(args.output).resolve() / 'report.json'}")
    print(f"Checkpoint local: {Path(args.output).resolve() / 'checkpoint.npz'}")


if __name__ == "__main__":
    main()

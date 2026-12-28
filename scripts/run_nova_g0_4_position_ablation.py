"""G0.4: ablación controlada de embeddings posicionales absolutos."""
from __future__ import annotations
import argparse, json, statistics, sys
from pathlib import Path
from typing import Any
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import evaluate_sequence_loss, train_sequence_steps, train_step

VOCAB_SIZE = 8
SEQUENCE_LENGTH = 7
DEFAULT_SEEDS = (11, 29, 41, 73, 101)

def make_sequences(increments: tuple[int, ...], starts: range) -> list[list[int]]:
    return [[(start + offset * increment) % VOCAB_SIZE for offset in range(SEQUENCE_LENGTH)]
            for increment in increments for start in starts]

def contextual_accuracy(model: TransformerG0, sequences: list[list[int]]) -> float:
    correct = total = 0
    for sequence in sequences:
        predictions = np.argmax(model.forward(sequence[:-1]), axis=-1)
        targets = np.asarray(sequence[1:], dtype=np.int64)
        correct += int(np.sum(predictions[1:] == targets[1:]))
        total += int(targets[1:].size)
    return correct / total

def train_with_zero_positions(model: TransformerG0, optimizer: Adam,
                              sequences: list[list[int]], steps: int) -> None:
    model.position_embedding.fill(0.0)
    for index in range(steps):
        train_step(model, optimizer, sequences[index % len(sequences)])
        model.position_embedding.fill(0.0)

def evaluate_condition(seed: int, steps: int, *, zero_positions: bool) -> dict[str, Any]:
    train = make_sequences((1, 2), range(6))
    known = make_sequences((1, 2), range(6, 8))
    unseen = make_sequences((3,), range(8))
    model = TransformerG0(TransformerConfig(
        vocab_size=VOCAB_SIZE, max_context=8, d_model=8,
        num_heads=2, num_layers=1, d_ff=12), seed=seed)
    optimizer = Adam(learning_rate=0.01)
    if zero_positions:
        train_with_zero_positions(model, optimizer, train, steps)
        model.position_embedding.fill(0.0)
    else:
        train_sequence_steps(model, optimizer, train, steps=steps, max_grad_norm=1.0)
    metrics: dict[str, Any] = {"seed": seed, "updates": optimizer.step_count}
    for name, sequences in {
        "train": train, "known_rule_unseen_starts": known, "unseen_rule": unseen
    }.items():
        metrics[name] = {
            "loss": evaluate_sequence_loss(model, sequences),
            "contextual_accuracy": contextual_accuracy(model, sequences)}
    metrics["position_embedding_max_abs"] = float(np.max(np.abs(model.position_embedding)))
    return metrics

def mean_stdev(values: list[float]) -> tuple[float, float]:
    return (values[0], 0.0) if len(values) == 1 else (statistics.mean(values), statistics.stdev(values))

def build_report(seeds: tuple[int, ...], steps: int) -> dict[str, Any]:
    if not seeds or any(isinstance(seed, bool) or not isinstance(seed, int) for seed in seeds):
        raise ValueError("seeds debe contener enteros y al menos uno")
    if len(set(seeds)) != len(seeds):
        raise ValueError("seeds debe contener valores únicos")
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 1:
        raise ValueError("steps debe ser un entero positivo")
    conditions = {}
    for name, zero in (("baseline", False), ("zero_position_embeddings", True)):
        rows = [evaluate_condition(seed, steps, zero_positions=zero) for seed in seeds]
        summary = {}
        for split in ("train", "known_rule_unseen_starts", "unseen_rule"):
            for metric in ("loss", "contextual_accuracy"):
                mean, stdev = mean_stdev([float(row[split][metric]) for row in rows])
                summary[f"{split}.{metric}"] = {"mean": mean, "stdev": stdev}
        conditions[name] = {"per_seed": rows, "summary": summary}
    return {
        "experiment": "NOVA G0.4 positional embedding ablation",
        "status": "completed",
        "data_notice": "Synthetic modular sequences only; not natural-language evaluation.",
        "config": {"vocab_size": VOCAB_SIZE, "sequence_length": SEQUENCE_LENGTH,
            "train_increments": [1, 2], "train_starts": list(range(6)),
            "known_rule_unseen_starts": [6, 7], "unseen_increment": 3,
            "seeds": list(seeds), "updates_per_seed_and_condition": steps,
            "learning_rate": 0.01,
            "model": {"d_model": 8, "num_heads": 2, "num_layers": 1, "d_ff": 12}},
        "conditions": conditions,
        "methodology": [
            "Baseline uses the unchanged Transformer and trains all parameters.",
            "Ablation keeps the absolute position embedding matrix exactly zero after every optimizer update.",
            "Both conditions use identical data, seeds, update counts, and optimizer settings.",
            "This isolates one architectural component; it does not prove a causal explanation for all generalization failures.",
            "Synthetic results do not measure Spanish understanding or conversational ability."]}

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=240)
    parser.add_argument("--seeds", default="11,29,41,73,101")
    parser.add_argument("--json-output", type=Path, default=None)
    args = parser.parse_args()
    if args.steps < 1: parser.error("--steps debe ser positivo")
    try: seeds = tuple(int(item.strip()) for item in args.seeds.split(",") if item.strip())
    except ValueError: parser.error("--seeds debe contener enteros separados por comas")
    if not seeds or len(set(seeds)) != len(seeds): parser.error("--seeds debe contener semillas únicas")
    report = build_report(seeds, args.steps)
    print("NOVA G0.4 — ABLACION DE EMBEDDINGS POSICIONALES")
    print("Datos modulares sinteticos; no miden comprension del lenguaje.")
    print(f"Semillas: {', '.join(map(str, seeds))} | actualizaciones por condicion: {args.steps}\n")
    print(f"{'CONDICION / CONJUNTO':<43} {'LOSS':>10} {'EXACTITUD':>12}")
    labels = {"train": "Entrenamiento", "known_rule_unseen_starts": "Regla vista / inicios nuevos",
              "unseen_rule": "Regla nueva"}
    for condition in ("baseline", "zero_position_embeddings"):
        for split, label in labels.items():
            summary = report["conditions"][condition]["summary"]
            print(f"{condition} / {label:<29} {summary[f'{split}.loss']['mean']:>10.5f} "
                  f"{summary[f'{split}.contextual_accuracy']['mean']:>11.2%}")
    maximum = max(row["position_embedding_max_abs"]
                  for row in report["conditions"]["zero_position_embeddings"]["per_seed"])
    print(f"\nControl: max |embedding posicional| = {maximum:.8f}")
    print("Experimento diagnostico; no modifica la arquitectura predeterminada.")
    if args.json_output is not None:
        destination = args.json_output.expanduser()
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        print(f"Informe JSON guardado en: {destination}")

if __name__ == "__main__":
    main()

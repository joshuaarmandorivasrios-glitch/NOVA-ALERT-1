"""G0.6: comprueba si el objetivo causal ambiguo dificulta aprender reglas."""
from __future__ import annotations

import argparse
import statistics
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova_g0.loss import next_token_cross_entropy_with_gradient
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import train_step

VOCAB_SIZE = 8
SEQUENCE_LENGTH = 7
RULE_INCREMENTS = tuple(range(1, VOCAB_SIZE))
DEFAULT_SEEDS = (11, 29, 41)
DEFAULT_BUDGETS = (240, 960)
OBJECTIVES = ("all_targets", "context_only")


def make_sequences(increment: int, starts: range = range(VOCAB_SIZE)) -> list[list[int]]:
    return [[(start + offset * increment) % VOCAB_SIZE for offset in range(SEQUENCE_LENGTH)]
            for start in starts]


def build_splits(heldout_increment: int) -> tuple[list[list[int]], list[list[int]]]:
    if isinstance(heldout_increment, bool) or not isinstance(heldout_increment, int) or heldout_increment not in RULE_INCREMENTS:
        raise ValueError("heldout_increment debe estar entre 1 y 7")
    train = [seq for inc in RULE_INCREMENTS if inc != heldout_increment for seq in make_sequences(inc)]
    return train, make_sequences(heldout_increment)


def context_target_mask(sequence_length: int) -> tuple[bool, ...]:
    if isinstance(sequence_length, bool) or not isinstance(sequence_length, int):
        raise TypeError("sequence_length debe ser int")
    if sequence_length < 3:
        raise ValueError("se necesitan al menos tres tokens para inferir una regla")
    return (False,) + (True,) * (sequence_length - 2)


def contextual_accuracy(model: TransformerG0, sequences: list[list[int]]) -> float:
    correct = total = 0
    for seq in sequences:
        logits = model.forward(seq[:-1])
        predictions = np.argmax(logits[1:], axis=-1)
        targets = np.asarray(seq[2:], dtype=np.int64)
        correct += int(np.sum(predictions == targets))
        total += int(targets.size)
    return correct / total


def contextual_loss(model: TransformerG0, sequences: list[list[int]]) -> float:
    total_loss = 0.0
    total_tokens = 0
    for seq in sequences:
        logits = model.forward(seq[:-1])
        targets = np.asarray(seq[1:], dtype=np.int64)
        loss, _ = next_token_cross_entropy_with_gradient(logits[1:], targets[1:])
        total_loss += loss * len(targets[1:])
        total_tokens += len(targets[1:])
    return float(total_loss / total_tokens)


def transition_set(sequences: list[list[int]]) -> set[tuple[int, int]]:
    return {(a, b) for seq in sequences for a, b in zip(seq, seq[1:])}


def oracle_accuracy(sequences: list[list[int]]) -> float:
    correct = total = 0
    for seq in sequences:
        increment = (seq[1] - seq[0]) % VOCAB_SIZE
        for index in range(2, len(seq)):
            correct += int((seq[index - 1] + increment) % VOCAB_SIZE == seq[index])
            total += 1
    return correct / total


def run_condition(heldout_increment: int, seed: int, budget: int, objective: str) -> dict[str, Any]:
    train, heldout = build_splits(heldout_increment)
    model = TransformerG0(TransformerConfig(
        vocab_size=VOCAB_SIZE, max_context=8, d_model=8,
        num_heads=2, num_layers=1, d_ff=12,
    ), seed=seed)
    optimizer = Adam(learning_rate=0.01)
    mask = context_target_mask(SEQUENCE_LENGTH) if objective == "context_only" else None
    for step in range(budget):
        sequence = train[step % len(train)]
        train_step(model, optimizer, sequence, target_mask=mask, max_grad_norm=1.0)
    train_edges = transition_set(train)
    heldout_edges = transition_set(heldout)
    return {
        "heldout_increment": heldout_increment,
        "seed": seed,
        "budget": budget,
        "objective": objective,
        "updates": optimizer.step_count,
        "train": {"contextual_loss": contextual_loss(model, train),
                  "contextual_accuracy": contextual_accuracy(model, train)},
        "heldout": {"contextual_loss": contextual_loss(model, heldout),
                    "contextual_accuracy": contextual_accuracy(model, heldout),
                    "oracle_accuracy": oracle_accuracy(heldout)},
        "shared_transitions": len(train_edges & heldout_edges),
    }


def mean_stdev(values: list[float]) -> tuple[float, float]:
    return (statistics.mean(values), statistics.stdev(values)) if len(values) > 1 else (values[0], 0.0)


def build_report(seeds: tuple[int, ...] = DEFAULT_SEEDS,
                 budgets: tuple[int, ...] = DEFAULT_BUDGETS) -> dict[str, Any]:
    if not seeds or any(isinstance(x, bool) or not isinstance(x, int) for x in seeds) or len(set(seeds)) != len(seeds):
        raise ValueError("seeds debe contener enteros únicos y al menos uno")
    if not budgets or any(isinstance(x, bool) or not isinstance(x, int) or x < 1 for x in budgets):
        raise ValueError("budgets debe contener enteros positivos")
    if tuple(sorted(set(budgets))) != budgets:
        raise ValueError("budgets debe estar ordenado y no contener duplicados")
    conditions = []
    for heldout in RULE_INCREMENTS:
        for objective in OBJECTIVES:
            for budget in budgets:
                rows = [run_condition(heldout, seed, budget, objective) for seed in seeds]
                metrics = {}
                for split in ("train", "heldout"):
                    for metric in ("contextual_loss", "contextual_accuracy"):
                        mean, stdev = mean_stdev([float(row[split][metric]) for row in rows])
                        metrics[f"{split}.{metric}"] = {"mean": mean, "stdev": stdev}
                conditions.append({"heldout_increment": heldout, "objective": objective,
                                   "budget": budget, "per_seed": rows, "summary": metrics})
    return {
        "experiment": "NOVA G0.6 objective alignment and training budget",
        "status": "completed",
        "data_notice": "Synthetic modular sequences only; not Spanish or natural-language evaluation.",
        "config": {"vocab_size": VOCAB_SIZE, "sequence_length": SEQUENCE_LENGTH,
                   "seeds": list(seeds), "budgets": list(budgets),
                   "objectives": list(OBJECTIVES), "learning_rate": 0.01,
                   "model": {"d_model": 8, "num_heads": 2, "num_layers": 1, "d_ff": 12}},
        "conditions": conditions,
        "methodology": [
            "Compares the ordinary next-token objective with a context-only objective.",
            "The first transition is ambiguous: a single start token does not identify the modular increment.",
            "context_only excludes that first target from loss while retaining all tokens as causal context.",
            "Both objectives are evaluated on identical contextual targets from the third sequence position.",
            "Each complete increment is held out in turn; directed transition overlap is audited.",
            "Each budget starts from fresh weights with the same seed for paired comparison.",
            "The oracle is an arithmetic control, not a neural model.",
            "This synthetic experiment does not measure Spanish understanding or conversational ability.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", default=",".join(map(str, DEFAULT_SEEDS)))
    parser.add_argument("--budgets", default=",".join(map(str, DEFAULT_BUDGETS)))
    args = parser.parse_args()
    try:
        seeds = tuple(int(x.strip()) for x in args.seeds.split(",") if x.strip())
        budgets = tuple(int(x.strip()) for x in args.budgets.split(",") if x.strip())
    except ValueError:
        parser.error("--seeds y --budgets deben contener enteros separados por comas")
    try:
        report = build_report(seeds, budgets)
    except (TypeError, ValueError) as exc:
        parser.error(str(exc))
    print("NOVA G0.6 — ALINEACION DEL OBJETIVO Y PRESUPUESTO")
    print("Datos modulares sinteticos; no miden comprension del lenguaje.")
    print(f"Semillas: {seeds} | presupuestos: {budgets}")
    print(f"{'REGLA':>5} {'OBJETIVO':<14} {'PASOS':>6} {'TRAIN':>10} {'HELD-OUT':>10} {'LOSS TRAIN':>12} {'LOSS HOLD':>12}")
    for row in report["conditions"]:
        s = row["summary"]
        print(f"{row['heldout_increment']:>5} {row['objective']:<14} {row['budget']:>6} "
              f"{s['train.contextual_accuracy']['mean']:>9.2%} "
              f"{s['heldout.contextual_accuracy']['mean']:>9.2%} "
              f"{s['train.contextual_loss']['mean']:>12.4f} "
              f"{s['heldout.contextual_loss']['mean']:>12.4f}")
    print("Solapamiento de transiciones: cero esperado en todas las condiciones.")
    print("No modifica la arquitectura predeterminada ni pesos de produccion.")


if __name__ == "__main__":
    main()

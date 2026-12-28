"""G0.7: compara regularización y parada temprana sin tocar pesos de producción."""
from __future__ import annotations
import argparse, math, statistics, sys
from pathlib import Path
from typing import Any
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import train_step

VOCAB_SIZE = 8
SEQUENCE_LENGTH = 7
RULE_INCREMENTS = tuple(range(1, VOCAB_SIZE))
CONDITIONS = ("baseline", "early_stopping", "weight_decay", "early_stopping_weight_decay")
DEFAULT_SEEDS = (11, 29, 41)
DEFAULT_EPOCHS = 20
DEFAULT_PATIENCE = 3
DEFAULT_WEIGHT_DECAY = 1e-3
TRAIN_STARTS = tuple(range(6))
VALIDATION_STARTS = (6, 7)


def make_sequences(increment: int, starts: tuple[int, ...]) -> list[list[int]]:
    return [[(start + offset * increment) % VOCAB_SIZE for offset in range(SEQUENCE_LENGTH)]
            for start in starts]


def build_splits(heldout_increment: int):
    if isinstance(heldout_increment, bool) or not isinstance(heldout_increment, int) or heldout_increment not in RULE_INCREMENTS:
        raise ValueError("heldout_increment debe estar entre 1 y 7")
    train, validation = [], []
    for increment in RULE_INCREMENTS:
        if increment == heldout_increment:
            continue
        train.extend(make_sequences(increment, TRAIN_STARTS))
        validation.extend(make_sequences(increment, VALIDATION_STARTS))
    return train, validation, make_sequences(heldout_increment, tuple(range(VOCAB_SIZE)))


def contextual_accuracy(model: TransformerG0, sequences: list[list[int]]) -> float:
    correct = total = 0
    for seq in sequences:
        predictions = np.argmax(model.forward(seq[:-1])[1:], axis=-1)
        targets = np.asarray(seq[2:], dtype=np.int64)
        correct += int(np.sum(predictions == targets))
        total += int(targets.size)
    return correct / total


def contextual_loss(model: TransformerG0, sequences: list[list[int]]) -> float:
    total_loss = total_tokens = 0
    for seq in sequences:
        logits = model.forward(seq[:-1])[1:].astype(np.float64)
        targets = np.asarray(seq[2:], dtype=np.int64)
        shifted = logits - np.max(logits, axis=-1, keepdims=True)
        log_probs = shifted - np.log(np.sum(np.exp(shifted), axis=-1, keepdims=True))
        total_loss += float(-np.sum(log_probs[np.arange(len(targets)), targets]))
        total_tokens += len(targets)
    if total_tokens == 0:
        raise ValueError("sequences no contiene objetivos contextuales")
    return total_loss / total_tokens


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


def apply_decoupled_weight_decay(parameters: dict[str, np.ndarray], *,
                                 learning_rate: float, weight_decay: float) -> int:
    """Decaimiento sobre embeddings y matrices de pesos; excluye bias y LayerNorm."""
    for name, value in (("learning_rate", learning_rate), ("weight_decay", weight_decay)):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{name} debe ser numérico")
        if not math.isfinite(value):
            raise ValueError(f"{name} debe ser finito")
    if learning_rate <= 0 or weight_decay < 0 or learning_rate * weight_decay >= 1:
        raise ValueError("se requiere learning_rate > 0, weight_decay >= 0 y producto < 1")
    selected = {name: value for name, value in parameters.items()
                if name in {"token_embedding", "position_embedding", "lm_head"}
                or name.endswith((".wq", ".wk", ".wv", ".wo", ".w1", ".w2"))}
    candidates = {}
    factor = 1.0 - learning_rate * weight_decay
    for name, value in selected.items():
        if not isinstance(value, np.ndarray) or not np.issubdtype(value.dtype, np.floating):
            raise TypeError(f"parámetro {name} debe ser un ndarray flotante")
        candidate = value * factor
        if not np.all(np.isfinite(candidate)):
            raise FloatingPointError(f"decay produciría valores no finitos: {name}")
        candidates[name] = candidate.astype(value.dtype, copy=False)
    for name, value in selected.items():
        value[...] = candidates[name]
    return len(selected)


def mean_stdev(values: list[float]) -> tuple[float, float]:
    return (statistics.mean(values), statistics.stdev(values)) if len(values) > 1 else (values[0], 0.0)


def run_condition(heldout_increment: int, seed: int, condition: str, *,
                  epochs: int = DEFAULT_EPOCHS, patience: int = DEFAULT_PATIENCE,
                  weight_decay: float = DEFAULT_WEIGHT_DECAY) -> dict[str, Any]:
    if condition not in CONDITIONS:
        raise ValueError("condition desconocida")
    train, validation, heldout = build_splits(heldout_increment)
    model = TransformerG0(TransformerConfig(
        vocab_size=VOCAB_SIZE, max_context=8, d_model=8, num_heads=2, num_layers=1, d_ff=12
    ), seed=seed)
    optimizer = Adam(learning_rate=0.01)
    mask = (False,) + (True,) * (SEQUENCE_LENGTH - 2)
    uses_decay = condition in {"weight_decay", "early_stopping_weight_decay"}
    uses_early = condition in {"early_stopping", "early_stopping_weight_decay"}
    best_loss, best_epoch, best_parameters = float("inf"), 0, None
    stale_epochs, stopped_early = 0, False
    for epoch in range(1, epochs + 1):
        for sequence in train:
            train_step(model, optimizer, sequence, target_mask=mask, max_grad_norm=1.0)
            if uses_decay:
                apply_decoupled_weight_decay(model.parameter_arrays(),
                    learning_rate=optimizer.learning_rate, weight_decay=weight_decay)
        val_loss = contextual_loss(model, validation)
        if val_loss < best_loss - 1e-6:
            best_loss, best_epoch, stale_epochs = val_loss, epoch, 0
            best_parameters = {name: value.copy() for name, value in model.parameter_arrays().items()}
        else:
            stale_epochs += 1
        if uses_early and stale_epochs >= patience:
            stopped_early = epoch < epochs
            break
    if uses_early and best_parameters is not None:
        for name, value in model.parameter_arrays().items():
            value[...] = best_parameters[name]
    return {
        "heldout_increment": heldout_increment, "seed": seed, "condition": condition,
        "epochs_completed": epoch, "updates": optimizer.step_count,
        "stopped_early": stopped_early, "best_epoch": best_epoch,
        "best_validation_loss": best_loss,
        "train": {"contextual_loss": contextual_loss(model, train),
                  "contextual_accuracy": contextual_accuracy(model, train)},
        "validation": {"contextual_loss": contextual_loss(model, validation),
                       "contextual_accuracy": contextual_accuracy(model, validation)},
        "heldout": {"contextual_loss": contextual_loss(model, heldout),
                    "contextual_accuracy": contextual_accuracy(model, heldout),
                    "oracle_accuracy": oracle_accuracy(heldout)},
        "shared_transitions": len(transition_set(train) & transition_set(heldout)),
        "validation_train_transition_overlap": len(transition_set(train) & transition_set(validation)),
    }


def build_report(seeds: tuple[int, ...] = DEFAULT_SEEDS, *, epochs: int = DEFAULT_EPOCHS,
                 patience: int = DEFAULT_PATIENCE, weight_decay: float = DEFAULT_WEIGHT_DECAY,
                 heldout_increments: tuple[int, ...] = RULE_INCREMENTS) -> dict[str, Any]:
    if not seeds or any(isinstance(x, bool) or not isinstance(x, int) for x in seeds) or len(set(seeds)) != len(seeds):
        raise ValueError("seeds debe contener enteros únicos y al menos uno")
    for name, value in (("epochs", epochs), ("patience", patience)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} debe ser int")
        if value < 1:
            raise ValueError(f"{name} debe ser >= 1")
    if isinstance(weight_decay, bool) or not isinstance(weight_decay, (int, float)) or not math.isfinite(weight_decay) or weight_decay <= 0:
        raise ValueError("weight_decay debe ser finito y > 0")
    if not heldout_increments or any(isinstance(x, bool) or not isinstance(x, int) or x not in RULE_INCREMENTS for x in heldout_increments) or len(set(heldout_increments)) != len(heldout_increments):
        raise ValueError("heldout_increments debe contener reglas únicas entre 1 y 7")
    rows_out = []
    for heldout in heldout_increments:
        for condition in CONDITIONS:
            rows = [run_condition(heldout, seed, condition, epochs=epochs,
                                  patience=patience, weight_decay=float(weight_decay))
                    for seed in seeds]
            summary = {}
            for split in ("train", "validation", "heldout"):
                for metric in ("contextual_loss", "contextual_accuracy"):
                    mean, stdev = mean_stdev([float(row[split][metric]) for row in rows])
                    summary[f"{split}.{metric}"] = {"mean": mean, "stdev": stdev}
            mean, stdev = mean_stdev([float(row["updates"]) for row in rows])
            summary["updates"] = {"mean": mean, "stdev": stdev}
            rows_out.append({"heldout_increment": heldout, "condition": condition,
                             "per_seed": rows, "summary": summary})
    return {
        "experiment": "NOVA G0.7 regularization and early stopping", "status": "completed",
        "data_notice": "Synthetic modular sequences only; not Spanish or natural-language evaluation.",
        "config": {"vocab_size": VOCAB_SIZE, "sequence_length": SEQUENCE_LENGTH,
                   "seeds": list(seeds), "epochs": epochs, "patience": patience,
                   "weight_decay": weight_decay, "conditions": list(CONDITIONS),
                   "train_starts": list(TRAIN_STARTS), "validation_starts": list(VALIDATION_STARTS),
                   "model": {"d_model": 8, "num_heads": 2, "num_layers": 1, "d_ff": 12}},
        "conditions_report": rows_out,
        "methodology": [
            "All conditions use the context-only target mask from G0.6.",
            "Baseline trains for the full epoch budget without regularization.",
            "Early stopping monitors internal validation loss and restores the best validation checkpoint.",
            "Decoupled weight decay affects embeddings and weight matrices, not biases or LayerNorm.",
            "For each known rule, starts 0-5 train and starts 6-7 form internal validation.",
            "Internal validation tests new starts for known rules; it is not a held-out-rule test.",
            "Each complete increment is held out in turn; train/held-out directed transition overlap is zero.",
            "Paired seeds use the same initialization for every condition in a fold.",
            "The oracle is an arithmetic control, not a neural model.",
            "No default architecture or production weights are modified.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", default=",".join(map(str, DEFAULT_SEEDS)))
    parser.add_argument("--epochs", type=int, default=DEFAULT_EPOCHS)
    parser.add_argument("--patience", type=int, default=DEFAULT_PATIENCE)
    parser.add_argument("--weight-decay", type=float, default=DEFAULT_WEIGHT_DECAY)
    args = parser.parse_args()
    try:
        seeds = tuple(int(x.strip()) for x in args.seeds.split(",") if x.strip())
        report = build_report(seeds, epochs=args.epochs, patience=args.patience,
                              weight_decay=args.weight_decay)
    except (TypeError, ValueError) as exc:
        parser.error(str(exc))
    print("NOVA G0.7 — REGULARIZACION Y PARADA TEMPRANA")
    print("Datos modulares sinteticos; no miden comprension del lenguaje.")
    print(f"Semillas: {seeds} | epocas maximas: {args.epochs} | paciencia: {args.patience} | decay: {args.weight_decay:g}")
    print(f"{'REGLA':>5} {'CONDICION':<29} {'EPOCAS':>7} {'UPDATES':>8} {'TRAIN':>9} {'VAL LOSS':>10} {'HELD-OUT':>10}")
    for item in report["conditions_report"]:
        summary = item["summary"]
        epochs_mean = statistics.mean([row["epochs_completed"] for row in item["per_seed"]])
        print(f"{item['heldout_increment']:>5} {item['condition']:<29} {epochs_mean:>7.1f} "
              f"{summary['updates']['mean']:>8.1f} {summary['train.contextual_accuracy']['mean']:>8.2%} "
              f"{summary['validation.contextual_loss']['mean']:>10.4f} "
              f"{summary['heldout.contextual_accuracy']['mean']:>9.2%}")
    print("Solapamiento train/held-out: cero esperado. Validación: nuevos inicios de reglas conocidas.")
    print("No modifica la arquitectura predeterminada ni pesos de producción.")


if __name__ == "__main__":
    main()

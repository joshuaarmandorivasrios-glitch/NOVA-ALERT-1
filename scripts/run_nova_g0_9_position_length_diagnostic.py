"""G0.9: diagnostica longitud y desplazamiento posicional con datos sintéticos."""
from __future__ import annotations

import argparse
import hashlib
import statistics
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import train_step

VOCAB_SIZE = 8
TRAIN_LENGTH = 5
EXTRAPOLATED_LENGTH = 9
TRAIN_STARTS = tuple(range(6))
VALIDATION_STARTS = (6, 7)
RULES = tuple(range(1, VOCAB_SIZE))
DEFAULT_SEEDS = (11, 29, 41)
DEFAULT_EPOCHS = 8
LEARNING_RATE = 0.01


def make_sequences(increment: int, starts: tuple[int, ...], length: int) -> list[list[int]]:
    return [[(start + offset * increment) % VOCAB_SIZE for offset in range(length)]
            for start in starts]


def build_splits(heldout_increment: int):
    if isinstance(heldout_increment, bool) or not isinstance(heldout_increment, int) or heldout_increment not in RULES:
        raise ValueError("heldout_increment debe estar entre 1 y 7")
    train, validation = [], []
    for increment in RULES:
        if increment == heldout_increment:
            continue
        train.extend(make_sequences(increment, TRAIN_STARTS, TRAIN_LENGTH))
        validation.extend(make_sequences(increment, VALIDATION_STARTS, TRAIN_LENGTH))
    heldout = make_sequences(heldout_increment, tuple(range(VOCAB_SIZE)), TRAIN_LENGTH)
    return train, validation, heldout


def contextual_metrics(model: TransformerG0, sequences: list[list[int]], *, prefix_length: int = 0) -> dict[str, float | int]:
    loss_sum = 0.0
    correct = total = 0
    for sequence in sequences:
        ids = np.asarray(sequence, dtype=np.int64)
        logits = model.forward(ids[:-1])[prefix_length + 1:].astype(np.float64)
        targets = ids[prefix_length + 2:]
        if len(targets) == 0 or len(logits) != len(targets):
            raise ValueError("secuencia insuficiente para objetivos contextuales")
        shifted = logits - np.max(logits, axis=-1, keepdims=True)
        log_probs = shifted - np.log(np.exp(shifted).sum(axis=-1, keepdims=True))
        loss_sum += float(-log_probs[np.arange(len(targets)), targets].sum())
        correct += int(np.sum(np.argmax(logits, axis=-1) == targets))
        total += int(len(targets))
    if total == 0:
        raise ValueError("no hay objetivos contextuales")
    return {"contextual_loss": loss_sum / total, "contextual_accuracy": correct / total,
            "tokens": total, "sequences": len(sequences)}


def _fingerprint(sequences: list[list[int]]) -> str:
    payload = "|".join(",".join(map(str, row)) for row in sequences)
    return hashlib.sha256(payload.encode("ascii")).hexdigest()


def run_condition(heldout_increment: int, seed: int, condition: str, *, epochs: int) -> dict[str, Any]:
    if condition not in ("learned_absolute", "zero_position"):
        raise ValueError("condition desconocida")
    train, validation, heldout = build_splits(heldout_increment)
    config = TransformerConfig(vocab_size=VOCAB_SIZE, max_context=12, d_model=8,
                               num_heads=2, num_layers=1, d_ff=12)
    model = TransformerG0(config, seed=seed)
    optimizer = Adam(learning_rate=LEARNING_RATE)
    zero_position = condition == "zero_position"
    if zero_position:
        model.position_embedding.fill(0.0)
    target_mask = (False, True, True, True)

    for _ in range(epochs):
        for sequence in train:
            train_step(model, optimizer, sequence, target_mask=target_mask, max_grad_norm=1.0)
            if zero_position:
                # Adam mantiene sus momentos, pero el parámetro posicional se proyecta a cero
                # después de CADA actualización; nunca queda entrenable entre pasos.
                model.position_embedding.fill(0.0)
                if not np.array_equal(model.position_embedding, np.zeros_like(model.position_embedding)):
                    raise AssertionError("embedding posicional dejó de ser cero")

    extrapolated = [make_sequences(rule, VALIDATION_STARTS, EXTRAPOLATED_LENGTH)
                    for rule in RULES if rule != heldout_increment]
    extrapolated_flat = [seq for group in extrapolated for seq in group]
    shifted = [[0] * prefix + seq for prefix in (1, 2)
               for rule in RULES if rule != heldout_increment
               for seq in make_sequences(rule, VALIDATION_STARTS, TRAIN_LENGTH)]
    metrics = {
        "train": contextual_metrics(model, train),
        "known_rule_same_length": contextual_metrics(model, validation),
        "known_rule_extrapolated_length": contextual_metrics(model, extrapolated_flat),
        "known_rule_shifted_position": contextual_metrics(
            model, shifted[:len(shifted)//2], prefix_length=1
        ),
        "known_rule_shifted_position_2": contextual_metrics(
            model, shifted[len(shifted)//2:], prefix_length=2
        ),
        "heldout_rule": contextual_metrics(model, heldout),
    }
    max_position_abs = float(np.max(np.abs(model.position_embedding)))
    if zero_position and max_position_abs != 0.0:
        raise AssertionError("la condición sin posición no conservó embeddings exactamente cero")
    return {
        "heldout_increment": heldout_increment, "seed": seed, "condition": condition,
        "epochs": epochs, "updates": optimizer.step_count, "metrics": metrics,
        "position_embedding_max_abs": max_position_abs,
        "train_fingerprint": _fingerprint(train),
        "validation_fingerprint": _fingerprint(validation),
        "heldout_fingerprint": _fingerprint(heldout),
        "train_validation_exact_overlap": len(set(map(tuple, train)) & set(map(tuple, validation))),
        "train_heldout_exact_overlap": len(set(map(tuple, train)) & set(map(tuple, heldout))),
    }


def _summary(values: list[float]) -> dict[str, float]:
    return {"mean": float(statistics.mean(values)),
            "stdev": float(statistics.stdev(values)) if len(values) > 1 else 0.0}


def build_report(seeds: tuple[int, ...] = DEFAULT_SEEDS, *, epochs: int = DEFAULT_EPOCHS,
                 heldout_increments: tuple[int, ...] = RULES) -> dict[str, Any]:
    if not isinstance(seeds, tuple) or not seeds:
        raise ValueError("seeds debe ser una tupla no vacía")
    if any(isinstance(x, bool) or not isinstance(x, int) for x in seeds) or len(set(seeds)) != len(seeds):
        raise ValueError("seeds debe contener enteros únicos")
    if isinstance(epochs, bool) or not isinstance(epochs, int):
        raise TypeError("epochs debe ser int")
    if epochs < 1:
        raise ValueError("epochs debe ser >= 1")
    if not isinstance(heldout_increments, tuple) or not heldout_increments:
        raise ValueError("heldout_increments debe ser una tupla no vacía")
    if any(isinstance(x, bool) or not isinstance(x, int) or x not in RULES for x in heldout_increments):
        raise ValueError("regla reservada inválida")
    if len(set(heldout_increments)) != len(heldout_increments):
        raise ValueError("heldout_increments debe contener reglas únicas")

    folds = []
    for rule in heldout_increments:
        conditions = {}
        for condition in ("learned_absolute", "zero_position"):
            rows = [run_condition(rule, seed, condition, epochs=epochs) for seed in seeds]
            metric_names = tuple(rows[0]["metrics"])
            summary = {}
            for metric_name in metric_names:
                for key in ("contextual_loss", "contextual_accuracy"):
                    summary[f"{metric_name}.{key}"] = _summary(
                        [float(row["metrics"][metric_name][key]) for row in rows]
                    )
            conditions[condition] = {"per_seed": rows, "summary": summary}
        baseline_rows = conditions["learned_absolute"]["per_seed"]
        zero_rows = conditions["zero_position"]["per_seed"]
        for base, zero in zip(baseline_rows, zero_rows):
            if (base["seed"] != zero["seed"]
                    or base["train_fingerprint"] != zero["train_fingerprint"]
                    or base["validation_fingerprint"] != zero["validation_fingerprint"]
                    or base["heldout_fingerprint"] != zero["heldout_fingerprint"]
                    or base["updates"] != zero["updates"]):
                raise AssertionError("las condiciones emparejadas no comparten protocolo")
        folds.append({"heldout_increment": rule, "conditions": conditions})

    return {
        "experiment": "NOVA G0.9 position and length extrapolation diagnostic",
        "status": "completed",
        "data_notice": "Synthetic modular sequences only; this is not Spanish or natural-language evaluation.",
        "config": {"seeds": list(seeds), "epochs": epochs, "learning_rate": LEARNING_RATE,
                   "vocab_size": VOCAB_SIZE, "train_length": TRAIN_LENGTH,
                   "extrapolated_length": EXTRAPOLATED_LENGTH,
                   "train_starts": list(TRAIN_STARTS), "validation_starts": list(VALIDATION_STARTS),
                   "max_context": 12, "model": {"d_model": 8, "num_heads": 2,
                   "num_layers": 1, "d_ff": 12},
                   "conditions": ["learned_absolute", "zero_position"]},
        "folds": folds,
        "methodology": [
            "Each fold reserves one complete modular increment; held-out metrics are reported separately.",
            "Training uses length-5 sequences; known-rule validation uses disjoint starts at length 5.",
            "Extrapolation evaluates the same known increments and validation starts at length 9.",
            "Position-shift controls prepend one or two fixed tokens and score only targets with two progression tokens of context.",
            "Both conditions use identical seeds, splits, sequence order, target masks, optimizer and update budgets.",
            "The zero-position condition projects the positional matrix to exact zero after every optimizer update.",
            "No held-out rule is used for model or hyperparameter selection.",
            "Default model configuration, production weights and natural-language data are unchanged.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", default=",".join(map(str, DEFAULT_SEEDS)))
    parser.add_argument("--epochs", type=int, default=DEFAULT_EPOCHS)
    args = parser.parse_args()
    try:
        seeds = tuple(int(x.strip()) for x in args.seeds.split(",") if x.strip())
        report = build_report(seeds, epochs=args.epochs)
    except (TypeError, ValueError) as exc:
        parser.error(str(exc))
    print("NOVA G0.9 — DIAGNÓSTICO POSICIONAL Y DE LONGITUD")
    print("Datos modulares sintéticos; no miden comprensión del español.")
    print(f"Semillas: {seeds} | épocas: {args.epochs} | LR: {LEARNING_RATE}")
    metric_keys = ("known_rule_same_length", "known_rule_extrapolated_length",
                   "known_rule_shifted_position", "known_rule_shifted_position_2", "heldout_rule")
    display_labels = ("MISMA_LEN", "LONGITUD", "DESPLAZ_1", "DESPLAZ_2", "RESERVADA")
    print(f"{'REGLA':>5} {'CONDICIÓN':<18} " +
          " ".join(f"{label:>11}" for label in display_labels))
    for fold in report["folds"]:
        for condition, result in fold["conditions"].items():
            values = [
                result["summary"][f"{key}.contextual_accuracy"]["mean"]
                for key in metric_keys
            ]
            print(f"{fold['heldout_increment']:>5} {condition:<18} " +
                  " ".join(f"{value:>10.2%}" for value in values))
            if condition == "zero_position" and any(
                row["position_embedding_max_abs"] != 0.0 for row in result["per_seed"]
            ):
                raise RuntimeError("falló la auditoría de embeddings posicionales cero")
    print("La regla reservada se informa por separado; no se usa para seleccionar condiciones.")


if __name__ == "__main__":
    main()

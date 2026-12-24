"""Checkpoints seguros y reanudables para Nova G0 (NumPy, sin pickle)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from .model import TransformerConfig, TransformerG0
from .optimizer import Adam


_FORMAT_VERSION = 1
_METADATA_KEY = "__nova_checkpoint_metadata__"


def save_checkpoint(
    model: TransformerG0,
    optimizer: Adam,
    path: str | os.PathLike[str],
    *,
    metadata: Mapping[str, Any] | None = None,
) -> Path:
    """Guarda modelo, configuración y estado Adam mediante reemplazo atómico."""
    if not isinstance(model, TransformerG0):
        raise TypeError("model debe ser TransformerG0")
    if not isinstance(optimizer, Adam):
        raise TypeError("optimizer debe ser Adam")
    if metadata is not None and not isinstance(metadata, Mapping):
        raise TypeError("metadata debe ser un mapping o None")

    destination = Path(path)
    if not str(destination):
        raise ValueError("path no puede estar vacío")
    destination.parent.mkdir(parents=True, exist_ok=True)

    parameters = model.parameter_arrays()
    optimizer_state = optimizer.state_dict()
    first_names = sorted(optimizer_state["first_moment"])
    second_names = sorted(optimizer_state["second_moment"])
    document = {
        "format": "nova-g0-checkpoint",
        "format_version": _FORMAT_VERSION,
        "config": {
            "vocab_size": model.config.vocab_size,
            "max_context": model.config.max_context,
            "d_model": model.config.d_model,
            "num_heads": model.config.num_heads,
            "num_layers": model.config.num_layers,
            "d_ff": model.config.d_ff,
        },
        "seed": model.seed,
        "parameter_names": sorted(parameters),
        "optimizer": {
            "learning_rate": optimizer_state["learning_rate"],
            "beta1": optimizer_state["beta1"],
            "beta2": optimizer_state["beta2"],
            "epsilon": optimizer_state["epsilon"],
            "step_count": optimizer_state["step_count"],
            "first_moment_names": first_names,
            "second_moment_names": second_names,
        },
        "metadata": dict(metadata or {}),
    }
    try:
        encoded = json.dumps(document, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("metadata debe contener valores JSON finitos y serializables") from exc

    arrays: dict[str, np.ndarray] = {
        _METADATA_KEY: np.frombuffer(encoded, dtype=np.uint8),
    }
    for name, value in parameters.items():
        arrays[f"parameter::{name}"] = value
    for name, value in optimizer_state["first_moment"].items():
        arrays[f"first::{name}"] = value
    for name, value in optimizer_state["second_moment"].items():
        arrays[f"second::{name}"] = value

    temporary = destination.with_name(destination.name + ".tmp")
    try:
        with temporary.open("wb") as stream:
            np.savez_compressed(stream, **arrays)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    return destination


def load_checkpoint(
    path: str | os.PathLike[str],
) -> tuple[TransformerG0, Adam, dict[str, Any]]:
    """Carga un checkpoint sin permitir deserialización pickle."""
    source = Path(path)
    try:
        archive = np.load(source, allow_pickle=False)
    except (OSError, ValueError) as exc:
        raise ValueError(f"no se pudo abrir el checkpoint: {source}") from exc

    with archive:
        if _METADATA_KEY not in archive.files:
            raise ValueError("checkpoint sin metadatos")
        try:
            raw = archive[_METADATA_KEY]
            if raw.dtype != np.uint8 or raw.ndim != 1:
                raise ValueError("metadatos del checkpoint tienen formato inválido")
            document = json.loads(raw.tobytes().decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("metadatos del checkpoint corruptos") from exc

        if not isinstance(document, dict) or document.get("format") != "nova-g0-checkpoint":
            raise ValueError("formato de checkpoint desconocido")
        if document.get("format_version") != _FORMAT_VERSION:
            raise ValueError("versión de checkpoint no compatible")
        try:
            config = TransformerConfig(**document["config"])
            seed = document["seed"]
            if isinstance(seed, bool) or not isinstance(seed, int):
                raise ValueError("semilla inválida")
            model = TransformerG0(config, seed=seed)
            optimizer_info = document["optimizer"]
            parameter_names = document["parameter_names"]
            first_names = optimizer_info["first_moment_names"]
            second_names = optimizer_info["second_moment_names"]
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("configuración o estado del checkpoint inválido") from exc

        parameters = model.parameter_arrays()
        if parameter_names != sorted(parameters):
            raise ValueError("nombres de parámetros incompatibles")
        expected_files = {
            _METADATA_KEY,
            *(f"parameter::{name}" for name in parameters),
            *(f"first::{name}" for name in first_names),
            *(f"second::{name}" for name in second_names),
        }
        if set(archive.files) != expected_files:
            raise ValueError("el checkpoint contiene arrays faltantes o inesperados")

        for name, parameter in parameters.items():
            saved = archive[f"parameter::{name}"]
            if saved.shape != parameter.shape or saved.dtype != parameter.dtype:
                raise ValueError(f"parámetro incompatible en checkpoint: {name}")
            if not np.all(np.isfinite(saved)):
                raise ValueError(f"parámetro no finito en checkpoint: {name}")
            parameter[...] = saved

        first_moment = {name: archive[f"first::{name}"].copy() for name in first_names}
        second_moment = {name: archive[f"second::{name}"].copy() for name in second_names}
        optimizer = Adam(
            learning_rate=optimizer_info["learning_rate"],
            beta1=optimizer_info["beta1"],
            beta2=optimizer_info["beta2"],
            epsilon=optimizer_info["epsilon"],
        )
        optimizer_state = {
            "learning_rate": optimizer.learning_rate,
            "beta1": optimizer.beta1,
            "beta2": optimizer.beta2,
            "epsilon": optimizer.epsilon,
            "step_count": optimizer_info["step_count"],
            "first_moment": first_moment,
            "second_moment": second_moment,
        }
        optimizer.load_state_dict(optimizer_state, parameters)

        metadata = document.get("metadata", {})
        if not isinstance(metadata, dict):
            raise ValueError("metadata del checkpoint debe ser un objeto")
        return model, optimizer, metadata


__all__ = ["load_checkpoint", "save_checkpoint"]

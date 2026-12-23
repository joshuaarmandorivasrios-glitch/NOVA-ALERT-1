"""Modelo decoder-only Transformer G0, forward NumPy y pesos aleatorios propios.

Esta versión es solo inferencia/forward para validar dimensiones y causalidad.
Todavía no implementa pérdida, gradientes, optimizador ni entrenamiento.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .attention import causal_attention
from .byte_tokenizer import ByteTokenizer


@dataclass(frozen=True)
class TransformerConfig:
    vocab_size: int = 256
    max_context: int = 128
    d_model: int = 64
    num_heads: int = 4
    num_layers: int = 2
    d_ff: int = 128

    def __post_init__(self) -> None:
        for name in ("vocab_size", "max_context", "d_model", "num_heads", "num_layers", "d_ff"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{name} debe ser int")
            if value < 1:
                raise ValueError(f"{name} debe ser >= 1")
        if self.d_model % self.num_heads:
            raise ValueError("d_model debe ser divisible entre num_heads")


def _layer_norm(x: np.ndarray, gamma: np.ndarray, beta: np.ndarray) -> np.ndarray:
    mean = np.mean(x, axis=-1, keepdims=True)
    variance = np.mean((x - mean) ** 2, axis=-1, keepdims=True)
    normalized = (x - mean) / np.sqrt(variance + np.float32(1e-5))
    return normalized * gamma + beta


def _gelu(x: np.ndarray) -> np.ndarray:
    coefficient = np.sqrt(np.float32(2.0 / np.pi))
    return np.float32(0.5) * x * (
        np.float32(1.0) + np.tanh(coefficient * (x + np.float32(0.044715) * x**3))
    )


class TransformerG0:
    """Transformer causal pequeño; acepta una secuencia de IDs [T]."""

    def __init__(self, config: TransformerConfig | None = None, *, seed: int = 7):
        self.config = config or TransformerConfig()
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise TypeError("seed debe ser int")
        self.seed = seed
        rng = np.random.default_rng(seed)
        c = self.config

        def weight(fan_in: int, fan_out: int) -> np.ndarray:
            limit = np.sqrt(6.0 / (fan_in + fan_out))
            return rng.uniform(-limit, limit, (fan_in, fan_out)).astype(np.float32)

        self.token_embedding = weight(c.vocab_size, c.d_model)
        self.position_embedding = weight(c.max_context, c.d_model)
        self.layers = []
        for _ in range(c.num_layers):
            self.layers.append({
                "ln1_gamma": np.ones(c.d_model, dtype=np.float32),
                "ln1_beta": np.zeros(c.d_model, dtype=np.float32),
                "wq": weight(c.d_model, c.d_model), "bq": np.zeros(c.d_model, dtype=np.float32),
                "wk": weight(c.d_model, c.d_model), "bk": np.zeros(c.d_model, dtype=np.float32),
                "wv": weight(c.d_model, c.d_model), "bv": np.zeros(c.d_model, dtype=np.float32),
                "wo": weight(c.d_model, c.d_model), "bo": np.zeros(c.d_model, dtype=np.float32),
                "ln2_gamma": np.ones(c.d_model, dtype=np.float32),
                "ln2_beta": np.zeros(c.d_model, dtype=np.float32),
                "w1": weight(c.d_model, c.d_ff), "b1": np.zeros(c.d_ff, dtype=np.float32),
                "w2": weight(c.d_ff, c.d_model), "b2": np.zeros(c.d_model, dtype=np.float32),
            })
        self.final_gamma = np.ones(c.d_model, dtype=np.float32)
        self.final_beta = np.zeros(c.d_model, dtype=np.float32)
        self.lm_head = weight(c.d_model, c.vocab_size)
        self.lm_bias = np.zeros(c.vocab_size, dtype=np.float32)

    @property
    def parameter_count(self) -> int:
        arrays = [self.token_embedding, self.position_embedding, self.final_gamma,
                  self.final_beta, self.lm_head, self.lm_bias]
        for layer in self.layers:
            arrays.extend(layer.values())
        return sum(array.size for array in arrays)

    def forward(self, token_ids: list[int] | tuple[int, ...] | np.ndarray) -> np.ndarray:
        ids = np.asarray(token_ids)
        if ids.ndim != 1:
            raise ValueError("token_ids debe tener forma [sequence]")
        if ids.size < 1:
            raise ValueError("la secuencia no puede estar vacía")
        if ids.size > self.config.max_context:
            raise ValueError("la secuencia supera max_context")
        if not np.issubdtype(ids.dtype, np.integer) or np.issubdtype(ids.dtype, np.bool_):
            raise TypeError("token_ids debe contener enteros")
        if np.any(ids < 0) or np.any(ids >= self.config.vocab_size):
            raise ValueError("token_id fuera del vocabulario")

        ids = ids.astype(np.int64, copy=False)
        positions = np.arange(ids.size)
        x = self.token_embedding[ids] + self.position_embedding[positions]
        heads = self.config.num_heads
        head_dim = self.config.d_model // heads

        for layer in self.layers:
            normalized = _layer_norm(x, layer["ln1_gamma"], layer["ln1_beta"])
            q = (normalized @ layer["wq"] + layer["bq"]).reshape(ids.size, heads, head_dim).transpose(1, 0, 2)
            k = (normalized @ layer["wk"] + layer["bk"]).reshape(ids.size, heads, head_dim).transpose(1, 0, 2)
            v = (normalized @ layer["wv"] + layer["bv"]).reshape(ids.size, heads, head_dim).transpose(1, 0, 2)
            attended, _ = causal_attention(q, k, v)
            attended = attended.transpose(1, 0, 2).reshape(ids.size, self.config.d_model)
            x = x + attended @ layer["wo"] + layer["bo"]

            normalized = _layer_norm(x, layer["ln2_gamma"], layer["ln2_beta"])
            feed_forward = _gelu(normalized @ layer["w1"] + layer["b1"])
            x = x + feed_forward @ layer["w2"] + layer["b2"]

        hidden = _layer_norm(x, self.final_gamma, self.final_beta)
        logits = hidden @ self.lm_head + self.lm_bias
        if not np.all(np.isfinite(logits)):
            raise FloatingPointError("el forward produjo logits no finitos")
        return logits.astype(np.float32, copy=False)

    def next_token_logits(self, token_ids: list[int] | tuple[int, ...] | np.ndarray) -> np.ndarray:
        """Logits del siguiente token, usando la última posición de la secuencia."""
        return self.forward(token_ids)[-1]


__all__ = ["TransformerConfig", "TransformerG0"]

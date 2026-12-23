"""Transformer decoder-only G0 con forward cacheable y backward NumPy."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .attention import causal_attention, causal_attention_backward
from .ops import (
    gelu_backward, gelu_forward,
    layer_norm_backward, layer_norm_forward,
    linear_backward, linear_forward,
)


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


class TransformerG0:
    """Transformer causal pequeño; sus pesos se inicializan aleatoriamente."""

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

    def _validate_ids(self, token_ids: list[int] | tuple[int, ...] | np.ndarray) -> np.ndarray:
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
        return ids.astype(np.int64, copy=False)

    def forward_with_cache(
        self, token_ids: list[int] | tuple[int, ...] | np.ndarray
    ) -> tuple[np.ndarray, dict]:
        """Ejecuta forward y conserva cachés necesarias para backward."""
        ids = self._validate_ids(token_ids)
        positions = np.arange(ids.size)
        x = self.token_embedding[ids] + self.position_embedding[positions]
        heads = self.config.num_heads
        head_dim = self.config.d_model // heads
        layer_caches = []

        for layer in self.layers:
            normalized1, ln1_cache = layer_norm_forward(
                x, layer["ln1_gamma"], layer["ln1_beta"]
            )
            q_flat, q_cache = linear_forward(normalized1, layer["wq"], layer["bq"])
            k_flat, k_cache = linear_forward(normalized1, layer["wk"], layer["bk"])
            v_flat, v_cache = linear_forward(normalized1, layer["wv"], layer["bv"])
            q = q_flat.reshape(ids.size, heads, head_dim).transpose(1, 0, 2)
            k = k_flat.reshape(ids.size, heads, head_dim).transpose(1, 0, 2)
            v = v_flat.reshape(ids.size, heads, head_dim).transpose(1, 0, 2)
            attended, weights = causal_attention(q, k, v)
            attended_flat = attended.transpose(1, 0, 2).reshape(ids.size, self.config.d_model)
            projected, wo_cache = linear_forward(attended_flat, layer["wo"], layer["bo"])
            residual1 = x + projected

            normalized2, ln2_cache = layer_norm_forward(
                residual1, layer["ln2_gamma"], layer["ln2_beta"]
            )
            ff1, w1_cache = linear_forward(normalized2, layer["w1"], layer["b1"])
            activated, gelu_cache = gelu_forward(ff1)
            ff2, w2_cache = linear_forward(activated, layer["w2"], layer["b2"])
            x_next = residual1 + ff2

            layer_caches.append({
                "ln1": ln1_cache, "q": q_cache, "k": k_cache, "v": v_cache,
                "q_shape": q.shape, "k_shape": k.shape, "v_shape": v.shape,
                "q_value": q, "k_value": k, "v_value": v, "weights": weights,
                "wo": wo_cache, "ln2": ln2_cache, "w1": w1_cache,
                "gelu": gelu_cache, "w2": w2_cache,
            })
            x = x_next

        final_hidden, final_ln_cache = layer_norm_forward(
            x, self.final_gamma, self.final_beta
        )
        logits, lm_cache = linear_forward(final_hidden, self.lm_head, self.lm_bias)
        if not np.all(np.isfinite(logits)):
            raise FloatingPointError("el forward produjo logits no finitos")
        cache = {
            "ids": ids, "positions": positions, "layers": layer_caches,
            "final_ln": final_ln_cache, "lm": lm_cache,
        }
        return logits.astype(np.float32, copy=False), cache

    def forward(self, token_ids: list[int] | tuple[int, ...] | np.ndarray) -> np.ndarray:
        """Devuelve logits [sequence, vocab]."""
        return self.forward_with_cache(token_ids)[0]

    def backward(self, logits_gradient: np.ndarray, cache: dict) -> dict[str, np.ndarray]:
        """Propaga gradientes desde logits hasta todos los parámetros entrenables."""
        grad_logits = np.asarray(logits_gradient, dtype=np.float32)
        ids = cache["ids"]
        expected = (ids.size, self.config.vocab_size)
        if grad_logits.shape != expected:
            raise ValueError(f"logits_gradient debe tener forma {expected}")
        if not np.all(np.isfinite(grad_logits)):
            raise ValueError("logits_gradient debe contener valores finitos")

        gradients: dict[str, np.ndarray] = {}
        grad_hidden, grad_lm_head, grad_lm_bias = linear_backward(grad_logits, cache["lm"])
        gradients["lm_head"] = grad_lm_head
        gradients["lm_bias"] = grad_lm_bias
        grad_hidden, grad_final_gamma, grad_final_beta = layer_norm_backward(
            grad_hidden, cache["final_ln"]
        )
        gradients["final_gamma"] = grad_final_gamma
        gradients["final_beta"] = grad_final_beta

        heads = self.config.num_heads
        head_dim = self.config.d_model // heads
        for index in reversed(range(self.config.num_layers)):
            layer = self.layers[index]
            saved = cache["layers"][index]

            # Residual de la MLP: x_next = residual1 + ff2.
            grad_residual = grad_hidden.copy()
            grad_ff2, grad_w2, grad_b2 = linear_backward(grad_hidden, saved["w2"])
            grad_activated = gelu_backward(grad_ff2, saved["gelu"])
            grad_normalized2, grad_w1, grad_b1 = linear_backward(
                grad_activated, saved["w1"]
            )
            grad_residual_ln, grad_ln2_gamma, grad_ln2_beta = layer_norm_backward(
                grad_normalized2, saved["ln2"]
            )
            grad_residual += grad_residual_ln

            # Residual de atención: residual1 = x + attention_projection.
            grad_x = grad_residual.copy()
            grad_attended_flat, grad_wo, grad_bo = linear_backward(
                grad_residual, saved["wo"]
            )
            grad_attended = grad_attended_flat.reshape(
                ids.size, heads, head_dim
            ).transpose(1, 0, 2)
            grad_q, grad_k, grad_v = causal_attention_backward(
                grad_attended, saved["q_value"], saved["k_value"],
                saved["v_value"], saved["weights"]
            )
            grad_q_flat = grad_q.transpose(1, 0, 2).reshape(ids.size, self.config.d_model)
            grad_k_flat = grad_k.transpose(1, 0, 2).reshape(ids.size, self.config.d_model)
            grad_v_flat = grad_v.transpose(1, 0, 2).reshape(ids.size, self.config.d_model)
            grad_norm_q, grad_wq, grad_bq = linear_backward(grad_q_flat, saved["q"])
            grad_norm_k, grad_wk, grad_bk = linear_backward(grad_k_flat, saved["k"])
            grad_norm_v, grad_wv, grad_bv = linear_backward(grad_v_flat, saved["v"])
            grad_normalized1 = grad_norm_q + grad_norm_k + grad_norm_v
            grad_x_ln, grad_ln1_gamma, grad_ln1_beta = layer_norm_backward(
                grad_normalized1, saved["ln1"]
            )
            grad_hidden = grad_x + grad_x_ln

            prefix = f"layers.{index}."
            gradients.update({
                prefix + "ln1_gamma": grad_ln1_gamma,
                prefix + "ln1_beta": grad_ln1_beta,
                prefix + "wq": grad_wq, prefix + "bq": grad_bq,
                prefix + "wk": grad_wk, prefix + "bk": grad_bk,
                prefix + "wv": grad_wv, prefix + "bv": grad_bv,
                prefix + "wo": grad_wo, prefix + "bo": grad_bo,
                prefix + "ln2_gamma": grad_ln2_gamma,
                prefix + "ln2_beta": grad_ln2_beta,
                prefix + "w1": grad_w1, prefix + "b1": grad_b1,
                prefix + "w2": grad_w2, prefix + "b2": grad_b2,
            })

        token_gradient = np.zeros_like(self.token_embedding)
        position_gradient = np.zeros_like(self.position_embedding)
        np.add.at(token_gradient, ids, grad_hidden)
        np.add.at(position_gradient, cache["positions"], grad_hidden)
        gradients["token_embedding"] = token_gradient
        gradients["position_embedding"] = position_gradient

        if len(gradients) != len(self.parameter_arrays()):
            raise RuntimeError("el backward no produjo un gradiente para cada parámetro")
        for name, gradient in gradients.items():
            if not np.all(np.isfinite(gradient)):
                raise FloatingPointError(f"gradiente no finito: {name}")
        return gradients

    def parameter_arrays(self) -> dict[str, np.ndarray]:
        """Devuelve una vista nombrada de todos los parámetros entrenables."""
        arrays = {
            "token_embedding": self.token_embedding,
            "position_embedding": self.position_embedding,
            "final_gamma": self.final_gamma,
            "final_beta": self.final_beta,
            "lm_head": self.lm_head,
            "lm_bias": self.lm_bias,
        }
        for index, layer in enumerate(self.layers):
            arrays.update({f"layers.{index}.{name}": value for name, value in layer.items()})
        return arrays

    def next_token_logits(self, token_ids: list[int] | tuple[int, ...] | np.ndarray) -> np.ndarray:
        """Logits del siguiente token, usando la última posición."""
        return self.forward(token_ids)[-1]


__all__ = ["TransformerConfig", "TransformerG0"]

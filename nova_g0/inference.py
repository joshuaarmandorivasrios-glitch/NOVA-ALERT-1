"""Inferencia incremental con caché KV para Nova G0.
La caché vive solo en memoria, pertenece a una instancia concreta del modelo y
no forma parte de checkpoints ni del estado de entrenamiento.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from .generation import _apply_repetition_controls, _sample_token, _validate_sampling
from .model import TransformerG0
from .ops import gelu_forward, layer_norm_forward, linear_forward

@dataclass
class KVCache:
    """Estado incremental de una secuencia; no es serializable ni entrenable."""
    model_identity: int
    keys: list[np.ndarray]
    values: list[np.ndarray]
    length: int
    logits: np.ndarray

def _forward_token(model, token_id, position, keys, values):
    c = model.config
    if not 0 <= token_id < c.vocab_size:
        raise ValueError("token_id fuera del vocabulario")
    if not 0 <= position < c.max_context:
        raise ValueError("position supera max_context")
    if len(keys) != c.num_layers or len(values) != c.num_layers:
        raise ValueError("la caché no coincide con num_layers")
    heads = c.num_heads
    head_dim = c.d_model // heads
    x = model.token_embedding[token_id:token_id + 1] + model.position_embedding[position:position + 1]
    next_keys, next_values = [], []
    for index, layer in enumerate(model.layers):
        normalized, _ = layer_norm_forward(x, layer["ln1_gamma"], layer["ln1_beta"])
        q_flat, _ = linear_forward(normalized, layer["wq"], layer["bq"])
        k_flat, _ = linear_forward(normalized, layer["wk"], layer["bk"])
        v_flat, _ = linear_forward(normalized, layer["wv"], layer["bv"])
        q = q_flat.reshape(1, heads, head_dim).transpose(1, 0, 2)
        k = k_flat.reshape(1, heads, head_dim).transpose(1, 0, 2)
        v = v_flat.reshape(1, heads, head_dim).transpose(1, 0, 2)
        all_keys = np.concatenate((keys[index], k), axis=1)
        all_values = np.concatenate((values[index], v), axis=1)
        scores = np.matmul(q, np.swapaxes(all_keys, -1, -2)) / np.sqrt(np.float32(head_dim))
        scores -= np.max(scores, axis=-1, keepdims=True)
        weights = np.exp(scores)
        weights /= np.sum(weights, axis=-1, keepdims=True)
        attended = np.matmul(weights, all_values)
        attended_flat = attended.transpose(1, 0, 2).reshape(1, c.d_model)
        projected, _ = linear_forward(attended_flat, layer["wo"], layer["bo"])
        residual = x + projected
        normalized2, _ = layer_norm_forward(residual, layer["ln2_gamma"], layer["ln2_beta"])
        ff1, _ = linear_forward(normalized2, layer["w1"], layer["b1"])
        activated, _ = gelu_forward(ff1)
        ff2, _ = linear_forward(activated, layer["w2"], layer["b2"])
        x = residual + ff2
        next_keys.append(all_keys.astype(np.float32, copy=False))
        next_values.append(all_values.astype(np.float32, copy=False))
    final_hidden, _ = layer_norm_forward(x, model.final_gamma, model.final_beta)
    logits, _ = linear_forward(final_hidden, model.lm_head, model.lm_bias)
    if logits.shape != (1, c.vocab_size) or not np.all(np.isfinite(logits)):
        raise FloatingPointError("la inferencia incremental produjo logits inválidos")
    return logits[0].astype(np.float32, copy=False), next_keys, next_values

def _validated_prompt(model: TransformerG0, token_ids) -> np.ndarray:
    if not isinstance(model, TransformerG0):
        raise TypeError("model debe ser TransformerG0")
    ids = np.asarray(token_ids)
    if ids.ndim != 1 or ids.size < 1:
        raise ValueError("token_ids debe ser una secuencia no vacía")
    if not np.issubdtype(ids.dtype, np.integer) or np.issubdtype(ids.dtype, np.bool_):
        raise TypeError("token_ids debe contener enteros")
    if np.any(ids < 0) or np.any(ids >= model.config.vocab_size):
        raise ValueError("token_id fuera del vocabulario")
    return ids.astype(np.int64, copy=False)


def prefill(model: TransformerG0, token_ids: list[int] | tuple[int, ...] | np.ndarray) -> KVCache:
    """Construye la caché procesando el prompt una sola vez, token por token."""
    ids = _validated_prompt(model, token_ids)[-model.config.max_context:]
    heads, head_dim = model.config.num_heads, model.config.d_model // model.config.num_heads
    keys = [np.empty((heads, 0, head_dim), dtype=np.float32) for _ in model.layers]
    values = [np.empty((heads, 0, head_dim), dtype=np.float32) for _ in model.layers]
    logits = None
    for position, token_id in enumerate(ids.tolist()):
        logits, keys, values = _forward_token(model, int(token_id), position, keys, values)
    assert logits is not None
    return KVCache(id(model), keys, values, len(ids), logits)

def append_token(model: TransformerG0, cache: KVCache, token_id: int) -> np.ndarray:
    """Añade un token y devuelve los logits del siguiente token."""
    if not isinstance(model, TransformerG0):
        raise TypeError("model debe ser TransformerG0")
    if not isinstance(cache, KVCache):
        raise TypeError("cache debe ser KVCache")
    if cache.model_identity != id(model):
        raise ValueError("la caché pertenece a otra instancia del modelo")
    if isinstance(token_id, bool) or not isinstance(token_id, (int, np.integer)):
        raise TypeError("token_id debe ser int")
    if cache.length >= model.config.max_context:
        raise ValueError("la caché alcanzó max_context; reconstruye con la ventana reciente")
    if len(cache.keys) != model.config.num_layers or len(cache.values) != model.config.num_layers:
        raise ValueError("estructura de caché incompatible")
    if any(item.shape[1] != cache.length for item in cache.keys + cache.values):
        raise ValueError("longitud interna de caché inconsistente")
    logits, keys, values = _forward_token(model, int(token_id), cache.length, cache.keys, cache.values)
    cache.keys, cache.values = keys, values
    cache.length += 1
    cache.logits = logits
    return logits

def generate_cached(
    model: TransformerG0, prompt_token_ids: list[int] | tuple[int, ...], *,
    max_new_tokens: int = 32, temperature: float = 1.0, top_k: int | None = None,
    top_p: float = 1.0, seed: int | None = None, eos_token_id: int | None = None,
    repetition_penalty: float = 1.0, no_repeat_ngram_size: int = 0,
) -> list[int]:
    """Genera usando KV cache; reconstruye la ventana solo al alcanzar el contexto."""
    if not isinstance(model, TransformerG0):
        raise TypeError("model debe ser TransformerG0")
    if not isinstance(prompt_token_ids, (list, tuple)) or not prompt_token_ids:
        raise ValueError("prompt_token_ids debe ser una lista o tupla no vacía")
    if isinstance(max_new_tokens, bool) or not isinstance(max_new_tokens, int):
        raise TypeError("max_new_tokens debe ser int")
    if max_new_tokens < 0:
        raise ValueError("max_new_tokens debe ser >= 0")
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        raise TypeError("seed debe ser int o None")
    prompt = _validated_prompt(model, prompt_token_ids).tolist()
    _validate_sampling(
        temperature, top_k, top_p, eos_token_id, model.config.vocab_size,
        repetition_penalty, no_repeat_ngram_size,
    )
    if max_new_tokens == 0:
        return []
    context = prompt[-model.config.max_context:]
    cache = prefill(model, context)
    rng, generated = np.random.default_rng(seed), []
    for _ in range(max_new_tokens):
        window = context[-model.config.max_context:]
        adjusted = _apply_repetition_controls(
            cache.logits, window, repetition_penalty=repetition_penalty,
            no_repeat_ngram_size=no_repeat_ngram_size,
        )
        token = _sample_token(adjusted, rng, temperature=temperature, top_k=top_k, top_p=top_p)
        generated.append(token)
        if eos_token_id is not None and token == eos_token_id:
            break
        context.append(token)
        if cache.length < model.config.max_context:
            append_token(model, cache, token)
        else:
            context = context[-model.config.max_context:]
            cache = prefill(model, context)
    return generated

__all__ = ["KVCache", "prefill", "append_token", "generate_cached"]

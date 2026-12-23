"""Primitivas NumPy para atención causal del Transformer Nova G0."""

from __future__ import annotations

import numpy as np


def causal_mask(sequence_length: int) -> np.ndarray:
    """Devuelve una máscara booleana [T,T]; True significa posición permitida."""
    if isinstance(sequence_length, bool) or not isinstance(sequence_length, int):
        raise TypeError("sequence_length debe ser int")
    if sequence_length < 1:
        raise ValueError("sequence_length debe ser >= 1")
    return np.tril(np.ones((sequence_length, sequence_length), dtype=np.bool_))


def stable_softmax(values: np.ndarray, axis: int = -1) -> np.ndarray:
    """Softmax numéricamente estable; rechaza NaN e infinitos en la entrada."""
    array = np.asarray(values, dtype=np.float32)
    if array.size == 0:
        raise ValueError("softmax no acepta arrays vacíos")
    if not np.all(np.isfinite(array)):
        raise ValueError("softmax requiere valores finitos")
    shifted = array - np.max(array, axis=axis, keepdims=True)
    exponentials = np.exp(shifted)
    denominator = np.sum(exponentials, axis=axis, keepdims=True)
    return exponentials / denominator


def causal_attention(
    query: np.ndarray, key: np.ndarray, value: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Atención causal para tensores [heads, sequence, features]."""
    q = np.asarray(query, dtype=np.float32)
    k = np.asarray(key, dtype=np.float32)
    v = np.asarray(value, dtype=np.float32)
    if q.ndim != 3 or k.ndim != 3 or v.ndim != 3:
        raise ValueError("query, key y value deben tener forma [heads, sequence, features]")
    if q.shape[0] != k.shape[0] or q.shape[0] != v.shape[0]:
        raise ValueError("query, key y value deben tener el mismo número de cabezas")
    if q.shape[1] < 1 or q.shape[1] != k.shape[1] or q.shape[1] != v.shape[1]:
        raise ValueError("query, key y value deben compartir una secuencia no vacía")
    if q.shape[2] != k.shape[2]:
        raise ValueError("query y key deben compartir la dimensión de características")
    if not (np.all(np.isfinite(q)) and np.all(np.isfinite(k)) and np.all(np.isfinite(v))):
        raise ValueError("query, key y value deben contener valores finitos")

    scores = np.matmul(q, np.swapaxes(k, -1, -2)) / np.sqrt(np.float32(q.shape[-1]))
    allowed = causal_mask(q.shape[1])
    scores = np.where(allowed[None, :, :], scores, -np.inf)
    row_max = np.max(scores, axis=-1, keepdims=True)
    weights = np.exp(scores - row_max)
    weights /= np.sum(weights, axis=-1, keepdims=True)
    output = np.matmul(weights, v)
    return output.astype(np.float32), weights.astype(np.float32)


def causal_attention_backward(
    output_gradient: np.ndarray,
    query: np.ndarray,
    key: np.ndarray,
    value: np.ndarray,
    weights: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Gradientes de la atención causal respecto a query, key y value."""
    grad = np.asarray(output_gradient, dtype=np.float32)
    q = np.asarray(query, dtype=np.float32)
    k = np.asarray(key, dtype=np.float32)
    v = np.asarray(value, dtype=np.float32)
    probabilities = np.asarray(weights, dtype=np.float32)
    if q.ndim != 3 or k.ndim != 3 or v.ndim != 3 or grad.ndim != 3:
        raise ValueError("todos los tensores deben tener forma [heads, sequence, features]")
    heads, sequence, key_dim = q.shape
    if k.shape != (heads, sequence, key_dim):
        raise ValueError("key debe coincidir con las dimensiones de query")
    if v.shape[:2] != (heads, sequence) or grad.shape != v.shape:
        raise ValueError("value y output_gradient deben compartir [heads, sequence, features]")
    if probabilities.shape != (heads, sequence, sequence):
        raise ValueError("weights debe tener forma [heads, sequence, sequence]")
    if not all(np.all(np.isfinite(item)) for item in (q, k, v, grad, probabilities)):
        raise ValueError("los tensores de backward deben contener valores finitos")

    grad_value = np.matmul(np.swapaxes(probabilities, -1, -2), grad)
    grad_weights = np.matmul(grad, np.swapaxes(v, -1, -2))
    grad_scores = probabilities * (
        grad_weights - np.sum(grad_weights * probabilities, axis=-1, keepdims=True)
    )
    grad_scores = np.where(causal_mask(sequence)[None, :, :], grad_scores, 0.0)
    scale = np.sqrt(np.float32(key_dim))
    grad_query = np.matmul(grad_scores, k) / scale
    grad_key = np.matmul(np.swapaxes(grad_scores, -1, -2), q) / scale
    return (
        grad_query.astype(np.float32),
        grad_key.astype(np.float32),
        grad_value.astype(np.float32),
    )

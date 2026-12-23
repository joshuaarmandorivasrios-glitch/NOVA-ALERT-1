"""Capas NumPy con propagación hacia delante y hacia atrás para Nova G0."""
from __future__ import annotations

import numpy as np


def _finite_array(value: np.ndarray, name: str) -> np.ndarray:
    array = np.asarray(value, dtype=np.float64)
    if array.size == 0 or not np.all(np.isfinite(array)):
        raise ValueError(f"{name} debe ser un array no vacío con valores finitos")
    return array


def linear_forward(
    inputs: np.ndarray, weights: np.ndarray, bias: np.ndarray
) -> tuple[np.ndarray, tuple[np.ndarray, np.ndarray]]:
    """Calcula X @ W + b y devuelve una caché para linear_backward."""
    x = _finite_array(inputs, "inputs")
    w = _finite_array(weights, "weights")
    b = _finite_array(bias, "bias")
    if x.ndim < 1 or w.ndim != 2 or b.ndim != 1:
        raise ValueError("se esperan inputs [..., in], weights [in, out], bias [out]")
    if x.shape[-1] != w.shape[0] or b.shape[0] != w.shape[1]:
        raise ValueError("dimensiones incompatibles en la capa lineal")
    output = np.matmul(x, w) + b
    return output, (x, w)


def linear_backward(
    grad_output: np.ndarray, cache: tuple[np.ndarray, np.ndarray]
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Devuelve gradientes respecto a inputs, weights y bias."""
    grad = _finite_array(grad_output, "grad_output")
    x, w = cache
    if grad.shape != (*x.shape[:-1], w.shape[1]):
        raise ValueError("grad_output tiene una forma incompatible con la caché")
    flat_x = x.reshape(-1, x.shape[-1])
    flat_grad = grad.reshape(-1, grad.shape[-1])
    grad_inputs = np.matmul(grad, w.T)
    grad_weights = np.matmul(flat_x.T, flat_grad)
    grad_bias = np.sum(flat_grad, axis=0)
    return grad_inputs, grad_weights, grad_bias


def layer_norm_forward(
    inputs: np.ndarray,
    gamma: np.ndarray,
    beta: np.ndarray,
    *,
    epsilon: float = 1e-5,
) -> tuple[np.ndarray, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Normaliza la última dimensión y conserva caché para el backward."""
    x = _finite_array(inputs, "inputs")
    scale = _finite_array(gamma, "gamma")
    shift = _finite_array(beta, "beta")
    if x.ndim < 1 or scale.ndim != 1 or shift.ndim != 1:
        raise ValueError("inputs debe ser [..., features] y gamma/beta [features]")
    if x.shape[-1] != scale.size or scale.shape != shift.shape:
        raise ValueError("dimensiones incompatibles en LayerNorm")
    if isinstance(epsilon, bool) or not isinstance(epsilon, (int, float)) or epsilon <= 0:
        raise ValueError("epsilon debe ser un número positivo")
    mean = np.mean(x, axis=-1, keepdims=True)
    centered = x - mean
    variance = np.mean(centered * centered, axis=-1, keepdims=True)
    inverse_std = 1.0 / np.sqrt(variance + float(epsilon))
    normalized = centered * inverse_std
    output = normalized * scale + shift
    return output, (normalized, inverse_std, scale)


def layer_norm_backward(
    grad_output: np.ndarray,
    cache: tuple[np.ndarray, np.ndarray, np.ndarray],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Devuelve gradientes respecto a inputs, gamma y beta."""
    grad = _finite_array(grad_output, "grad_output")
    normalized, inverse_std, gamma = cache
    if grad.shape != normalized.shape:
        raise ValueError("grad_output debe tener la misma forma que la entrada")
    feature_count = normalized.shape[-1]
    grad_gamma = np.sum(grad * normalized, axis=tuple(range(grad.ndim - 1)))
    grad_beta = np.sum(grad, axis=tuple(range(grad.ndim - 1)))
    grad_normalized = grad * gamma
    sum_grad = np.sum(grad_normalized, axis=-1, keepdims=True)
    sum_grad_normalized = np.sum(
        grad_normalized * normalized, axis=-1, keepdims=True
    )
    grad_inputs = (inverse_std / feature_count) * (
        feature_count * grad_normalized
        - sum_grad
        - normalized * sum_grad_normalized
    )
    return grad_inputs, grad_gamma, grad_beta


__all__ = [
    "linear_forward", "linear_backward",
    "layer_norm_forward", "layer_norm_backward",
]

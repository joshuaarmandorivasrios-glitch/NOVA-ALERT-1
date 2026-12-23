"""Operaciones NumPy con caché y backward para construir el entrenamiento G0."""

from __future__ import annotations

import numpy as np


def _finite_array(value: np.ndarray, name: str) -> np.ndarray:
    array = np.asarray(value, dtype=np.float32)
    if array.size == 0:
        raise ValueError(f"{name} no puede estar vacío")
    if not np.all(np.isfinite(array)):
        raise ValueError(f"{name} debe contener valores finitos")
    return array


def linear_forward(
    inputs: np.ndarray, weight: np.ndarray, bias: np.ndarray
) -> tuple[np.ndarray, tuple[np.ndarray, np.ndarray]]:
    """Calcula x @ W + b y conserva lo necesario para backward."""
    x = _finite_array(inputs, "inputs")
    w = _finite_array(weight, "weight")
    b = _finite_array(bias, "bias")
    if x.ndim < 1 or w.ndim != 2 or b.ndim != 1:
        raise ValueError("se esperan inputs [..., in], weight [in, out], bias [out]")
    if x.shape[-1] != w.shape[0] or b.shape[0] != w.shape[1]:
        raise ValueError("dimensiones incompatibles en la operación lineal")
    output = x @ w + b
    return output.astype(np.float32, copy=False), (x, w)


def linear_backward(
    output_gradient: np.ndarray,
    cache: tuple[np.ndarray, np.ndarray],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Devuelve gradientes respecto a inputs, weight y bias."""
    x, w = cache
    grad = _finite_array(output_gradient, "output_gradient")
    if grad.shape != (*x.shape[:-1], w.shape[1]):
        raise ValueError("output_gradient tiene una forma incompatible")
    x_rows = x.reshape(-1, x.shape[-1]).astype(np.float64)
    grad_rows = grad.reshape(-1, grad.shape[-1]).astype(np.float64)
    weight_gradient = x_rows.T @ grad_rows
    bias_gradient = np.sum(grad_rows, axis=0)
    input_gradient = grad @ w.T
    return (
        input_gradient.astype(np.float32),
        weight_gradient.astype(np.float32),
        bias_gradient.astype(np.float32),
    )


def layer_norm_forward(
    inputs: np.ndarray,
    gamma: np.ndarray,
    beta: np.ndarray,
    *,
    epsilon: float = 1e-5,
) -> tuple[np.ndarray, tuple[np.ndarray, np.ndarray, np.ndarray, tuple[int, ...]]]:
    """LayerNorm sobre el último eje, guardando estadísticas para backward."""
    x = _finite_array(inputs, "inputs")
    scale = _finite_array(gamma, "gamma")
    shift = _finite_array(beta, "beta")
    if x.ndim < 1 or scale.ndim != 1 or shift.ndim != 1:
        raise ValueError("inputs debe tener al menos un eje y gamma/beta ser vectores")
    if x.shape[-1] != scale.size or scale.shape != shift.shape:
        raise ValueError("gamma y beta deben coincidir con la última dimensión")
    if isinstance(epsilon, bool) or not isinstance(epsilon, (int, float)) or epsilon <= 0:
        raise ValueError("epsilon debe ser un número positivo")
    mean = np.mean(x, axis=-1, keepdims=True)
    centered = x - mean
    variance = np.mean(centered * centered, axis=-1, keepdims=True)
    inverse_std = 1.0 / np.sqrt(variance + epsilon)
    normalized = centered * inverse_std
    output = normalized * scale + shift
    cache = (normalized, inverse_std, scale, x.shape)
    return output.astype(np.float32), cache


def layer_norm_backward(
    output_gradient: np.ndarray,
    cache: tuple[np.ndarray, np.ndarray, np.ndarray, tuple[int, ...]],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Devuelve gradientes respecto a inputs, gamma y beta."""
    normalized, inverse_std, gamma, input_shape = cache
    grad = _finite_array(output_gradient, "output_gradient")
    if grad.shape != input_shape:
        raise ValueError("output_gradient debe coincidir con la forma de inputs")
    axes = tuple(range(grad.ndim - 1))
    grad_scale = grad * gamma
    width = input_shape[-1]
    input_gradient = (inverse_std / width) * (
        width * grad_scale
        - np.sum(grad_scale, axis=-1, keepdims=True)
        - normalized * np.sum(grad_scale * normalized, axis=-1, keepdims=True)
    )
    gamma_gradient = np.sum(grad * normalized, axis=axes) if axes else grad * normalized
    beta_gradient = np.sum(grad, axis=axes) if axes else grad
    return (
        input_gradient.astype(np.float32),
        gamma_gradient.astype(np.float32),
        beta_gradient.astype(np.float32),
    )


def gelu_forward(
    inputs: np.ndarray,
) -> tuple[np.ndarray, tuple[np.ndarray, np.ndarray]]:
    """GELU aproximada con tanh, igual a la usada en el Transformer G0."""
    x = _finite_array(inputs, "inputs")
    coefficient = np.sqrt(np.float32(2.0 / np.pi))
    inner = coefficient * (x + np.float32(0.044715) * x**3)
    tanh_inner = np.tanh(inner)
    output = np.float32(0.5) * x * (np.float32(1.0) + tanh_inner)
    return output.astype(np.float32), (x, tanh_inner)


def gelu_backward(
    output_gradient: np.ndarray,
    cache: tuple[np.ndarray, np.ndarray],
) -> np.ndarray:
    """Deriva la aproximación tanh de GELU respecto a sus entradas."""
    x, tanh_inner = cache
    grad = _finite_array(output_gradient, "output_gradient")
    if grad.shape != x.shape:
        raise ValueError("output_gradient debe coincidir con la forma de inputs")
    coefficient = np.sqrt(np.float32(2.0 / np.pi))
    inner_derivative = coefficient * (
        np.float32(1.0) + np.float32(3.0 * 0.044715) * x**2
    )
    derivative = (
        np.float32(0.5) * (np.float32(1.0) + tanh_inner)
        + np.float32(0.5) * x * (np.float32(1.0) - tanh_inner**2) * inner_derivative
    )
    return (grad * derivative).astype(np.float32)


__all__ = [
    "gelu_backward",
    "gelu_forward",
    "layer_norm_backward",
    "layer_norm_forward",
    "linear_backward",
    "linear_forward",
]

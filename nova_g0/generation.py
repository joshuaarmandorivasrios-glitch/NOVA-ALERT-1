"""Generación autoregresiva básica para Nova G0."""

from __future__ import annotations

import math

import numpy as np

from .model import TransformerG0


def _validate_sampling(
    temperature: float,
    top_k: int | None,
    top_p: float,
    eos_token_id: int | None,
    vocab_size: int,
) -> None:
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)):
        raise TypeError("temperature debe ser numérico")
    if not math.isfinite(temperature) or temperature < 0:
        raise ValueError("temperature debe ser finita y >= 0")
    if top_k is not None:
        if isinstance(top_k, bool) or not isinstance(top_k, int):
            raise TypeError("top_k debe ser int o None")
        if not 1 <= top_k <= vocab_size:
            raise ValueError("top_k debe estar entre 1 y vocab_size")
    if isinstance(top_p, bool) or not isinstance(top_p, (int, float)):
        raise TypeError("top_p debe ser numérico")
    if not math.isfinite(top_p) or not 0 < top_p <= 1:
        raise ValueError("top_p debe estar en (0, 1]")
    if eos_token_id is not None:
        if isinstance(eos_token_id, bool) or not isinstance(eos_token_id, int):
            raise TypeError("eos_token_id debe ser int o None")
        if not 0 <= eos_token_id < vocab_size:
            raise ValueError("eos_token_id fuera del vocabulario")


def _sample_token(
    logits: np.ndarray,
    rng: np.random.Generator,
    *,
    temperature: float,
    top_k: int | None,
    top_p: float,
) -> int:
    scores = np.asarray(logits, dtype=np.float64)
    if scores.ndim != 1 or scores.size == 0 or not np.all(np.isfinite(scores)):
        raise ValueError("logits deben ser un vector no vacío y finito")
    if temperature == 0:
        return int(np.argmax(scores))

    # Centrar antes de dividir evita overflow positivo al escalar logits
    # grandes. Diferencias negativas que excedan float64 pueden convertirse
    # en -inf de forma segura: su probabilidad softmax es exactamente cero.
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        scores = scores - np.max(scores)
        scores = scores / temperature

    if top_k is not None and top_k < scores.size:
        keep = np.argpartition(scores, -top_k)[-top_k:]
        filtered = np.full(scores.shape, -np.inf, dtype=np.float64)
        filtered[keep] = scores[keep]
        scores = filtered

    shifted = scores - np.max(scores)
    probabilities = np.exp(shifted)
    probabilities /= probabilities.sum()

    if top_p < 1:
        order = np.argsort(probabilities)[::-1]
        cumulative = np.cumsum(probabilities[order])
        remove = cumulative - probabilities[order] >= top_p
        probabilities[order[remove]] = 0.0
        probabilities /= probabilities.sum()

    return int(rng.choice(scores.size, p=probabilities))


def generate(
    model: TransformerG0,
    prompt_token_ids: list[int] | tuple[int, ...],
    *,
    max_new_tokens: int = 32,
    temperature: float = 1.0,
    top_k: int | None = None,
    top_p: float = 1.0,
    seed: int | None = None,
    eos_token_id: int | None = None,
    use_cache: bool = False,
) -> list[int]:
    """Genera IDs nuevos; el prompt no se incluye en el resultado.

    temperature=0 usa greedy. El contexto se recorta al límite del modelo.
    Por defecto recalcula el forward completo; use_cache=True activa KV cache.
    """
    if not isinstance(use_cache, bool):
        raise TypeError("use_cache debe ser bool")
    if use_cache:
        # Importación local para evitar ciclo: inference reutiliza el muestreador
        # y las validaciones de este módulo.
        from .inference import generate_cached
        return generate_cached(
            model, prompt_token_ids, max_new_tokens=max_new_tokens,
            temperature=temperature, top_k=top_k, top_p=top_p,
            seed=seed, eos_token_id=eos_token_id,
        )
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

    prompt = list(prompt_token_ids)
    for index, token_id in enumerate(prompt):
        if isinstance(token_id, bool) or not isinstance(token_id, (int, np.integer)):
            raise TypeError(f"token_id en posición {index} debe ser int")
        if not 0 <= int(token_id) < model.config.vocab_size:
            raise ValueError(f"token_id fuera de rango en posición {index}")
    prompt = [int(token_id) for token_id in prompt]
    _validate_sampling(temperature, top_k, top_p, eos_token_id, model.config.vocab_size)
    if max_new_tokens == 0:
        return []

    rng = np.random.default_rng(seed)
    generated: list[int] = []
    context = prompt.copy()
    for _ in range(max_new_tokens):
        window = context[-model.config.max_context:]
        logits = model.next_token_logits(window)
        token_id = _sample_token(
            logits, rng, temperature=temperature, top_k=top_k, top_p=top_p
        )
        generated.append(token_id)
        if eos_token_id is not None and token_id == eos_token_id:
            break
        context.append(token_id)
    return generated


__all__ = ["generate"]

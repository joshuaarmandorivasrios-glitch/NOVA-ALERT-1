"""Generación autoregresiva para Nova G0, con controles opcionales de repetición."""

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
    repetition_penalty: float = 1.0,
    no_repeat_ngram_size: int = 0,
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
    if isinstance(repetition_penalty, bool) or not isinstance(repetition_penalty, (int, float)):
        raise TypeError("repetition_penalty debe ser numérico")
    if not math.isfinite(repetition_penalty) or repetition_penalty < 1.0:
        raise ValueError("repetition_penalty debe ser finito y >= 1")
    if isinstance(no_repeat_ngram_size, bool) or not isinstance(no_repeat_ngram_size, int):
        raise TypeError("no_repeat_ngram_size debe ser int")
    if no_repeat_ngram_size < 0:
        raise ValueError("no_repeat_ngram_size debe ser >= 0")


def _apply_repetition_controls(
    logits: np.ndarray,
    history: list[int],
    *,
    repetition_penalty: float,
    no_repeat_ngram_size: int,
) -> np.ndarray:
    """Ajusta logits según el historial; 1.0 y 0 desactivan ambos controles."""
    scores = np.asarray(logits, dtype=np.float64).copy()
    if repetition_penalty > 1.0:
        for token_id in set(history):
            if 0 <= token_id < scores.size:
                scores[token_id] = (
                    scores[token_id] * repetition_penalty
                    if scores[token_id] < 0
                    else scores[token_id] / repetition_penalty
                )
    if no_repeat_ngram_size:
        size = no_repeat_ngram_size
        if size == 1:
            banned = set(history)
        elif len(history) >= size - 1:
            prefix = history[-(size - 1):]
            banned = {
                history[index + size - 1]
                for index in range(len(history) - size + 1)
                if history[index:index + size - 1] == prefix
            }
        else:
            banned = set()
        banned = {token for token in banned if 0 <= token < scores.size}
        if len(banned) >= scores.size:
            raise ValueError("no_repeat_ngram_size bloqueó todo el vocabulario")
        # Valor finito extremo: conserva la validación estricta de logits y
        # obtiene probabilidad numéricamente nula tras el desplazamiento softmax.
        for token_id in banned:
            scores[token_id] = -1e300
    return scores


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
    repetition_penalty: float = 1.0,
    no_repeat_ngram_size: int = 0,
) -> list[int]:
    """Genera IDs nuevos; el prompt no se incluye en el resultado.

    temperature=0 usa greedy. Los controles de repetición están desactivados
    por defecto. En tokenizadores byte-level actúan sobre bytes, no palabras.
    """
    if not isinstance(use_cache, bool):
        raise TypeError("use_cache debe ser bool")
    if use_cache:
        from .inference import generate_cached
        return generate_cached(
            model, prompt_token_ids, max_new_tokens=max_new_tokens,
            temperature=temperature, top_k=top_k, top_p=top_p,
            seed=seed, eos_token_id=eos_token_id,
            repetition_penalty=repetition_penalty,
            no_repeat_ngram_size=no_repeat_ngram_size,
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
    _validate_sampling(
        temperature, top_k, top_p, eos_token_id, model.config.vocab_size,
        repetition_penalty, no_repeat_ngram_size,
    )
    if max_new_tokens == 0:
        return []

    rng = np.random.default_rng(seed)
    generated: list[int] = []
    context = prompt.copy()
    for _ in range(max_new_tokens):
        window = context[-model.config.max_context:]
        logits = model.next_token_logits(window)
        adjusted = _apply_repetition_controls(
            logits, window, repetition_penalty=repetition_penalty,
            no_repeat_ngram_size=no_repeat_ngram_size,
        )
        token_id = _sample_token(
            adjusted, rng, temperature=temperature, top_k=top_k, top_p=top_p
        )
        generated.append(token_id)
        if eos_token_id is not None and token_id == eos_token_id:
            break
        context.append(token_id)
    return generated


__all__ = ["generate"]

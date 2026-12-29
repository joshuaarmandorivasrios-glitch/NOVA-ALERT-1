"""Comparación reproducible de generación normal y KV cache en Nova G0.

No entrena ni modifica pesos/datos. La salida informa tiempos observados;
no impone que KV cache sea más rápida en todos los dispositivos.
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
import sys
from pathlib import Path

# Al ejecutar `python scripts/...py`, Python coloca scripts/ y no la raíz
# del repositorio en sys.path. Añadimos la raíz para resolver nova_g0 sin
# exigir PYTHONPATH ni instalación editable del proyecto.
_REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(_REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPOSITORY_ROOT))

from nova_g0.generation import generate
from nova_g0.model import TransformerConfig, TransformerG0


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round((len(ordered) - 1) * fraction))))
    return ordered[index]


def measure(model, prompt, new_tokens: int, repeats: int, use_cache: bool) -> dict:
    durations = []
    outputs = []
    for _ in range(repeats):
        start = time.perf_counter()
        output = generate(
            model, prompt, max_new_tokens=new_tokens, temperature=0,
            use_cache=use_cache,
        )
        durations.append(time.perf_counter() - start)
        outputs.append(output)
    if any(output != outputs[0] for output in outputs[1:]):
        raise RuntimeError("la generación greedy no fue determinista")
    return {
        "mode": "kv_cache" if use_cache else "full_forward",
        "seconds_median": statistics.median(durations),
        "seconds_p95": percentile(durations, 0.95),
        "tokens_per_second_median": (
            len(outputs[0]) / statistics.median(durations)
            if statistics.median(durations) > 0 else None
        ),
        "generated_tokens": len(outputs[0]),
        "output_token_ids": outputs[0],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--prompt-length", type=int, default=24)
    parser.add_argument("--new-tokens", type=int, default=24)
    parser.add_argument("--seed", type=int, default=28028)
    args = parser.parse_args()
    if args.repeats < 1 or args.prompt_length < 1 or args.new_tokens < 1:
        parser.error("repeats, prompt-length y new-tokens deben ser >= 1")

    config = TransformerConfig()
    if args.prompt_length > config.max_context:
        parser.error("prompt-length supera max_context")
    model = TransformerG0(config, seed=args.seed)
    prompt = [((index * 37) + 11) % config.vocab_size for index in range(args.prompt_length)]

    # Calentamiento fuera de las mediciones.
    generate(model, prompt, max_new_tokens=min(2, args.new_tokens), temperature=0)
    full = measure(model, prompt, args.new_tokens, args.repeats, False)
    cached = measure(model, prompt, args.new_tokens, args.repeats, True)
    equivalent = full["output_token_ids"] == cached["output_token_ids"]
    if not equivalent:
        raise RuntimeError("full_forward y kv_cache generaron secuencias distintas")

    print(json.dumps({
        "schema": "nova-g0-28-inference-benchmark-v1",
        "seed": args.seed,
        "parameters": model.parameter_count,
        "max_context": config.max_context,
        "prompt_length": args.prompt_length,
        "requested_new_tokens": args.new_tokens,
        "repeats": args.repeats,
        "outputs_equivalent": equivalent,
        "full_forward": full,
        "kv_cache": cached,
        "speedup_ratio_median": (
            full["seconds_median"] / cached["seconds_median"]
            if cached["seconds_median"] > 0 else None
        ),
        "limitations": [
            "benchmark sintético de IDs; no mide calidad lingüística",
            "tiempos dependientes del dispositivo, carga y versión de NumPy",
            "la caché usa memoria adicional; este script no mide RAM pico",
            "no se exige que KV cache sea más rápida para prompts cortos",
        ],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

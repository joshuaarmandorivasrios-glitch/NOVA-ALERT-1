"""Tokenizador BPE experimental con fallback byte-level y gate de aprobación.

Este candidato es independiente del ByteTokenizer y no cambia checkpoints G0.
Solo acepta registros con revisión editorial, licencia y privacidad aprobadas.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Iterable, Mapping


@dataclass(frozen=True)
class TokenizerTrainingRecord:
    """Registro explícitamente aprobado para construir el vocabulario."""

    record_id: str
    text: str
    provenance_id: str
    review_status: str
    license_status: str
    privacy_status: str


class SubwordTokenizer:
    """BPE determinista sobre bytes UTF-8, con reversibilidad exacta."""

    schema_version = 1
    base_vocab_size = 256

    def __init__(self, merges: Iterable[tuple[int, int]] = ()) -> None:
        self.merges: list[tuple[int, int]] = []
        self._token_bytes: list[bytes] = [bytes((value,)) for value in range(256)]
        for index, pair in enumerate(merges):
            if not isinstance(pair, (tuple, list)) or len(pair) != 2:
                raise ValueError(f"merge {index} debe contener dos IDs")
            left, right = pair
            if any(isinstance(value, bool) or not isinstance(value, int) for value in pair):
                raise TypeError(f"merge {index} debe contener IDs enteros")
            if not 0 <= left < len(self._token_bytes) or not 0 <= right < len(self._token_bytes):
                raise ValueError(f"merge {index} referencia un token inexistente")
            self.merges.append((left, right))
            self._token_bytes.append(self._token_bytes[left] + self._token_bytes[right])

    @property
    def vocab_size(self) -> int:
        return len(self._token_bytes)

    @property
    def fingerprint(self) -> str:
        payload = {
            "schema_version": self.schema_version,
            "base_vocab_size": self.base_vocab_size,
            "merges": [list(pair) for pair in self.merges],
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    @classmethod
    def train_from_records(
        cls,
        records: Iterable[TokenizerTrainingRecord],
        *,
        vocab_size: int = 512,
        min_pair_frequency: int = 2,
    ) -> "SubwordTokenizer":
        """Aprende merges únicamente de registros con las tres revisiones aprobadas.

        No se conservan los textos de entrenamiento dentro del tokenizador.
        """
        if isinstance(vocab_size, bool) or not isinstance(vocab_size, int):
            raise TypeError("vocab_size debe ser int")
        if not cls.base_vocab_size <= vocab_size <= 65536:
            raise ValueError("vocab_size debe estar entre 256 y 65536")
        if isinstance(min_pair_frequency, bool) or not isinstance(min_pair_frequency, int):
            raise TypeError("min_pair_frequency debe ser int")
        if min_pair_frequency < 2:
            raise ValueError("min_pair_frequency debe ser >= 2")

        items = list(records)
        if not items:
            raise ValueError("se requiere al menos un registro aprobado")
        seen_ids: set[str] = set()
        sequences: list[list[int]] = []
        for index, record in enumerate(items):
            if not isinstance(record, TokenizerTrainingRecord):
                raise TypeError(f"record en posición {index} debe ser TokenizerTrainingRecord")
            for field in ("record_id", "provenance_id"):
                value = getattr(record, field)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{field} no puede estar vacío")
            if record.record_id in seen_ids:
                raise ValueError(f"record_id duplicado: {record.record_id}")
            seen_ids.add(record.record_id)
            for field in ("review_status", "license_status", "privacy_status"):
                if getattr(record, field) != "approved":
                    raise ValueError(f"registro {record.record_id}: {field} debe ser approved")
            if not isinstance(record.text, str):
                raise TypeError(f"text del registro {record.record_id} debe ser str")
            if record.text:
                sequences.append(list(record.text.encode("utf-8")))

        if not sequences:
            raise ValueError("los registros aprobados no contienen texto entrenable")

        merges: list[tuple[int, int]] = []
        current_vocab_size = cls.base_vocab_size
        while current_vocab_size < vocab_size:
            counts: Counter[tuple[int, int]] = Counter()
            for sequence in sequences:
                counts.update(zip(sequence, sequence[1:]))
            if not counts:
                break
            highest = max(counts.values())
            if highest < min_pair_frequency:
                break
            pair = min(pair for pair, count in counts.items() if count == highest)
            new_id = current_vocab_size
            for sequence_index, sequence in enumerate(sequences):
                merged: list[int] = []
                position = 0
                while position < len(sequence):
                    if (
                        position + 1 < len(sequence)
                        and (sequence[position], sequence[position + 1]) == pair
                    ):
                        merged.append(new_id)
                        position += 2
                    else:
                        merged.append(sequence[position])
                        position += 1
                sequences[sequence_index] = merged
            merges.append(pair)
            current_vocab_size += 1
        return cls(merges)

    def encode(self, text: str) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text debe ser str")
        tokens = list(text.encode("utf-8"))
        for merge_index, pair in enumerate(self.merges):
            new_id = self.base_vocab_size + merge_index
            merged: list[int] = []
            position = 0
            while position < len(tokens):
                if (
                    position + 1 < len(tokens)
                    and (tokens[position], tokens[position + 1]) == pair
                ):
                    merged.append(new_id)
                    position += 2
                else:
                    merged.append(tokens[position])
                    position += 1
            tokens = merged
        return tokens

    def encode_batch(self, texts: Iterable[str]) -> list[list[int]]:
        return [self.encode(text) for text in texts]

    def decode(
        self, token_ids: Iterable[int], *, errors: str = "strict"
    ) -> str:
        if errors not in ("strict", "replace", "ignore"):
            raise ValueError("errors debe ser strict, replace o ignore")
        output = bytearray()
        for index, token_id in enumerate(token_ids):
            if isinstance(token_id, bool) or not isinstance(token_id, int):
                raise TypeError(f"token_id en posición {index} debe ser int")
            if not 0 <= token_id < self.vocab_size:
                raise ValueError(f"token_id fuera del vocabulario en posición {index}")
            output.extend(self._token_bytes[token_id])
        return bytes(output).decode("utf-8", errors=errors)

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "base_vocab_size": self.base_vocab_size,
            "vocab_size": self.vocab_size,
            "merges": [list(pair) for pair in self.merges],
            "fingerprint": self.fingerprint,
        }

    @classmethod
    def from_dict(cls, payload: Mapping) -> "SubwordTokenizer":
        if not isinstance(payload, Mapping):
            raise TypeError("payload debe ser un mapping")
        if payload.get("schema_version") != cls.schema_version:
            raise ValueError("schema_version incompatible")
        if payload.get("base_vocab_size") != cls.base_vocab_size:
            raise ValueError("base_vocab_size incompatible")
        merges = payload.get("merges")
        if not isinstance(merges, list):
            raise ValueError("merges debe ser una lista")
        tokenizer = cls(merges)
        if payload.get("vocab_size") != tokenizer.vocab_size:
            raise ValueError("vocab_size no coincide con merges")
        if payload.get("fingerprint") != tokenizer.fingerprint:
            raise ValueError("fingerprint del tokenizador no coincide")
        return tokenizer

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, indent=2)

    @classmethod
    def from_json(cls, content: str) -> "SubwordTokenizer":
        if not isinstance(content, str):
            raise TypeError("content debe ser str")
        try:
            payload = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError("JSON de tokenizador inválido") from exc
        return cls.from_dict(payload)


__all__ = ["SubwordTokenizer", "TokenizerTrainingRecord"]

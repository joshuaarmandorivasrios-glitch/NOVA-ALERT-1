"""Runtime conversacional offline para un checkpoint propio de NOVA G0.

El runtime no usa APIs externas ni modelos de terceros. Los pesos aprendidos
se guardan en el checkpoint; el historial conversacional se guarda aparte.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .byte_tokenizer import ByteTokenizer
from .checkpoint import load_checkpoint
from .generation import generate
from .model import TransformerG0
from .private_training import TRAINING_FORMAT


class NovaPrivateAssistant:
    """Asistente local mínimo que genera con su propio Transformer entrenado."""

    session_schema = "nova-private-session-v1"

    def __init__(
        self,
        model: TransformerG0,
        checkpoint_metadata: dict[str, Any],
        *,
        max_history_turns: int = 8,
    ) -> None:
        if not isinstance(model, TransformerG0):
            raise TypeError("model debe ser TransformerG0")
        if model.config.vocab_size != ByteTokenizer.vocab_size:
            raise ValueError("el runtime estable requiere ByteTokenizer con vocabulario 256")
        if isinstance(max_history_turns, bool) or not isinstance(max_history_turns, int):
            raise TypeError("max_history_turns debe ser int")
        if max_history_turns < 1:
            raise ValueError("max_history_turns debe ser >= 1")
        if not isinstance(checkpoint_metadata, dict):
            raise TypeError("checkpoint_metadata debe ser dict")
        if checkpoint_metadata.get("training_format") != TRAINING_FORMAT:
            raise ValueError("el checkpoint no procede del entrenamiento conversacional privado")
        if checkpoint_metadata.get("training_enabled") is not True:
            raise ValueError("el checkpoint no acredita entrenamiento habilitado")
        if checkpoint_metadata.get("human_review_required") is not False:
            raise ValueError("el checkpoint no acredita revisión humana completada")
        if int(checkpoint_metadata.get("training_eligible_records", 0)) < 1:
            raise ValueError("el checkpoint no contiene registros de entrenamiento acreditados")

        self.model = model
        self.metadata = dict(checkpoint_metadata)
        self.tokenizer = ByteTokenizer()
        self.max_history_turns = max_history_turns
        self.history: list[tuple[str, str]] = []

    @classmethod
    def from_checkpoint(
        cls,
        checkpoint_path: str | os.PathLike[str],
        *,
        max_history_turns: int = 8,
    ) -> "NovaPrivateAssistant":
        model, _optimizer, metadata = load_checkpoint(checkpoint_path)
        return cls(model, metadata, max_history_turns=max_history_turns)

    def _prompt(self, user_text: str) -> list[int]:
        turns = self.history[-self.max_history_turns * 2:]
        pieces: list[str] = []
        for role, content in turns:
            label = "Usuario" if role == "user" else "NOVA"
            pieces.append(f"\n{label}: {content}")
        pieces.append(f"\nUsuario: {user_text}\nNOVA: ")
        ids = self.tokenizer.encode("".join(pieces))
        limit = self.model.config.max_context
        if len(ids) > limit:
            ids = ids[-limit:]
            while ids and 0x80 <= ids[0] <= 0xBF:
                ids.pop(0)
        if not ids:
            raise ValueError("el prompt quedó vacío después de limitar el contexto")
        return ids

    def reply(
        self,
        user_text: str,
        *,
        max_new_tokens: int = 96,
        temperature: float = 0.75,
        top_k: int = 40,
        top_p: float = 0.92,
        seed: int | None = None,
    ) -> str:
        if not isinstance(user_text, str):
            raise TypeError("user_text debe ser str")
        if not user_text.strip():
            raise ValueError("el mensaje no puede estar vacío")
        if len(user_text) > 20_000:
            raise ValueError("el mensaje supera 20.000 caracteres")
        if isinstance(max_new_tokens, bool) or not isinstance(max_new_tokens, int):
            raise TypeError("max_new_tokens debe ser int")
        if not 1 <= max_new_tokens <= 512:
            raise ValueError("max_new_tokens debe estar entre 1 y 512")

        prompt_ids = self._prompt(user_text)
        output_ids = generate(
            self.model,
            prompt_ids,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_k=min(top_k, self.model.config.vocab_size),
            top_p=top_p,
            seed=seed,
            use_cache=True,
            # Byte-level: no se aplican penalizaciones por palabra.
            repetition_penalty=1.0,
            no_repeat_ngram_size=0,
        )
        # El corpus conversacional termina cada respuesta con salto de línea.
        # Se usa ese límite aprendido como cierre simple de turno.
        if 10 in output_ids:
            output_ids = output_ids[:output_ids.index(10)]
        answer = self.tokenizer.decode(output_ids, errors="replace").strip()
        if not answer:
            answer = "No pude formar una respuesta. ¿Puedes expresarlo de otra manera?"
        self.history.extend((("user", user_text), ("assistant", answer)))
        return answer

    def clear_history(self) -> None:
        self.history.clear()

    def save_session(self, path: str | os.PathLike[str]) -> Path:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        document = {
            "schema": self.session_schema,
            "model": {
                "seed": self.model.seed,
                "config": {
                    "vocab_size": self.model.config.vocab_size,
                    "max_context": self.model.config.max_context,
                    "d_model": self.model.config.d_model,
                    "num_heads": self.model.config.num_heads,
                    "num_layers": self.model.config.num_layers,
                    "d_ff": self.model.config.d_ff,
                },
                "train_sha256": self.metadata.get("train_sha256"),
                "training_format": self.metadata.get("training_format"),
            },
            "history": [{"role": role, "content": content} for role, content in self.history],
        }
        temporary = destination.with_name(destination.name + ".tmp")
        try:
            with temporary.open("w", encoding="utf-8") as stream:
                json.dump(document, stream, ensure_ascii=False, sort_keys=True, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        finally:
            if temporary.exists():
                temporary.unlink()
        return destination

    def load_session(self, path: str | os.PathLike[str]) -> None:
        source = Path(path)
        with source.open("r", encoding="utf-8") as stream:
            document = json.load(stream)
        if not isinstance(document, dict) or document.get("schema") != self.session_schema:
            raise ValueError("archivo de conversación incompatible")
        model_info = document.get("model")
        expected_config = {
            "vocab_size": self.model.config.vocab_size,
            "max_context": self.model.config.max_context,
            "d_model": self.model.config.d_model,
            "num_heads": self.model.config.num_heads,
            "num_layers": self.model.config.num_layers,
            "d_ff": self.model.config.d_ff,
        }
        if not isinstance(model_info, dict) or model_info.get("config") != expected_config:
            raise ValueError("la conversación pertenece a otra arquitectura de NOVA")
        if model_info.get("train_sha256") != self.metadata.get("train_sha256"):
            raise ValueError("la conversación pertenece a otro checkpoint de NOVA")
        raw_history = document.get("history")
        if not isinstance(raw_history, list) or len(raw_history) > 10_000:
            raise ValueError("historial inválido o demasiado grande")
        restored: list[tuple[str, str]] = []
        expected_role = "user"
        for index, item in enumerate(raw_history):
            if not isinstance(item, dict) or set(item) != {"role", "content"}:
                raise ValueError(f"turno {index} inválido")
            if item["role"] != expected_role or not isinstance(item["content"], str):
                raise ValueError(f"orden o contenido inválido en turno {index}")
            if not item["content"] or len(item["content"]) > 20_000:
                raise ValueError(f"contenido inválido en turno {index}")
            restored.append((item["role"], item["content"]))
            expected_role = "assistant" if expected_role == "user" else "user"
        if len(restored) % 2:
            raise ValueError("el historial debe terminar con un turno assistant")
        self.history = restored


__all__ = ["NovaPrivateAssistant"]

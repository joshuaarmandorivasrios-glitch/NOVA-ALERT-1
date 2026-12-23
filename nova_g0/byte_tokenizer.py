"""Tokenizador byte-level UTF-8 para el experimento Nova G0.

Cada byte UTF-8 se representa con un ID entre 0 y 255. No aprende vocabulario
ni usa pesos, embeddings o dependencias de modelos preentrenados.
"""

from __future__ import annotations


class ByteTokenizer:
    """Codifica texto UTF-8 en IDs de byte y reconstruye texto desde esos IDs."""

    vocab_size = 256
    pad_token_id = None
    bos_token_id = None
    eos_token_id = None

    def encode(self, text: str) -> list[int]:
        """Devuelve los bytes UTF-8 del texto como enteros de 0 a 255."""
        if not isinstance(text, str):
            raise TypeError("text debe ser str")
        return list(text.encode("utf-8"))

    def decode(self, token_ids: list[int] | tuple[int, ...], *, errors: str = "replace") -> str:
        """Decodifica IDs UTF-8; por defecto reemplaza secuencias incompletas.

        errors='strict' permite detectar secuencias UTF-8 incompletas o inválidas.
        """
        if not isinstance(token_ids, (list, tuple)):
            raise TypeError("token_ids debe ser list[int] o tuple[int, ...]")
        values: list[int] = []
        for index, token_id in enumerate(token_ids):
            if isinstance(token_id, bool) or not isinstance(token_id, int):
                raise TypeError(f"token_id en posición {index} debe ser int")
            if not 0 <= token_id < self.vocab_size:
                raise ValueError(f"token_id fuera de rango en posición {index}: {token_id}")
            values.append(token_id)
        return bytes(values).decode("utf-8", errors=errors)

    def encode_batch(self, texts: list[str] | tuple[str, ...]) -> list[list[int]]:
        """Codifica una colección de textos sin añadir padding."""
        if not isinstance(texts, (list, tuple)):
            raise TypeError("texts debe ser list[str] o tuple[str, ...]")
        return [self.encode(text) for text in texts]

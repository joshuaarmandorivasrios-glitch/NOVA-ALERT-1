"""Detección conservadora de datos personales y secretos en texto del corpus.

El escáner devuelve únicamente categorías estables; nunca devuelve coincidencias,
fragmentos del documento ni valores detectados.
"""
from __future__ import annotations

import re

EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
PHONE_RE = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")
PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----", re.I
)
CREDENTIAL_ASSIGNMENT_RE = re.compile(
    r"""(?ix)
    \b(?:api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|
       password|passwd|secret|refresh[_-]?token)\b
    \s*[:=]\s*["']?[^\s"' ,;]{8,}
    """
)
BEARER_RE = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{12,}")
KNOWN_TOKEN_RE = re.compile(
    r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"xox[baprs]-[A-Za-z0-9-]{12,}|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,})\b"
)


def scan_sensitive_text(text: str) -> tuple[str, ...]:
    """Devuelve etiquetas de riesgo sin filtrar valores ni texto del documento."""
    if not isinstance(text, str):
        raise TypeError("El texto para análisis de privacidad debe ser str.")
    findings = []
    if EMAIL_RE.search(text) or PHONE_RE.search(text):
        findings.append("possible_personal_contact")
    if PRIVATE_KEY_RE.search(text):
        findings.append("private_key_material")
    if CREDENTIAL_ASSIGNMENT_RE.search(text) or BEARER_RE.search(text) or KNOWN_TOKEN_RE.search(text):
        findings.append("possible_credential")
    return tuple(findings)

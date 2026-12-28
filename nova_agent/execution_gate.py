"""Fail-closed policy gate for a future isolated test runner.

This module evaluates trusted backend evidence only. It never executes code.
"""
from __future__ import annotations

from dataclasses import dataclass
import re


_BACKEND_ID_RE = re.compile(r"[a-z][a-z0-9_.-]{1,63}")

_REQUIRED_CONTROLS = (
    "backend_verified",
    "filesystem_isolated",
    "network_disabled",
    "process_isolated",
    "resource_limits_enforced",
    "source_read_only",
    "scratch_workspace",
    "timeout_enforced",
    "output_limited",
)


@dataclass(frozen=True)
class SandboxEvidence:
    """Claims produced by a trusted, locally configured backend adapter.

    These values must never be populated directly from a model plan or user
    request. This data class is a policy contract, not a security boundary.
    """
    backend_id: str
    backend_verified: bool = False
    filesystem_isolated: bool = False
    network_disabled: bool = False
    process_isolated: bool = False
    resource_limits_enforced: bool = False
    source_read_only: bool = False
    scratch_workspace: bool = False
    timeout_enforced: bool = False
    output_limited: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.backend_id, str) or not _BACKEND_ID_RE.fullmatch(self.backend_id):
            raise ValueError("Identificador de backend inválido.")
        for field_name in _REQUIRED_CONTROLS:
            if type(getattr(self, field_name)) is not bool:
                raise ValueError(f"{field_name} debe ser booleano.")


@dataclass(frozen=True)
class ExecutionGateDecision:
    allowed: bool
    backend_id: str | None
    missing_controls: tuple[str, ...]
    reason: str


def evaluate_execution_gate(
    evidence: SandboxEvidence | None,
    *,
    trusted_backend_ids: frozenset[str] = frozenset(),
) -> ExecutionGateDecision:
    """Decide si la evidencia satisface la política; jamás inicia ejecución."""
    if evidence is None:
        return ExecutionGateDecision(
            False, None, _REQUIRED_CONTROLS, "sandbox_evidence_missing"
        )
    if not isinstance(evidence, SandboxEvidence):
        return ExecutionGateDecision(
            False, None, _REQUIRED_CONTROLS, "sandbox_evidence_invalid"
        )
    if evidence.backend_id not in trusted_backend_ids:
        return ExecutionGateDecision(
            False, evidence.backend_id, _REQUIRED_CONTROLS,
            "backend_not_in_local_trust_allowlist",
        )

    missing = tuple(
        name for name in _REQUIRED_CONTROLS
        if getattr(evidence, name) is not True
    )
    if missing:
        return ExecutionGateDecision(
            False, evidence.backend_id, missing, "required_isolation_controls_missing"
        )
    return ExecutionGateDecision(
        False, evidence.backend_id, (),
        "policy_satisfied_but_execution_not_implemented",
    )

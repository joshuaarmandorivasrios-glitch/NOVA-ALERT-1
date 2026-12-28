"""Runtime seguro inicial para NOVA Personal (J1).

No ejecuta comandos, no accede al sistema de archivos y no conecta dispositivos
por sí mismo. Solo invoca handlers explícitamente registrados por el integrador.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any, Callable, Mapping
from uuid import uuid4


class AgentError(ValueError):
    """Error de contrato o política del runtime."""


class ToolRisk:
    QUERY = 0
    REVERSIBLE = 1
    SENSITIVE = 2
    CRITICAL = 3


class StepStatus:
    SIMULATED = "simulated"
    EXECUTED = "executed"
    BLOCKED = "blocked"
    FAILED = "failed"


@dataclass(frozen=True)
class ToolResult:
    success: bool
    output: Any = None
    verified: bool = False
    evidence: tuple[str, ...] = ()
    error_code: str | None = None


ToolHandler = Callable[[Mapping[str, Any]], ToolResult]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    risk: int
    required_args: tuple[str, ...] = ()
    allowed_args: tuple[str, ...] = ()
    handler: ToolHandler | None = field(default=None, compare=False, repr=False)

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,63}", self.name):
            raise AgentError("Nombre de herramienta inválido.")
        if self.risk not in (ToolRisk.QUERY, ToolRisk.REVERSIBLE,
                             ToolRisk.SENSITIVE, ToolRisk.CRITICAL):
            raise AgentError("Nivel de riesgo inválido.")
        if set(self.required_args) - set(self.allowed_args):
            raise AgentError("Los argumentos obligatorios deben estar permitidos.")
        if len(set(self.allowed_args)) != len(self.allowed_args):
            raise AgentError("Argumentos duplicados en la herramienta.")


class ToolRegistry:
    """Registro allowlist: no existe resolución dinámica de funciones."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise AgentError("La herramienta ya está registrada.")
        self._tools[spec.name] = spec

    def get(self, name: str) -> ToolSpec:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise AgentError("Herramienta no registrada.") from exc

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tools))


@dataclass(frozen=True)
class PlanStep:
    step_id: str
    tool: str
    args: Mapping[str, Any]
    purpose: str


@dataclass(frozen=True)
class AgentPlan:
    plan_id: str
    goal: str
    steps: tuple[PlanStep, ...]
    created_at: str


class Planner:
    """Convierte pasos estructurados en un plan validado; no simula comprensión LLM."""

    MAX_STEPS = 20
    MAX_GOAL_LENGTH = 1000

    def create_plan(self, goal: str, steps: list[Mapping[str, Any]]) -> AgentPlan:
        if not isinstance(goal, str) or not goal.strip():
            raise AgentError("El objetivo no puede estar vacío.")
        if len(goal) > self.MAX_GOAL_LENGTH:
            raise AgentError("El objetivo supera el límite permitido.")
        if not isinstance(steps, list) or not steps or len(steps) > self.MAX_STEPS:
            raise AgentError("El plan debe contener entre 1 y 20 pasos.")
        built: list[PlanStep] = []
        for index, raw in enumerate(steps, 1):
            if not isinstance(raw, Mapping):
                raise AgentError("Cada paso debe ser un objeto.")
            if set(raw) != {"tool", "args", "purpose"}:
                raise AgentError("Cada paso debe declarar solo tool, args y purpose.")
            tool = raw["tool"]
            args = raw["args"]
            purpose = raw["purpose"]
            if not isinstance(tool, str) or not isinstance(args, Mapping):
                raise AgentError("Herramienta o argumentos inválidos.")
            if not isinstance(purpose, str) or not purpose.strip() or len(purpose) > 500:
                raise AgentError("Propósito inválido.")
            built.append(PlanStep(f"step-{index:02d}", tool, dict(args), purpose.strip()))
        return AgentPlan(
            plan_id=str(uuid4()),
            goal=goal.strip(),
            steps=tuple(built),
            created_at=datetime.now(timezone.utc).isoformat(),
        )


class PermissionPolicy:
    """Aprobaciones por paso; el nivel crítico nunca se automatiza."""

    def decide(self, spec: ToolSpec, step_id: str,
               approved_step_ids: set[str]) -> tuple[bool, str]:
        if spec.risk == ToolRisk.CRITICAL:
            return False, "critical_action_requires_direct_owner_flow"
        if spec.risk == ToolRisk.SENSITIVE and step_id not in approved_step_ids:
            return False, "explicit_step_approval_required"
        return True, "allowed_by_policy"


class AuditJournal:
    """Registro local opcional sin argumentos, contenido ni resultados privados."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def append(self, event: Mapping[str, Any]) -> None:
        safe = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "plan_id": str(event.get("plan_id", ""))[:80],
            "step_id": str(event.get("step_id", ""))[:40],
            "tool": str(event.get("tool", ""))[:64],
            "status": str(event.get("status", ""))[:24],
            "risk": int(event.get("risk", 0)),
            "reason": str(event.get("reason", ""))[:100],
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(safe, ensure_ascii=False) + "\n")


class ResultVerifier:
    """Solo acepta verificación explícita acompañada de evidencia no vacía."""

    @staticmethod
    def verify(result: ToolResult) -> bool:
        return (
            isinstance(result, ToolResult)
            and result.success is True
            and result.verified is True
            and isinstance(result.evidence, tuple)
            and bool(result.evidence)
            and all(isinstance(item, str) and item.strip() for item in result.evidence)
        )


class AgentRuntime:
    def __init__(
        self,
        registry: ToolRegistry,
        planner: Planner | None = None,
        policy: PermissionPolicy | None = None,
        journal: AuditJournal | None = None,
    ) -> None:
        self.registry = registry
        self.planner = planner or Planner()
        self.policy = policy or PermissionPolicy()
        self.journal = journal
        self.verifier = ResultVerifier()

    @staticmethod
    def _validate_args(spec: ToolSpec, args: Mapping[str, Any]) -> None:
        if not isinstance(args, Mapping):
            raise AgentError("Los argumentos deben ser un objeto.")
        keys = set(args)
        if keys - set(spec.allowed_args):
            raise AgentError("La herramienta recibió argumentos no permitidos.")
        if set(spec.required_args) - keys:
            raise AgentError("Faltan argumentos obligatorios.")
        # Limita tamaño y tipos para evitar cargas arbitrarias en handlers.
        try:
            encoded = json.dumps(dict(args), ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise AgentError("Los argumentos deben ser JSON válido.") from exc
        if len(encoded) > 16_000:
            raise AgentError("Los argumentos superan 16 KB.")

    @staticmethod
    def _validate_plan(plan: AgentPlan) -> None:
        if not isinstance(plan.plan_id, str) or not plan.plan_id.strip() or len(plan.plan_id) > 80:
            raise AgentError("ID de plan inválido.")
        if not isinstance(plan.goal, str) or not plan.goal.strip() or len(plan.goal) > Planner.MAX_GOAL_LENGTH:
            raise AgentError("Objetivo de plan inválido.")
        if not isinstance(plan.created_at, str) or not plan.created_at:
            raise AgentError("Fecha de creación inválida.")
        if not isinstance(plan.steps, tuple) or not plan.steps or len(plan.steps) > Planner.MAX_STEPS:
            raise AgentError("Cantidad de pasos inválida.")
        seen: set[str] = set()
        for step in plan.steps:
            if not isinstance(step, PlanStep):
                raise AgentError("Paso de plan inválido.")
            if not isinstance(step.step_id, str) or not re.fullmatch(r"step-[0-9]{2}", step.step_id):
                raise AgentError("ID de paso inválido.")
            if step.step_id in seen:
                raise AgentError("IDs de paso duplicados.")
            seen.add(step.step_id)
            if not isinstance(step.tool, str) or not isinstance(step.args, Mapping):
                raise AgentError("Herramienta o argumentos inválidos.")
            if not isinstance(step.purpose, str) or not step.purpose.strip() or len(step.purpose) > 500:
                raise AgentError("Propósito de paso inválido.")

    def run(
        self,
        plan: AgentPlan,
        *,
        dry_run: bool = True,
        approved_step_ids: set[str] | None = None,
    ) -> dict[str, Any]:
        if not isinstance(plan, AgentPlan):
            raise AgentError("Se requiere un AgentPlan.")
        self._validate_plan(plan)
        if not isinstance(dry_run, bool):
            raise AgentError("dry_run debe ser booleano.")
        approvals = set(approved_step_ids or ())
        known_ids = {step.step_id for step in plan.steps}
        if approvals - known_ids:
            raise AgentError("La aprobación referencia un paso inexistente.")

        results: list[dict[str, Any]] = []
        for step in plan.steps:
            spec = self.registry.get(step.tool)
            self._validate_args(spec, step.args)
            allowed, reason = self.policy.decide(spec, step.step_id, approvals)
            tool_output: Any = None
            if not allowed:
                status = StepStatus.BLOCKED
                verified = False
                error_code = reason
            elif dry_run:
                status = StepStatus.SIMULATED
                verified = False
                error_code = None
            elif spec.handler is None:
                status = StepStatus.BLOCKED
                verified = False
                error_code = "tool_has_no_execution_handler"
            else:
                try:
                    tool_result = spec.handler(dict(step.args))
                    if not isinstance(tool_result, ToolResult):
                        raise AgentError("El handler debe devolver ToolResult.")
                    verified = self.verifier.verify(tool_result)
                    status = StepStatus.EXECUTED if tool_result.success else StepStatus.FAILED
                    error_code = tool_result.error_code
                    if tool_result.success:
                        tool_output = tool_result.output
                    if tool_result.success and not verified:
                        error_code = "result_not_verified"
                except Exception:
                    status = StepStatus.FAILED
                    verified = False
                    error_code = "handler_failed"

            record = {
                "step_id": step.step_id,
                "tool": step.tool,
                "risk": spec.risk,
                "status": status,
                "verified": verified,
                "error_code": error_code,
                "purpose": step.purpose,
                "output": tool_output,
            }
            results.append(record)
            if self.journal is not None:
                self.journal.append({
                    "plan_id": plan.plan_id,
                    "step_id": step.step_id,
                    "tool": step.tool,
                    "status": status,
                    "risk": spec.risk,
                    "reason": error_code or reason,
                })

        completed = bool(results) and all(
            item["status"] == StepStatus.EXECUTED and item["verified"]
            for item in results
        )
        return {
            "schema": "nova_agent_run_v1",
            "plan_id": plan.plan_id,
            "goal": plan.goal,
            "dry_run": dry_run,
            "completed": completed,
            "steps": results,
        }

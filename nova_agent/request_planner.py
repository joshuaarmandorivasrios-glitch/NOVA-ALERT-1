"""Interpretación conservadora de solicitudes en español para NOVA Personal.

Este módulo usa reglas explícitas; no es un modelo de lenguaje ni ejecuta acciones
por sí solo. Solo puede planificar herramientas de consulta incluidas en una allowlist.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
import unicodedata
from typing import Any, Iterable

from .runtime import AgentError, AgentPlan, AgentRuntime, ToolRisk


READ_ONLY_TOOLS = frozenset({"inspect_project", "read_file", "git_status"})
PROJECT_RE = re.compile(r"\bproyecto\s+([a-zA-Z0-9][a-zA-Z0-9_-]{0,39})\b", re.IGNORECASE)
FILE_RE = re.compile(
    r"\b(?:lee|leer|abre|abrir|muestra|mostrar|revisa|revisar|analiza|analizar)"
    r"\s+(?:(?:el|la)\s+)?(?:archivo|documento)\s+"
    r"([a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*)"
    r"|\b(?:lee|leer|abre|abrir|muestra|mostrar|revisa|revisar|analiza|analizar)"
    r"\s+([a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*\.[a-zA-Z0-9_-]+)",
    re.IGNORECASE,
)
GIT_RE = re.compile(r"\b(?:git\s+(?:status|estado)|estado\s+(?:de\s+)?git|estado\s+del\s+repositorio)\b")
INSPECT_RE = re.compile(
    r"\b(?:inspecciona|inspeccionar|explora|explorar|lista|listar|"
    r"estructura|archivos|contenido\s+del\s+proyecto|revisa\s+(?:(?:mi|el)\s+)?proyecto)\b"
)
MUTATION_RE = re.compile(
    r"\b(?:modifica|modificar|edita|editar|escribe|escribir|crea|crear|"
    r"borra|borrar|elimina|eliminar|instala|instalar|ejecuta|ejecutar|"
    r"aplica|aplicar|reemplaza|reemplazar|mueve|mover|renombra|renombrar)\b"
)


@dataclass(frozen=True)
class RequestPlanningResult:
    status: str
    interpretation: str
    plan: AgentPlan | None = None
    clarification: str | None = None
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        plan_data = None
        if self.plan is not None:
            plan_data = {
                "plan_id": self.plan.plan_id,
                "goal": self.plan.goal,
                "created_at": self.plan.created_at,
                "steps": [
                    {
                        "step_id": step.step_id,
                        "tool": step.tool,
                        "args": dict(step.args),
                        "purpose": step.purpose,
                    }
                    for step in self.plan.steps
                ],
            }
        return {
            "schema": "nova_request_plan_v1",
            "status": self.status,
            "interpretation": self.interpretation,
            "plan": plan_data,
            "clarification": self.clarification,
            "reason": self.reason,
        }


class RequestPlanner:
    """Mapea frases conocidas a planes tipados; ante ambigüedad pregunta."""

    MAX_REQUEST_LENGTH = 1000

    @staticmethod
    def _normalize(value: str) -> str:
        normalized = unicodedata.normalize("NFKC", value).casefold()
        return " ".join(normalized.split())

    @staticmethod
    def _resolve_project(request: str, project_ids: Iterable[str]) -> tuple[str | None, str | None]:
        available = tuple(project_ids)
        match = PROJECT_RE.search(request)
        if match:
            requested = match.group(1).casefold()
            for project_id in available:
                if project_id.casefold() == requested:
                    return project_id, None
            return None, "El proyecto indicado no está entre los proyectos autorizados."
        if len(available) == 1:
            return available[0], None
        if not available:
            return None, "No hay proyectos autorizados para esta sesión."
        return None, "¿Qué proyecto autorizado quieres que revise? Indica su identificador."

    def create_plan(
        self, request: str, project_ids: Iterable[str], runtime: AgentRuntime
    ) -> RequestPlanningResult:
        if not isinstance(request, str) or not request.strip():
            return RequestPlanningResult(
                "clarification_required", "Solicitud vacía.",
                clarification="¿Qué quieres que haga?",
                reason="empty_request",
            )
        if len(request) > self.MAX_REQUEST_LENGTH:
            return RequestPlanningResult(
                "rejected", "La solicitud supera el límite permitido.",
                reason="request_too_long",
            )

        normalized = self._normalize(request)
        if MUTATION_RE.search(normalized):
            return RequestPlanningResult(
                "unsupported", "La solicitud parece pedir una modificación o ejecución.",
                clarification="Esta etapa solo permite inspeccionar, leer archivos y consultar Git. ¿Quieres que prepare una revisión de solo lectura?",
                reason="write_or_execution_intent_not_supported",
            )

        file_match = FILE_RE.search(request)
        wants_git = bool(GIT_RE.search(normalized))
        wants_inspection = bool(INSPECT_RE.search(normalized)) and file_match is None
        if file_match is None and not wants_git and not wants_inspection:
            return RequestPlanningResult(
                "clarification_required", "No pude identificar una herramienta de consulta segura.",
                clarification="¿Quieres inspeccionar la estructura del proyecto, leer un archivo concreto o consultar el estado de Git?",
                reason="intent_not_recognized",
            )

        project_id, project_error = self._resolve_project(normalized, project_ids)
        if project_error:
            return RequestPlanningResult(
                "clarification_required", "La acción se reconoce, pero falta identificar un proyecto autorizado.",
                clarification=project_error,
                reason="project_not_resolved",
            )

        steps: list[dict[str, Any]] = []
        if wants_inspection:
            steps.append({
                "tool": "inspect_project",
                "args": {"project_id": project_id},
                "purpose": "Inspeccionar la estructura limitada del proyecto autorizado.",
            })
        if file_match is not None:
            path = (file_match.group(1) or file_match.group(2)).rstrip(".,;:")
            if path.casefold() in {"archivo", "proyecto", "git", "estado"}:
                return RequestPlanningResult(
                    "clarification_required", "Se detectó una lectura, pero no un nombre de archivo válido.",
                    clarification="Indica la ruta relativa exacta del archivo que quieres leer.",
                    reason="file_path_missing",
                )
            steps.append({
                "tool": "read_file",
                "args": {"project_id": project_id, "path": path},
                "purpose": "Leer un archivo de texto dentro del proyecto autorizado.",
            })
        if wants_git:
            steps.append({
                "tool": "git_status",
                "args": {"project_id": project_id},
                "purpose": "Consultar el estado Git mediante una operación fija de solo lectura.",
            })

        # Segunda barrera: el planificador nunca puede elevar herramientas o riesgos.
        for item in steps:
            try:
                spec = runtime.registry.get(item["tool"])
            except AgentError:
                return RequestPlanningResult(
                    "unsupported", "La herramienta requerida no está registrada.",
                    reason="required_tool_not_registered",
                )
            if item["tool"] not in READ_ONLY_TOOLS or spec.risk != ToolRisk.QUERY or spec.handler is None:
                return RequestPlanningResult(
                    "unsupported", "La herramienta requerida no cumple la política de consulta.",
                    reason="tool_not_read_only_or_unavailable",
                )
            try:
                runtime._validate_args(spec, item["args"])
            except AgentError:
                return RequestPlanningResult(
                    "unsupported", "Los argumentos no cumplen el contrato de la herramienta.",
                    reason="tool_arguments_rejected",
                )

        plan = runtime.planner.create_plan(request.strip(), steps)
        return RequestPlanningResult(
            "ready",
            "Preparé un plan compuesto únicamente por herramientas de consulta autorizadas.",
            plan=plan,
        )


class RequestOrchestrator:
    """Une interpretación, plan y runtime; simula por defecto."""

    def __init__(self, runtime: AgentRuntime, planner: RequestPlanner | None = None) -> None:
        self.runtime = runtime
        self.planner = planner or RequestPlanner()

    def handle(
        self,
        request: str,
        project_ids: Iterable[str],
        *,
        execute: bool = False,
    ) -> dict[str, Any]:
        if not isinstance(execute, bool):
            raise AgentError("execute debe ser booleano.")
        planned = self.planner.create_plan(request, project_ids, self.runtime)
        response = planned.to_dict()
        if planned.plan is None:
            response["execution"] = None
            return response

        # Nunca se ejecuta por inferencia lingüística. El integrador debe optar
        # explícitamente por execute=True después de aplicar su propio permiso.
        response["execution"] = self.runtime.run(planned.plan, dry_run=not execute)
        response["execution_mode"] = "explicit_read_only_execution" if execute else "simulation"
        return response

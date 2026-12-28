"""Capa conversacional en memoria para aclaraciones y confirmación de planes.

No persiste mensajes ni ejecuta durante submit/reply. La confirmación es una llamada
separada y solo puede ejecutar los tres handlers QUERY permitidos por J2.4.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from .request_planner import READ_ONLY_TOOLS, RequestPlanner, RequestPlanningResult
from .runtime import AgentError, AgentRuntime, ToolRisk


@dataclass
class _PendingTurn:
    request: str
    project_ids: tuple[str, ...]
    planning: RequestPlanningResult
    attempts: int = 0


class ConversationSession:
    """Sesión efímera de un turno pendiente; no guarda historial ni datos en disco."""

    MAX_CLARIFICATION_ATTEMPTS = 3

    def __init__(self, runtime: AgentRuntime, planner: RequestPlanner | None = None) -> None:
        self.runtime = runtime
        self.planner = planner or RequestPlanner()
        self._pending: _PendingTurn | None = None

    @property
    def has_pending_turn(self) -> bool:
        return self._pending is not None

    @staticmethod
    def _normalize_reply(value: object) -> str:
        if not isinstance(value, str):
            raise AgentError("La respuesta debe ser texto.")
        reply = value.strip()
        if not reply:
            raise AgentError("La respuesta no puede estar vacía.")
        if len(reply) > RequestPlanner.MAX_REQUEST_LENGTH:
            raise AgentError("La respuesta supera el límite permitido.")
        return reply

    @staticmethod
    def _public_plan(planning: RequestPlanningResult) -> dict[str, Any] | None:
        data = planning.to_dict()
        return data["plan"]

    def _response(
        self,
        status: str,
        message: str,
        *,
        planning: RequestPlanningResult | None = None,
        plan_id: str | None = None,
        execution: dict[str, Any] | None = None,
        reason: str | None = None,
    ) -> dict[str, Any]:
        return {
            "schema": "nova_conversation_v1",
            "status": status,
            "message": message,
            "plan_id": plan_id,
            "preview": self._public_plan(planning) if planning else None,
            "clarification": planning.clarification if planning else None,
            "reason": reason or (planning.reason if planning else None),
            "execution": execution,
            "confirmation_required": status == "awaiting_confirmation",
        }

    def _plan_request(self, request: str, project_ids: tuple[str, ...]) -> dict[str, Any]:
        planning = self.planner.create_plan(request, project_ids, self.runtime)
        if planning.status == "ready" and planning.plan is not None:
            self._pending = _PendingTurn(request, project_ids, planning)
            return self._response(
                "awaiting_confirmation",
                "Preparé una vista previa. No he leído ni ejecutado ninguna herramienta. Confirma este plan para realizar las consultas de solo lectura.",
                planning=planning,
                plan_id=planning.plan.plan_id,
            )
        if planning.status == "clarification_required":
            self._pending = _PendingTurn(request, project_ids, planning)
            return self._response(
                "clarification_required",
                "Necesito un dato antes de preparar el plan.",
                planning=planning,
            )
        self._pending = None
        return self._response(
            planning.status,
            planning.interpretation,
            planning=planning,
        )

    def submit(self, request: str, project_ids: Iterable[str]) -> dict[str, Any]:
        """Interpreta una solicitud y muestra preview; jamás invoca handlers."""
        if not isinstance(request, str):
            raise AgentError("La solicitud debe ser texto.")
        if len(request) > RequestPlanner.MAX_REQUEST_LENGTH:
            planning = self.planner.create_plan(request, (), self.runtime)
            self._pending = None
            return self._response("rejected", planning.interpretation, planning=planning)
        if isinstance(project_ids, (str, bytes)):
            raise AgentError("Los proyectos deben proporcionarse como una colección de IDs.")
        try:
            ids = tuple(project_ids)
        except TypeError as exc:
            raise AgentError("La lista de proyectos autorizados es inválida.") from exc
        if any(not isinstance(item, str) or not item.strip() for item in ids):
            raise AgentError("Los IDs de proyecto deben ser textos no vacíos.")
        normalized_ids = [item.casefold() for item in ids]
        if len(ids) > 100 or len(set(normalized_ids)) != len(ids):
            raise AgentError("La lista de proyectos autorizados es inválida o ambigua.")
        return self._plan_request(request, ids)

    def reply(self, answer: str) -> dict[str, Any]:
        """Resuelve una aclaración limitada; nunca ejecuta ni confirma por texto."""
        if self._pending is None or self._pending.planning.status != "clarification_required":
            return self._response(
                "no_pending_clarification",
                "No hay una aclaración pendiente.",
                reason="no_pending_clarification",
            )
        reply = self._normalize_reply(answer)
        pending = self._pending
        if pending.attempts >= self.MAX_CLARIFICATION_ATTEMPTS:
            self._pending = None
            return self._response(
                "clarification_limit_reached",
                "Se alcanzó el límite de aclaraciones. Inicia una solicitud nueva.",
                reason="clarification_limit_reached",
            )

        reason = pending.planning.reason
        if reason == "project_not_resolved":
            matches = [item for item in pending.project_ids if item.casefold() == reply.casefold()]
            if len(matches) != 1:
                pending.attempts += 1
                return self._response(
                    "clarification_required",
                    "Indica exactamente el ID de uno de los proyectos autorizados.",
                    planning=pending.planning,
                    reason="authorized_project_id_required",
                )
            if "proyecto" in pending.request.casefold().split():
                combined = f"{pending.request} {matches[0]}"
            else:
                combined = f"{pending.request} proyecto {matches[0]}"
        else:
            combined = f"{pending.request} {reply}"

        if len(combined) > RequestPlanner.MAX_REQUEST_LENGTH:
            pending.attempts += 1
            return self._response(
                "clarification_required",
                "La aclaración supera el límite. Responde con una ruta o dato más corto.",
                planning=pending.planning,
                reason="clarification_too_long",
            )

        next_planning = self.planner.create_plan(combined, pending.project_ids, self.runtime)
        if next_planning.status == "clarification_required":
            pending.request = combined
            pending.planning = next_planning
            pending.attempts += 1
            return self._response(
                "clarification_required",
                "Todavía falta información para preparar un plan seguro.",
                planning=next_planning,
            )
        if next_planning.status != "ready" or next_planning.plan is None:
            self._pending = None
            return self._response(
                next_planning.status,
                next_planning.interpretation,
                planning=next_planning,
            )

        self._pending = _PendingTurn(combined, pending.project_ids, next_planning, pending.attempts + 1)
        return self._response(
            "awaiting_confirmation",
            "Aclaración resuelta. Esta es la vista previa; todavía no se ha ejecutado nada.",
            planning=next_planning,
            plan_id=next_planning.plan.plan_id,
        )

    def confirm(self, plan_id: str, *, approved: bool) -> dict[str, Any]:
        """Ejecuta únicamente el plan pendiente tras una aprobación explícita."""
        if not isinstance(approved, bool):
            raise AgentError("approved debe ser booleano.")
        if not approved:
            return self.cancel()
        pending = self._pending
        if pending is None or pending.planning.plan is None:
            return self._response(
                "no_pending_plan",
                "No hay un plan pendiente para confirmar.",
                reason="no_pending_plan",
            )
        if not isinstance(plan_id, str) or plan_id != pending.planning.plan.plan_id:
            return self._response(
                "stale_confirmation",
                "La confirmación no coincide con el plan pendiente.",
                plan_id=pending.planning.plan.plan_id,
                reason="plan_id_mismatch",
            )

        plan = pending.planning.plan
        # Revalidar cada herramienta justo antes de invocar el runtime.
        for step in plan.steps:
            if step.tool not in READ_ONLY_TOOLS:
                return self._response(
                    "blocked",
                    "El plan contiene una herramienta fuera de la allowlist de solo lectura.",
                    plan_id=plan.plan_id,
                    reason="tool_not_allowlisted",
                )
            try:
                spec = self.runtime.registry.get(step.tool)
                self.runtime._validate_args(spec, step.args)
            except AgentError:
                return self._response(
                    "blocked",
                    "La herramienta o sus argumentos ya no cumplen el contrato.",
                    plan_id=plan.plan_id,
                    reason="tool_contract_changed",
                )
            if spec.risk != ToolRisk.QUERY or spec.handler is None:
                return self._response(
                    "blocked",
                    "La herramienta ya no está disponible como consulta de solo lectura.",
                    plan_id=plan.plan_id,
                    reason="tool_not_read_only_or_unavailable",
                )

        self._pending = None
        result = self.runtime.run(plan, dry_run=False)
        return self._response(
            "execution_reported",
            "El runtime devolvió un resultado. Revisa el estado y la verificación de cada paso.",
            plan_id=plan.plan_id,
            execution=result,
        )

    def cancel(self) -> dict[str, Any]:
        """Descarta el turno pendiente sin invocar herramientas."""
        self._pending = None
        return self._response(
            "cancelled",
            "Solicitud pendiente cancelada. No se ejecutó ninguna herramienta.",
            reason="cancelled_by_user",
        )

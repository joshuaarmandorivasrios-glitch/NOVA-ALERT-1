import json
import tempfile
import unittest
from pathlib import Path

from nova_agent.runtime import (
    AgentError, AgentPlan, AgentRuntime, AuditJournal, PlanStep, PermissionPolicy, Planner,
    StepStatus, ToolRegistry, ToolResult, ToolRisk, ToolSpec,
)


class AgentRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.registry = ToolRegistry()
        self.registry.register(ToolSpec(
            name="inspect_project",
            description="Inspecciona un proyecto autorizado.",
            risk=ToolRisk.QUERY,
            required_args=("project_id",),
            allowed_args=("project_id",),
            handler=self._inspect,
        ))
        self.registry.register(ToolSpec(
            name="replace_file",
            description="Reemplazo sensible de archivo.",
            risk=ToolRisk.SENSITIVE,
            required_args=("path",),
            allowed_args=("path",),
            handler=self._replace,
        ))
        self.registry.register(ToolSpec(
            name="critical_action",
            description="Acción crítica de prueba.",
            risk=ToolRisk.CRITICAL,
            handler=self._inspect,
        ))
        self.runtime = AgentRuntime(self.registry)

    def _inspect(self, args):
        self.calls.append(("inspect", dict(args)))
        return ToolResult(True, {"files": 2}, True, ("project_manifest_checked",))

    def _replace(self, args):
        self.calls.append(("replace", dict(args)))
        return ToolResult(True, {"changed": True}, True, ("change_hash_checked",))

    def plan(self, tool="inspect_project", args=None):
        return self.runtime.planner.create_plan("Revisar proyecto", [{
            "tool": tool,
            "args": args if args is not None else {"project_id": "demo"},
            "purpose": "Inspección controlada",
        }])

    def test_dry_run_never_calls_handler(self):
        result = self.runtime.run(self.plan(), dry_run=True)
        self.assertEqual(result["steps"][0]["status"], StepStatus.SIMULATED)
        self.assertFalse(result["completed"])
        self.assertEqual(self.calls, [])

    def test_query_tool_executes_and_requires_verification(self):
        result = self.runtime.run(self.plan(), dry_run=False)
        self.assertEqual(result["steps"][0]["status"], StepStatus.EXECUTED)
        self.assertTrue(result["steps"][0]["verified"])
        self.assertTrue(result["completed"])
        self.assertEqual(result["steps"][0]["output"], {"files": 2})
        self.assertEqual(len(self.calls), 1)

    def test_sensitive_tool_requires_step_approval(self):
        plan = self.plan("replace_file", {"path": "draft.txt"})
        blocked = self.runtime.run(plan, dry_run=False)
        self.assertEqual(blocked["steps"][0]["status"], StepStatus.BLOCKED)
        self.assertEqual(self.calls, [])
        allowed = self.runtime.run(
            plan, dry_run=False, approved_step_ids={"step-01"}
        )
        self.assertEqual(allowed["steps"][0]["status"], StepStatus.EXECUTED)
        self.assertTrue(allowed["completed"])

    def test_critical_tool_is_never_automatically_allowed(self):
        result = self.runtime.run(
            self.plan("critical_action", {}), dry_run=False,
            approved_step_ids={"step-01"},
        )
        self.assertEqual(result["steps"][0]["status"], StepStatus.BLOCKED)
        self.assertEqual(self.calls, [])

    def test_unknown_tool_is_rejected(self):
        with self.assertRaises(AgentError):
            self.runtime.run(self.plan("shell", {}), dry_run=True)

    def test_extra_arguments_are_rejected(self):
        with self.assertRaises(AgentError):
            self.runtime.run(
                self.plan("inspect_project", {"project_id": "demo", "command": "id"}),
                dry_run=True,
            )

    def test_missing_arguments_are_rejected(self):
        with self.assertRaises(AgentError):
            self.runtime.run(self.plan("inspect_project", {}), dry_run=True)

    def test_handler_output_without_evidence_is_not_verified(self):
        self.registry.register(ToolSpec(
            name="unverified",
            description="Resultado sin evidencia.",
            risk=ToolRisk.QUERY,
            handler=lambda args: ToolResult(True, {"ok": True}, True, ()),
        ))
        result = self.runtime.run(self.plan("unverified", {}), dry_run=False)
        self.assertFalse(result["steps"][0]["verified"])
        self.assertFalse(result["completed"])
        self.assertEqual(result["steps"][0]["error_code"], "result_not_verified")

    def test_handler_exception_does_not_leak_exception_text(self):
        self.registry.register(ToolSpec(
            name="broken",
            description="Handler defectuoso.",
            risk=ToolRisk.QUERY,
            handler=lambda args: (_ for _ in ()).throw(RuntimeError("private path")),
        ))
        result = self.runtime.run(self.plan("broken", {}), dry_run=False)
        self.assertEqual(result["steps"][0]["status"], StepStatus.FAILED)
        self.assertEqual(result["steps"][0]["error_code"], "handler_failed")
        self.assertNotIn("private path", json.dumps(result))

    def test_journal_records_metadata_only(self):
        with tempfile.TemporaryDirectory() as temp:
            journal = AuditJournal(Path(temp) / "logs" / "agent.jsonl")
            runtime = AgentRuntime(self.registry, journal=journal)
            plan = self.plan()
            runtime.run(plan, dry_run=True)
            data = journal.path.read_text(encoding="utf-8")
            self.assertIn("inspect_project", data)
            self.assertNotIn("demo", data)
            self.assertNotIn("project_manifest_checked", data)
            self.assertEqual(len(data.strip().splitlines()), 1)

    def test_runtime_rejects_forged_plan_with_duplicate_step_ids(self):
        plan = AgentPlan(
            "forged-plan", "goal",
            (
                PlanStep("step-01", "inspect_project", {"project_id": "a"}, "first"),
                PlanStep("step-01", "inspect_project", {"project_id": "b"}, "second"),
            ),
            "now",
        )
        with self.assertRaises(AgentError):
            self.runtime.run(plan, dry_run=True)

    def test_planner_rejects_extra_step_fields(self):
        with self.assertRaises(AgentError):
            self.runtime.planner.create_plan("goal", [{
                "tool": "inspect_project", "args": {"project_id": "x"},
                "purpose": "test", "shell": "echo nope",
            }])

    def test_planner_enforces_step_limit(self):
        steps = [{
            "tool": "inspect_project", "args": {"project_id": "x"},
            "purpose": "test",
        }] * 21
        with self.assertRaises(AgentError):
            self.runtime.planner.create_plan("goal", steps)


if __name__ == "__main__":
    unittest.main()

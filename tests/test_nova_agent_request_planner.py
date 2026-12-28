import tempfile
import unittest
from pathlib import Path

from nova_agent.project_adapter import ProjectAdapter, register_project_tools
from nova_agent.request_planner import RequestOrchestrator, RequestPlanner
from nova_agent.runtime import AgentError, AgentRuntime, ToolRegistry, ToolResult, ToolRisk, ToolSpec


class RequestPlannerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "demo"
        self.root.mkdir()
        (self.root / "README.md").write_text("# Demo\n", encoding="utf-8")
        (self.root / ".git").mkdir()
        self.adapter = ProjectAdapter({"demo": self.root})
        self.registry = ToolRegistry()
        register_project_tools(self.registry, self.adapter)
        self.runtime = AgentRuntime(self.registry)
        self.orchestrator = RequestOrchestrator(self.runtime)
        self.planner = RequestPlanner()

    def tearDown(self):
        self.temp.cleanup()

    def plan_for(self, request, project_ids=("demo",)):
        return self.planner.create_plan(request, project_ids, self.runtime)

    def test_inspection_request_creates_typed_plan(self):
        result = self.plan_for("Revisa mi proyecto")
        self.assertEqual(result.status, "ready")
        self.assertEqual([step.tool for step in result.plan.steps], ["inspect_project"])
        self.assertEqual(result.plan.steps[0].args, {"project_id": "demo"})

    def test_explicit_project_id_is_resolved_case_insensitively(self):
        result = self.plan_for("Inspecciona la estructura del proyecto DEMO")
        self.assertEqual(result.status, "ready")
        self.assertEqual(result.plan.steps[0].args["project_id"], "demo")

    def test_multiple_projects_require_clarification(self):
        result = self.plan_for("Revisa mi proyecto", ("demo", "other"))
        self.assertEqual(result.status, "clarification_required")
        self.assertEqual(result.reason, "project_not_resolved")
        self.assertIsNone(result.plan)

    def test_unknown_project_is_not_substituted(self):
        result = self.plan_for("Revisa el proyecto personal")
        self.assertEqual(result.status, "clarification_required")
        self.assertIn("no está", result.clarification)

    def test_no_authorized_projects_requires_clarification(self):
        result = self.plan_for("Consulta el estado de Git", ())
        self.assertEqual(result.status, "clarification_required")
        self.assertEqual(result.reason, "project_not_resolved")

    def test_git_status_request_maps_to_read_only_tool(self):
        result = self.plan_for("Consulta el estado de git del proyecto demo")
        self.assertEqual(result.status, "ready")
        self.assertEqual([step.tool for step in result.plan.steps], ["git_status"])

    def test_file_read_request_extracts_relative_path(self):
        result = self.plan_for("Lee el archivo src/app.py del proyecto demo")
        self.assertEqual(result.status, "ready")
        self.assertEqual(result.plan.steps[0].tool, "read_file")
        self.assertEqual(result.plan.steps[0].args["path"], "src/app.py")

    def test_readme_request_extracts_filename(self):
        result = self.plan_for("Muestra README.md del proyecto demo")
        self.assertEqual(result.status, "ready")
        self.assertEqual(result.plan.steps[0].args["path"], "readme.md")

    def test_compound_inspection_and_git_request_creates_two_steps(self):
        result = self.plan_for("Revisa mi proyecto demo y consulta su estado de git")
        self.assertEqual(result.status, "ready")
        self.assertEqual(
            [step.tool for step in result.plan.steps],
            ["inspect_project", "git_status"],
        )

    def test_compound_file_and_git_request_creates_two_steps(self):
        result = self.plan_for("Lee README.md y consulta git status del proyecto demo")
        self.assertEqual(result.status, "ready")
        self.assertEqual(
            [step.tool for step in result.plan.steps],
            ["read_file", "git_status"],
        )

    def test_write_or_execution_request_is_rejected(self):
        result = self.plan_for("Modifica README.md del proyecto demo")
        self.assertEqual(result.status, "unsupported")
        self.assertEqual(result.reason, "write_or_execution_intent_not_supported")
        self.assertIsNone(result.plan)

    def test_arbitrary_shell_request_is_not_planned(self):
        result = self.plan_for("Ejecuta rm -rf en el proyecto demo")
        self.assertEqual(result.status, "unsupported")
        self.assertIsNone(result.plan)

    def test_unrecognized_request_asks_a_clarifying_question(self):
        result = self.plan_for("Ayúdame con mi código")
        self.assertEqual(result.status, "clarification_required")
        self.assertEqual(result.reason, "intent_not_recognized")

    def test_empty_request_is_rejected_with_question(self):
        result = self.plan_for("   ")
        self.assertEqual(result.status, "clarification_required")
        self.assertEqual(result.reason, "empty_request")

    def test_oversized_request_is_rejected(self):
        result = self.plan_for("x" * 1001)
        self.assertEqual(result.status, "rejected")
        self.assertEqual(result.reason, "request_too_long")

    def test_missing_required_tool_is_not_guessed(self):
        empty = AgentRuntime(ToolRegistry())
        result = RequestPlanner().create_plan("Revisa mi proyecto", ("demo",), empty)
        self.assertEqual(result.status, "unsupported")
        self.assertEqual(result.reason, "required_tool_not_registered")

    def test_risky_tool_cannot_be_used_even_if_named_allowlisted(self):
        registry = ToolRegistry()
        registry.register(ToolSpec(
            name="inspect_project", description="unsafe test",
            risk=ToolRisk.SENSITIVE, required_args=("project_id",),
            allowed_args=("project_id",), handler=lambda args: ToolResult(True),
        ))
        runtime = AgentRuntime(registry)
        result = RequestPlanner().create_plan("Revisa mi proyecto", ("demo",), runtime)
        self.assertEqual(result.status, "unsupported")
        self.assertEqual(result.reason, "tool_not_read_only_or_unavailable")

    def test_missing_handler_cannot_be_planned_for_execution(self):
        registry = ToolRegistry()
        registry.register(ToolSpec(
            name="inspect_project", description="no handler",
            risk=ToolRisk.QUERY, required_args=("project_id",),
            allowed_args=("project_id",), handler=None,
        ))
        runtime = AgentRuntime(registry)
        result = RequestPlanner().create_plan("Revisa mi proyecto", ("demo",), runtime)
        self.assertEqual(result.status, "unsupported")

    def test_orchestrator_simulates_by_default_without_calling_handler(self):
        calls = []
        registry = ToolRegistry()
        registry.register(ToolSpec(
            name="inspect_project", description="inspection",
            risk=ToolRisk.QUERY, required_args=("project_id",),
            allowed_args=("project_id",),
            handler=lambda args: calls.append(args) or ToolResult(True, {"ok": True}, True, ("checked",)),
        ))
        response = RequestOrchestrator(AgentRuntime(registry)).handle("Revisa mi proyecto", ("demo",))
        self.assertEqual(response["status"], "ready")
        self.assertEqual(response["execution_mode"], "simulation")
        self.assertEqual(response["execution"]["steps"][0]["status"], "simulated")
        self.assertEqual(calls, [])

    def test_orchestrator_executes_only_after_explicit_integrator_opt_in(self):
        response = self.orchestrator.handle(
            "Lee README.md del proyecto demo", ("demo",), execute=True
        )
        self.assertEqual(response["execution_mode"], "explicit_read_only_execution")
        self.assertTrue(response["execution"]["completed"])
        self.assertEqual(response["execution"]["steps"][0]["output"]["content"], "# Demo\n")

    def test_execute_flag_must_be_boolean(self):
        with self.assertRaises(AgentError):
            self.orchestrator.handle("Revisa mi proyecto", ("demo",), execute="yes")

    def test_result_serialization_contains_no_executable_payload(self):
        result = self.plan_for("Revisa mi proyecto")
        data = result.to_dict()
        self.assertEqual(data["schema"], "nova_request_plan_v1")
        self.assertEqual(data["plan"]["steps"][0]["tool"], "inspect_project")
        self.assertNotIn("handler", str(data))


if __name__ == "__main__":
    unittest.main()

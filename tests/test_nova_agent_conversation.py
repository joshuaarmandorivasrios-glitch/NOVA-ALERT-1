import tempfile
import unittest
from pathlib import Path

from nova_agent.conversation import ConversationSession
from nova_agent.project_adapter import ProjectAdapter, register_project_tools
from nova_agent.runtime import AgentError, AgentRuntime, ToolRegistry, ToolResult, ToolRisk, ToolSpec


class ConversationSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "demo"
        self.root.mkdir()
        (self.root / "README.md").write_text("# Demo\n", encoding="utf-8")
        (self.root / ".git").mkdir()
        adapter = ProjectAdapter({"demo": self.root})
        registry = ToolRegistry()
        register_project_tools(registry, adapter)
        self.runtime = AgentRuntime(registry)
        self.session = ConversationSession(self.runtime)

    def tearDown(self):
        self.temp.cleanup()

    def test_submit_only_prepares_preview_and_does_not_call_handler(self):
        calls = []
        registry = ToolRegistry()
        registry.register(ToolSpec(
            name="inspect_project", description="inspect",
            risk=ToolRisk.QUERY, required_args=("project_id",),
            allowed_args=("project_id",),
            handler=lambda args: calls.append(args) or ToolResult(True, {"ok": True}, True, ("checked",)),
        ))
        session = ConversationSession(AgentRuntime(registry))
        response = session.submit("Revisa mi proyecto", ("demo",))
        self.assertEqual(response["status"], "awaiting_confirmation")
        self.assertTrue(response["confirmation_required"])
        self.assertEqual(calls, [])
        self.assertTrue(session.has_pending_turn)

    def test_confirmation_executes_exact_pending_read_only_plan(self):
        response = self.session.submit("Lee README.md del proyecto demo", ("demo",))
        result = self.session.confirm(response["plan_id"], approved=True)
        self.assertEqual(result["status"], "execution_reported")
        self.assertTrue(result["execution"]["completed"])
        self.assertEqual(result["execution"]["steps"][0]["output"]["content"], "# Demo\n")
        self.assertFalse(self.session.has_pending_turn)

    def test_confirmation_requires_exact_plan_id(self):
        response = self.session.submit("Revisa mi proyecto", ("demo",))
        result = self.session.confirm("different-plan", approved=True)
        self.assertEqual(result["status"], "stale_confirmation")
        self.assertTrue(self.session.has_pending_turn)
        self.assertEqual(result["plan_id"], response["plan_id"])

    def test_negative_confirmation_cancels_without_execution(self):
        response = self.session.submit("Revisa mi proyecto", ("demo",))
        result = self.session.confirm(response["plan_id"], approved=False)
        self.assertEqual(result["status"], "cancelled")
        self.assertFalse(self.session.has_pending_turn)

    def test_stale_negative_confirmation_cannot_cancel_newer_plan(self):
        first = self.session.submit("Revisa mi proyecto", ("demo",))
        second = self.session.submit("Consulta el estado de git", ("demo",))
        result = self.session.confirm(first["plan_id"], approved=False)
        self.assertEqual(result["status"], "stale_confirmation")
        self.assertTrue(self.session.has_pending_turn)
        final = self.session.confirm(second["plan_id"], approved=False)
        self.assertEqual(final["status"], "cancelled")

    def test_project_clarification_accepts_only_an_authorized_exact_id(self):
        response = self.session.submit("Revisa mi proyecto", ("demo", "other"))
        self.assertEqual(response["status"], "clarification_required")
        invalid = self.session.reply("personal")
        self.assertEqual(invalid["status"], "clarification_required")
        ready = self.session.reply("demo")
        self.assertEqual(ready["status"], "awaiting_confirmation")
        self.assertEqual(ready["preview"]["steps"][0]["args"]["project_id"], "demo")

    def test_project_clarification_also_works_when_original_request_omits_project_word(self):
        response = self.session.submit("Consulta el estado de git", ("demo", "other"))
        self.assertEqual(response["status"], "clarification_required")
        ready = self.session.reply("demo")
        self.assertEqual(ready["status"], "awaiting_confirmation")
        self.assertEqual(ready["preview"]["steps"][0]["args"]["project_id"], "demo")

    def test_file_path_clarification_builds_preview_without_execution(self):
        response = self.session.submit("Lee el archivo", ("demo",))
        self.assertEqual(response["status"], "clarification_required")
        ready = self.session.reply("README.md")
        self.assertEqual(ready["status"], "awaiting_confirmation")
        self.assertEqual(ready["preview"]["steps"][0]["args"]["path"], "README.md")

    def test_reply_cannot_confirm_or_execute_a_plan(self):
        response = self.session.submit("Revisa mi proyecto", ("demo",))
        self.assertEqual(response["status"], "awaiting_confirmation")
        reply = self.session.reply("sí, confirma")
        self.assertEqual(reply["status"], "no_pending_clarification")
        self.assertTrue(self.session.has_pending_turn)

    def test_cancel_discards_pending_plan(self):
        self.session.submit("Revisa mi proyecto", ("demo",))
        result = self.session.cancel()
        self.assertEqual(result["status"], "cancelled")
        self.assertFalse(self.session.has_pending_turn)

    def test_new_submission_replaces_old_pending_plan(self):
        first = self.session.submit("Revisa mi proyecto", ("demo",))
        second = self.session.submit("Consulta el estado de git", ("demo",))
        stale = self.session.confirm(first["plan_id"], approved=True)
        self.assertEqual(stale["status"], "stale_confirmation")
        done = self.session.confirm(second["plan_id"], approved=True)
        self.assertEqual(done["status"], "execution_reported")
        self.assertEqual(done["execution"]["steps"][0]["tool"], "git_status")

    def test_unsupported_mutation_never_creates_confirmable_plan(self):
        response = self.session.submit("Modifica README.md del proyecto demo", ("demo",))
        self.assertEqual(response["status"], "unsupported")
        self.assertIsNone(response["plan_id"])
        self.assertFalse(self.session.has_pending_turn)

    def test_unknown_request_can_be_clarified_without_automatic_execution(self):
        response = self.session.submit("Ayúdame con mi código", ("demo",))
        self.assertEqual(response["status"], "clarification_required")
        next_response = self.session.reply("Revisa mi proyecto")
        self.assertEqual(next_response["status"], "awaiting_confirmation")

    def test_confirmation_rechecks_tool_risk_and_handler(self):
        response = self.session.submit("Revisa mi proyecto", ("demo",))
        spec = self.runtime.registry.get("inspect_project")
        self.runtime.registry._tools[spec.name] = ToolSpec(
            name=spec.name, description=spec.description, risk=ToolRisk.SENSITIVE,
            required_args=spec.required_args, allowed_args=spec.allowed_args,
            handler=spec.handler,
        )
        result = self.session.confirm(response["plan_id"], approved=True)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "tool_not_read_only_or_unavailable")

    def test_confirmation_flag_must_be_boolean(self):
        response = self.session.submit("Revisa mi proyecto", ("demo",))
        with self.assertRaises(AgentError):
            self.session.confirm(response["plan_id"], approved="yes")

    def test_project_ids_must_be_unique_and_unambiguous(self):
        with self.assertRaises(AgentError):
            self.session.submit("Revisa mi proyecto", ("demo", "demo"))
        with self.assertRaises(AgentError):
            self.session.submit("Revisa mi proyecto", ("demo", "DEMO"))
        with self.assertRaises(AgentError):
            self.session.submit("Revisa mi proyecto", "demo")

    def test_clarification_attempts_are_bounded(self):
        self.session.submit("Ayúdame con mi código", ("demo",))
        self.session.reply("no sé")
        self.session.reply("tampoco")
        self.session.reply("quizá")
        result = self.session.reply("otra cosa")
        self.assertEqual(result["status"], "clarification_limit_reached")
        self.assertFalse(self.session.has_pending_turn)

    def test_cancelled_or_completed_session_has_no_replayable_plan(self):
        response = self.session.submit("Revisa mi proyecto", ("demo",))
        self.session.confirm(response["plan_id"], approved=True)
        again = self.session.confirm(response["plan_id"], approved=True)
        self.assertEqual(again["status"], "no_pending_plan")


if __name__ == "__main__":
    unittest.main()

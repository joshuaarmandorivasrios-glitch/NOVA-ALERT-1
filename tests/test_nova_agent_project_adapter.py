import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from subprocess import CompletedProcess

from nova_agent.project_adapter import ProjectAccessError, ProjectAdapter, register_project_tools
from nova_agent.runtime import AgentRuntime, Planner, StepStatus, ToolRegistry


class ProjectAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "project"
        self.root.mkdir()
        (self.root / "README.md").write_text("# Demo\n", encoding="utf-8")
        (self.root / "src").mkdir()
        (self.root / "src" / "app.py").write_text("print('hello')\n", encoding="utf-8")
        (self.root / ".env").write_text("TOKEN=do-not-read\n", encoding="utf-8")
        self.adapter = ProjectAdapter({"demo": self.root})
        self.registry = ToolRegistry()
        register_project_tools(self.registry, self.adapter)
        self.runtime = AgentRuntime(self.registry)

    def test_only_explicit_project_ids_are_authorized(self):
        with self.assertRaises(ProjectAccessError):
            self.adapter.read_file({"project_id": "other", "path": "README.md"})

    def test_inspection_skips_secrets_and_dependency_directories(self):
        (self.root / "node_modules").mkdir()
        (self.root / "node_modules" / "pkg.js").write_text("ignored", encoding="utf-8")
        result = self.adapter.inspect_project({"project_id": "demo"})
        self.assertTrue(result.success)
        self.assertIn("README.md", result.output["files"])
        self.assertNotIn(".env", result.output["files"])
        self.assertNotIn("node_modules/pkg.js", result.output["files"])

    def test_read_file_returns_content_and_sha256(self):
        result = self.adapter.read_file({"project_id": "demo", "path": "src/app.py"})
        self.assertTrue(result.success)
        self.assertEqual(result.output["content"], "print('hello')\n")
        self.assertEqual(
            result.output["sha256"],
            hashlib.sha256(b"print('hello')\n").hexdigest(),
        )

    def test_path_traversal_is_rejected(self):
        for path in ("../outside.txt", "/etc/passwd", "src/../../outside", ""):
            with self.subTest(path=path):
                with self.assertRaises(ProjectAccessError):
                    self.adapter.read_file({"project_id": "demo", "path": path})

    def test_secret_paths_are_rejected(self):
        for path in (".env", ".env.local", ".ssh/id_rsa", "certs/private.pem"):
            with self.subTest(path=path):
                with self.assertRaises(ProjectAccessError):
                    self.adapter.read_file({"project_id": "demo", "path": path})

    def test_symlink_escape_is_rejected(self):
        outside = Path(self.temp.name) / "outside.txt"
        outside.write_text("private", encoding="utf-8")
        (self.root / "escape.txt").symlink_to(outside)
        with self.assertRaises(ProjectAccessError):
            self.adapter.read_file({"project_id": "demo", "path": "escape.txt"})

    def test_binary_file_is_not_returned(self):
        (self.root / "image.bin").write_bytes(b"\x00\x01\x02")
        result = self.adapter.read_file({"project_id": "demo", "path": "image.bin"})
        self.assertFalse(result.success)
        self.assertEqual(result.error_code, "binary_file_not_supported")

    def test_large_file_is_not_returned(self):
        (self.root / "large.txt").write_bytes(b"x" * (128 * 1024 + 1))
        result = self.adapter.read_file({"project_id": "demo", "path": "large.txt"})
        self.assertFalse(result.success)
        self.assertEqual(result.error_code, "file_too_large")

    def test_invalid_utf8_is_not_returned(self):
        (self.root / "invalid.txt").write_bytes(b"\xff\xfe")
        result = self.adapter.read_file({"project_id": "demo", "path": "invalid.txt"})
        self.assertFalse(result.success)
        self.assertEqual(result.error_code, "file_not_utf8")

    def test_patch_is_preview_only_and_does_not_modify_file(self):
        original = "print('hello')\n"
        path = self.root / "src" / "app.py"
        before = path.read_bytes()
        digest = hashlib.sha256(before).hexdigest()
        result = self.adapter.propose_patch({
            "project_id": "demo", "path": "src/app.py",
            "expected_sha256": digest, "new_content": "print('NOVA')\n",
        })
        self.assertTrue(result.success)
        self.assertFalse(result.output["applied"])
        self.assertIn("-print('hello')", result.output["diff"])
        self.assertIn("+print('NOVA')", result.output["diff"])
        self.assertEqual(path.read_bytes(), before)

    def test_patch_rejects_stale_source_hash(self):
        result = self.adapter.propose_patch({
            "project_id": "demo", "path": "src/app.py",
            "expected_sha256": "0" * 64, "new_content": "new\n",
        })
        self.assertFalse(result.success)
        self.assertEqual(result.error_code, "source_hash_mismatch")

    @patch("nova_agent.project_adapter.subprocess.run")
    def test_git_status_uses_fixed_read_only_command(self, run):
        (self.root / ".git").mkdir()
        run.return_value = CompletedProcess(args=["git"], returncode=0, stdout="## main\n", stderr="")
        result = self.adapter.git_status({"project_id": "demo"})
        self.assertTrue(result.success)
        self.assertIn("## main", result.output["status"])
        args = run.call_args.args[0]
        self.assertEqual(args[-4:], ["status", "--porcelain=v1", "--branch", "--untracked-files=no"])
        self.assertEqual(run.call_args.kwargs["timeout"], 5)

    def test_runtime_simulates_project_tools_without_reading(self):
        plan = Planner().create_plan("Inspeccionar demo", [{
            "tool": "read_file",
            "args": {"project_id": "demo", "path": "README.md"},
            "purpose": "Prueba de simulación",
        }])
        result = self.runtime.run(plan, dry_run=True)
        self.assertEqual(result["steps"][0]["status"], StepStatus.SIMULATED)
        self.assertFalse(result["completed"])

    def test_runtime_executes_registered_read_only_adapter(self):
        plan = Planner().create_plan("Leer README", [{
            "tool": "read_file",
            "args": {"project_id": "demo", "path": "README.md"},
            "purpose": "Lectura dentro de raíz autorizada",
        }])
        result = self.runtime.run(plan, dry_run=False)
        self.assertTrue(result["completed"])
        self.assertEqual(result["steps"][0]["status"], StepStatus.EXECUTED)
        self.assertEqual(result["steps"][0]["output"]["content"], "# Demo\\n")


if __name__ == "__main__":
    unittest.main()

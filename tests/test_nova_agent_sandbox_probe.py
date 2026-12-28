import unittest
from unittest.mock import patch

from nova_agent.sandbox_probe import (
    CANDIDATE_BINARIES,
    build_report,
    probe_environment,
)


class SandboxProbeTests(unittest.TestCase):
    def test_report_never_enables_execution(self):
        report = build_report(
            platform_name="Android",
            binary_lookup=lambda name: None,
        )
        self.assertFalse(report["sandbox_backend_configured"])
        self.assertFalse(report["execution_enabled"])
        self.assertEqual(report["assessment"], "no_candidate_found")

    def test_candidate_presence_is_not_treated_as_verified_sandbox(self):
        report = build_report(
            platform_name="Linux",
            binary_lookup=lambda name: "/usr/bin/proot" if name == "proot" else None,
            namespace_names=("mnt", "pid"),
            cgroup_v2=True,
        )
        self.assertEqual(report["assessment"], "candidate_found_but_not_verified")
        self.assertEqual(report["available_candidates"], ["proot"])
        self.assertFalse(report["execution_enabled"])
        self.assertEqual(report["indicators"]["namespace_types"], ["mnt", "pid"])

    def test_unknown_namespace_values_are_filtered(self):
        report = build_report(
            platform_name="test",
            binary_lookup=lambda name: None,
            namespace_names=("user", "", None, "x" * 41, "net"),
        )
        self.assertEqual(report["indicators"]["namespace_types"], ["net", "user"])

    def test_binary_inventory_is_complete_and_boolean(self):
        report = build_report(
            platform_name="test",
            binary_lookup=lambda name: "/bin/" + name if name in {"proot", "unshare"} else None,
        )
        self.assertEqual(set(report["candidate_binaries"]), set(CANDIDATE_BINARIES))
        self.assertTrue(all(type(value) is bool for value in report["candidate_binaries"].values()))

    @patch("nova_agent.sandbox_probe.shutil.which", return_value=None)
    @patch("nova_agent.sandbox_probe.Path.is_dir", return_value=False)
    @patch("nova_agent.sandbox_probe.Path.is_file", return_value=False)
    def test_probe_is_passive_and_handles_missing_proc(self, is_file, is_dir, which):
        report = probe_environment()
        self.assertFalse(report["execution_enabled"])
        self.assertEqual(report["assessment"], "no_candidate_found")
        self.assertTrue(which.called)


if __name__ == "__main__":
    unittest.main()

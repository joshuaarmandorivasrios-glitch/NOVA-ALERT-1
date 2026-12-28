import unittest
from dataclasses import replace

from nova_agent.execution_gate import (
    SandboxEvidence,
    evaluate_execution_gate,
)


class ExecutionGateTests(unittest.TestCase):
    TRUSTED = frozenset({"ci.ephemeral-v1"})

    def complete_evidence(self):
        return SandboxEvidence(
            backend_id="ci.ephemeral-v1",
            backend_verified=True,
            filesystem_isolated=True,
            network_disabled=True,
            process_isolated=True,
            resource_limits_enforced=True,
            source_read_only=True,
            scratch_workspace=True,
            timeout_enforced=True,
            output_limited=True,
        )

    def test_missing_evidence_fails_closed(self):
        decision = evaluate_execution_gate(None, trusted_backend_ids=self.TRUSTED)
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "sandbox_evidence_missing")

    def test_untrusted_backend_fails_closed(self):
        decision = evaluate_execution_gate(
            self.complete_evidence(),
            trusted_backend_ids=frozenset(),
        )
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "backend_not_in_local_trust_allowlist")

    def test_each_missing_control_blocks(self):
        evidence = self.complete_evidence()
        fields = (
            "backend_verified", "filesystem_isolated", "network_disabled",
            "process_isolated", "resource_limits_enforced", "source_read_only",
            "scratch_workspace", "timeout_enforced", "output_limited",
        )
        for field in fields:
            with self.subTest(field=field):
                decision = evaluate_execution_gate(
                    replace(evidence, **{field: False}),
                    trusted_backend_ids=self.TRUSTED,
                )
                self.assertFalse(decision.allowed)
                self.assertIn(field, decision.missing_controls)

    def test_complete_evidence_still_does_not_enable_execution(self):
        decision = evaluate_execution_gate(
            self.complete_evidence(),
            trusted_backend_ids=self.TRUSTED,
        )
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.missing_controls, ())
        self.assertEqual(
            decision.reason,
            "policy_satisfied_but_execution_not_implemented",
        )

    def test_backend_id_must_be_valid(self):
        with self.assertRaises(ValueError):
            SandboxEvidence(backend_id="../untrusted")

    def test_control_values_must_be_real_booleans(self):
        with self.assertRaises(ValueError):
            SandboxEvidence(backend_id="ci.ephemeral-v1", network_disabled=1)

    def test_invalid_evidence_type_fails_closed(self):
        decision = evaluate_execution_gate(
            object(), trusted_backend_ids=self.TRUSTED
        )
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "sandbox_evidence_invalid")


if __name__ == "__main__":
    unittest.main()

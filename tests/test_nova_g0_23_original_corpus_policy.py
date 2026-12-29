import json
import tempfile
import unittest
from pathlib import Path
from scripts.validate_nova_g0_23_original_corpus_policy import validate_policy

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "data/own_data/policy/nova_original_corpus_policy.json"

class G023PolicyTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(POLICY.read_text(encoding="utf-8"))

    def validate_data(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "policy.json"
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return validate_policy(path)

    def test_repository_policy_is_original_first_and_locked(self):
        result = validate_policy(POLICY)
        self.assertEqual(result["provenance_fields"], 14)
        self.assertFalse(result["external_datasets_required"])
        self.assertFalse(result["training_enabled"])\n        self.assertIn("ai_assisted_original_pending_human_review", result["allowed_origins"])

    def test_rejects_policy_activation(self):
        data = dict(self.data); data["status"] = "active"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_external_dataset_as_required(self):
        data = json.loads(json.dumps(self.data))
        data["source_policy"]["external_datasets"] = "required_for_core_training"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_private_conversation_import(self):
        data = json.loads(json.dumps(self.data))
        data["source_policy"]["private_conversations"] = "allowed"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_unknown_origin(self):
        data = json.loads(json.dumps(self.data)); data["allowed_content_origins"].append("unknown_source")
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_missing_provenance_field(self):
        data = json.loads(json.dumps(self.data)); data["provenance_required"].remove("human_editor")
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_automatic_approval(self):
        data = json.loads(json.dumps(self.data))
        data["review_gates"]["no_automatic_approval"] = False
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_editorial_gate_bypass(self):
        data = json.loads(json.dumps(self.data))
        data["review_gates"]["editorial_review"] = "approved"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_rights_gate_bypass(self):
        data = json.loads(json.dumps(self.data))
        data["review_gates"]["rights_review"] = "approved"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_proprietary_license_claim_as_granted(self):
        data = json.loads(json.dumps(self.data))
        data["licensing"]["current_status"] = "granted"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_training_unlock(self):
        data = json.loads(json.dumps(self.data)); data["training"]["enabled"] = True
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_nonzero_approved_records(self):
        data = json.loads(json.dumps(self.data)); data["training"]["approved_records"] = 1
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_third_party_obligation_removal(self):
        data = json.loads(json.dumps(self.data))
        data["licensing"]["third_party_obligations"] = "none"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_requires_separate_public_edition(self):
        data = json.loads(json.dumps(self.data))
        data["public_release"]["separate_public_edition"] = False
        with self.assertRaises(ValueError): self.validate_data(data)

if __name__ == "__main__":
    unittest.main()

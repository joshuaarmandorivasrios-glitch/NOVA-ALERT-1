import json
import tempfile
import unittest
from pathlib import Path
from scripts.validate_nova_g0_25_four_turn_original_dialogue_pack import validate_pack

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "data/own_data/drafts/nova_g0_25_four_turn_original_dialogue_pack.json"

class G025FourTurnTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(PACK.read_text(encoding="utf-8"))

    def validate_data(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pack.json"
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return validate_pack(path)

    def test_repository_pack_has_24_dialogues_and_96_checked_turns(self):
        report = validate_pack(PACK)
        self.assertEqual(report["records_validated"], 24)
        self.assertEqual(report["assistant_turns_checked"], 96)
        self.assertEqual(len(report["families"]), 8)
        self.assertFalse(report["training_eligible"])

    def test_rejects_training_unlock(self):
        data = json.loads(json.dumps(self.data)); data["training_enabled"] = True
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_policy_approval(self):
        data = json.loads(json.dumps(self.data)); data["policy"]["editorial_review"] = "approved"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_wrong_record_count(self):
        data = json.loads(json.dumps(self.data)); data["records"].pop(); data["record_count"] = 23
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_duplicate_ids(self):
        data = json.loads(json.dumps(self.data)); data["records"][1]["example_id"] = data["records"][0]["example_id"]
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_duplicate_provenance_ids(self):
        data = json.loads(json.dumps(self.data)); data["records"][1]["provenance"]["record_id"] = data["records"][0]["provenance"]["record_id"]
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_unbalanced_families(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["task_family"] = "fidelidad_a_fuente_y_limites"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_bad_message_roles(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["messages"][2]["role"] = "assistant"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_missing_message(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["messages"].pop()
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_missing_turn_check(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["turn_checks"].pop()
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_missing_anchor(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["messages"][7]["content"] = "Respuesta diferente sin el dato requerido."
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_duplicate_final_answer(self):
        data = json.loads(json.dumps(self.data)); data["records"][1]["messages"][7]["content"] = data["records"][0]["messages"][7]["content"]
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_private_contact_signal(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["messages"][0]["content"] = "Escríbeme a persona@example.com"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_false_human_review_claim(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["provenance"]["human_editor"] = "already_reviewed"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_external_source_reference(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["provenance"]["source_references"] = ["https://example.org"]
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_rights_approval(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["provenance"]["rights_review"] = "approved"
        with self.assertRaises(ValueError): self.validate_data(data)

    def test_rejects_missing_provenance(self):
        data = json.loads(json.dumps(self.data)); del data["records"][0]["provenance"]["privacy_review"]
        with self.assertRaises(ValueError): self.validate_data(data)

if __name__ == "__main__":
    unittest.main()

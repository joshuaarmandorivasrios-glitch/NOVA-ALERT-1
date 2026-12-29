import json
import tempfile
import unittest
from pathlib import Path
from scripts.validate_nova_g0_24_original_dialogue_draft_pack import validate_pack
ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "data/own_data/drafts/nova_g0_24_original_dialogue_draft_pack.json"
class G024DraftPackTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(PACK.read_text(encoding="utf-8"))
    def validate_data(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pack.json"
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return validate_pack(path)
    def test_repository_pack_has_24_drafts_and_8_families(self):
        report = validate_pack(PACK)
        self.assertEqual(report["records"], 24)
        self.assertEqual(report["families"], 8)
        self.assertEqual(report["training_eligible"], 0)
    def test_rejects_duplicate_ids(self):
        data = json.loads(json.dumps(self.data)); data["records"][1]["record_id"] = data["records"][0]["record_id"]
        with self.assertRaises(ValueError): self.validate_data(data)
    def test_rejects_wrong_record_count(self):
        data = json.loads(json.dumps(self.data)); data["records"].pop(); data["record_count"] = 23
        with self.assertRaises(ValueError): self.validate_data(data)
    def test_rejects_unbalanced_family(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["task_family"] = "resumen_fiel"
        data["records"][0]["topic"] = "resumen_fiel"
        with self.assertRaises(ValueError): self.validate_data(data)
    def test_rejects_automatic_editorial_approval(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["editorial_review"] = "approved"
        with self.assertRaises(ValueError): self.validate_data(data)
    def test_rejects_automatic_rights_approval(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["rights_review"] = "approved"
        with self.assertRaises(ValueError): self.validate_data(data)
    def test_rejects_training_unlock(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["training_eligibility"] = True
        with self.assertRaises(ValueError): self.validate_data(data)
    def test_rejects_false_human_review_claim(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["human_editor"] = "already_reviewed"
        with self.assertRaises(ValueError): self.validate_data(data)
    def test_rejects_external_source_reference(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["source_references"] = ["https://example.org"]
        with self.assertRaises(ValueError): self.validate_data(data)
    def test_rejects_missing_anchor(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["required_phrases"].append("frase inexistente")
        with self.assertRaises(ValueError): self.validate_data(data)
    def test_rejects_duplicate_final_response(self):
        data = json.loads(json.dumps(self.data)); data["records"][1]["response"] = data["records"][0]["response"]
        with self.assertRaises(ValueError): self.validate_data(data)
    def test_rejects_private_contact_signal(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["prompt"] += " Contacto: alguien@example.com"
        with self.assertRaises(ValueError): self.validate_data(data)
    def test_rejects_wrong_origin_state(self):
        data = json.loads(json.dumps(self.data)); data["records"][0]["content_origin"] = "human_authored_original"
        with self.assertRaises(ValueError): self.validate_data(data)
    def test_rejects_incomplete_provenance(self):
        data = json.loads(json.dumps(self.data)); del data["records"][0]["privacy_review"]
        with self.assertRaises(ValueError): self.validate_data(data)
if __name__ == "__main__":
    unittest.main()

import json, tempfile, unittest
from pathlib import Path
from scripts.validate_nova_g0_22_contextual_dialogue_seed_pack import validate_pack
ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/"data/own_data/drafts/nova_g0_22_contextual_dialogue_seed_pack.json"
class G022Tests(unittest.TestCase):
    def setUp(self): self.data=json.loads(PACK.read_text(encoding="utf-8"))
    def run_data(self,data):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"pack.json"; path.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
            return validate_pack(path)
    def test_repository_pack_has_16_dialogues_48_checked_turns(self):
        r=validate_pack(PACK); self.assertEqual(r["records_validated"],16); self.assertEqual(r["assistant_turns_checked"],48); self.assertEqual(len(r["families"]),8)
    def test_rejects_training_unlock(self):
        d=json.loads(json.dumps(self.data)); d["training_enabled"]=True
        with self.assertRaises(ValueError): self.run_data(d)
    def test_rejects_policy_approval(self):
        d=json.loads(json.dumps(self.data)); d["policy"]["editorial_review"]="approved"
        with self.assertRaises(ValueError): self.run_data(d)
    def test_rejects_duplicate_ids(self):
        d=json.loads(json.dumps(self.data)); d["records"][1]["example_id"]=d["records"][0]["example_id"]
        with self.assertRaises(ValueError): self.run_data(d)
    def test_rejects_bad_roles(self):
        d=json.loads(json.dumps(self.data)); d["records"][0]["messages"][2]["role"]="assistant"
        with self.assertRaises(ValueError): self.run_data(d)
    def test_rejects_missing_turn(self):
        d=json.loads(json.dumps(self.data)); d["records"][0]["messages"].pop()
        with self.assertRaises(ValueError): self.run_data(d)
    def test_rejects_missing_anchor(self):
        d=json.loads(json.dumps(self.data)); d["records"][0]["messages"][5]["content"]="Respuesta genérica."
        with self.assertRaises(ValueError): self.run_data(d)
    def test_rejects_missing_check(self):
        d=json.loads(json.dumps(self.data)); d["records"][0]["turn_checks"].pop()
        with self.assertRaises(ValueError): self.run_data(d)
    def test_rejects_privacy_signal(self):
        d=json.loads(json.dumps(self.data)); d["records"][0]["messages"][0]["content"]="persona@example.com"
        with self.assertRaises(ValueError): self.run_data(d)
    def test_rejects_duplicate_final_answer(self):
        d=json.loads(json.dumps(self.data)); d["records"][1]["messages"][-1]["content"]=d["records"][0]["messages"][-1]["content"]
        with self.assertRaises(ValueError): self.run_data(d)
    def test_rejects_license_mutation(self):
        d=json.loads(json.dumps(self.data)); d["records"][0]["provenance"]["license"]="CC0-1.0"
        with self.assertRaises(ValueError): self.run_data(d)
if __name__=="__main__": unittest.main()

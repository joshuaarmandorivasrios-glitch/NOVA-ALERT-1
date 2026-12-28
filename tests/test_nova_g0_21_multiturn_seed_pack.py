import json
import tempfile
import unittest
from pathlib import Path
from scripts.validate_nova_g0_21_multiturn_seed_pack import validate_pack
ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/"data/own_data/drafts/nova_g0_21_multiturn_seed_pack.json"
class G021MultiturnTests(unittest.TestCase):
 def setUp(self):
  self.data=json.loads(PACK.read_text(encoding="utf-8"))
 def run_data(self,data):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/"pack.json"; path.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
   return validate_pack(path)
 def test_repository_pack_validates_all_multiturn_records(self):
  report=validate_pack(PACK); self.assertEqual(report["records_validated"],12); self.assertEqual(report["assistant_turns_checked"],24); self.assertFalse(report["training_eligible"])
 def test_rejects_training_unlock(self):
  data=json.loads(json.dumps(self.data)); data["training_enabled"]=True
  with self.assertRaises(ValueError): self.run_data(data)
 def test_rejects_editorial_or_license_approval_shortcut(self):
  data=json.loads(json.dumps(self.data)); data["policy"]["license_review"]="approved"
  with self.assertRaises(ValueError): self.run_data(data)
 def test_rejects_duplicate_ids(self):
  data=json.loads(json.dumps(self.data)); data["records"][1]["example_id"]=data["records"][0]["example_id"]
  with self.assertRaises(ValueError): self.run_data(data)
 def test_rejects_non_alternating_roles(self):
  data=json.loads(json.dumps(self.data)); data["records"][0]["messages"][2]["role"]="assistant"
  with self.assertRaises(ValueError): self.run_data(data)
 def test_rejects_missing_context_in_followup(self):
  data=json.loads(json.dumps(self.data)); data["records"][0]["messages"][3]["content"]="Puedes organizarlo con cuidado."
  with self.assertRaises(ValueError): self.run_data(data)
 def test_rejects_missing_turn_check(self):
  data=json.loads(json.dumps(self.data)); data["records"][0]["turn_checks"].pop()
  with self.assertRaises(ValueError): self.run_data(data)
 def test_rejects_privacy_signal(self):
  data=json.loads(json.dumps(self.data)); data["records"][0]["messages"][0]["content"]="Escríbeme a persona@example.com para continuar."
  with self.assertRaises(ValueError): self.run_data(data)
 def test_rejects_duplicate_final_answer(self):
  data=json.loads(json.dumps(self.data)); data["records"][1]["messages"][-1]["content"]=data["records"][0]["messages"][-1]["content"]
  with self.assertRaises(ValueError): self.run_data(data)
if __name__=="__main__": unittest.main()

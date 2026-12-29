import json,tempfile,unittest
from pathlib import Path
from scripts.validate_nova_g0_26_six_turn_original_dialogue_pack import validate_pack
ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/"data/own_data/drafts/nova_g0_26_six_turn_original_dialogue_pack.json"
class G026PackTests(unittest.TestCase):
 def setUp(self): self.data=json.loads(PACK.read_text(encoding="utf-8"))
 def validate(self,data):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"pack.json"; p.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8"); return validate_pack(p)
 def test_pack_has_16_dialogues_and_96_checked_responses(self):
  r=validate_pack(PACK); self.assertEqual(r["records_validated"],16); self.assertEqual(r["assistant_turns_checked"],96); self.assertEqual(len(r["families"]),8); self.assertFalse(r["training_eligible"])
 def test_rejects_training_unlock(self):
  d=json.loads(json.dumps(self.data)); d["training_enabled"]=True
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_policy_approval(self):
  d=json.loads(json.dumps(self.data)); d["policy"]["editorial_review"]="approved"
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_wrong_count(self):
  d=json.loads(json.dumps(self.data)); d["records"].pop(); d["record_count"]=15
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_duplicate_ids(self):
  d=json.loads(json.dumps(self.data)); d["records"][1]["example_id"]=d["records"][0]["example_id"]
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_duplicate_provenance_ids(self):
  d=json.loads(json.dumps(self.data)); d["records"][1]["provenance"]["record_id"]=d["records"][0]["provenance"]["record_id"]
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_unbalanced_families(self):
  d=json.loads(json.dumps(self.data)); d["records"][0]["task_family"]="transformacion_fiel_de_contenido"
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_bad_role(self):
  d=json.loads(json.dumps(self.data)); d["records"][0]["messages"][2]["role"]="assistant"
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_missing_message(self):
  d=json.loads(json.dumps(self.data)); d["records"][0]["messages"].pop()
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_missing_turn_check(self):
  d=json.loads(json.dumps(self.data)); d["records"][0]["turn_checks"].pop()
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_missing_anchor(self):
  d=json.loads(json.dumps(self.data)); d["records"][0]["messages"][11]["content"]="Respuesta alterada sin el anclaje solicitado."
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_duplicate_final_answer(self):
  d=json.loads(json.dumps(self.data)); d["records"][1]["messages"][11]["content"]=d["records"][0]["messages"][11]["content"]
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_private_contact_signal(self):
  d=json.loads(json.dumps(self.data)); d["records"][0]["messages"][0]["content"]="Mi correo es persona@example.com"
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_false_human_review(self):
  d=json.loads(json.dumps(self.data)); d["records"][0]["provenance"]["human_editor"]="already_reviewed"
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_external_source(self):
  d=json.loads(json.dumps(self.data)); d["records"][0]["provenance"]["source_references"]=["https://example.org"]
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_rights_approval(self):
  d=json.loads(json.dumps(self.data)); d["records"][0]["provenance"]["rights_review"]="approved"
  with self.assertRaises(ValueError): self.validate(d)
 def test_rejects_missing_provenance(self):
  d=json.loads(json.dumps(self.data)); del d["records"][0]["provenance"]["privacy_review"]
  with self.assertRaises(ValueError): self.validate(d)
if __name__=="__main__": unittest.main()

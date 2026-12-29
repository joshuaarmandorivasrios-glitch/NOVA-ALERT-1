import json, tempfile, unittest
from pathlib import Path
from scripts.audit_nova_g0_26_cross_pack import audit
ROOT=Path(__file__).resolve().parents[1]
P24=ROOT/"data/own_data/drafts/nova_g0_24_original_dialogue_draft_pack.json"
P25=ROOT/"data/own_data/drafts/nova_g0_25_four_turn_original_dialogue_pack.json"
P26=ROOT/"data/own_data/drafts/nova_g0_26_six_turn_original_dialogue_pack.json"\nPOL=ROOT/"data/own_data/policy/nova_original_corpus_policy.json"
class G026Tests(unittest.TestCase):
 def setUp(self):
  self.a=json.loads(P24.read_text(encoding="utf-8")); self.b=json.loads(P25.read_text(encoding="utf-8")); self.c=json.loads(P26.read_text(encoding="utf-8")); self.p=json.loads(POL.read_text(encoding="utf-8"))
 def run_audit(self,a=None,b=None,c=None,p=None):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); paths=[]
   for name,data in (("a.json",a or self.a),("b.json",b or self.b),("c.json",c or self.c)):
    x=root/name; x.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8"); paths.append(x)
   policy=root/"policy.json"; policy.write_text(json.dumps(p or self.p),encoding="utf-8")
   return audit(paths,policy)
 def test_both_repository_packs_remain_locked(self):
  r=self.run_audit(); self.assertEqual(r["records_audited"],64); self.assertFalse(r["training_enabled"]); self.assertEqual(r["training_eligible_records"],0)
 def test_counts_assistant_outputs(self):
  self.assertEqual(self.run_audit()["assistant_responses_audited"],216)
 def test_rejects_cross_pack_duplicate_ids(self):
  b=json.loads(json.dumps(self.b)); b["records"][0]["example_id"]=self.a["records"][0]["record_id"]; b["records"][0]["provenance"]["record_id"]=self.a["records"][0]["record_id"]
  with self.assertRaises(ValueError): self.run_audit(b=b)
 def test_rejects_training_unlock(self):
  p=json.loads(json.dumps(self.p)); p["training"]["enabled"]=True
  with self.assertRaises(ValueError): self.run_audit(p=p)
 def test_rejects_nonzero_eligible(self):
  p=json.loads(json.dumps(self.p)); p["training"]["eligible_records"]=1
  with self.assertRaises(ValueError): self.run_audit(p=p)
 def test_rejects_pack_unlock(self):
  b=json.loads(json.dumps(self.b)); b["training_enabled"]=True
  with self.assertRaises(ValueError): self.run_audit(b=b)
 def test_rejects_review_claim(self):
  b=json.loads(json.dumps(self.b)); b["records"][0]["quality"]["semantic_review"]="approved"
  with self.assertRaises(ValueError): self.run_audit(b=b)
 def test_rejects_external_references(self):
  a=json.loads(json.dumps(self.a)); a["records"][0]["source_references"]=["https://example.org"]
  with self.assertRaises(ValueError): self.run_audit(a=a)
 def test_reports_exact_duplicate_as_review_signal(self):
  b=json.loads(json.dumps(self.b)); b["records"][1]["messages"][-1]["content"]=b["records"][0]["messages"][-1]["content"]
  self.assertTrue(self.run_audit(b=b)["exact_duplicate_candidates"])
 def test_rejects_bad_threshold(self):
  with tempfile.TemporaryDirectory() as d:
   a=Path(d)/"a"; b=Path(d)/"b"; p=Path(d)/"p"
   a.write_text(json.dumps(self.a)); b.write_text(json.dumps(self.b)); p.write_text(json.dumps(self.p))
   with self.assertRaises(ValueError): audit([a,b],p,1.1)
if __name__=="__main__": unittest.main()

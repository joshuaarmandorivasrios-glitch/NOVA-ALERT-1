import csv,json,tempfile,unittest
from pathlib import Path
from scripts.audit_nova_g0_15_corpus import audit_dataset

def write(path,items):
    path.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in items),encoding="utf-8")

class CorpusAuditG015Tests(unittest.TestCase):
    def fixture(self,root):
        src,rev=root/"src",root/"rev"; src.mkdir(); rev.mkdir()
        for split,n in (("train",3),("validation",1),("test",1)):
            originals=[]; pending=[]
            for i in range(n):
                eid=f"{split}-{i}"
                msgs=[{"role":"system","content":"Responde en español."},{"role":"user","content":f"Pregunta {i} {split}"},{"role":"assistant","content":f"Respuesta útil {i} {split}"}]
                originals.append({"id":eid,"messages":msgs,"metadata":{"task_family":"qa" if i%2==0 else "chat","domain":"general"}})
                pending.append({"schema_version":"nova-own-data-v1","example_id":eid,"messages":msgs[1:],"quality":{"review_status":"pending"},"provenance":{"license_review":"pending"}})
            write(src/f"{split}-00000-of-00001.jsonl",originals); write(rev/f"{split}.pending.jsonl",pending)
        return src,rev
    def test_audits_splits_and_exports_train_only_sample(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); src,rev=self.fixture(root)
            r=audit_dataset(src,rev,root/"out",sample_size=2)
            self.assertEqual(r["records_audited"],5); self.assertEqual(r["human_sample"]["records"],2)
            with (root/"out"/"train_human_sample.csv").open(encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),2); self.assertTrue(all(x["example_id"].startswith("train-") for x in rows))
            self.assertFalse(r["training_started"]); self.assertEqual(r["review_status"],"pending")
    def test_rejects_records_not_pending(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); src,rev=self.fixture(root); p=rev/"train.pending.jsonl"
            items=[json.loads(x) for x in p.read_text().splitlines()]; items[0]["quality"]["review_status"]="approved"; write(p,items)
            with self.assertRaisesRegex(ValueError,"pending"): audit_dataset(src,rev,root/"out")
    def test_refuses_existing_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); src,rev=self.fixture(root); out=root/"out"; out.mkdir()
            with self.assertRaises(FileExistsError): audit_dataset(src,rev,out)
    def test_counts_exact_duplicate_dialogue(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); src,rev=self.fixture(root)
            for folder,name in ((src,"train-00000-of-00001.jsonl"),(rev,"train.pending.jsonl")):
                p=folder/name; items=[json.loads(x) for x in p.read_text().splitlines()]
                dup=json.loads(json.dumps(items[0]))
                if folder==src: dup["id"]="dup"
                else: dup["example_id"]="dup"
                items.append(dup); write(p,items)
            r=audit_dataset(src,rev,root/"out",sample_size=2)
            self.assertEqual(r["splits"]["train"]["duplicate_dialogues"],1)
if __name__=="__main__": unittest.main()

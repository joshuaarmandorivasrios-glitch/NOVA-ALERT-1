# G0.34: cobertura del triaje automático conservador y sus límites.
import tempfile, unittest
from pathlib import Path
from nova_g0.corpus_auto_review import analyse_records, write_report

def make_record(rid="r1", answer="30 dividido entre 5 es 6.", **extra):
    row={"record_id":rid,"phase":"G0.34","task_family":"explicacion_clara","domain":"general",
         "content_origin":"ai_assisted_original_pending_human_review",
         "creation_method":"assistant_generated_draft_for_nova","source_references":[],
         "messages":[{"role":"user","content":"Calcula 30 entre 5."},
                     {"role":"assistant","content":answer}]}
    row.update(extra)
    return row

class AutoReviewTests(unittest.TestCase):
    def test_never_approves_or_enables_training(self):
        r=analyse_records([make_record()])["records"][0]
        self.assertFalse(r["training_eligible"])
        self.assertTrue(all(v=="pending_human_decision" for v in r["human_gates"].values()))
    def test_detects_private_contact_without_echoing_value(self):
        secret="demo@example.com"
        report=analyse_records([make_record(answer="Escribe a "+secret)])
        self.assertIn("possible_personal_contact",str(report))
        self.assertNotIn(secret,str(report))
    def test_detects_wrong_division(self):
        r=analyse_records([make_record(answer="30 dividido entre 5 es 7.")])["records"][0]
        self.assertIn("arithmetic_claim_needs_correction",{x["code"] for x in r["findings"]})
        self.assertEqual(r["risk_level"],"high")
    def test_detects_placeholder_and_repeated_word(self):
        r=analyse_records([make_record(answer="Hola [nombre], este ejemplo ejemplo es un ejemplo.")])["records"][0]
        codes={x["code"] for x in r["findings"]}
        self.assertTrue({"unresolved_placeholder","repeated_word_candidate"}<=codes)
    def test_suggests_but_does_not_apply_editorial_correction(self):
        original="Conviene ahorrar y invertir con cuidado."
        r=analyse_records([make_record(answer=original)])["records"][0]
        finding=next(x for x in r["findings"] if x["code"]=="spanish_euphony")
        self.assertEqual(finding["suggested_replacement"],"ahorrar e invertir")
        self.assertEqual(r["training_eligible"],False)
    def test_detects_exact_duplicates(self):
        report=analyse_records([make_record("a"),make_record("b")])
        self.assertEqual(len(report["exact_duplicate_candidates"]),1)
    def test_detects_near_duplicates(self):
        a="Una copia de seguridad permite recuperar archivos importantes cuando se pierden."
        b="Una copia de seguridad permite recuperar archivos importantes cuando se pierden por accidente."
        report=analyse_records([make_record("a",a),make_record("b",b)],threshold=0.85)
        self.assertTrue(report["near_duplicate_candidates"])
    def test_rejects_invalid_threshold(self):
        with self.assertRaises(ValueError): analyse_records([make_record()],threshold=1.1)
    def test_marks_ai_provenance_and_rights_as_human_review(self):
        codes={x["code"] for x in analyse_records([make_record()])["records"][0]["findings"]}
        self.assertIn("ai_assistance_requires_transparent_provenance",codes)
        self.assertIn("rights_review_requires_evidence_and_human_decision",codes)
    def test_report_is_private_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.json"; report=analyse_records([make_record()])
            write_report(report,p)
            with self.assertRaises(FileExistsError): write_report(report,p)
        root=Path(__file__).resolve().parents[1]
        with self.assertRaises(ValueError): write_report({},root/"forbidden.json")
    def test_empty_input_is_safe(self):
        r=analyse_records([])
        self.assertEqual(r["records_analysed"],0)
        self.assertFalse(r["training_started"])
    def test_delimiter_and_word_warnings(self):
        r=analyse_records([make_record(answer="Este ejemplo ejemplo es un ejemplo (abierto.")])["records"][0]
        codes={x["code"] for x in r["findings"]}
        self.assertTrue({"repeated_word_candidate","unbalanced_delimiters"}<=codes)

if __name__=="__main__": unittest.main()

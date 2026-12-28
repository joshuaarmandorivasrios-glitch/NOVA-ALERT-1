import unittest
from scripts.run_nova_g0_11_comprehensive_audit import (
    SWITCH_AFTER, _composition_metrics, _tokenizer_audit, build_report, build_splits, make_composition, _triple_coverage,
)

class NovaG011ComprehensiveAuditTests(unittest.TestCase):
    def test_composition_switches_after_three_transitions(self):
        self.assertEqual(make_composition(2,5,1),[1,3,5,7,4,1,6,3])
        self.assertEqual(SWITCH_AFTER,3)

    def test_train_validation_and_compositions_are_disjoint(self):
        train,val,comp=build_splits()
        self.assertEqual((len(train),len(val),len(comp)),(42,14,336))
        self.assertFalse(set(map(tuple,train))&set(map(tuple,val)))
        self.assertFalse(set(map(tuple,train))&set(map(tuple,comp)))

    def test_composition_metrics_exclude_unidentifiable_first_switch_token(self):
        train, _, compositions = build_splits()
        from scripts.run_nova_g0_11_comprehensive_audit import _config
        from nova_g0.model import TransformerG0
        model = TransformerG0(_config(8), seed=11)
        metrics = _composition_metrics(model, compositions)
        coverage = _triple_coverage(train, compositions)
        self.assertEqual(metrics["tokens"], len(compositions) * 3)
        self.assertEqual(coverage["composition_targets"], len(compositions) * 3)

    def test_composition_rejects_invalid_or_identical_rules(self):
        for args in ((1,1,0),(0,2,0),(2,8,0),(2,5,9)):
            with self.subTest(args=args):
                with self.assertRaises(ValueError): make_composition(*args)

    def test_tokenizer_audit_round_trips_utf8_and_reports_byte_cost(self):
        report=_tokenizer_audit()
        self.assertTrue(report["all_round_trip"])
        self.assertEqual(report["vocab_size"],256)
        self.assertGreater(report["bytes_per_character"],1.0)
        self.assertIsNone(report["special_tokens"]["bos"])
        self.assertIsNone(report["special_tokens"]["eos"])

    def test_report_is_reproducible_and_keeps_all_dimensions(self):
        first=build_report((11,),epochs=1,model_sizes=(8,))
        second=build_report((11,),epochs=1,model_sizes=(8,))
        self.assertEqual(first["config"],second["config"])
        self.assertEqual(first["summaries"],second["summaries"])
        self.assertEqual(first["runs"][0]["trained"],second["runs"][0]["trained"])
        self.assertEqual(first["runs"][0]["initial"],second["runs"][0]["initial"])
        self.assertEqual(first["runs"][0]["train_fingerprint"],second["runs"][0]["train_fingerprint"])
        self.assertEqual(first["runs"][0]["validation_fingerprint"],second["runs"][0]["validation_fingerprint"])
        self.assertEqual(first["runs"][0]["composition_fingerprint"],second["runs"][0]["composition_fingerprint"])
        self.assertEqual(len(first["runs"]),1)
        self.assertEqual(first["config"]["updates_per_condition"],42)
        summary=first["summaries"][0]["summary"]
        for key in ("train.accuracy","validation.accuracy","composition.accuracy",
                    "shift_1.accuracy","shift_2.accuracy",
                    "free_run.token_accuracy","free_run.exact_sequence_accuracy"):
            self.assertIn(key,summary)
        self.assertEqual(first["runs"][0]["train_validation_exact_overlap"],0)
        self.assertEqual(first["runs"][0]["train_composition_exact_overlap"],0)

    def test_report_rejects_invalid_configuration(self):
        invalid=(((),{"epochs":1,"model_sizes":(8,)}),
          ((11,11),{"epochs":1,"model_sizes":(8,)}),
          ((True,),{"epochs":1,"model_sizes":(8,)}),
          ((11,),{"epochs":0,"model_sizes":(8,)}),
          ((11,),{"epochs":True,"model_sizes":(8,)}),
          ((11,),{"epochs":1,"model_sizes":(32,)}),
          ((11,),{"epochs":1,"model_sizes":()}),
          ((11,),{"epochs":1,"model_sizes":(8,8)}))
        for seeds,kwargs in invalid:
            with self.subTest(seeds=seeds,kwargs=kwargs):
                with self.assertRaises((TypeError,ValueError)):
                    build_report(seeds,**kwargs)

if __name__=="__main__": unittest.main()

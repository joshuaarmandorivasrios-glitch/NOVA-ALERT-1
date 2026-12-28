import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_nova_g0_20_seed_pack import validate_pack

PACK = Path(__file__).resolve().parents[1] / "data/own_data/drafts/nova_g0_20_original_seed_pack.json"


class G020OriginalSeedPackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "pack.json"
        self.pack = json.loads(PACK.read_text(encoding="utf-8"))

    def tearDown(self):
        self.temp.cleanup()

    def write(self):
        self.path.write_text(json.dumps(self.pack, ensure_ascii=False), encoding="utf-8")

    def test_repository_seed_pack_passes_all_task_validators(self):
        report = validate_pack(PACK)
        self.assertEqual(report["records_validated"], 18)
        self.assertEqual(set(report["families"]), {
            "matematicas", "explicacion", "dialogo", "resumen", "reescritura", "programacion"
        })
        self.assertFalse(report["training_eligible"])
        self.assertEqual(report["approved_records_created"], 0)

    def test_rejects_duplicate_ids(self):
        self.pack["records"].append(copy.deepcopy(self.pack["records"][0]))
        self.write()
        with self.assertRaisesRegex(ValueError, "duplicado"):
            validate_pack(self.path)

    def test_rejects_identical_answer_for_different_prompt(self):
        self.pack["records"][1]["messages"][1]["content"] = self.pack["records"][0]["messages"][1]["content"]
        self.write()
        with self.assertRaisesRegex(ValueError, "respuesta idéntica"):
            validate_pack(self.path)

    def test_rejects_wrong_arithmetic_answer(self):
        self.pack["records"][0]["messages"][1]["content"] = "El resultado es 46."
        self.write()
        with self.assertRaisesRegex(ValueError, "expected numeric"):
            validate_pack(self.path)

    def test_rejects_summary_that_drops_a_source_fact(self):
        row = next(item for item in self.pack["records"] if item["task_family"] == "resumen")
        row["messages"][1]["content"] = "La reunión será el miércoles. La agenda se mantiene."
        self.write()
        with self.assertRaisesRegex(ValueError, "preservar"):
            validate_pack(self.path)

    def test_rejects_rewrite_that_invents_a_forbidden_detail(self):
        row = next(item for item in self.pack["records"] if item["task_family"] == "reescritura")
        row["messages"][1]["content"] += " También queda aprobado el documento."
        self.write()
        with self.assertRaisesRegex(ValueError, "prohibido"):
            validate_pack(self.path)

    def test_rejects_missing_context_in_dialogue(self):
        row = next(item for item in self.pack["records"] if item["task_family"] == "dialogo")
        row["messages"][1]["content"] = "Pueden conversar y buscar una solución."
        self.write()
        with self.assertRaisesRegex(ValueError, "elementos contextuales"):
            validate_pack(self.path)

    def test_rejects_missing_required_code(self):
        row = next(item for item in self.pack["records"] if item["task_family"] == "programacion")
        row["messages"][1]["content"] = "Usa una función para resolverlo."
        self.write()
        with self.assertRaisesRegex(ValueError, "elementos de código"):
            validate_pack(self.path)

    def test_rejects_any_privacy_signal(self):
        self.pack["records"][0]["messages"][0]["content"] += " Escribe a alguien@example.org."
        self.write()
        with self.assertRaisesRegex(ValueError, "privacidad"):
            validate_pack(self.path)

    def test_rejects_any_attempt_to_unlock_training(self):
        self.pack["policy"]["training_eligible"] = True
        self.write()
        with self.assertRaisesRegex(ValueError, "habilitar entrenamiento"):
            validate_pack(self.path)


if __name__ == "__main__":
    unittest.main()

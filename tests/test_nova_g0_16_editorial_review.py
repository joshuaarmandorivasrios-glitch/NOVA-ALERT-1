import unittest
from scripts.register_nova_g0_16_editorial_review import validate_registry


def fixture():
    return {
        "schema": "nova-g0-16-editorial-proposal-v1",
        "dataset": "fixture",
        "sample_size": 3,
        "review_status": "propuesta_pendiente_de_aprobacion",
        "human_approval": "pending",
        "license_review": "pending",
        "training_eligible": False,
        "decisions": [
            {"example_id": "a", "proposed_decision": "ACEPTAR", "notes": "Correcto."},
            {"example_id": "b", "proposed_decision": "REVISAR", "notes": "Mejorar."},
            {"example_id": "c", "proposed_decision": "RECHAZAR", "notes": "No responde."},
        ],
    }


class EditorialReviewG016Tests(unittest.TestCase):
    def test_validates_proposal_without_approval(self):
        report = validate_registry(fixture())
        self.assertEqual(report["sample_size"], 3)
        self.assertEqual(report["decision_counts"], {"ACEPTAR": 1, "RECHAZAR": 1, "REVISAR": 1})
        self.assertEqual(report["human_approval"], "pending")
        self.assertFalse(report["training_eligible"])
        self.assertEqual(report["approved_records_created"], 0)

    def test_rejects_duplicate_ids(self):
        data = fixture()
        data["decisions"][1]["example_id"] = "a"
        with self.assertRaisesRegex(ValueError, "duplicado"):
            validate_registry(data)

    def test_rejects_unknown_decision(self):
        data = fixture()
        data["decisions"][0]["proposed_decision"] = "APPROVED"
        with self.assertRaisesRegex(ValueError, "decisión inválida"):
            validate_registry(data)

    def test_rejects_human_approval_change(self):
        data = fixture()
        data["human_approval"] = "approved"
        with self.assertRaisesRegex(ValueError, "pending"):
            validate_registry(data)

    def test_rejects_training_eligibility(self):
        data = fixture()
        data["training_eligible"] = True
        with self.assertRaisesRegex(ValueError, "false"):
            validate_registry(data)

    def test_rejects_empty_notes(self):
        data = fixture()
        data["decisions"][0]["notes"] = " "
        with self.assertRaisesRegex(ValueError, "vacía"):
            validate_registry(data)


if __name__ == "__main__":
    unittest.main()

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.run_nova_g0_dialogue_experiment import run_experiment


def write_dialogues(path, count=8, *, review="approved", license_review="approved"):
    with path.open("w", encoding="utf-8") as stream:
        for index in range(count):
            row = {
                "schema_version": "nova-own-data-v1",
                "example_id": f"fixture-{index}",
                "quality": {"review_status": review, "privacy_status": "approved"},
                "provenance": {"license_review": license_review},
                "messages": [
                    {"role": "user", "content": f"Pregunta {index}: ¿qué es una estrella?"},
                    {"role": "assistant", "content": f"Una estrella es una esfera de plasma, caso {index}."},
                ],
            }
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


class DialogueExperimentRunnerTests(unittest.TestCase):
    def test_cli_self_test_runs_when_invoked_as_script(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "run_nova_g0_dialogue_experiment.py"
        result = subprocess.run(
            [sys.executable, str(script), "--self-test", "--epochs", "1"],
            cwd=Path(__file__).resolve().parents[1],
            check=True, capture_output=True, text=True, timeout=30,
        )
        self.assertIn("NOVA G0.2 SELF-TEST COMPLETADO", result.stdout)
    def test_end_to_end_reports_each_epoch_and_generates_from_held_out(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset, output = root / "approved.jsonl", root / "run"
            write_dialogues(dataset)
            report = run_experiment(dataset_path=dataset, output_dir=output,
                                    seed=31, epochs=2, batch_size=2, max_new_tokens=8)
            self.assertEqual(report["status"], "completed")
            self.assertEqual([row["epoch"] for row in report["metrics"]], [1, 2])
            self.assertTrue(all(row["train_loss"] > 0 for row in report["metrics"]))
            self.assertTrue(all(row["validation_loss"] > 0 for row in report["metrics"]))
            self.assertTrue(set(report["train_dialogue_ids"]).isdisjoint(report["validation_dialogue_ids"]))
            generation = report["generation"]
            self.assertIn(generation["dialogue_id"], report["validation_dialogue_ids"])
            self.assertFalse(generation["used_for_training"])
            self.assertNotIn("Una estrella es una esfera de plasma", generation["prompt"])
            self.assertTrue((output / "report.json").is_file())
            self.assertTrue((output / "checkpoint.npz").is_file())

    def test_rejects_pending_review_before_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset, output = root / "pending.jsonl", root / "run"
            write_dialogues(dataset, review="pending")
            with self.assertRaisesRegex(ValueError, "no aprobado"):
                run_experiment(dataset_path=dataset, output_dir=output, epochs=1)
            self.assertFalse(output.exists())

    def test_rejects_pending_license_before_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset, output = root / "pending.jsonl", root / "run"
            write_dialogues(dataset, license_review="pending")
            with self.assertRaisesRegex(ValueError, "licencia"):
                run_experiment(dataset_path=dataset, output_dir=output, epochs=1)
            self.assertFalse(output.exists())

    def test_never_overwrites_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset, output = root / "approved.jsonl", root / "run"
            write_dialogues(dataset)
            output.mkdir()
            marker = output / "keep.txt"
            marker.write_text("preserve", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                run_experiment(dataset_path=dataset, output_dir=output, epochs=1)
            self.assertEqual(marker.read_text(encoding="utf-8"), "preserve")


if __name__ == "__main__":
    unittest.main()

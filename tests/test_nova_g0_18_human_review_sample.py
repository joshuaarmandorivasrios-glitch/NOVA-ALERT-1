import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.export_nova_g0_18_human_review_sample import export_review_sample


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _record(eid, family="plan", domain="vida cotidiana", user="Necesito organizar un proyecto comunitario.", assistant="Podemos dividirlo en tareas y revisar avances cada semana."):
    return {
        "schema_version": "nova-own-data-v1",
        "example_id": eid,
        "messages": [{"role": "user", "content": user}, {"role": "assistant", "content": assistant}],
        "metadata": {"task_family": family, "domain": domain},
        "quality": {"review_status": "pending"},
        "provenance": {
            "license_review": "pending",
            "dataset_id": "OysterCoreAI/SFT-General-Spanish-50K",
            "dataset_version": "1.0.0",
            "license": "CC-BY-4.0",
            "attribution": "SFT-General-Spanish-50K v1.0.0; CC BY 4.0.",
            "source_record_id": eid,
        },
    }


class HumanReviewSampleG018Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.review = self.root / "review"
        self.quality = self.root / "quality"
        self.review.mkdir()
        self.quality.mkdir()
        self.output = self.root / "out"
        rows = [
            _record("tr-1", "plan", "vida cotidiana"),
            _record("tr-2", "plan", "aprendizaje autónomo"),
            _record("tr-3", "gramatica", "escritura profesional"),
            _record("tr-4", "logica", "pensamiento científico"),
            _record("tr-5", "gramatica", "aprendizaje de idiomas"),
            _record("tr-6", "logica", "lectura crítica"),
        ]
        with (self.review / "train.pending.jsonl").open("w", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        with (self.quality / "train_review_queue.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=[
                "example_id", "task_family", "domain", "quality_signals", "g0_16_proposal"
            ])
            writer.writeheader()
            for index, row in enumerate(rows):
                writer.writerow({
                    "example_id": row["example_id"],
                    "task_family": row["metadata"]["task_family"],
                    "domain": row["metadata"]["domain"],
                    "quality_signals": "assistant_under_40_chars" if index % 2 == 0 else "literal_priority_label",
                    "g0_16_proposal": "REVISAR" if index == 0 else "",
                })
        report = {
            "schema": "nova-g0-17-corpus-quality-v1",
            "train_review_queue": {
                "file": "train_review_queue.csv",
                "records": len(rows),
                "contains_conversation_text": False,
                "validation_or_test_ids_exported": False,
            },
            "status": {
                "editorial_approval": "pending",
                "license_approval": "pending",
                "training_eligible": False,
                "training_started": False,
            },
        }
        report_path = self.quality / "quality_report.json"
        report_path.write_text(json.dumps(report), encoding="utf-8")
        manifest = {
            "schema": "nova-g0-17-manifest-v1",
            "quality_report_sha256": _hash(report_path),
            "train_review_queue_sha256": _hash(self.quality / "train_review_queue.csv"),
        }
        (self.quality / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_exports_train_only_text_and_balanced_metadata(self):
        result = export_review_sample(
            review_dir=self.review, quality_dir=self.quality,
            output_dir=self.output, sample_size=4, seed=18018,
        )
        self.assertEqual(result["sample_size"], 4)
        self.assertFalse(result["validation_or_test_included"])
        self.assertFalse(result["contains_conversation_text"])
        items = [
            json.loads(line)
            for line in (self.output / "human_review_sample.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        self.assertEqual(len(items), 4)
        self.assertTrue(all(item["split"] == "train" for item in items))
        self.assertTrue(all(item["review_status"] == "pending" for item in items))
        self.assertTrue(all("messages" in item for item in items))
        self.assertIn("Necesito organizar", (self.output / "human_review_sample.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(len(result["task_families"]), 3)\n        self.assertEqual(sorted(result["task_families"].values()), [1, 1, 2])

    def test_selection_is_reproducible_for_same_seed(self):
        first = export_review_sample(
            review_dir=self.review, quality_dir=self.quality,
            output_dir=self.output, sample_size=4, seed=22,
        )
        second_dir = self.root / "out-second"
        second = export_review_sample(
            review_dir=self.review, quality_dir=self.quality,
            output_dir=second_dir, sample_size=4, seed=22,
        )
        self.assertEqual(first["task_families"], second["task_families"])
        self.assertEqual(
            (self.output / "human_review_sample.jsonl").read_bytes(),
            (second_dir / "human_review_sample.jsonl").read_bytes(),
        )

    def test_manifest_hashes_and_summary_exclude_conversation_text(self):
        export_review_sample(
            review_dir=self.review, quality_dir=self.quality,
            output_dir=self.output, sample_size=3,
        )
        manifest = json.loads((self.output / "manifest.json").read_text(encoding="utf-8"))
        summary_text = (self.output / "summary.json").read_text(encoding="utf-8")
        self.assertEqual(manifest["sample_sha256"], _hash(self.output / "human_review_sample.jsonl"))
        self.assertEqual(manifest["summary_sha256"], _hash(self.output / "summary.json"))
        self.assertNotIn("Necesito organizar", summary_text)
        self.assertFalse(manifest["validation_or_test_included"])
        self.assertFalse(manifest["training_eligible"])

    def test_rejects_tampered_g017_queue(self):
        with (self.quality / "train_review_queue.csv").open("a", encoding="utf-8") as stream:
            stream.write("tampered\n")
        with self.assertRaisesRegex(ValueError, "hash"):
            export_review_sample(
                review_dir=self.review, quality_dir=self.quality,
                output_dir=self.output, sample_size=2,
            )
        self.assertFalse(self.output.exists())

    def test_rejects_missing_queue_candidate(self):
        (self.review / "train.pending.jsonl").write_text("", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "ausentes"):
            export_review_sample(
                review_dir=self.review, quality_dir=self.quality,
                output_dir=self.output, sample_size=2,
            )
        self.assertFalse(self.output.exists())

    def test_rejects_privacy_signal_before_export(self):
        rows = [_record("tr-1", user="Mi correo es ejemplo@example.com")]
        with (self.review / "train.pending.jsonl").open("w", encoding="utf-8") as stream:
            stream.write(json.dumps(rows[0], ensure_ascii=False) + "\n")
        # Keep only the matching queue entry and refresh its integrity hash.
        queue_path = self.quality / "train_review_queue.csv"
        with queue_path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=[
                "example_id", "task_family", "domain", "quality_signals", "g0_16_proposal"
            ])
            writer.writeheader()
            writer.writerow({
                "example_id": "tr-1", "task_family": "plan", "domain": "vida cotidiana",
                "quality_signals": "placeholder", "g0_16_proposal": "",
            })
        report_path = self.quality / "quality_report.json"
        report = json.loads(report_path.read_text(encoding="utf-8"))
        report["train_review_queue"]["records"] = 1
        report_path.write_text(json.dumps(report), encoding="utf-8")
        manifest = {
            "schema": "nova-g0-17-manifest-v1",
            "quality_report_sha256": _hash(report_path),
            "train_review_queue_sha256": _hash(queue_path),
        }
        (self.quality / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "privacidad"):
            export_review_sample(
                review_dir=self.review, quality_dir=self.quality,
                output_dir=self.output, sample_size=1,
            )
        self.assertFalse(self.output.exists())

    def test_rejects_non_pending_record(self):
        rows = [_record("tr-1")]
        rows[0]["quality"]["review_status"] = "approved"
        with (self.review / "train.pending.jsonl").open("w", encoding="utf-8") as stream:
            stream.write(json.dumps(rows[0]) + "\n")
        with self.assertRaisesRegex(ValueError, "pendientes"):
            export_review_sample(
                review_dir=self.review, quality_dir=self.quality,
                output_dir=self.output, sample_size=1,
            )

    def test_rejects_unapproved_source_license(self):
        rows = [_record("tr-1")]
        rows[0]["provenance"]["license"] = "UNKNOWN"
        with (self.review / "train.pending.jsonl").open("w", encoding="utf-8") as stream:
            stream.write(json.dumps(rows[0]) + "\n")
        queue_path = self.quality / "train_review_queue.csv"
        with queue_path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["example_id", "task_family", "domain", "quality_signals", "g0_16_proposal"])
            writer.writeheader()
            writer.writerow({"example_id": "tr-1", "task_family": "plan", "domain": "vida cotidiana", "quality_signals": "placeholder", "g0_16_proposal": ""})
        report_path = self.quality / "quality_report.json"
        report = json.loads(report_path.read_text(encoding="utf-8"))
        report["train_review_queue"]["records"] = 1
        report_path.write_text(json.dumps(report), encoding="utf-8")
        (self.quality / "manifest.json").write_text(json.dumps({"schema": "nova-g0-17-manifest-v1", "quality_report_sha256": _hash(report_path), "train_review_queue_sha256": _hash(queue_path)}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "licencia"):
            export_review_sample(review_dir=self.review, quality_dir=self.quality, output_dir=self.output, sample_size=1)
        self.assertFalse(self.output.exists())

    def test_rejects_sample_size_above_candidate_count(self):
        with self.assertRaisesRegex(ValueError, "sample-size"):
            export_review_sample(
                review_dir=self.review, quality_dir=self.quality,
                output_dir=self.output, sample_size=99,
            )

    def test_refuses_existing_output(self):
        self.output.mkdir()
        with self.assertRaises(FileExistsError):
            export_review_sample(
                review_dir=self.review, quality_dir=self.quality,
                output_dir=self.output, sample_size=2,
            )


if __name__ == "__main__":
    unittest.main()

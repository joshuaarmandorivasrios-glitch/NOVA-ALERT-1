import json
import tempfile
import unittest
from pathlib import Path

from scripts.prepare_nova_g0_corpus import prepare_corpus


class CorpusPreparationRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.root = self.base / "corpus"
        self.root.mkdir()
        (self.root / "doc.txt").write_text(
            "Este documento de prueba contiene suficiente texto para preparar secuencias.",
            encoding="utf-8",
        )
        record = {
            "document_id": "doc-1", "path": "doc.txt", "license": "CC0-1.0",
            "collection_method": "user_provided", "is_public": True,
            "terms_reviewed": True, "source_url": "https://example.org/doc",
            "language": "es",
        }
        (self.root / "manifest.jsonl").write_text(
            json.dumps(record) + "\n", encoding="utf-8"
        )
        self.output = self.base / "prepared"

    def tearDown(self):
        self.temp.cleanup()

    def test_writes_three_splits_and_audit_report(self):
        report = prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=self.output, seed=7, max_context=16,
        )
        self.assertTrue((self.output / "train.jsonl").is_file())
        self.assertTrue((self.output / "validation.jsonl").is_file())
        self.assertTrue((self.output / "test.jsonl").is_file())
        saved = json.loads((self.output / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["seed"], 7)
        self.assertEqual(saved["documents"], 1)
        self.assertEqual(saved["tokenizer"], "utf8-byte-v1")
        self.assertEqual(report["outputs"]["train.jsonl"]["sequences"],
                         report["splits"]["train"]["sequences"])
        for name in ("train", "validation", "test"):
            for line in (self.output / f"{name}.jsonl").read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                self.assertEqual(set(row), {"document_id", "tokens"})
                self.assertTrue(all(isinstance(token, int) for token in row["tokens"]))

    def test_refuses_to_overwrite_existing_output(self):
        self.output.mkdir()
        with self.assertRaises(FileExistsError):
            prepare_corpus(
                root=self.root, manifest=self.root / "manifest.jsonl",
                output=self.output,
            )

    def test_refuses_output_inside_corpus_root(self):
        with self.assertRaises(ValueError):
            prepare_corpus(
                root=self.root, manifest=self.root / "manifest.jsonl",
                output=self.root / "prepared",
            )


if __name__ == "__main__":
    unittest.main()

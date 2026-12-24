import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.prepare_nova_g0_corpus import _split_for, prepare_corpus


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
            "source_title": "Colección de prueba",
            "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
            "terms_url": "https://example.org/terms",
            "collected_at": "2026-12-23T10:00:00Z",
            "reviewed_at": "2026-12-23T11:00:00Z",
            "reviewer_id": "reviewer:test-01",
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
        self.assertEqual(saved["processing"]["mode"], "document_streaming")
        self.assertEqual(saved["processing"]["deduplication"], "sqlite")
        self.assertFalse(saved["processing"]["document_ids_in_report"])
        self.assertEqual(saved["provenance"]["schema"], "nova-provenance-v1")
        self.assertEqual(saved["provenance"]["records"], 1)
        self.assertEqual(saved["provenance"]["audit"], "passed")
        self.assertEqual(saved["provenance"]["records_checked"], 1)
        self.assertEqual(saved["integrity"]["provenance_audit"], "passed")
        self.assertEqual(saved["integrity"]["document_membership_audit"], "passed")
        self.assertEqual(saved["integrity"]["documents_checked"], 1)
        self.assertEqual(saved["fingerprints"]["schema"], "nova-fingerprint-v1")
        self.assertEqual(saved["fingerprints"]["records"], 1)
        self.assertEqual(saved["fingerprints"]["algorithm"], "sha256")
        self.assertEqual(saved["fingerprints"]["audit"], "passed")
        self.assertEqual(saved["reproducibility"]["schema"], "nova-reproducibility-v1")
        run_manifest = json.loads((self.output / "run_manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(run_manifest["deterministic"])
        self.assertEqual(set(run_manifest["artifacts"]), {
            "train.jsonl", "validation.jsonl", "test.jsonl",
            "provenance.jsonl", "fingerprints.jsonl", "report.json",
        })
        from nova_g0.reproducibility import verify_run_manifest
        self.assertTrue(verify_run_manifest(self.output, self.root / "manifest.jsonl")["valid"])
        fingerprint = json.loads((self.output / "fingerprints.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(fingerprint["document_id"], "doc-1")
        self.assertEqual(fingerprint["algorithm"], "sha256")
        self.assertEqual(len(fingerprint["source_sha256"]), 64)
        self.assertEqual(len(fingerprint["normalized_content_sha256"]), 64)
        self.assertGreater(fingerprint["source_bytes"], 0)
        self.assertGreater(fingerprint["normalized_utf8_bytes"], 0)
        self.assertNotIn("text", fingerprint)
        self.assertNotIn("path", fingerprint)
        provenance = json.loads((self.output / "provenance.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(provenance["document_id"], "doc-1")
        self.assertEqual(provenance["source_title"], "Colección de prueba")
        self.assertEqual(provenance["license"], "CC0-1.0")
        self.assertEqual(provenance["collection_method"], "user_provided")
        self.assertEqual(provenance["reviewer_id"], "reviewer:test-01")
        self.assertNotIn("text", provenance)
        self.assertNotIn("path", provenance)
        self.assertEqual(report["outputs"]["train.jsonl"]["sequences"],
                         report["splits"]["train"]["sequences"])
        for name in ("train", "validation", "test"):
            for line in (self.output / f"{name}.jsonl").read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                self.assertEqual(set(row), {"document_id", "tokens"})
                self.assertTrue(all(isinstance(token, int) for token in row["tokens"]))


    def test_runner_rejects_secrets_and_never_writes_them_to_outputs(self):
        secret = "api_key=super-secret-value-12345"
        (self.root / "doc.txt").write_text(
            "Documento con una credencial privada: " + secret,
            encoding="utf-8",
        )
        report = prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=self.output, seed=7, max_context=16,
        )
        self.assertEqual(report["documents"], 0)
        self.assertEqual(report["rejection_reasons"]["possible_credential"], 1)
        for path in self.output.iterdir():
            if path.is_file():
                self.assertNotIn(secret, path.read_text(encoding="utf-8"))
        self.assertNotIn(secret, json.dumps(report))

    def test_runner_rejects_sensitive_source_metadata(self):
        record = json.loads(
            (self.root / "manifest.jsonl").read_text(encoding="utf-8")
        )
        record["source_title"] = "Contacto persona@example.org"
        (self.root / "manifest.jsonl").write_text(
            json.dumps(record) + "\n", encoding="utf-8"
        )
        report = prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=self.output, seed=7, max_context=16,
        )
        self.assertEqual(report["documents"], 0)
        self.assertEqual(report["rejection_reasons"]["possible_personal_contact"], 1)
        self.assertNotIn("persona@example.org", json.dumps(report))
        provenance = (self.output / "provenance.jsonl").read_text(encoding="utf-8")
        self.assertEqual(provenance, "")


    def test_runner_rejects_corrupt_sequences_and_cleans_temporary_output(self):
        from scripts import prepare_nova_g0_corpus as runner
        original = runner._write_document

        def write_corrupt_sequence(stream, document_id, text, tokenizer, max_context):
            result = original(stream, document_id, text, tokenizer, max_context)
            stream.write(json.dumps({
                "document_id": document_id,
                "tokens": [256, 0],
            }) + "\n")
            return result

        with patch(
            "scripts.prepare_nova_g0_corpus._write_document",
            side_effect=write_corrupt_sequence,
        ):
            with self.assertRaisesRegex(ValueError, "Secuencia inválida"):
                prepare_corpus(
                    root=self.root, manifest=self.root / "manifest.jsonl",
                    output=self.output, seed=7, max_context=16,
                )
        self.assertFalse(self.output.exists())

    def test_fingerprint_changes_when_source_bytes_change(self):
        original = (self.root / "doc.txt").read_bytes()
        changed = original + b" "
        (self.root / "doc.txt").write_bytes(changed)
        report = prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=self.output, seed=7, max_context=16,
        )
        fingerprint = json.loads(
            (self.output / "fingerprints.jsonl").read_text(encoding="utf-8")
        )
        import hashlib
        self.assertEqual(fingerprint["source_sha256"], hashlib.sha256(changed).hexdigest())
        self.assertEqual(report["fingerprints"]["audit"], "passed")

    def test_duplicate_document_ids_and_text_are_counted_without_loading_corpus(self):
        original = json.loads((self.root / "manifest.jsonl").read_text(encoding="utf-8"))
        duplicate_id = dict(original, path="doc.txt")
        duplicate_text = dict(original, document_id="doc-2", path="copy.txt")
        (self.root / "copy.txt").write_text(
            "ESTE DOCUMENTO DE PRUEBA CONTIENE SUFICIENTE TEXTO PARA PREPARAR SECUENCIAS.",
            encoding="utf-8",
        )
        with (self.root / "manifest.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(duplicate_id) + "\n")
            stream.write(json.dumps(duplicate_text) + "\n")

        report = prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=self.output, seed=7, max_context=16,
        )
        self.assertEqual(report["documents"], 1)
        self.assertEqual(report["rejected_documents"], 2)
        self.assertEqual(report["rejection_reasons"]["duplicate_document_id"], 1)
        self.assertEqual(report["rejection_reasons"]["duplicate_text"], 1)

    def test_run_manifest_is_byte_identical_for_same_inputs_and_config(self):
        prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=self.output, seed=123, max_context=16,
        )
        second_output = self.base / "prepared-reproducible"
        prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=second_output, seed=123, max_context=16,
        )
        self.assertEqual(
            (self.output / "run_manifest.json").read_bytes(),
            (second_output / "run_manifest.json").read_bytes(),
        )

    def test_run_manifest_detects_modified_artifact_and_input(self):
        from nova_g0.reproducibility import verify_run_manifest
        prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=self.output, seed=123, max_context=16,
        )
        self.assertTrue(verify_run_manifest(
            self.output, self.root / "manifest.jsonl"
        )["valid"])
        with (self.output / "train.jsonl").open("ab") as stream:
            stream.write(b" ")
        result = verify_run_manifest(self.output, self.root / "manifest.jsonl")
        self.assertFalse(result["valid"])
        self.assertIn("artifact_mismatch:train.jsonl", result["errors"])
        changed_input = self.base / "changed-manifest.jsonl"
        changed_input.write_text(
            (self.root / "manifest.jsonl").read_text(encoding="utf-8") + "\\n",
            encoding="utf-8",
        )
        result = verify_run_manifest(self.output, changed_input)
        self.assertIn("input_manifest_mismatch", result["errors"])

    def test_split_assignment_is_stable_for_same_seed(self):
        first = prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=self.output, seed=123, max_context=16,
        )
        second_output = self.base / "prepared-again"
        second = prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=second_output, seed=123, max_context=16,
        )
        self.assertEqual(first["splits"], second["splits"])
        for name in ("train", "validation", "test"):
            self.assertEqual(
                (self.output / f"{name}.jsonl").read_bytes(),
                (second_output / f"{name}.jsonl").read_bytes(),
            )


    def test_report_audits_language_source_overlap_and_sequence_integrity(self):
        base = json.loads((self.root / "manifest.jsonl").read_text(encoding="utf-8"))
        ids_by_split = {}
        candidate = 0
        while len(ids_by_split) < 2:
            document_id = f"source-doc-{candidate}"
            split = _split_for(f"group:{document_id}", 17, 0.8, 0.1)
            ids_by_split.setdefault(split, document_id)
            candidate += 1
        records = []
        for index, (split, document_id) in enumerate(ids_by_split.items()):
            filename = f"source-{index}.txt"
            (self.root / filename).write_text(
                f"Documento de auditoría de idioma y procedencia número {index}, "
                "con contenido suficientemente extenso para generar secuencias.",
                encoding="utf-8",
            )
            record = dict(
                base, document_id=document_id, path=filename,
                language="es" if index == 0 else "en",
                source_group=document_id,
                source_url=f"https://shared.example.org/dataset/{index}",
            )
            records.append(record)
        (self.root / "manifest.jsonl").write_text(
            "".join(json.dumps(record) + "\n" for record in records),
            encoding="utf-8",
        )
        report = prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=self.output, seed=17, max_context=16,
        )
        self.assertEqual(sum(
            sum(counts.values())
            for counts in report["language_distribution"].values()
        ), 2)
        self.assertEqual(report["source_overlap"]["hosts_in_multiple_splits"], 1)
        self.assertEqual(report["grouping"]["groups_in_multiple_splits"], 0)
        self.assertEqual(report["integrity"]["group_assignment_audit"], "passed")
        self.assertTrue(report["integrity"]["source_groups_kept_whole"])
        self.assertTrue(report["integrity"]["document_ids_unique_across_splits"])
        self.assertTrue(report["integrity"]["documents_kept_whole"])
        self.assertEqual(report["integrity"]["sequence_audit"], "passed")
        self.assertEqual(
            report["integrity"]["sequences_checked"],
            sum(item["sequences"] for item in report["splits"].values()),
        )

    def test_same_host_documents_are_kept_in_one_split_by_default(self):
        base = json.loads((self.root / "manifest.jsonl").read_text(encoding="utf-8"))
        records = []
        for index in range(2):
            filename = f"host-{index}.txt"
            (self.root / filename).write_text(
                f"Contenido independiente del mismo dominio, documento {index}, "
                "con longitud suficiente para generar ventanas de entrenamiento.",
                encoding="utf-8",
            )
            records.append(dict(
                base, document_id=f"host-doc-{index}", path=filename,
                source_url=f"https://same.example.org/docs/{index}",
            ))
        (self.root / "manifest.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in records), encoding="utf-8"
        )
        report = prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=self.output, seed=31, max_context=16,
        )
        populated = [
            name for name, values in report["splits"].items()
            if values["documents"] == 2
        ]
        self.assertEqual(len(populated), 1)
        self.assertEqual(report["grouping"]["unique_groups"], 1)
        self.assertEqual(report["grouping"]["groups_in_multiple_splits"], 0)
        self.assertEqual(report["source_overlap"]["hosts_in_multiple_splits"], 0)
        self.assertEqual(report["integrity"]["group_assignment_audit"], "passed")

    def test_explicit_source_group_keeps_mirrored_hosts_together(self):
        base = json.loads((self.root / "manifest.jsonl").read_text(encoding="utf-8"))
        records = []
        for index, host in enumerate(("origin.example.org", "mirror.example.net")):
            filename = f"mirror-{index}.txt"
            (self.root / filename).write_text(
                f"Dataset replicado, documento distinto número {index}, "
                "con suficiente contenido para producir secuencias causales.",
                encoding="utf-8",
            )
            records.append(dict(
                base, document_id=f"mirror-doc-{index}", path=filename,
                source_group="dataset:mirrorable-v1",
                source_url=f"https://{host}/collection/{index}",
            ))
        (self.root / "manifest.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in records), encoding="utf-8"
        )
        report = prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=self.output, seed=53, max_context=16,
        )
        self.assertEqual(report["documents"], 2)
        self.assertEqual(report["grouping"]["unique_groups"], 1)
        self.assertEqual(report["grouping"]["groups_in_multiple_splits"], 0)
        self.assertEqual(report["source_overlap"]["hosts_in_multiple_splits"], 0)
        self.assertEqual(
            sum(item["documents"] for item in report["splits"].values()), 2
        )

    def test_invalid_source_group_is_rejected(self):
        record = json.loads((self.root / "manifest.jsonl").read_text(encoding="utf-8"))
        record["source_group"] = "../unsafe-group"
        (self.root / "manifest.jsonl").write_text(
            json.dumps(record) + "\n", encoding="utf-8"
        )
        report = prepare_corpus(
            root=self.root, manifest=self.root / "manifest.jsonl",
            output=self.output, seed=17, max_context=16,
        )
        self.assertEqual(report["documents"], 0)
        self.assertEqual(report["rejection_reasons"]["invalid_source_group"], 1)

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

    def test_rejects_manifest_outside_corpus_root(self):
        external_manifest = self.base / "outside.jsonl"
        external_manifest.write_text("", encoding="utf-8")
        with self.assertRaises(ValueError):
            prepare_corpus(
                root=self.root, manifest=external_manifest,
                output=self.output,
            )

    def test_invalid_ratios_are_rejected_before_creating_output(self):
        with self.assertRaises(ValueError):
            prepare_corpus(
                root=self.root, manifest=self.root / "manifest.jsonl",
                output=self.output, train_ratio=0.9, validation_ratio=0.2,
            )
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()

"""Pruebas del manifiesto de reproducibilidad."""
import json
import tempfile
import unittest
from pathlib import Path

from nova_g0.reproducibility import (
    ARTIFACT_FILES,
    build_run_manifest,
    verify_run_manifest,
)


class ReproducibilityTests(unittest.TestCase):
    def test_manifest_records_input_config_and_artifact_hashes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "input.jsonl"
            source.write_text('{"id":"one"}\\n', encoding="utf-8")
            output = root / "output"
            output.mkdir()
            for filename in ARTIFACT_FILES:
                (output / filename).write_text(filename + "\\n", encoding="utf-8")
            manifest = build_run_manifest(
                input_manifest=source,
                output_dir=output,
                config={"seed": 17, "max_context": 128},
            )
            self.assertEqual(manifest["schema"], "nova-reproducibility-v1")
            self.assertEqual(manifest["config"]["seed"], 17)
            self.assertEqual(set(manifest["artifacts"]), set(ARTIFACT_FILES))
            self.assertEqual(len(manifest["input_manifest"]["sha256"]), 64)

    def test_verifier_rejects_invalid_manifest_and_missing_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "run_manifest.json").write_text(
                json.dumps({"schema": "wrong"}), encoding="utf-8"
            )
            self.assertEqual(
                verify_run_manifest(root)["errors"], ["invalid_schema"]
            )


if __name__ == "__main__":
    unittest.main()

"""Manifiestos deterministas y verificación de ejecuciones del corpus."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

RUN_MANIFEST_SCHEMA = "nova-reproducibility-v1"
ARTIFACT_FILES = (
    "train.jsonl",
    "validation.jsonl",
    "test.jsonl",
    "provenance.jsonl",
    "fingerprints.jsonl",
    "report.json",
)


def _file_digest(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def build_run_manifest(*, input_manifest: str | Path, output_dir: str | Path,
                        config: dict) -> dict:
    """Registra hash de entrada, parámetros y hashes/tamaños de artefactos."""
    input_path = Path(input_manifest)
    output_path = Path(output_dir)
    input_hash, input_size = _file_digest(input_path)
    artifacts = {}
    for filename in ARTIFACT_FILES:
        digest, size = _file_digest(output_path / filename)
        artifacts[filename] = {"sha256": digest, "bytes": size}
    return {
        "schema": RUN_MANIFEST_SCHEMA,
        "algorithm": "sha256",
        "deterministic": True,
        "input_manifest": {"sha256": input_hash, "bytes": input_size},
        "config": dict(config),
        "artifacts": artifacts,
    }


def verify_run_manifest(output_dir: str | Path,
                        input_manifest: str | Path | None = None) -> dict:
    """Recalcula hashes y reporta discrepancias sin modificar archivos."""
    output_path = Path(output_dir)
    manifest_path = output_path / "run_manifest.json"
    try:
        saved = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {"valid": False, "errors": ["run_manifest_unreadable"]}

    errors = []
    if not isinstance(saved, dict) or saved.get("schema") != RUN_MANIFEST_SCHEMA:
        return {"valid": False, "errors": ["invalid_schema"]}
    if saved.get("algorithm") != "sha256" or saved.get("deterministic") is not True:
        errors.append("invalid_manifest_metadata")
    artifacts = saved.get("artifacts")
    if not isinstance(artifacts, dict) or set(artifacts) != set(ARTIFACT_FILES):
        return {"valid": False, "errors": errors + ["invalid_artifact_list"]}

    for filename in ARTIFACT_FILES:
        expected = artifacts.get(filename)
        if not isinstance(expected, dict):
            errors.append(f"invalid_record:{filename}")
            continue
        try:
            digest, size = _file_digest(output_path / filename)
        except OSError:
            errors.append(f"missing_artifact:{filename}")
            continue
        if digest != expected.get("sha256") or size != expected.get("bytes"):
            errors.append(f"artifact_mismatch:{filename}")

    if input_manifest is not None:
        try:
            digest, size = _file_digest(Path(input_manifest))
        except OSError:
            errors.append("input_manifest_unreadable")
        else:
            expected_input = saved.get("input_manifest")
            if (not isinstance(expected_input, dict)
                    or digest != expected_input.get("sha256")
                    or size != expected_input.get("bytes")):
                errors.append("input_manifest_mismatch")

    return {"valid": not errors, "errors": errors}

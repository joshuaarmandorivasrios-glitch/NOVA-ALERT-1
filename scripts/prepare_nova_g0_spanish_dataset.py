"""Importa SFT-General-Spanish-50K a revisión local; nunca aprueba ni entrena."""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, sys, tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from nova_g0.privacy import scan_sensitive_text

DATASET_ID = "OysterCoreAI/SFT-General-Spanish-50K"
VERSION = "1.0.0"
DATASET_URL = "https://huggingface.co/datasets/OysterCoreAI/SFT-General-Spanish-50K"
LICENSE = "CC-BY-4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
ATTRIBUTION = "SFT-General-Spanish-50K v1.0.0; authors/compilers of this release; CC BY 4.0."
FILES = {
    "train": "train-00000-of-00001.jsonl",
    "validation": "validation-00000-of-00001.jsonl",
    "test": "test-00000-of-00001.jsonl",
}
EXPECTED = {
    "train": ("4271225a04f6ccb3eac984bd9ef1b9321193c4534c1115844f47ffa22c40373b", 129482244),
    "validation": ("43430ead59fff0abefeab64d4ce2b8b9fb3094e88953631b2fd8b75103a12f99", 2700210),
    "test": ("7cb82873c0379b4225e034ebd42f04ea5e2c82295f373678782d4419b7bbe091", 2695681),
}
EXPECTED_ROWS = {"train": 48397, "validation": 1008, "test": 1008}


def _hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _convert(row, split):
    if not isinstance(row, dict):
        raise ValueError("invalid_record")
    example_id = row.get("id")
    if not isinstance(example_id, str) or not example_id.strip() or len(example_id) > 128:
        raise ValueError("invalid_id")
    meta = row.get("metadata")
    if not isinstance(meta, dict):
        raise ValueError("invalid_metadata")
    if meta.get("split") != split:
        raise ValueError("split_mismatch")
    if meta.get("license") != LICENSE:
        raise ValueError("license_mismatch")
    if meta.get("content_origin") != "original_synthetic_editorial":
        raise ValueError("unverified_content_origin")
    if not isinstance(meta.get("source_attribution"), str) or not meta["source_attribution"].strip():
        raise ValueError("missing_source_attribution")
    messages = row.get("messages")
    if not isinstance(messages, list) or len(messages) < 3 or len(messages) % 2 == 0:
        raise ValueError("invalid_message_count")
    system = messages[0]
    if not isinstance(system, dict) or system.get("role") != "system":
        raise ValueError("system_message_required")
    if not isinstance(system.get("content"), str) or not system["content"].strip():
        raise ValueError("invalid_system_message")
    clean, expected_role = [], "user"
    for message in messages[1:]:
        if not isinstance(message, dict) or set(message) != {"role", "content"}:
            raise ValueError("invalid_message")
        role, content = message["role"], message["content"]
        if role != expected_role:
            raise ValueError("non_alternating_roles")
        if not isinstance(content, str) or not content.strip() or len(content) > 100_000:
            raise ValueError("invalid_message_content")
        findings = scan_sensitive_text(content)
        if findings:
            raise ValueError(findings[0])
        clean.append({"role": role, "content": content.strip()})
        expected_role = "assistant" if expected_role == "user" else "user"
    if clean[-1]["role"] != "assistant":
        raise ValueError("dialogue_must_end_with_assistant")
    return {
        "schema_version": "nova-own-data-v1",
        "example_id": example_id.strip(),
        "messages": clean,
        "metadata": {
            "task_family": str(meta.get("task_family") or "unspecified"),
            "domain": str(meta.get("domain") or "unspecified"),
        },
        "quality": {
            "review_status": "pending",
            "synthetic": True,
            "review_note": "Revisión editorial humana obligatoria; importar no equivale a aprobar.",
        },
        "provenance": {
            "license_review": "pending",
            "dataset_id": DATASET_ID,
            "dataset_version": VERSION,
            "source_url": DATASET_URL,
            "license": LICENSE,
            "license_url": LICENSE_URL,
            "attribution": ATTRIBUTION,
            "source_split": split,
            "source_record_id": example_id.strip(),
            "content_origin": "original_synthetic_editorial",
            "changes": "Se eliminaron mensajes system; se conservaron turnos user/assistant.",
        },
    }


def prepare_dataset(*, input_dir, output_dir, verify_release=True):
    source, output = Path(input_dir).resolve(), Path(output_dir).resolve()
    if not source.is_dir():
        raise FileNotFoundError(f"No existe el directorio de entrada: {source}")
    if output.exists():
        raise FileExistsError(f"La salida ya existe; no se sobrescribirá: {output}")
    if not output.parent.is_dir():
        raise FileNotFoundError(f"No existe el directorio padre: {output.parent}")
    if output == source or source in output.parents:
        raise ValueError("La salida no puede estar dentro del directorio de entrada.")
    paths = {split: source / filename for split, filename in FILES.items()}
    for split, path in paths.items():
        if not path.is_file():
            raise FileNotFoundError(f"Falta el archivo {split}: {path}")
    hashes, sizes = {}, {}
    for split, path in paths.items():
        hashes[split], sizes[split] = _hash(path), path.stat().st_size
        expected_hash, expected_size = EXPECTED[split]
        if verify_release and (hashes[split] != expected_hash or sizes[split] != expected_size):
            raise ValueError(f"La partición {split} no coincide con la release fijada {VERSION}.")
    temp = Path(tempfile.mkdtemp(prefix=f".{output.name}.tmp-", dir=str(output.parent)))
    ids, dialogue_hashes = set(), set()
    accepted, rejected, reasons = Counter(), 0, Counter()
    try:
        output_hashes = {}
        for split, path in paths.items():
            target = temp / f"{split}.pending.jsonl"
            with path.open("r", encoding="utf-8") as reader, target.open(
                "w", encoding="utf-8", newline="\n"
            ) as writer:
                for line in reader:
                    if not line.strip():
                        continue
                    try:
                        converted = _convert(json.loads(line), split)
                        key = converted["example_id"]
                        if key in ids:
                            raise ValueError("duplicate_id_across_splits")
                        normalized = json.dumps(
                            [{"role": m["role"], "content": " ".join(m["content"].casefold().split())}
                             for m in converted["messages"]],
                            ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                        )
                        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
                        if digest in dialogue_hashes:
                            raise ValueError("duplicate_dialogue_across_splits")
                        ids.add(key)
                        dialogue_hashes.add(digest)
                        writer.write(json.dumps(converted, ensure_ascii=False, separators=(",", ":")) + "\n")
                        accepted[split] += 1
                    except (json.JSONDecodeError, UnicodeError):
                        reasons["invalid_json_or_encoding"] += 1
                        rejected += 1
                    except ValueError as exc:
                        reasons[str(exc)] += 1
                        rejected += 1
            output_hashes[target.name] = _hash(target)
        report = {
            "schema": "nova-spanish-dataset-review-v1",
            "dataset": DATASET_ID, "version": VERSION,
            "license": LICENSE, "license_url": LICENSE_URL, "attribution": ATTRIBUTION,
            "input_verification": {
                "release_hash_check": "passed" if verify_release else "disabled_for_tests_only",
                "sha256": hashes, "bytes": sizes,
            },
            "splits": {
                split: {
                    "input_records_expected": EXPECTED_ROWS[split],
                    "accepted_pending_review": accepted[split],
                    "output_file": f"{split}.pending.jsonl",
                } for split in FILES
            },
            "accepted_pending_review": sum(accepted.values()),
            "rejected_records": rejected,
            "rejection_reasons": dict(sorted(reasons.items())),
            "system_messages_removed": True,
            "user_assistant_turns_preserved": True,
            "duplicate_dialogues_checked_across_splits": True,
            "editorial_review": "pending", "license_review": "pending",
            "training_ready": False, "training_started": False,
            "warning": "No aprobar registros automáticamente. Revisar contenido, licencia y atribución antes de entrenamiento o uso comercial.",
        }
        report_path = temp / "report.json"
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        run_manifest = {
            "schema": "nova-spanish-import-run-v1", "deterministic": True,
            "dataset_version": VERSION, "input_sha256": hashes,
            "artifacts_sha256": {**output_hashes, "report.json": _hash(report_path)},
        }
        (temp / "run_manifest.json").write_text(
            json.dumps(run_manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        os.replace(temp, output)
        return report
    except Exception:
        shutil.rmtree(temp, ignore_errors=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True, help="Carpeta con los tres JSONL originales.")
    parser.add_argument("--output-dir", required=True, help="Nueva carpeta de revisión; no debe existir.")
    args = parser.parse_args()
    report = prepare_dataset(input_dir=args.input_dir, output_dir=args.output_dir)
    print("NOVA G0.14 — IMPORTACIÓN SEGURA A REVISIÓN")
    print(f"Dataset: {report['dataset']} v{report['version']} | licencia declarada: {report['license']}")
    for split, item in report["splits"].items():
        print(f"{split}: {item['accepted_pending_review']} pendientes (release: {item['input_records_expected']})")
    print(f"Pendientes: {report['accepted_pending_review']} | rechazados: {report['rejected_records']}")
    print(f"Motivos: {report['rejection_reasons']}")
    print("REVISIÓN EDITORIAL: PENDIENTE | REVISIÓN DE LICENCIA: PENDIENTE")
    print("ENTRENAMIENTO: NO INICIADO")


if __name__ == "__main__":
    main()

"""Prepara un corpus local de Nova G0 y escribe secuencias e informe auditables.

Uso:
  python scripts/prepare_nova_g0_corpus.py --root corpus_local \
      --manifest corpus_local/manifest.jsonl --output prepared_nova_g0
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from nova_g0.corpus import (
    build_sequences,
    corpus_report,
    load_documents,
    split_documents,
)


def _write_jsonl(path: Path, documents: list[dict], *, max_context: int) -> int:
    count = 0
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for document in documents:
            for tokens in build_sequences([document], max_context=max_context):
                stream.write(json.dumps(
                    {"document_id": document["document_id"], "tokens": tokens},
                    ensure_ascii=False, separators=(",", ":"),
                ) + "\n")
                count += 1
        stream.flush()
        os.fsync(stream.fileno())
    return count


def prepare_corpus(*, root: str | Path, manifest: str | Path,
                   output: str | Path, seed: int = 17,
                   max_context: int = 128, train_ratio: float = 0.8,
                   validation_ratio: float = 0.1) -> dict:
    """Genera tres JSONL de secuencias y un informe, sin sobrescribir resultados."""
    root_path = Path(root).resolve()
    output_path = Path(output).resolve()
    if output_path == root_path or root_path in output_path.parents:
        raise ValueError("La salida debe estar fuera de la carpeta del corpus.")
    if output_path.exists():
        raise FileExistsError(f"La salida ya existe; no se sobrescribirá: {output_path}")
    if not output_path.parent.is_dir():
        raise FileNotFoundError(f"No existe la carpeta padre de salida: {output_path.parent}")

    loaded = load_documents(root_path, manifest)
    documents = loaded["documents"]
    splits = split_documents(
        documents, seed=seed, train_ratio=train_ratio,
        validation_ratio=validation_ratio,
    )
    report = corpus_report(documents, splits, max_context=max_context)
    report.update({
        "seed": seed,
        "ratios": {
            "train": train_ratio,
            "validation": validation_ratio,
            "test": 1.0 - train_ratio - validation_ratio,
        },
        "rejected_documents": len(loaded["rejected"]),
        "rejection_reasons": dict(sorted(Counter(
            item["reason"] for item in loaded["rejected"]
        ).items())),
        "licenses": dict(sorted(Counter(d["license"] for d in documents).items())),
        "collection_methods": dict(sorted(Counter(
            d["collection_method"] for d in documents
        ).items())),
        "outputs": {},
    })

    temporary = Path(tempfile.mkdtemp(
        prefix=f".{output_path.name}.tmp-", dir=str(output_path.parent)
    ))
    try:
        for split_name in ("train", "validation", "test"):
            count = _write_jsonl(
                temporary / f"{split_name}.jsonl",
                splits[split_name], max_context=max_context,
            )
            report["outputs"][f"{split_name}.jsonl"] = {"sequences": count}
        report_path = temporary / "report.json"
        with report_path.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        # mkdir is atomic and refuses to replace a concurrently-created target.
        os.rename(temporary, output_path)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, help="raíz de documentos y manifiesto")
    parser.add_argument("--manifest", required=True, help="ruta JSONL dentro de --root")
    parser.add_argument("--output", required=True, help="directorio nuevo fuera de --root")
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--max-context", type=int, default=128)
    parser.add_argument("--train-ratio", type=float, default=0.8)
    parser.add_argument("--validation-ratio", type=float, default=0.1)
    args = parser.parse_args()
    if args.max_context < 1:
        parser.error("--max-context debe ser positivo")
    try:
        report = prepare_corpus(
            root=args.root, manifest=args.manifest, output=args.output,
            seed=args.seed, max_context=args.max_context,
            train_ratio=args.train_ratio,
            validation_ratio=args.validation_ratio,
        )
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    print("NOVA G0 — PREPARACIÓN DE CORPUS COMPLETADA")
    print(f"Documentos aceptados: {report['documents']}")
    print(f"Documentos rechazados: {report['rejected_documents']}")
    print(f"Bytes UTF-8: {report['bytes_utf8']}")
    for name, metrics in report["splits"].items():
        print(f"{name}: {metrics['documents']} documentos, "
              f"{metrics['tokens']} tokens, {metrics['sequences']} secuencias")
    print(f"Informe: {Path(args.output).resolve() / 'report.json'}")
    print("Nota: revisar licencias, procedencia y rechazos antes de cualquier entrenamiento.")


if __name__ == "__main__":
    main()

"""Valida una propuesta editorial G0.16 sin aprobar ni promover ejemplos."""
import argparse
import json
from collections import Counter
from pathlib import Path

SCHEMA = "nova-g0-16-editorial-proposal-v1"
DECISIONS = {"ACEPTAR", "REVISAR", "RECHAZAR"}
REQUIRED_REVIEW_STATUS = "propuesta_pendiente_de_aprobacion"


def validate_registry(data):
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError("schema de registro inválido")
    if data.get("review_status") != REQUIRED_REVIEW_STATUS:
        raise ValueError("la propuesta debe permanecer pendiente de aprobación")
    if data.get("human_approval") != "pending":
        raise ValueError("la aprobación humana debe permanecer pending")
    if data.get("license_review") != "pending":
        raise ValueError("la revisión de licencia debe permanecer pending")
    if data.get("training_eligible") is not False:
        raise ValueError("training_eligible debe ser false")
    decisions = data.get("decisions")
    if not isinstance(decisions, list) or len(decisions) != data.get("sample_size"):
        raise ValueError("cantidad de decisiones no coincide con sample_size")
    ids = set()
    counts = Counter()
    for index, item in enumerate(decisions, 1):
        if not isinstance(item, dict):
            raise ValueError(f"decisión {index} no es objeto")
        eid, decision, notes = item.get("example_id"), item.get("proposed_decision"), item.get("notes")
        if not isinstance(eid, str) or not eid.strip():
            raise ValueError(f"ID inválido en decisión {index}")
        if eid in ids:
            raise ValueError(f"ID duplicado: {eid}")
        ids.add(eid)
        if decision not in DECISIONS:
            raise ValueError(f"decisión inválida para {eid}")
        if not isinstance(notes, str) or not notes.strip():
            raise ValueError(f"observación vacía para {eid}")
        counts[decision] += 1
    return {
        "schema": "nova-g0-16-editorial-validation-v1",
        "dataset": data.get("dataset"),
        "sample_size": len(decisions),
        "decision_counts": {key: counts.get(key, 0) for key in sorted(DECISIONS)},
        "review_status": REQUIRED_REVIEW_STATUS,
        "human_approval": "pending",
        "license_review": "pending",
        "training_eligible": False,
        "approved_records_created": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    source, output = Path(args.registry), Path(args.output)
    if not source.is_file():
        raise FileNotFoundError(source)
    if output.exists():
        raise FileExistsError(output)
    data = json.loads(source.read_text(encoding="utf-8"))
    report = validate_registry(data)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + chr(10), encoding="utf-8")
    print("NOVA G0.16 — VALIDACIÓN DE PROPUESTA EDITORIAL")
    print(f"Ejemplos: {report['sample_size']}")
    for key, value in report["decision_counts"].items():
        print(f"{key}: {value}")
    print("APROBACIÓN HUMANA: PENDIENTE | LICENCIA: PENDIENTE | ENTRENAMIENTO: BLOQUEADO")


if __name__ == "__main__":
    main()

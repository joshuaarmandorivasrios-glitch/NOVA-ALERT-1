"""Validador fail-closed de diálogos originales de cuatro turnos G0.25; no aprueba ni entrena."""
from __future__ import annotations
import argparse, json, sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from nova_g0.privacy import scan_sensitive_text

SCHEMA = "nova-g0-25-four-turn-original-dialogue-pack-v1"
FAMILIES = ["continuidad_de_contexto","acumulacion_y_cambio_de_restricciones","correccion_de_datos_y_recalculo","referencia_y_desambiguacion_contextual","seguimiento_de_estado_y_pendientes","razonamiento_multietapa_verificable","fidelidad_a_fuente_y_limites","depuracion_iterativa_basica"]
PROVENANCE = {
    "record_id", "content_origin", "creation_method", "human_editor",
    "created_at", "language_variant", "topic", "task_family",
    "source_references", "similarity_review", "privacy_review",
    "editorial_review", "rights_review", "training_eligibility",
}
def norm(value: str) -> str:
    return " ".join(value.casefold().split())

def validate_pack(path: str | Path = ROOT / "data/own_data/drafts/nova_g0_25_four_turn_original_dialogue_pack.json") -> dict:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    try:
        pack = json.loads(source.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("El paquete debe ser JSON UTF-8 válido.") from exc
    if not isinstance(pack, dict) or pack.get("schema") != SCHEMA:
        raise ValueError("Schema G0.25 incompatible.")
    if pack.get("phase") != "G0.25" or pack.get("status") != "draft_pending_human_review":
        raise ValueError("G0.25 debe permanecer como borrador.")
    if pack.get("training_enabled") is not False:
        raise ValueError("El entrenamiento debe permanecer deshabilitado.")
    policy = pack.get("policy")
    expected_policy = {
        "editorial_review": "pending", "rights_review": "pending",
        "privacy_review": "required", "approved_records_created": 0,
        "training_eligible": False, "training_started": False,
    }
    if not isinstance(policy, dict) or any(policy.get(k) != v for k, v in expected_policy.items()):
        raise ValueError("La política de revisión y entrenamiento no es segura.")
    records = pack.get("records")
    if not isinstance(records, list) or len(records) != 24 or pack.get("record_count") != 24:
        raise ValueError("Se requieren exactamente 24 diálogos.")
    ids, provenance_ids, finals, counts = set(), set(), set(), Counter()
    checked = 0
    for number, record in enumerate(records, 1):
        if not isinstance(record, dict):
            raise ValueError(f"Registro {number} inválido.")
        eid = record.get("example_id")
        if not isinstance(eid, str) or not eid.strip() or eid in ids:
            raise ValueError(f"ID inválido o duplicado en registro {number}.")
        ids.add(eid)
        family = record.get("task_family")
        if family not in FAMILIES or record.get("domain") not in ("organización","estudio","planificación","redacción","matemáticas","cálculo","selección","archivos","gestión","proyecto","compras","tiempo","proporciones","resumen","datos","informe","Python"):
            raise ValueError(f"{eid}: familia o dominio no permitido.")
        counts[family] += 1
        messages = record.get("messages")
        if not isinstance(messages, list) or len(messages) != 8:
            raise ValueError(f"{eid}: se requieren ocho mensajes y cuatro turnos.")
        contents = []
        for pos, msg in enumerate(messages):
            expected_role = "user" if pos % 2 == 0 else "assistant"
            if not isinstance(msg, dict) or set(msg) != {"role", "content"}:
                raise ValueError(f"{eid}: mensaje mal formado.")
            content = msg.get("content")
            if msg.get("role") != expected_role or not isinstance(content, str) or not content.strip() or len(content) > 5000:
                raise ValueError(f"{eid}: roles, contenido o longitud inválidos.")
            if scan_sensitive_text(content):
                raise ValueError(f"{eid}: señal heurística de privacidad.")
            contents.append(norm(content))
        if any(len(messages[i]["content"].strip()) < 20 for i in (1,3,5,7)):
            raise ValueError(f"{eid}: respuesta assistant demasiado corta.")
        if contents[-1] in finals:
            raise ValueError(f"{eid}: respuesta final duplicada.")
        finals.add(contents[-1])
        checks = record.get("turn_checks")
        if not isinstance(checks, list) or len(checks) != 4:
            raise ValueError(f"{eid}: deben comprobarse las cuatro respuestas.")
        seen = set()
        for check in checks:
            if not isinstance(check, dict):
                raise ValueError(f"{eid}: comprobación inválida.")
            idx = check.get("assistant_index")
            terms = check.get("terms")
            if idx not in (1,3,5,7) or idx in seen:
                raise ValueError(f"{eid}: índice de respuesta duplicado o inválido.")
            if not isinstance(terms, list) or not terms or any(
                not isinstance(term, str) or not term.strip() or norm(term) not in contents[idx]
                for term in terms
            ):
                raise ValueError(f"{eid}: anclaje ausente.")
            seen.add(idx)
            checked += 1
        if seen != {1,3,5,7}:
            raise ValueError(f"{eid}: faltan comprobaciones de turno.")
        quality = record.get("quality")
        if not isinstance(quality, dict) or any(quality.get(k) != "pending" for k in ("review_status","semantic_review","similarity_review","privacy_review")):
            raise ValueError(f"{eid}: revisiones humanas deben permanecer pendientes.")
        provenance = record.get("provenance")
        if not isinstance(provenance, dict) or not PROVENANCE.issubset(provenance):
            raise ValueError(f"{eid}: procedencia incompleta.")
        pid = provenance.get("record_id")
        if not isinstance(pid, str) or not pid or pid in provenance_ids:
            raise ValueError(f"{eid}: ID de procedencia vacío o duplicado.")
        provenance_ids.add(pid)
        expected = {
            "content_origin":"ai_assisted_original_pending_human_review",
            "creation_method":"assistant_generated_draft_for_nova",
            "human_editor":"pending_assignment",
            "created_at":"2026-12-28",
            "language_variant":"español_general_neutro",
            "topic":family,"task_family":family,"source_references":[],
            "similarity_review":"pending","privacy_review":"pending",
            "editorial_review":"pending","rights_review":"pending",
            "training_eligibility":False,
        }
        if any(provenance.get(k) != v for k,v in expected.items()):
            raise ValueError(f"{eid}: origen, procedencia o estado de derechos no permitido.")
    if set(counts) != set(FAMILIES) or any(counts[f] != 3 for f in FAMILIES):
        raise ValueError("Se requieren tres diálogos por cada una de ocho familias.")
    if set(pack.get("families", [])) != set(FAMILIES):
        raise ValueError("El catálogo de familias no coincide.")
    return {
        "records_validated":len(records),"families":dict(sorted(counts.items())),
        "assistant_turns_checked":checked,"privacy_signals":0,
        "editorial_review":"pending","rights_review":"pending",
        "training_eligible":False,"training_started":False,
    }

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", default=str(ROOT / "data/own_data/drafts/nova_g0_25_four_turn_original_dialogue_pack.json"))
    args = parser.parse_args()
    report = validate_pack(args.pack)
    print("NOVA G0.25 — DIÁLOGOS ORIGINALES DE CUATRO TURNOS")
    print(f"Diálogos: {report['records_validated']} | familias: {len(report['families'])}")
    print(f"Respuestas assistant comprobadas: {report['assistant_turns_checked']}")
    print("PRIVACIDAD: 0 SEÑALES | REVISIÓN: PENDIENTE | DERECHOS: PENDIENTE | ENTRENAMIENTO: BLOQUEADO")

if __name__ == "__main__":
    main()

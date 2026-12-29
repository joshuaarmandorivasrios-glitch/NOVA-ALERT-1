"""Validador fail-closed del primer banco original G0.24; no aprueba ni entrena."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "data/own_data/drafts/nova_g0_24_original_dialogue_draft_pack.json"
sys.path.insert(0, str(ROOT))
from nova_g0.privacy import scan_sensitive_text
SCHEMA = "nova-g0-24-original-dialogue-draft-pack-v1"
FAMILIES = {
    "explicacion_clara", "matematicas_verificables", "seguimiento_contexto",
    "resumen_fiel", "reescritura_fiel", "programacion_basica",
    "razonamiento_multidato", "incertidumbre_y_limites",
}
ORIGIN = "ai_assisted_original_pending_human_review"
PROVENANCE = {
    "record_id", "content_origin", "creation_method", "human_editor",
    "created_at", "language_variant", "topic", "task_family",
    "source_references", "similarity_review", "privacy_review",
    "editorial_review", "rights_review", "training_eligibility",
}
def validate_pack(path: str | Path = DEFAULT) -> dict:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("El paquete debe ser JSON UTF-8 válido.") from exc
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError("Schema G0.24 incompatible.")
    if data.get("phase") != "G0.24" or data.get("status") != "draft_pending_human_review":
        raise ValueError("El paquete debe permanecer como borrador.")
    records = data.get("records")
    if not isinstance(records, list) or len(records) != 24 or data.get("record_count") != 24:
        raise ValueError("G0.24 requiere exactamente 24 borradores.")
    ids, responses = set(), set()
    counts = {family: 0 for family in FAMILIES}
    for row in records:
        if not isinstance(row, dict) or not PROVENANCE.issubset(row):
            raise ValueError("Registro inválido o procedencia incompleta.")
        rid = row["record_id"]
        if not isinstance(rid, str) or not rid or rid in ids:
            raise ValueError("ID vacío o duplicado.")
        ids.add(rid)
        family = row["task_family"]
        if family not in FAMILIES or row.get("topic") != family:
            raise ValueError("Familia o tópico no permitido.")
        counts[family] += 1
        if row.get("content_origin") != ORIGIN:
            raise ValueError("El origen debe declarar borrador asistido por IA pendiente de revisión.")
        if row.get("creation_method") != "assistant_generated_draft_for_nova":
            raise ValueError("Método de creación no documentado.")
        if row.get("human_editor") != "pending_assignment":
            raise ValueError("No se puede declarar una edición humana no realizada.")
        if row.get("created_at") != "2026-12-28" or row.get("language_variant") != "español_general_neutro":
            raise ValueError("Fecha o variedad lingüística inesperada.")
        if row.get("source_references") != []:
            raise ValueError("Este paquete debe ser original y no incorporar fuentes externas.")
        for field in ("similarity_review", "privacy_review", "editorial_review", "rights_review"):
            if row.get(field) != "pending":
                raise ValueError("No se permiten aprobaciones automáticas.")
        if row.get("training_eligibility") is not False or row.get("review_state") != "draft_pending_human_review":
            raise ValueError("Los borradores no pueden habilitar entrenamiento.")
        prompt, response = row.get("prompt"), row.get("response")
        if not isinstance(prompt, str) or len(prompt.strip()) < 12:
            raise ValueError("Prompt vacío o demasiado corto.")
        if not isinstance(response, str) or len(response.strip()) < 35:
            raise ValueError("Respuesta vacía o demasiado corta.")
        if response in responses:
            raise ValueError("Respuesta final duplicada.")
        responses.add(response)
        anchors = row.get("required_phrases")
        if not isinstance(anchors, list) or len(anchors) < 2 or any(
            not isinstance(x, str) or not x.strip() or x not in response for x in anchors
        ):
            raise ValueError("Anclajes ausentes o no encontrados.")
        if scan_sensitive_text(prompt) or scan_sensitive_text(response):
            raise ValueError("Señal heurística de privacidad; revisar fuera del paquete.")
    if any(counts[x] != 3 for x in FAMILIES) or set(data.get("families", [])) != FAMILIES:
        raise ValueError("Cobertura desequilibrada: se requieren 3 registros por cada una de 8 familias.")
    return {"records": len(records), "families": len(FAMILIES), "counts": counts,
            "training_eligible": 0, "review_status": "pending", "privacy_signals": 0}
def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", default=str(DEFAULT))
    args = parser.parse_args()
    report = validate_pack(args.pack)
    print("NOVA G0.24 — BANCO ORIGINAL EN BORRADOR")
    print(f"Registros: {report['records']} | familias: {report['families']} | 3 por familia")
    print("REVISIÓN HUMANA: PENDIENTE | DERECHOS: PENDIENTE | ENTRENAMIENTO: BLOQUEADO")
if __name__ == "__main__":
    main()

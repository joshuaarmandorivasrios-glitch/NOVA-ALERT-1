"""Validador fail-closed del banco contextual multi-turno G0.22."""
from __future__ import annotations
import argparse, json, sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from nova_g0.privacy import scan_sensitive_text
SCHEMA = "nova-g0-22-contextual-dialogue-seed-pack-v1"
FAMILIES = {"continuidad_de_contexto","actualizacion_de_restricciones","aclaracion_y_desambiguacion","seguimiento_de_estado","incertidumbre_y_limites","razonamiento_multidato","fidelidad_y_transformacion","adaptacion_de_estilo"}
def norm(value): return " ".join(value.casefold().split())
def validate_pack(path):
    source = Path(path)
    if not source.is_file(): raise FileNotFoundError(source)
    try: pack = json.loads(source.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc: raise ValueError("JSON UTF-8 inválido.") from exc
    if not isinstance(pack, dict) or pack.get("schema") != SCHEMA: raise ValueError("schema incompatible.")
    if pack.get("training_enabled") is not False: raise ValueError("training_enabled debe ser false.")
    policy = pack.get("policy")
    expected = {"editorial_review":"pending","license_review":"pending","approved_records_created":0,"training_eligible":False,"training_started":False}
    if not isinstance(policy, dict) or any(policy.get(k) != v for k,v in expected.items()): raise ValueError("política editorial/licencia/entrenamiento no segura.")
    records = pack.get("records")
    if not isinstance(records, list) or len(records) != 16: raise ValueError("se requieren exactamente 16 registros.")
    ids, finals, counts = set(), set(), Counter()
    checked = 0
    for number, record in enumerate(records, 1):
        if not isinstance(record, dict): raise ValueError(f"registro {number} inválido.")
        eid = record.get("example_id")
        if not isinstance(eid, str) or not eid.strip() or eid in ids: raise ValueError(f"ID inválido/duplicado en registro {number}.")
        ids.add(eid)
        family = record.get("task_family")
        if family not in FAMILIES: raise ValueError(f"{eid}: familia no permitida.")
        counts[family] += 1
        messages = record.get("messages")
        if not isinstance(messages, list) or len(messages) != 6: raise ValueError(f"{eid}: se requieren seis mensajes.")
        contents = []
        for pos, msg in enumerate(messages):
            role = "user" if pos % 2 == 0 else "assistant"
            if not isinstance(msg, dict) or set(msg) != {"role","content"}: raise ValueError(f"{eid}: mensaje mal formado.")
            content = msg.get("content")
            if msg.get("role") != role or not isinstance(content, str) or not content.strip(): raise ValueError(f"{eid}: roles/contenido inválidos.")
            if len(content) > 5000 or scan_sensitive_text(content): raise ValueError(f"{eid}: longitud o señal de privacidad.")
            contents.append(norm(content))
        quality, provenance = record.get("quality"), record.get("provenance")
        if not isinstance(quality, dict) or quality.get("review_status") != "pending": raise ValueError(f"{eid}: revisión editorial debe quedar pending.")
        if not isinstance(provenance, dict) or provenance.get("content_origin") != "original_synthetic_authored" or provenance.get("license") != "TBD" or provenance.get("license_review") != "pending": raise ValueError(f"{eid}: procedencia/licencia no aprobada.")
        checks = record.get("turn_checks")
        if not isinstance(checks, list) or len(checks) != 3: raise ValueError(f"{eid}: deben comprobarse tres respuestas.")
        seen = set()
        for check in checks:
            if not isinstance(check, dict): raise ValueError(f"{eid}: comprobación inválida.")
            idx = check.get("assistant_index")
            if idx not in (1,3,5) or idx in seen: raise ValueError(f"{eid}: índice duplicado/inválido.")
            terms = check.get("terms")
            if not isinstance(terms, list) or not terms or any(not isinstance(t,str) or not t.strip() or norm(t) not in contents[idx] for t in terms): raise ValueError(f"{eid}: anclaje ausente.")
            seen.add(idx); checked += 1
        if contents[-1] in finals: raise ValueError(f"{eid}: respuesta final duplicada.")
        finals.add(contents[-1])
    if set(counts) != FAMILIES or any(counts[f] != 2 for f in FAMILIES): raise ValueError("debe haber dos diálogos por cada familia.")
    return {"records_validated":len(records),"families":dict(sorted(counts.items())),"assistant_turns_checked":checked,"privacy_signals":0,"editorial_review":"pending","license_review":"pending","training_eligible":False,"training_started":False}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack",default=str(ROOT/"data/own_data/drafts/nova_g0_22_contextual_dialogue_seed_pack.json"))
    args=parser.parse_args(); report=validate_pack(args.pack)
    print("NOVA G0.22 — VALIDACIÓN CONTEXTUAL MULTI-TURNO")
    print(f"Diálogos: {report['records_validated']}")
    print(f"Respuestas assistant comprobadas: {report['assistant_turns_checked']}")
    for family,count in report["families"].items(): print(f"  {family}: {count}")
    print("PRIVACIDAD: 0 SEÑALES | REVISIÓN: PENDIENTE | LICENCIA: PENDIENTE | ENTRENAMIENTO: BLOQUEADO")
if __name__ == "__main__": main()

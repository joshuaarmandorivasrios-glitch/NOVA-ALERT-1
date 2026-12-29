"""Validador fail-closed de diálogos G0.26; no aprueba ni entrena."""
from __future__ import annotations
import argparse,json,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from nova_g0.privacy import scan_sensitive_text
SCHEMA="nova-g0-26-six-turn-original-dialogue-pack-v1"
FAMILIES=["continuidad_de_contexto_largo","acumulacion_de_restricciones","correccion_y_recalculo","desambiguacion_y_confirmacion","incertidumbre_y_evidencia","planificacion_multietapa","depuracion_iterativa","transformacion_fiel_de_contenido"]
PROVENANCE={"record_id","content_origin","creation_method","human_editor","created_at","language_variant","topic","task_family","source_references","similarity_review","privacy_review","editorial_review","rights_review","training_eligibility"}
def norm(s): return " ".join(s.casefold().split())
def validate_pack(path=ROOT/"data/own_data/drafts/nova_g0_26_six_turn_original_dialogue_pack.json"):
 source=Path(path)
 if not source.is_file(): raise FileNotFoundError(source)
 try: pack=json.loads(source.read_text(encoding="utf-8"))
 except (UnicodeError,json.JSONDecodeError) as exc: raise ValueError("El paquete debe ser JSON UTF-8 válido") from exc
 if not isinstance(pack,dict) or pack.get("schema")!=SCHEMA: raise ValueError("Schema G0.26 incompatible")
 if pack.get("phase")!="G0.26" or pack.get("status")!="draft_pending_human_review": raise ValueError("G0.26 debe permanecer como borrador")
 if pack.get("language_variant")!="español_general_neutro": raise ValueError("Variante lingüística inesperada")
 if pack.get("training_enabled") is not False: raise ValueError("Entrenamiento debe permanecer deshabilitado")
 expected={"editorial_review":"pending","rights_review":"pending","privacy_review":"required","approved_records_created":0,"training_eligible":False,"training_started":False}
 policy=pack.get("policy")
 if not isinstance(policy,dict) or any(policy.get(k)!=v for k,v in expected.items()): raise ValueError("Política de revisión/entrenamiento insegura")
 records=pack.get("records")
 if not isinstance(records,list) or len(records)!=16 or pack.get("record_count")!=16: raise ValueError("Se requieren exactamente 16 diálogos")
 ids=set(); prov_ids=set(); finals=set(); counts=Counter(); checked=0
 for number,rec in enumerate(records,1):
  if not isinstance(rec,dict): raise ValueError(f"Registro {number} inválido")
  eid=rec.get("example_id")
  if not isinstance(eid,str) or not eid.strip() or eid in ids: raise ValueError(f"ID vacío o duplicado en registro {number}")
  ids.add(eid); family=rec.get("task_family")
  if family not in FAMILIES or not isinstance(rec.get("domain"),str) or not rec["domain"].strip(): raise ValueError(f"{eid}: familia o dominio inválido")
  counts[family]+=1; messages=rec.get("messages")
  if not isinstance(messages,list) or len(messages)!=12: raise ValueError(f"{eid}: se requieren doce mensajes/seis turnos")
  contents=[]
  for pos,msg in enumerate(messages):
   role="user" if pos%2==0 else "assistant"
   if not isinstance(msg,dict) or set(msg)!={"role","content"}: raise ValueError(f"{eid}: mensaje mal formado")
   content=msg.get("content")
   if msg.get("role")!=role or not isinstance(content,str) or not content.strip() or len(content)>5000: raise ValueError(f"{eid}: rol o contenido inválido")
   if scan_sensitive_text(content): raise ValueError(f"{eid}: señal heurística de privacidad")
   contents.append(norm(content))
  if any(len(messages[i]["content"].strip())<20 for i in (1,3,5,7,9,11)): raise ValueError(f"{eid}: respuesta demasiado corta")
  if contents[-1] in finals: raise ValueError(f"{eid}: respuesta final duplicada")
  finals.add(contents[-1]); checks=rec.get("turn_checks")
  if not isinstance(checks,list) or len(checks)!=6: raise ValueError(f"{eid}: deben comprobarse seis respuestas")
  seen=set()
  for check in checks:
   if not isinstance(check,dict): raise ValueError(f"{eid}: comprobación inválida")
   idx=check.get("assistant_index"); terms=check.get("terms")
   if idx not in (1,3,5,7,9,11) or idx in seen: raise ValueError(f"{eid}: índice de respuesta duplicado/inválido")
   if not isinstance(terms,list) or not terms or any(not isinstance(t,str) or not t.strip() or norm(t) not in contents[idx] for t in terms): raise ValueError(f"{eid}: anclaje ausente")
   seen.add(idx); checked+=1
  if seen!={1,3,5,7,9,11}: raise ValueError(f"{eid}: faltan comprobaciones")
  q=rec.get("quality")
  if not isinstance(q,dict) or any(q.get(k)!="pending" for k in ("review_status","semantic_review","similarity_review","privacy_review")): raise ValueError(f"{eid}: revisiones deben seguir pendientes")
  p=rec.get("provenance")
  if not isinstance(p,dict) or not PROVENANCE.issubset(p): raise ValueError(f"{eid}: procedencia incompleta")
  pid=p.get("record_id")
  if not isinstance(pid,str) or not pid or pid in prov_ids: raise ValueError(f"{eid}: ID de procedencia duplicado")
  prov_ids.add(pid)
  expected_p={"record_id":"nova-"+eid,"content_origin":"ai_assisted_original_pending_human_review","creation_method":"assistant_generated_draft_for_nova","human_editor":"pending_assignment","created_at":"2026-12-28","language_variant":"español_general_neutro","topic":family,"task_family":family,"source_references":[],"similarity_review":"pending","privacy_review":"pending","editorial_review":"pending","rights_review":"pending","training_eligibility":False}
  if any(p.get(k)!=v for k,v in expected_p.items()): raise ValueError(f"{eid}: procedencia/origen/derechos inválidos")
 if set(counts)!=set(FAMILIES) or any(counts[f]!=2 for f in FAMILIES): raise ValueError("Se requieren dos diálogos por cada familia")
 if set(pack.get("families",[]))!=set(FAMILIES): raise ValueError("Catálogo de familias no coincide")
 return {"records_validated":len(records),"families":dict(sorted(counts.items())),"assistant_turns_checked":checked,"privacy_signals":0,"editorial_review":"pending","rights_review":"pending","training_eligible":False,"training_started":False}
def main():
 ap=argparse.ArgumentParser(description=__doc__); ap.add_argument("--pack",default=str(ROOT/"data/own_data/drafts/nova_g0_26_six_turn_original_dialogue_pack.json")); args=ap.parse_args()
 r=validate_pack(args.pack)
 print("NOVA G0.26 — DIÁLOGOS ORIGINALES DE SEIS TURNOS")
 print(f"Diálogos: {r['records_validated']} | familias: {len(r['families'])} | respuestas comprobadas: {r['assistant_turns_checked']}")
 print("PRIVACIDAD: 0 SEÑALES | REVISIÓN PENDIENTE | DERECHOS PENDIENTES | ENTRENAMIENTO BLOQUEADO")
if __name__=="__main__": main()

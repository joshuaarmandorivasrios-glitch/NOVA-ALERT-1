"""Validador fail-closed del banco conversacional multi-turno G0.21."""
from __future__ import annotations
import argparse, json, sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from nova_g0.privacy import scan_sensitive_text
SCHEMA="nova-g0-21-multiturn-seed-pack-v1"
FAMILIES={"seguimiento_de_contexto","corrección_y_actualización","aclaración_de_ambigüedad","estado_de_tarea"}
def norm(value:str)->str: return " ".join(value.casefold().split())
def contains(text:str,term:str)->bool: return norm(term) in norm(text)
def validate_pack(path:str|Path)->dict:
 source=Path(path)
 if not source.is_file(): raise FileNotFoundError(source)
 try: pack=json.loads(source.read_text(encoding="utf-8"))
 except (UnicodeError,json.JSONDecodeError) as exc: raise ValueError("JSON UTF-8 inválido.") from exc
 if not isinstance(pack,dict) or pack.get("schema")!=SCHEMA: raise ValueError("schema incompatible.")
 if pack.get("training_enabled") is not False: raise ValueError("training_enabled debe ser false.")
 policy=pack.get("policy")
 if not isinstance(policy,dict) or policy.get("editorial_review")!="pending" or policy.get("license_review")!="pending" or policy.get("approved_records_created")!=0 or policy.get("training_eligible") is not False or policy.get("training_started") is not False: raise ValueError("política editorial/licencia/entrenamiento no segura.")
 records=pack.get("records")
 if not isinstance(records,list) or not records: raise ValueError("records debe ser lista no vacía.")
 ids=set(); answers=set(); counts=Counter(); turns=0
 for index,record in enumerate(records,1):
  if not isinstance(record,dict): raise ValueError(f"registro {index} inválido.")
  eid=record.get("example_id")
  if not isinstance(eid,str) or not eid.strip() or eid in ids: raise ValueError(f"ID inválido/duplicado en registro {index}.")
  ids.add(eid); family=record.get("task_family")
  if family not in FAMILIES: raise ValueError(f"{eid}: familia no permitida.")
  counts[family]+=1
  messages=record.get("messages")
  if not isinstance(messages,list) or len(messages)<4 or len(messages)>8 or len(messages)%2: raise ValueError(f"{eid}: se requieren 2 a 4 turnos completos.")
  normalized=[]
  for pos,msg in enumerate(messages):
   expected="user" if pos%2==0 else "assistant"
   if not isinstance(msg,dict) or set(msg)!={"role","content"} or msg.get("role")!=expected or not isinstance(msg.get("content"),str) or not msg["content"].strip(): raise ValueError(f"{eid}: secuencia de roles/contenido inválida.")
   content=msg["content"]
   if len(content)>5000 or scan_sensitive_text(content): raise ValueError(f"{eid}: longitud o señal de privacidad.")
   normalized.append(content)
  quality=record.get("quality"); provenance=record.get("provenance")
  if not isinstance(quality,dict) or quality.get("review_status")!="pending": raise ValueError(f"{eid}: revisión editorial debe quedar pending.")
  if not isinstance(provenance,dict) or provenance.get("content_origin")!="original_synthetic_authored" or provenance.get("license")!="TBD" or provenance.get("license_review")!="pending": raise ValueError(f"{eid}: procedencia/licencia no aprobada.")
  checks=record.get("turn_checks")
  assistant_positions=list(range(1,len(messages),2))
  if not isinstance(checks,list) or len(checks)!=len(assistant_positions): raise ValueError(f"{eid}: debe comprobarse cada respuesta assistant.")
  checked=set()
  for check in checks:
   if not isinstance(check,dict) or check.get("assistant_index") not in assistant_positions or check["assistant_index"] in checked: raise ValueError(f"{eid}: índice de turno inválido/duplicado.")
   terms=check.get("terms")
   if not isinstance(terms,list) or not terms or any(not isinstance(t,str) or not t.strip() or not contains(normalized[check["assistant_index"]],t) for t in terms): raise ValueError(f"{eid}: respuesta no conserva los anclajes de contexto requeridos.")
   checked.add(check["assistant_index"]); turns+=1
  final=norm(normalized[-1])
  if final in answers: raise ValueError(f"{eid}: respuesta final duplicada.")
  answers.add(final)
 if set(counts)!=FAMILIES: raise ValueError("el banco debe cubrir las cuatro familias.")
 return {"schema":"nova-g0-21-validation-report-v1","pack_id":pack.get("pack_id"),"records_validated":len(records),"families":dict(sorted(counts.items())),"assistant_turns_checked":turns,"privacy_signals":0,"editorial_review":"pending","license_review":"pending","approved_records_created":0,"training_eligible":False,"training_started":False}
def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument("--pack",default=str(ROOT/"data/own_data/drafts/nova_g0_21_multiturn_seed_pack.json")); a=p.parse_args()
 r=validate_pack(a.pack); print("NOVA G0.21 — VALIDACIÓN MULTI-TURNO"); print(f"Diálogos: {r['records_validated']}"); print(f"Respuestas assistant comprobadas: {r['assistant_turns_checked']}")
 for family,count in r["families"].items(): print(f"  {family}: {count}")
 print("PRIVACIDAD: 0 SEÑALES | REVISIÓN: PENDIENTE | LICENCIA: PENDIENTE | ENTRENAMIENTO: BLOQUEADO")
if __name__=="__main__": main()

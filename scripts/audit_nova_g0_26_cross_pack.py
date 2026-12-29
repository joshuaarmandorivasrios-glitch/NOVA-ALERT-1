"""Auditoría cruzada G0.24/G0.25/G0.26. Diagnóstico; nunca aprueba ni habilita entrenamiento."""
from __future__ import annotations
import argparse, json, re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DEFAULT_PACKS=[ROOT/"data/own_data/drafts/nova_g0_24_original_dialogue_draft_pack.json",ROOT/"data/own_data/drafts/nova_g0_25_four_turn_original_dialogue_pack.json",ROOT/"data/own_data/drafts/nova_g0_26_six_turn_original_dialogue_pack.json"]
DEFAULT_POLICY=ROOT/"data/own_data/policy/nova_original_corpus_policy.json"
def normalize(s): return re.sub(r"\s+"," ",s.casefold()).strip()
def rid(r): return str(r.get("record_id") or r.get("example_id") or "")
def answers(r):
    if isinstance(r.get("messages"),list):
        return [m.get("content","") for m in r["messages"] if isinstance(m,dict) and m.get("role")=="assistant" and isinstance(m.get("content"),str)]
    return [r["response"]] if isinstance(r.get("response"),str) else []
def load(p):
    try: d=json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError,UnicodeError,json.JSONDecodeError) as e: raise ValueError("JSON ausente o inválido: "+Path(p).name) from e
    if not isinstance(d,dict): raise ValueError("Raíz JSON inválida")
    return d
def audit(packs=None,policy_path=DEFAULT_POLICY,similarity_threshold=0.92):
    paths=[Path(p) for p in (packs or DEFAULT_PACKS)]
    if len(paths)<2: raise ValueError("Se requieren al menos dos paquetes")
    if not 0.5<=similarity_threshold<=1: raise ValueError("Umbral fuera de rango")
    pol=load(policy_path).get("training",{})
    if pol.get("enabled") is not False or pol.get("started") is not False or pol.get("eligible_records")!=0 or pol.get("approved_records")!=0:
        raise ValueError("Política insegura: entrenamiento debe permanecer bloqueado")
    ids, exact, texts=set(),{},[]
    total=total_answers=0; families=Counter(); summaries=[]; exact_dups=[]; errors=[]
    for path in paths:
        pack=load(path)
        if pack.get("status")!="draft_pending_human_review" or pack.get("training_enabled",False) is not False:
            errors.append(path.name+": paquete no permanece en borrador bloqueado")
        records=pack.get("records")
        if not isinstance(records,list) or pack.get("record_count")!=len(records):
            errors.append(path.name+": record_count no coincide"); continue
        local=set()
        for rec in records:
            if not isinstance(rec,dict): errors.append(path.name+": registro inválido"); continue
            key=rid(rec)
            if not key or key in local: errors.append(path.name+": ID vacío o repetido"); continue
            local.add(key)
            if key in ids: errors.append("ID repetido entre paquetes: "+key)
            ids.add(key); total+=1
            families[str(rec.get("task_family") or rec.get("topic") or "sin_familia")]+=1
            prov=rec.get("provenance",rec)
            for field in ("editorial_review","rights_review","privacy_review","similarity_review"):
                if prov.get(field)!="pending": errors.append(key+": "+field+" debe seguir pending")
            if prov.get("training_eligibility") is not False: errors.append(key+": elegibilidad debe ser false")
            if prov.get("source_references")!=[]: errors.append(key+": referencias requieren revisión")
            quality=rec.get("quality")
            if quality is not None and any(quality.get(k)!="pending" for k in ("review_status","semantic_review","similarity_review","privacy_review")):
                errors.append(key+": revisión de calidad no pendiente")
            for answer in answers(rec):
                norm=normalize(answer)
                if not norm: errors.append(key+": respuesta vacía"); continue
                total_answers+=1
                if norm in exact: exact_dups.append({"ids":[exact[norm],key]})
                else: exact[norm]=key
                texts.append((key,norm))
        summaries.append({"pack":path.name,"records":len(records)})
    if errors: raise ValueError("Auditoría bloqueada: "+" | ".join(errors[:20]))
    near=[]
    for i,(left_id,left) in enumerate(texts):
        for right_id,right in texts[i+1:]:
            if left_id==right_id or left==right: continue
            if abs(len(left)-len(right))/max(len(left),len(right),1)>0.15: continue
            score=SequenceMatcher(None,left,right,autojunk=False).ratio()
            if score>=similarity_threshold: near.append({"ids":[left_id,right_id],"ratio":round(score,4)})
    return {"packs":summaries,"records_audited":total,"assistant_responses_audited":total_answers,
      "families":dict(sorted(families.items())),"exact_duplicate_candidates":exact_dups,
      "near_duplicate_candidates":near,"similarity_threshold":similarity_threshold,
      "training_enabled":False,"training_eligible_records":0,"human_review_required":True,
      "limitations":["La similitud es heurística, no determina plagio ni equivalencia semántica.",
      "La ausencia de señales no prueba originalidad, exactitud, privacidad o titularidad.",
      "No aprueba registros ni modifica corpus, pesos o checkpoints."]}
def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument("--threshold",type=float,default=0.92); args=ap.parse_args()
    report=audit(similarity_threshold=args.threshold)
    print("NOVA G0.26 — AUDITORÍA CRUZADA ORIGINAL-FIRST")
    print(json.dumps(report,ensure_ascii=False,indent=2))
    print("DIAGNÓSTICO COMPLETADO | REVISIÓN HUMANA PENDIENTE | ENTRENAMIENTO BLOQUEADO")
if __name__=="__main__": main()

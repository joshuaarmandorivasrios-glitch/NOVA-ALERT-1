"""Auditoría local G0.15: no modifica, aprueba ni entrena."""
from __future__ import annotations
import argparse, csv, hashlib, json, re, shutil, sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from nova_g0.privacy import scan_sensitive_text
SPLITS=("train","validation","test")
PLACEHOLDER=re.compile(r"\[(?:nombre|name|dato|fecha|url|email|correo|telefono|phone)[^\]]*\]",re.I)

def norm(s): return " ".join(s.casefold().split())
def digest(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
def rows(path):
    with path.open(encoding="utf-8") as f:
        for n,line in enumerate(f,1):
            if line.strip():
                try: yield n,json.loads(line)
                except json.JSONDecodeError as e: raise ValueError(f"JSON inválido en {path.name}, línea {n}") from e

def audit_dataset(source_dir,review_dir,output_dir,sample_size=30,seed=15015):
    source,review,out=map(lambda p:Path(p).resolve(),(source_dir,review_dir,output_dir))
    for label,p in (("source",source),("review",review)):
        if not p.is_dir(): raise FileNotFoundError(f"No existe {label}: {p}")
        if p==ROOT or ROOT in p.parents: raise ValueError(f"{label} debe estar fuera del repositorio")
    if out.exists(): raise FileExistsError(f"La salida ya existe: {out}")
    if out==ROOT or ROOT in out.parents: raise ValueError("La salida debe estar fuera del repositorio")
    if not out.parent.is_dir(): raise FileNotFoundError(f"No existe el padre: {out.parent}")
    if isinstance(sample_size,bool) or not isinstance(sample_size,int) or sample_size<1: raise ValueError("sample_size inválido")
    out.mkdir()
    stats_by_split={}; ids=set(); dialogue_hashes=set(); privacy=Counter(); families=Counter(); domains=Counter()
    assistant_texts=Counter(); pool=[]; total=0
    try:
        for split in SPLITS:
            raw=source/f"{split}-00000-of-00001.jsonl"; pending=review/f"{split}.pending.jsonl"
            if not raw.is_file() or not pending.is_file(): raise FileNotFoundError(f"Falta original o pendiente de {split}")
            st=Counter(); user_lengths=[]; assistant_lengths=[]
            with raw.open(encoding="utf-8") as rf,pending.open(encoding="utf-8") as pf:
                line_no=0
                while True:
                    a,b=rf.readline(),pf.readline()
                    if not a and not b: break
                    line_no+=1
                    if bool(a.strip())!=bool(b.strip()): raise ValueError(f"Desalineación {split}, línea {line_no}")
                    if not a.strip(): continue
                    original,record=json.loads(a),json.loads(b)
                    if not isinstance(original,dict) or not isinstance(record,dict): raise ValueError("Registro no es objeto")
                    meta=original.get("metadata") or {}; eid=original.get("id")
                    if record.get("example_id")!=eid: raise ValueError(f"ID no coincide {split}, línea {line_no}")
                    if record.get("quality",{}).get("review_status")!="pending": raise ValueError("review_status debe ser pending")
                    if record.get("provenance",{}).get("license_review")!="pending": raise ValueError("license_review debe ser pending")
                    if eid in ids: st["duplicate_ids"]+=1
                    ids.add(eid)
                    for m in original.get("messages",[]):
                        if isinstance(m,dict) and isinstance(m.get("content"),str):
                            privacy.update(scan_sensitive_text(m["content"]))
                    messages=record.get("messages")
                    if not isinstance(messages,list) or not messages: raise ValueError("messages pendientes inválidos")
                    normalized=[]; users=[]; assistants=[]
                    for m in messages:
                        role,content=m.get("role"),m.get("content")
                        if role not in ("user","assistant") or not isinstance(content,str): raise ValueError("mensaje inválido")
                        normalized.append({"role":role,"content":norm(content)})
                        st["messages"]+=1; st[f"{role}_messages"]+=1; st["characters"]+=len(content)
                        if len(content)>5000: st["very_long_messages"]+=1
                        if PLACEHOLDER.search(content): st["placeholder_messages"]+=1
                        privacy.update(scan_sensitive_text(content))
                        if role=="user": users.append(content); user_lengths.append(len(content))
                        else:
                            assistants.append(content); assistant_lengths.append(len(content))
                            if len(content.strip())<12: st["short_assistant_messages"]+=1
                            assistant_texts[digest(norm(content))]+=1
                    dh=digest(json.dumps(normalized,ensure_ascii=False,sort_keys=True,separators=(",",":")))
                    if dh in dialogue_hashes: st["duplicate_dialogues"]+=1
                    dialogue_hashes.add(dh)
                    family=str(meta.get("task_family") or "unspecified"); domain=str(meta.get("domain") or "unspecified")
                    families[family]+=1; domains[domain]+=1; st["records"]+=1; total+=1
                    if split=="train":
                        priority=int(digest(f"{seed}:{eid}")[:16],16)
                        pool.append((priority,str(eid),family,domain,users,assistants))
                        if len(pool)>max(sample_size*4,120):
                            pool.sort(key=lambda x:(x[0],x[1])); del pool[max(sample_size*4,120):]
            st["user_char_mean"]=round(sum(user_lengths)/max(1,len(user_lengths)),2)
            st["assistant_char_mean"]=round(sum(assistant_lengths)/max(1,len(assistant_lengths)),2)
            st["user_char_max"]=max(user_lengths,default=0); st["assistant_char_max"]=max(assistant_lengths,default=0)
            stats_by_split[split]=dict(st)
        pool.sort(key=lambda x:(x[0],x[1])); chosen=[]; chosen_ids=set(); seen_families=set()
        for item in pool:
            if item[2] not in seen_families and len(chosen)<sample_size:
                chosen.append(item); chosen_ids.add(item[1]); seen_families.add(item[2])
        for item in pool:
            if len(chosen)>=sample_size: break
            if item[1] not in chosen_ids: chosen.append(item); chosen_ids.add(item[1])
        chosen.sort(key=lambda x:(x[2],x[0],x[1]))
        sample=out/"train_human_sample.csv"
        with sample.open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.DictWriter(f,fieldnames=["example_id","task_family","domain","conversation_for_review","editorial_decision","notes"]); w.writeheader()
            for _,eid,family,domain,users,assistants in chosen:
                turns=[]
                for i in range(max(len(users),len(assistants))):
                    if i<len(users): turns.append("USUARIO: "+users[i])
                    if i<len(assistants): turns.append("ASISTENTE: "+assistants[i])
                w.writerow({"example_id":eid,"task_family":family,"domain":domain,"conversation_for_review":"\n".join(turns),"editorial_decision":"pending","notes":""})
        report={"schema":"nova-g0-15-corpus-audit-v1","dataset":"OysterCoreAI/SFT-General-Spanish-50K","records_audited":total,"splits":stats_by_split,"task_family_counts":dict(sorted(families.items())),"domain_counts":dict(sorted(domains.items())),"privacy_findings_by_category":dict(sorted(privacy.items())),"repeated_assistant_text":{"extra_occurrences":sum(n-1 for n in assistant_texts.values() if n>1),"distinct_repeated_texts":sum(n>1 for n in assistant_texts.values())},"human_sample":{"file":sample.name,"records":len(chosen),"requested":sample_size,"seed":seed,"scope":"train only; validation/test are not exported"},"review_status":"pending","license_review":"pending","training_ready":False,"training_started":False,"limitations":["Duplicados exactos tras normalizar; no detecta paráfrasis semánticas.","Longitud, repetición y placeholders son señales, no decisiones automáticas.","El escáner de privacidad es heurístico y no garantiza ausencia absoluta de datos sensibles.","Familias y dominios proceden de metadatos declarados por la fuente."]}
        rp=out/"audit_report.json"; rp.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
        manifest={"schema":"nova-g0-15-audit-manifest-v1","audit_report_sha256":hashlib.sha256(rp.read_bytes()).hexdigest(),"sample_sha256":hashlib.sha256(sample.read_bytes()).hexdigest(),"sample_ids":[x[1] for x in chosen]}
        (out/"audit_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        return report
    except Exception:
        shutil.rmtree(out,ignore_errors=True); raise

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-dir",required=True); p.add_argument("--review-dir",required=True); p.add_argument("--output-dir",required=True)
    p.add_argument("--sample-size",type=int,default=30); p.add_argument("--seed",type=int,default=15015); a=p.parse_args()
    r=audit_dataset(a.source_dir,a.review_dir,a.output_dir,a.sample_size,a.seed)
    print("NOVA G0.15 — AUDITORÍA DEL CORPUS")
    print(f"Registros auditados: {r['records_audited']}")
    for split,s in r["splits"].items(): print(f"{split}: {s['records']} | duplicados exactos: {s.get('duplicate_dialogues',0)}")
    print("Señales de privacidad:",sum(r["privacy_findings_by_category"].values()))
    print("Respuestas repetidas:",r["repeated_assistant_text"]["extra_occurrences"])
    print("Muestra humana train:",r["human_sample"]["records"])
    print("REVISIÓN EDITORIAL: PENDIENTE | REVISIÓN DE LICENCIA: PENDIENTE | ENTRENAMIENTO: NO INICIADO")
if __name__=="__main__": main()

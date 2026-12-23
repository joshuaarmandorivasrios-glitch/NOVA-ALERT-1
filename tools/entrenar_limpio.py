#!/usr/bin/env python3
"""Entrena Alert 1 sin volver a introducir frases reservadas mediante augment."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

LEAKY = "W=train(aug(entrena+[p for p in test if clave(p[0]) not in {clave(a) for a,_ in val+prueba}]))"
CLEAN = """reservadas = {clave(a) for a,_ in val+prueba+test}
catalog_keys = {clave(row['text']) for row in catalog['rows']}
base_pairs = [p for p in entrena if clave(p[0]) not in catalog_keys]
catalog_pairs = [p for p in entrena if clave(p[0]) in catalog_keys]
candidatos = aug(base_pairs) + catalog_pairs
train_pairs = list({(clave(a),b):(a,b) for a,b in candidatos if clave(a) not in reservadas}.values())
assert not ({clave(a) for a,_ in train_pairs} & reservadas), 'FUGA: augment volvió a generar una frase reservada'
W=train(train_pairs)
def fit_temperature(S):
    logits=np.array([np.tanh(feats(a)@W[0]+W[1])@W[2]+W[3] for a,y in S])
    labels=np.array([y for a,y in S])
    candidates=np.exp(np.linspace(-2.0,2.0,81))
    best_loss=float('inf')
    best_temp=1.0
    for temp in candidates:
        z=logits/temp
        z=z-z.max(axis=1,keepdims=True)
        p=np.exp(z)
        p=p/p.sum(axis=1,keepdims=True)
        loss=-np.log(np.clip(p[np.arange(len(labels)),labels],1e-12,1)).mean()
        if loss<best_loss:
            best_loss=float(loss)
            best_temp=float(temp)
    return best_temp
CAL_TEMP=fit_temperature(val)
print('TEMPERATURE_CALIBRADA_VALIDACION',round(CAL_TEMP,4))"""
PRINT_OLD = "print('VAL',ev(val),'PRUEBA',ev(prueba),'EXAMEN58',ev(test),'n',len(entrena),len(base)-len(entrena),len(val),len(prueba),len(test))"
PRINT_NEW = PRINT_OLD + """
def macro_f1(S):
    y=[b for a,b in S]
    p=[pred(W,a) for a,b in S]
    scores=[]
    for k in sorted(set(y)):
        tp=sum(1 for a,b in zip(y,p) if a==k and b==k)
        fp=sum(1 for a,b in zip(y,p) if a!=k and b==k)
        fn=sum(1 for a,b in zip(y,p) if a==k and b!=k)
        precision=tp/(tp+fp) if tp+fp else 0
        recall=tp/(tp+fn) if tp+fn else 0
        scores.append(2*precision*recall/(precision+recall) if precision+recall else 0)
    return round(sum(scores)/len(scores),4) if scores else 0
print('MACRO_F1', 'VAL',macro_f1(val),'PRUEBA',macro_f1(prueba),'EXAMEN58',macro_f1(test))
print('TRAIN_AUG_SIN_FUGAS',len(train_pairs))
"""
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("zip",nargs="?",default="Proyecto_Nova_v3.zip")
    ap.add_argument("--epochs",type=int,default=500,help="Épocas de entrenamiento (predeterminado: 500)")
    ap.add_argument("--out",default="alert1-clean-output")
    ap.add_argument("--dataset",default=str(Path(__file__).resolve().parent.parent/"datasets/alert1_intent_catalog_v1.json"))
    args=ap.parse_args()
    archive=Path(args.zip).resolve()
    dataset=Path(args.dataset).resolve()
    if not dataset.is_file():
        raise SystemExit("No encuentro el catálogo de 1000 ejemplos: "+str(dataset))
    if not archive.is_file():
        raise SystemExit("No encuentro el ZIP: "+str(archive))
    if args.epochs<1 or args.epochs>2000:
        raise SystemExit("--epochs debe estar entre 1 y 2000.")
    with tempfile.TemporaryDirectory(prefix="alert1-clean-") as temp:
        work=Path(temp)
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(work)
        trainer=work/"astro_train.py"
        if not trainer.is_file():
            raise SystemExit("El ZIP no contiene astro_train.py.")
        source=trainer.read_text(encoding="utf-8")
        if LEAKY not in source:
            raise SystemExit("No coincide la línea de entrenamiento esperada; no se modificó nada.")
        if PRINT_OLD not in source:
            raise SystemExit("No coincide la línea de métricas esperada; no se modificó nada.")
        catalog_marker="names=list(D)"
        catalog_code = "catalog = json.load(open('alert1_intent_catalog_v1.json',encoding='utf-8'))\nassert catalog.get('count') == 1000 and len(catalog.get('rows',[])) == 1000, 'Catálogo incompleto'\nassert all(row.get('split') == 'train' and row.get('intent') in D for row in catalog['rows']), 'Etiqueta o partición inválida'\nfor row in catalog['rows']:\n    MORE.setdefault(row['intent'], []).append(row['text'])\n"
        if catalog_marker not in source:
            raise SystemExit("No se encontró el punto de integración del catálogo.")
        source=source.replace(catalog_marker,catalog_code+catalog_marker,1)
        source=source.replace(LEAKY,CLEAN,1)
        old_train="r=np.random.default_rng(seed); X=np.array([feats(a) for a,_ in pairs]); Y=np.eye(len(names))[[b for _,b in pairs]]\\n    W=[r.normal(0,.1,(N,160)),np.zeros(160),r.normal(0,.1,(160,len(names))),np.zeros(len(names))]"
        new_train="r=np.random.default_rng(seed); X=np.asarray([feats(a) for a,_ in pairs],dtype=np.float32); Y=np.eye(len(names),dtype=np.float32)[[b for _,b in pairs]]\\n    W=[r.normal(0,.1,(N,160)).astype(np.float32),np.zeros(160,dtype=np.float32),r.normal(0,.1,(160,len(names))).astype(np.float32),np.zeros(len(names),dtype=np.float32)]"
        if old_train not in source:
            raise SystemExit("No coincide la función train() esperada.")
        source=source.replace(old_train,new_train,1)
        source=source.replace('"n":N,"ans":','"n":N,"temp":CAL_TEMP,"ans":',1)
        source=source.replace("for t in range(1,501):","for t in range(1,int(__import__('os').environ.get('ALERT1_EPOCHS','500'))+1):",1)
        source=source.replace(PRINT_OLD,PRINT_NEW,1)
        source=source.replace("i=int(r.integers(len(a))); out.append((a[:i]+a[i+1:],b))","# Se omite borrar letras al azar: generaba ruido ortográfico no controlado.")
        trainer.write_text(source,encoding="utf-8")
        shutil.copy2(dataset,work/"alert1_intent_catalog_v1.json")
        env=os.environ.copy()
        env.setdefault("OPENBLAS_NUM_THREADS","1")
        env.setdefault("OMP_NUM_THREADS","1")
        env.setdefault("MKL_NUM_THREADS","1")
        env["ALERT1_EPOCHS"]=str(args.epochs)
        run=subprocess.run([sys.executable,str(trainer)],cwd=work,env=env,text=True,capture_output=True)
        print(run.stdout)
        if run.returncode:
            print(run.stderr,file=sys.stderr)
            raise SystemExit(run.returncode)
        out=Path(args.out).resolve()
        out.mkdir(parents=True,exist_ok=True)
        for src,name in [
            (trainer,"astro_train_clean.py"),
            (work/"astro.html","astro_alert1_clean.html"),
            (work/"pruebas_reservadas.json","pruebas_reservadas.json"),
            (dataset,"alert1_intent_catalog_v1.json"),
        ]:
            if not src.is_file():
                raise SystemExit("Falta el artefacto esperado: "+str(src.name))
            shutil.copy2(src,out/name)
        (out/"resultado_entrenamiento.txt").write_text(run.stdout,encoding="utf-8")
        print("Artefactos guardados en:",out)
        print("El ZIP original permanece intacto.")
if __name__=="__main__":
    main()

"""G0.11: auditoría integral sintética de aprendizaje, composición y generación."""
from __future__ import annotations
import argparse, hashlib, platform, statistics, sys, time
from pathlib import Path
from typing import Any
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nova_g0.byte_tokenizer import ByteTokenizer
from nova_g0.generation import generate
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import train_step

VOCAB_SIZE=8
SEQUENCE_LENGTH=8
SWITCH_AFTER=3
RULES=tuple(range(1,VOCAB_SIZE))
TRAIN_STARTS=tuple(range(6))
VALIDATION_STARTS=(6,7)
DEFAULT_SEEDS=(11,29,41)
DEFAULT_EPOCHS=8
DEFAULT_MODEL_SIZES=(8,16)
LEARNING_RATE=0.01
TARGET_MASK=(False,)+(True,)*(SEQUENCE_LENGTH-2)
SPANISH_FIXTURES=("hola, ¿cómo estás?","Necesito ayuda con mi proyecto.",
 "No entiendo por qué falló.","¿Puedes explicarlo paso a paso?","jajaja, qué onda bro")

def make_rule_sequence(increment:int,start:int,length:int=SEQUENCE_LENGTH)->list[int]:
    if increment not in RULES or not 0<=start<VOCAB_SIZE or length<3:
        raise ValueError("regla, inicio o longitud inválidos")
    return [(start+i*increment)%VOCAB_SIZE for i in range(length)]

def make_composition(first:int,second:int,start:int,length:int=SEQUENCE_LENGTH)->list[int]:
    if first not in RULES or second not in RULES or first==second:
        raise ValueError("se necesitan dos reglas distintas entre 1 y 7")
    if not 0<=start<VOCAB_SIZE or length<=SWITCH_AFTER+1:
        raise ValueError("inicio o longitud inválidos")
    values=[start]
    for transition in range(1,length):
        inc=first if transition<=SWITCH_AFTER else second
        values.append((values[-1]+inc)%VOCAB_SIZE)
    return values

def build_splits():
    train=[make_rule_sequence(r,s) for r in RULES for s in TRAIN_STARTS]
    validation=[make_rule_sequence(r,s) for r in RULES for s in VALIDATION_STARTS]
    compositions=[make_composition(a,b,s) for a in RULES for b in RULES if a!=b for s in range(VOCAB_SIZE)]
    if set(map(tuple,train))&set(map(tuple,validation)): raise AssertionError("solapamiento train/validation")
    if set(map(tuple,train))&set(map(tuple,compositions)): raise AssertionError("composición presente en train")
    return train,validation,compositions

def _fingerprint(rows):
    payload="|".join(",".join(map(str,row)) for row in rows)
    return hashlib.sha256(payload.encode("ascii")).hexdigest()

def _score(model,rows,first_target=2):
    loss_sum=0.0; correct=total=0
    for row in rows:
        ids=np.asarray(row,dtype=np.int64)
        logits=model.forward(ids[:-1]).astype(np.float64)
        targets=ids[1:]
        start=max(1,first_target)
        selected=logits[start:]; expected=targets[start:]
        if len(expected)==0 or len(selected)!=len(expected): raise ValueError("sin objetivos evaluables")
        shifted=selected-np.max(selected,axis=-1,keepdims=True)
        log_probs=shifted-np.log(np.exp(shifted).sum(axis=-1,keepdims=True))
        loss_sum+=float(-log_probs[np.arange(len(expected)),expected].sum())
        correct+=int(np.sum(np.argmax(selected,axis=-1)==expected)); total+=len(expected)
    if not total: raise ValueError("sin objetivos")
    return {"accuracy":correct/total,"loss":loss_sum/total,"tokens":total,"sequences":len(rows)}

def _shift(rows,count):
    if not count:return rows
    return [[(7+i+j)%VOCAB_SIZE for j in range(count)]+row for i,row in enumerate(rows)]

def _composition_metrics(model,rows,shift=0):
    return _score(model,_shift(rows,shift),first_target=SWITCH_AFTER+1+shift)

def _triple_coverage(train,compositions):
    seen={(r[i-2],r[i-1],r[i]) for r in train for i in range(2,len(r))}
    targets=[(r[i-2],r[i-1],r[i]) for r in compositions for i in range(SWITCH_AFTER+2,len(r))]
    covered=sum(x in seen for x in targets)
    return {"seen_local_triples":covered,"composition_targets":len(targets),"local_triple_coverage":covered/len(targets)}

def _free_run(model,rows):
    exact=correct=total=0
    for row in rows:
        expected=row[SWITCH_AFTER+2:]
        predicted=generate(model,row[:SWITCH_AFTER+2],max_new_tokens=len(expected),temperature=0)
        correct+=sum(a==b for a,b in zip(predicted,expected)); total+=len(expected)
        exact+=int(predicted==expected)
    return {"token_accuracy":correct/total,"exact_sequence_accuracy":exact/len(rows),
            "sequences":len(rows),"tokens":total}

def _config(size):
    if size not in (8,16): raise ValueError("model_sizes solo admite 8 y 16")
    return TransformerConfig(vocab_size=VOCAB_SIZE,max_context=12,d_model=size,
                              num_heads=2,num_layers=1,d_ff=size*2)

def _tokenizer_audit():
    tokenizer=ByteTokenizer(); rows=[]
    for sample in SPANISH_FIXTURES:
        ids=tokenizer.encode(sample)
        rows.append({"characters":len(sample),"utf8_bytes":len(ids),
                     "round_trip":tokenizer.decode(ids,errors="strict")==sample})
    chars=sum(r["characters"] for r in rows); bytes_count=sum(r["utf8_bytes"] for r in rows)
    return {"vocab_size":256,"special_tokens":{"bos":None,"eos":None,"pad":None},
      "fixture_count":len(rows),"all_round_trip":all(r["round_trip"] for r in rows),
      "characters":chars,"utf8_bytes":bytes_count,"bytes_per_character":bytes_count/chars,
      "max_context_bytes":128,"estimated_average_characters_per_context":128*chars/bytes_count,
      "fixtures":rows,"limitations":["Cada byte UTF-8 es un token; acentos y emojis consumen varios.",
      "No hay vocabulario subword ni tokens BOS/EOS/PAD.","Round-trip no mide comprensión."]}

def _architecture_audit():
    cfg=TransformerConfig(); model=TransformerG0(cfg,seed=7); arrays=model.parameter_arrays()
    size=sum(a.nbytes for a in arrays.values())
    return {"default_config":{"vocab_size":cfg.vocab_size,"max_context":cfg.max_context,
      "d_model":cfg.d_model,"num_heads":cfg.num_heads,"num_layers":cfg.num_layers,"d_ff":cfg.d_ff},
      "parameter_count":model.parameter_count,"fp32_parameter_bytes":size,
      "fp32_parameter_mib":size/(1024*1024),
      "parameter_groups":{k:int(v.size) for k,v in arrays.items()},
      "initialized_from_random_seed":7,"has_kv_cache":False,
      "generation_recomputes_full_context":True,
      "notes":["Decoder-only Transformer NumPy con forward/backward propios.",
      "Los pesos predeterminados se inicializan aleatoriamente; inventario no implica entrenamiento.",
      "La generación recalcula todo el contexto; no hay KV cache."]}

def run_condition(seed,epochs,size):
    train,val,comp=build_splits()
    model=TransformerG0(_config(size),seed=seed); opt=Adam(learning_rate=LEARNING_RATE)
    initial={"train":_score(model,train),"validation":_score(model,val),
      "composition":_composition_metrics(model,comp),"shift_1":_composition_metrics(model,comp,1),
      "shift_2":_composition_metrics(model,comp,2)}
    started=time.perf_counter()
    for _ in range(epochs):
        for seq in train: train_step(model,opt,seq,target_mask=TARGET_MASK,max_grad_norm=1.0)
    train_seconds=time.perf_counter()-started
    eval_started=time.perf_counter()
    trained={"train":_score(model,train),"validation":_score(model,val),
      "composition":_composition_metrics(model,comp),"shift_1":_composition_metrics(model,comp,1),
      "shift_2":_composition_metrics(model,comp,2),"free_run":_free_run(model,comp)}
    eval_seconds=time.perf_counter()-eval_started
    finite=all(bool(np.all(np.isfinite(a))) for a in model.parameter_arrays().values())
    if not finite: raise FloatingPointError("parámetros no finitos")
    return {"seed":seed,"d_model":size,"parameter_count":model.parameter_count,"epochs":epochs,
      "updates":opt.step_count,"initial":initial,"trained":trained,
      "training_seconds":train_seconds,"evaluation_seconds":eval_seconds,"parameters_finite":finite,
      "train_fingerprint":_fingerprint(train),"validation_fingerprint":_fingerprint(val),
      "composition_fingerprint":_fingerprint(comp),
      "train_validation_exact_overlap":len(set(map(tuple,train))&set(map(tuple,val))),
      "train_composition_exact_overlap":len(set(map(tuple,train))&set(map(tuple,comp)))}

def _summary(values):
    return {"mean":float(statistics.mean(values)),
            "stdev":float(statistics.stdev(values)) if len(values)>1 else 0.0}

def _flags(rows):
    flags=[]
    gap=statistics.mean(r["trained"]["train"]["accuracy"]-r["trained"]["validation"]["accuracy"] for r in rows)
    if gap>0.20: flags.append(f"Brecha train-validation: {gap:.1%}; posible memorización/transferencia débil.")
    gap=statistics.mean(r["trained"]["validation"]["accuracy"]-r["trained"]["composition"]["accuracy"] for r in rows)
    if gap>0.15: flags.append(f"Composición queda {gap:.1%} por debajo de validation.")
    gap=statistics.mean(r["trained"]["composition"]["accuracy"]-r["trained"]["free_run"]["token_accuracy"] for r in rows)
    if gap>0.15: flags.append(f"Free-run cae {gap:.1%} frente a teacher-forced.")
    gap=statistics.mean(r["trained"]["composition"]["accuracy"]-r["trained"]["shift_2"]["accuracy"] for r in rows)
    if gap>0.15: flags.append(f"Desplazamiento de dos tokens cae {gap:.1%}.")
    return flags or ["No se activaron umbrales exploratorios; revisar métricas y ejemplos."]

def build_report(seeds=DEFAULT_SEEDS,*,epochs=DEFAULT_EPOCHS,model_sizes=DEFAULT_MODEL_SIZES):
    if not isinstance(seeds,tuple) or not seeds or any(isinstance(x,bool) or not isinstance(x,int) for x in seeds) or len(set(seeds))!=len(seeds):
        raise ValueError("seeds debe ser tupla no vacía de enteros únicos")
    if isinstance(epochs,bool) or not isinstance(epochs,int) or epochs<1: raise ValueError("epochs debe ser entero >= 1")
    if not isinstance(model_sizes,tuple) or not model_sizes or len(set(model_sizes))!=len(model_sizes):
        raise ValueError("model_sizes debe ser tupla no vacía sin duplicados")
    for size in model_sizes: _config(size)
    train,val,comp=build_splits(); coverage=_triple_coverage(train,comp)
    runs=[]; summaries=[]
    for size in model_sizes:
        rows=[run_condition(seed,epochs,size) for seed in seeds]
        if any(r["updates"]!=epochs*len(train) for r in rows): raise AssertionError("presupuesto incorrecto")
        if any(r["train_validation_exact_overlap"] or r["train_composition_exact_overlap"] for r in rows):
            raise AssertionError("solapamiento exacto detectado")
        if len({r["validation_fingerprint"] for r in rows})!=1 or len({r["composition_fingerprint"] for r in rows})!=1:
            raise AssertionError("splits distintos entre semillas")
        summary={}
        for metric in ("train","validation","composition","shift_1","shift_2"):
            for key in ("accuracy","loss"):
                summary[f"{metric}.{key}"]=_summary([float(r["trained"][metric][key]) for r in rows])
        for key in ("token_accuracy","exact_sequence_accuracy"):
            summary[f"free_run.{key}"]=_summary([float(r["trained"]["free_run"][key]) for r in rows])
        summaries.append({"d_model":size,"parameter_count":rows[0]["parameter_count"],
                          "summary":summary,"diagnostic_flags":_flags(rows)})
        runs.extend(rows)
    return {"experiment":"NOVA G0.11 comprehensive learning and generation audit","status":"completed",
      "data_notice":"Synthetic modular rules plus authored UTF-8 fixtures; not a Spanish comprehension benchmark.",
      "environment":{"python":platform.python_version(),"platform":platform.platform(),"numpy":np.__version__},
      "config":{"seeds":list(seeds),"epochs":epochs,"model_sizes":list(model_sizes),
        "learning_rate":LEARNING_RATE,"sequence_length":SEQUENCE_LENGTH,"switch_after_transitions":SWITCH_AFTER,
        "vocab_size":VOCAB_SIZE,"train_sequences":len(train),"validation_sequences":len(val),
        "composition_sequences":len(comp),"updates_per_condition":epochs*len(train),"target_mask":list(TARGET_MASK)},
      "architecture_audit":_architecture_audit(),"tokenizer_audit":_tokenizer_audit(),
      "local_composition_coverage":coverage,"summaries":summaries,"runs":runs,
      "methodology":["Train contiene siete reglas elementales e inicios 0..5; validation usa 6 y 7.",
        "Composición reserva los 42 pares ordenados de reglas distintas, con ocho inicios por par.",
        "La primera regla actúa tres transiciones y la segunda completa el sufijo.",
        "Teacher-forced evalúa siguiente token con el contexto correcto; free-run consume sus propias predicciones.",
        "Shift-1/shift-2 anteponen tokens fijos y prueban sensibilidad posicional.",
        "Cobertura local mide triples (anterior, actual, siguiente) vistos en train.",
        "Compara d_model 8/16, semillas fijas y presupuestos idénticos.",
        "Las composiciones reservadas nunca se optimizan ni seleccionan hiperparámetros.",
        "Fixtures españoles solo miden bytes UTF-8 y round-trip; no comprensión.",
        "No carga corpus, conversaciones privadas, piloto pendiente ni pesos de producción."],
      "interpretation_limits":["Las reglas sintéticas no demuestran comprensión del español.",
        "Cobertura local alta y composición baja sugiere dificultad de combinación, no una causa única.",
        "Brecha teacher-forced/free-run indica acumulación de errores autoregresivos.",
        "Los dos anchos son sondas, no selección de arquitectura final.",
        "Tiempos dependen del dispositivo y no comparan calidad entre hardware."]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds",default=",".join(map(str,DEFAULT_SEEDS)))
    parser.add_argument("--epochs",type=int,default=DEFAULT_EPOCHS)
    parser.add_argument("--model-sizes",default=",".join(map(str,DEFAULT_MODEL_SIZES)))
    args=parser.parse_args()
    try:
        seeds=tuple(int(x.strip()) for x in args.seeds.split(",") if x.strip())
        sizes=tuple(int(x.strip()) for x in args.model_sizes.split(",") if x.strip())
        report=build_report(seeds,epochs=args.epochs,model_sizes=sizes)
    except (TypeError,ValueError) as exc: parser.error(str(exc))
    print("NOVA G0.11 — AUDITORÍA INTEGRAL DEL CEREBRO")
    print("Reglas sintéticas y fixtures UTF-8; NO mide comprensión del español.")
    print(f"Semillas: {seeds} | épocas: {args.epochs} | tamaños: {sizes}")
    arch=report["architecture_audit"]; tok=report["tokenizer_audit"]
    print(f"Modelo predeterminado: {arch['parameter_count']:,} parámetros | {arch['fp32_parameter_mib']:.2f} MiB FP32 | contexto {arch['default_config']['max_context']}")
    print(f"Tokenizer: {tok['vocab_size']} bytes | {tok['bytes_per_character']:.2f} bytes/caracter | round-trip: {tok['all_round_trip']}")
    cov=report["local_composition_coverage"]
    print(f"Cobertura de triples locales: {cov['local_triple_coverage']:.1%} ({cov['seen_local_triples']}/{cov['composition_targets']})")
    print(f"{'D_MODEL':>8} {'TRAIN':>9} {'VAL':>9} {'COMP':>9} {'FREE-RUN':>10} {'SHIFT-2':>9}")
    for item in report["summaries"]:
        s=item["summary"]
        print(f"{item['d_model']:>8} {s['train.accuracy']['mean']:>8.2%} {s['validation.accuracy']['mean']:>8.2%} {s['composition.accuracy']['mean']:>8.2%} {s['free_run.token_accuracy']['mean']:>9.2%} {s['shift_2.accuracy']['mean']:>8.2%}")
        for flag in item["diagnostic_flags"]: print("  - "+flag)
    print("DETALLE POR SEMILLA")
    print(f"{'SEED':>5} {'WIDTH':>5} {'INIT_VAL':>9} {'VAL':>9} {'COMP':>9} {'FREE':>9} {'EXACT':>9} {'SHIFT1':>9} {'SHIFT2':>9} {'VAL_LOSS':>10} {'COMP_LOSS':>10}")
    for row in report["runs"]:
        init=row["initial"]; trained=row["trained"]
        print(f"{row['seed']:>5} {row['d_model']:>5} "
              f"{init['validation']['accuracy']:>8.2%} "
              f"{trained['validation']['accuracy']:>8.2%} "
              f"{trained['composition']['accuracy']:>8.2%} "
              f"{trained['free_run']['token_accuracy']:>8.2%} "
              f"{trained['free_run']['exact_sequence_accuracy']:>8.2%} "
              f"{trained['shift_1']['accuracy']:>8.2%} "
              f"{trained['shift_2']['accuracy']:>8.2%} "
              f"{trained['validation']['loss']:>9.4f} "
              f"{trained['composition']['loss']:>9.4f}")
    print("El informe conserva métricas por semilla, pérdidas, fingerprints y tiempos.")
    print("No modifica arquitectura predeterminada, corpus ni pesos de producción.")

if __name__=="__main__": main()

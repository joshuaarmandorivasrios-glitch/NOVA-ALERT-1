# NOVA OWN DATA — Revisiones del piloto español general V3

**Estado:** borrador de revisión, no aprobado para entrenamiento.  
**Archivo:** `nova_es_general_pilot_v3_revisions_draft.jsonl`  
**Cantidad:** 2 propuestas alternativas para los IDs 000048 y 000052.

Este archivo no agrega dos ejemplos nuevos al corpus: propone reemplazos editoriales para dos registros de `nova_es_general_pilot_v3_draft.jsonl`. Los IDs repetidos son intencionales.

## Qué cambia

- **000048:** ahora entrega un plan de cinco sesiones y hace explícita la suposición de disponibilidad del sábado. Cada sesión suma dos horas incluyendo descansos; jueves queda libre y matemáticas recibe prioridad.
- **000052:** distingue entre lo que aparece en el contexto visible y lo que el usuario atribuye al asistente; después corrige la conversión de tiempo.

## Validación

Desde la raíz del repositorio:

```bash
python - <<'PY'
from nova_g0.own_corpus import load_jsonl
from nova_g0.corpus_quality import evaluate_examples

path = "data/own_data/pilot/nova_es_general_pilot_v3_revisions_draft.jsonl"
loaded = load_jsonl(path)
print("Aceptados:", len(loaded["examples"]))
print("Rechazados:", len(loaded["rejected"]))
for item in loaded["rejected"]:
    print(item)

report = evaluate_examples(loaded["examples"])
print("Evaluados:", report["examples_evaluated"])
print("Hallazgos:", report["findings_count"])
print("Por tipo:", report["findings_by_code"])
for finding in report["findings"]:
    print(finding)
PY
```

Esperado estructural: 2 aceptados y 0 rechazados. No entrenar ni cambiar estados de revisión por superar el validador. La procedencia sintética y la licencia siguen pendientes de revisión.

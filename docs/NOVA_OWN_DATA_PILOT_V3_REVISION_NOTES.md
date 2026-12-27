# NOVA OWN DATA — Notas de revisión editorial V3

**Estado:** propuestas de revisión; pendientes de validación local y aprobación humana.  
**Archivo candidato:** `data/own_data/pilot/nova_es_general_pilot_v3_revisions_draft.jsonl`  
**Original preservado:** `data/own_data/pilot/nova_es_general_pilot_v3_draft.jsonl`

## Alcance

Este archivo contiene dos propuestas alternativas para los ejemplos 000048 y 000052. Los IDs se repiten intencionalmente para señalar qué registros originales se revisan. No se deben concatenar el borrador V3 original y este archivo como si fueran cuatro ejemplos independientes.

## Cambios propuestos

| ID | Problema detectado | Corrección propuesta |
|---|---|---|
| 000048 | El asistente repetía las restricciones, pero no entregaba el plan solicitado. | Presenta cinco sesiones, deja jueves libre, prioriza matemáticas, incorpora descansos dentro del máximo de dos horas y declara explícitamente la suposición de que sábado está disponible. |
| 000052 | El usuario atribuye al asistente una afirmación que no aparece en el diálogo previo. | El asistente señala con precisión que no encuentra esa afirmación en el contexto visible y corrige el dato sin aceptar una atribución no respaldada. |

## Reglas de conservación

- Los dos registros mantienen `quality.review_status=needs_revision`.
- Los dos mantienen `provenance.license_review=pending`.
- El archivo V3 original no se modifica.
- No mezclar este archivo con V3 original para entrenar: los IDs son revisiones alternativas.
- La validación automática no sustituye la revisión semántica, factual, de privacidad ni de derechos.
- No exportar ni entrenar con estos candidatos todavía.

## Validación local

Después de sincronizar la rama, ejecutar:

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

Resultado estructural esperado: dos aceptados y cero rechazados. El evaluador podría señalar problemas heurísticos; cada hallazgo debe revisarse en contexto. Un resultado de cero hallazgos no equivale a aprobación editorial.

## Decisiones editoriales pendientes

1. Confirmar que el sábado es una suposición explícita y aceptable en 000048; si se desea evitarla, reemplazarla por una pregunta de aclaración.
2. Confirmar que la frase de 000052 se limita al contexto visible de la conversación y no niega que el error pudiera haber ocurrido en otra conversación.
3. Comparar ambos candidatos con V1/V2 para detectar duplicación semántica.
4. Mantener la revisión de derechos separada de la revisión editorial.

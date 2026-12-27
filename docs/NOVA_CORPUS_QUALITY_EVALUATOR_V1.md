# NOVA Corpus Quality Evaluator v1

**Estado:** primera versión heurística; solo apoyo a revisión humana.  
**Módulo:** `nova_g0.corpus_quality`  
**Función pública:** `evaluate_examples(examples, near_duplicate_threshold=0.94)`

## Uso

Después de cargar un JSONL con el validador estructural:

```python
from nova_g0.own_corpus import load_jsonl
from nova_g0.corpus_quality import evaluate_examples

path = "data/own_data/pilot/nova_es_general_pilot_v2_revisions_draft.jsonl"
loaded = load_jsonl(path)
report = evaluate_examples(loaded["examples"])

print("Ejemplos evaluados:", report["examples_evaluated"])
print("Hallazgos:", report["findings_count"])
for finding in report["findings"]:
    print(finding)
```

## Señales disponibles

| Código | Nivel | Qué señala |
|---|---|---|
| `incomplete_final_turn` | warning | El último mensaje es del usuario. |
| `very_short_assistant_response` | info | Mensaje del asistente seleccionado como objetivo de entrenamiento con ocho caracteres normalizados o menos; puede ser válido según el contexto. |
| `repeated_assistant_message` | warning | El asistente repite el mismo contenido entre mensajes seleccionados como objetivos de entrenamiento. |
| `no_trainable_assistant_target` | warning | Hay mensajes assistant, pero todos tienen `train_target=false`. |
| `near_duplicate_examples` | warning | Dos diálogos completos superan el umbral de similitud textual configurado. |
| `missing_messages` / `invalid_example_input` | error | Entrada no evaluable. |

## Reglas de seguridad

- El evaluador no modifica los ejemplos ni los archivos.
- No cambia `review_status` ni `license_review`.
- No aprueba ni rechaza ejemplos.
- No exporta datos ni inicia entrenamiento.
- Los duplicados cercanos son candidatos a revisión, no duplicados confirmados.
- Las comprobaciones de brevedad y repetición se aplican solo a mensajes assistant con `train_target=true` (o sin el campo, cuyo valor predeterminado es true). Los mensajes `train_target=false` se conservan como contexto y no generan estas dos señales.\n- Una respuesta breve puede ser correcta; el hallazgo informativo no la invalida.
- No se afirma detectar contradicciones semánticas ni errores factuales. Eso requiere evaluación más avanzada y evidencia contextual.

## Pruebas

```bash
python -m unittest discover -s tests -p 'test_nova_g0_corpus_quality.py' -v
```

La prueba unitaria comprueba las reglas y la ausencia de mutaciones. No constituye una certificación de calidad del corpus ni demuestra que NOVA haya aprendido español.

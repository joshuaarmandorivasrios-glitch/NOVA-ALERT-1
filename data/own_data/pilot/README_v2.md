# NOVA OWN DATA — Piloto español general v2

Este lote añade 20 ejemplos originales sintéticos a la fase piloto de NOVA OWN DATA.

## Alcance

- Archivo: `nova_es_general_pilot_v2.jsonl`
- IDs: `nova-esg-pilot-000021` a `nova-esg-pilot-000040`
- Idioma: español general (`es-general`)
- Mensajes por ejemplo: 2, 4, 6 u 8; ya no todos tienen la misma longitud.
- Colecciones: diálogos, contexto, intención, lenguaje y calidad.
- Procedencia: `original_authored`, `ai_assisted_original`, sin material fuente externo.
- Todos los registros siguen como `review_status=pending` y `license_review=pending`.

## Distribución de longitudes

| Mensajes | Ejemplos |
|---:|---:|
| 2 | 2 |
| 4 | 7 |
| 6 | 10 |
| 8 | 1 |

## Temas incluidos

Planificación, solución de problemas cotidianos, toma de decisiones, explicaciones conceptuales, seguimiento de preferencias, corrección de datos, restricciones, retomar contexto, aclaraciones, solicitudes con varias condiciones, rechazo seguro, incertidumbre, conflictos de instrucciones, adaptación de registro, gramática, analogías, matemáticas, detección de información faltante y corrección de errores.

## Validación y límites

La estructura fue comprobada antes de publicar: 20 IDs únicos, roles alternados usuario/asistente, conteos de mensajes coherentes con `turn_count` y campos de procedencia presentes. Esto no sustituye la validación local con `nova_g0.own_corpus.load_jsonl`, la revisión editorial, la comprobación de privacidad ni la revisión de derechos.

No marcar ejemplos como aprobados automáticamente. No exportar ni entrenar con este lote mientras las revisiones estén pendientes. Los ejemplos son sintéticos y este piloto no constituye un corpus suficiente para preentrenar un LLM general.

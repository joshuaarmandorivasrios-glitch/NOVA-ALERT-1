# NOVA OWN DATA — Piloto español general v3 (borrador)

**Estado:** borrador sintético para revisión; no autorizado para entrenamiento.
**Archivo:** `nova_es_general_pilot_v3_draft.jsonl`
**Cantidad:** 12 ejemplos nuevos, IDs 000041–000052.
**Idioma/variedad:** español general (`es` / `es-general`).
**Procedencia:** redacción original asistida por IA; sin material fuente externo declarado.

## Objetivo

Ampliar habilidades poco representadas o que requieren pruebas más explícitas después de V1 y V2. V3 es un lote independiente: no reemplaza ni modifica V1, V2 ni el borrador de revisiones V2.

## Cobertura prevista

| ID | Habilidad principal |
|---|---|
| 000041 | Resolver referencias a opciones mencionadas anteriormente |
| 000042 | Seguir varias restricciones y aplicar una revisión de estilo |
| 000043 | Detectar datos faltantes y pedir los necesarios sin inventarlos |
| 000044 | Incorporar una corrección del usuario y mantener datos aún no definidos |
| 000045 | Cambiar de tema conservando solo el contexto pertinente |
| 000046 | Explicar un concepto con analogía y después con definición técnica |
| 000047 | Reconocer incertidumbre y proponer verificación sin exigir datos privados |
| 000048 | Mantener varias restricciones y actualizar un plan |
| 000049 | Aclarar una instrucción ambigua antes de descartar contenido |
| 000050 | Dar una respuesta completa con cierre natural sin pregunta innecesaria |
| 000051 | Distinguir un resumen de un documento de una explicación general del tema |
| 000052 | Corregir una afirmación errónea y explicar la distinción con transparencia |

## Distribución estructural

Los diálogos tienen longitudes variables (4, 6 u 8 mensajes). Se evita que todos terminen con una pregunta y se incluyen cierres completos, aclaraciones y cambios de objetivo.

## Reglas de revisión

- Todos los registros permanecen con `quality.review_status=needs_revision`.
- Todos conservan `provenance.license_review=pending`.
- No cambiar estados automáticamente por superar un validador.
- No concatenar V3 con archivos de revisiones V2 que reutilizan IDs.
- No exportar ni entrenar hasta completar revisión editorial y de derechos por separado.
- Los ejemplos son sintéticos y no deben describirse como conversaciones humanas reales.

## Validación local

Desde la raíz del repositorio:

```bash
python - <<'PY'
from nova_g0.own_corpus import load_jsonl
from nova_g0.corpus_quality import evaluate_examples

path = "data/own_data/pilot/nova_es_general_pilot_v3_draft.jsonl"
loaded = load_jsonl(path)
print("Aceptados:", len(loaded["examples"]))
print("Rechazados:", len(loaded["rejected"]))
for item in loaded["rejected"]:
    print(item)

report = evaluate_examples(loaded["examples"])
print("Ejemplos evaluados:", report["examples_evaluated"])
print("Hallazgos:", report["findings_count"])
print(report["findings"])
PY
```

El resultado debe revisarse en Termux y compartirse antes de considerar validado el lote. La validación estructural y el evaluador heurístico no comprueban por sí solos factualidad, naturalidad, redundancia semántica, privacidad completa ni derechos comerciales.

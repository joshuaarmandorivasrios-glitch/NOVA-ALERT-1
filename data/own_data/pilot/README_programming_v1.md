# NOVA OWN DATA — piloto especializado de programación V1

**Estado:** borrador sintético para revisión; no aprobado para entrenamiento.  
**Archivo:** `nova_es_programming_pilot_v1_draft.jsonl`  
**Cantidad:** 6 diálogos originales.  
**Idioma:** español general.

## Objetivo

Probar por separado habilidades de asistencia de programación: generar código desde requisitos, depurar errores, diseñar pruebas, inspeccionar un repositorio antes de modificarlo, evitar inventar APIs dependientes de versión y revisar comandos potencialmente destructivos.

## Distribución

| ID | Habilidad principal |
|---|---|
| 000001 | Implementación desde una especificación y pruebas básicas |
| 000002 | Diagnóstico de error de índice y corrección |
| 000003 | Diseño de pruebas de límites y contrato de tipos |
| 000004 | Inspección del repositorio antes de proponer cambios |
| 000005 | Manejo de incertidumbre sobre APIs y versiones |
| 000006 | Seguridad al revisar comandos de borrado |

## Reglas de interpretación

- Los ejemplos son sintéticos y fueron redactados para NOVA; no son conversaciones reales ni evidencia de ejecución.
- Los fragmentos de código son originales y deliberadamente pequeños.
- Cuando una respuesta dice que no ejecutó las pruebas, esa limitación forma parte del comportamiento deseado: NOVA no debe inventar resultados.
- El lote no enseña a ejecutar código con permisos ilimitados. Debe favorecer inspección, cambios acotados y revisión previa.
- La categoría de programación no demuestra competencia real: se necesitarán pruebas de código ejecutables y repositorios de evaluación reservados.

## Procedencia y estado

Todos los registros usan `origin=original_authored`, `authoring_method=ai_assisted_original`, `source_material=none`, `synthetic=true`, `review_status=needs_revision` y `license_review=pending`. No se asigna licencia ni se afirma autorización comercial. No exportar ni entrenar con este lote hasta completar revisión editorial, de seguridad, procedencia y derechos.

## Validación local

Después de sincronizar la rama:

```bash
python - <<'PY'
from nova_g0.own_corpus import load_jsonl
from nova_g0.corpus_quality import evaluate_examples

path = "data/own_data/pilot/nova_es_programming_pilot_v1_draft.jsonl"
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

Esperado estructural: 6 aceptados y 0 rechazados. El evaluador conversacional es heurístico y no comprueba que el código compile, pase pruebas, sea seguro o sea correcto en todos los casos.

## Siguiente evaluación técnica

Crear un benchmark separado, no incluido en este JSONL, con:
1. Pruebas unitarias ocultas para funciones pequeñas.
2. Casos de depuración con reproducción mínima.
3. Revisión de diffs y preservación de comportamiento existente.
4. Verificación de dependencias y documentación por versión.
5. Pruebas de comandos seguros en un entorno temporal aislado.
6. Evaluación humana de explicaciones y reconocimiento de incertidumbre.

No usar estos seis ejemplos como test reservado: son candidatos de entrenamiento/revisión y podrían filtrarse a la evaluación si se reutilizan.

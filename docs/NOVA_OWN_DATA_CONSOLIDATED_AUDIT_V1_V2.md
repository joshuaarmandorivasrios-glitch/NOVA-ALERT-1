# NOVA OWN DATA — Auditoría consolidada de los pilotos v1 y v2

**Estado:** auditoría técnica y editorial preliminar; ningún registro está aprobado para entrenamiento.  
**Fecha de consolidación:** 2026-12-26.  
**Archivos originales:** `data/own_data/pilot/nova_es_general_pilot_v1.jsonl` y `data/own_data/pilot/nova_es_general_pilot_v2.jsonl`.  
**Herramientas:** `nova_g0.own_corpus.load_jsonl` y `nova_g0.corpus_quality.evaluate_examples`.

## 1. Alcance y reglas de interpretación

Esta auditoría reúne los resultados estructurales, las señales heurísticas y las decisiones editoriales preliminares documentadas para los dos lotes. No sustituye una revisión humana independiente, una evaluación por hablantes nativos, una comprobación factual exhaustiva ni una revisión jurídica de derechos y términos.

Se mantienen separadas tres decisiones:

- **Validación estructural:** el registro cumple el esquema y las reglas del cargador.
- **Revisión editorial:** el contenido puede conservarse como base o necesita cambios.
- **Revisión de derechos:** procedencia, licencias y términos aplicables deben revisarse por separado.

“Conservar como base” no significa “aprobado para entrenamiento”. Ningún resultado automático cambia estados de revisión.

## 2. Resultado estructural reportado

| Lote | Registros aceptados | Rechazados |
|---|---:|---:|
| Piloto v1 | 20 | 0 |
| Piloto v2 | 20 | 0 |
| **Total** | **40** | **0** |

Los 40 registros originales son sintéticos, redactados originalmente con asistencia de IA y declaran no utilizar material fuente externo. La aceptación estructural no demuestra exactitud, naturalidad ni autorización comercial.

## 3. Resultado del evaluador de calidad

La ejecución local reportada sobre los 40 registros originales produjo:

- Ejemplos evaluados: **40**
- Hallazgos: **1**
- Señales: `very_short_assistant_response: 1`
- Ejemplo señalado: `nova-esg-pilot-000039`

No se detectaron pares que superaran el umbral heurístico de duplicación cercana configurado por defecto (0.94), ni diálogos que terminaran con un mensaje del usuario sin respuesta.

### Revisión del hallazgo 000039

El diálogo original contiene:

1. Usuario: “¿Cuánto es 18 dividido entre 3?”
2. Asistente: “Es 5.”
3. Usuario: “Creo que te equivocaste.”
4. Asistente: reconoce el error y explica que el resultado correcto es 6.

En el archivo original v2, la primera respuesta no tiene `train_target:false`; por tanto, el codificador la considera objetivo por defecto. El hallazgo informativo es correcto para ese archivo: la respuesta es breve y, además, matemáticamente incorrecta.

Existe un archivo alternativo separado, `nova_es_general_pilot_v2_revisions_draft.jsonl`, que conserva “Es 5.” como contexto con `train_target:false` y mantiene la autocorrección como objetivo. La evaluación local reportada de esos cinco candidatos produjo **5 ejemplos, 0 hallazgos**. Ese resultado corresponde al borrador, no al original v2, y no aprueba el candidato automáticamente.

**Decisión:** preservar intacto el original; mantener 000039 marcado para revisión; validar el borrador y la máscara de entrenamiento antes de considerar cualquier incorporación futura.

## 4. Resumen editorial combinado

### Piloto v1

La auditoría individual marca como **conservar como base** los IDs:

`000001, 000005, 000006, 000008, 000010, 000011, 000013, 000014, 000019, 000020`.

Los demás diez registros (`000002–000004`, `000007`, `000009`, `000012`, `000015–000018`) requieren revisión o mejora editorial según las observaciones de `NOVA_OWN_DATA_PILOT_AUDIT_V1.md`.

Hallazgo transversal: los 20 ejemplos tienen exactamente cuatro mensajes. Los próximos lotes deben ampliar la variedad de longitudes, secuencias, cambios de objetivo y cierres.

### Piloto v2

**Conservar como base:** `000021–000025`, `000027–000029`, `000031–000032` y `000035–000038`, además de `000040`.

**Necesitan revisión:** `000026`, `000030`, `000033`, `000034` y `000039`.

El lote v2 mejora la variedad estructural: incluye diálogos de 2, 4, 6 y 8 mensajes. Persisten oportunidades de diversificar cierres y habilidades.

### Balance editorial preliminar

| Clasificación preliminar | Cantidad |
|---|---:|
| Conservar como base en v1 | 10 |
| Necesitan revisión en v1 | 10 |
| Conservar como base en v2 | 15 |
| Necesitan revisión en v2 | 5 |
| **Conservar como base (total)** | **25** |
| **Necesitan revisión (total)** | **15** |
| Aprobados para entrenamiento | **0** |

Estas cantidades resumen las auditorías editoriales existentes; no son decisiones nuevas ni aprobaciones.

## 5. Solapamientos temáticos entre lotes

Las auditorías individuales identifican temas que aparecen en ambos lotes: planificación, preferencias de formato, aclaración de peticiones, incertidumbre, adaptación de registro, explicaciones conceptuales y seguimiento de restricciones.

El evaluador no encontró duplicados cercanos por encima de 0.94. Esto no descarta redundancia semántica: dos diálogos pueden enseñar la misma habilidad con palabras diferentes. Los siguientes lotes deben ampliar habilidades y contextos, no limitarse a cambiar nombres o vocabulario de escenarios existentes.

## 6. Estado de los borradores de revisión v2

El archivo `nova_es_general_pilot_v2_revisions_draft.jsonl` contiene cinco alternativas para los IDs `000026`, `000030`, `000033`, `000034` y `000039`.

Reglas obligatorias:

- No concatenar el borrador con el original v2: los IDs repetidos identifican versiones alternativas.
- No reemplazar ni borrar los originales.
- Mantener `quality.review_status=needs_revision` hasta que una persona revise y decida cada candidato.
- Mantener `provenance.license_review=pending`; una revisión editorial no resuelve los derechos.
- No exportar ni entrenar con estos candidatos todavía.

## 7. Próximas acciones

1. Revisar individualmente los 15 registros marcados para revisión y decidir qué correcciones son necesarias.
2. Revisar los cinco candidatos alternativos v2, especialmente la alineación de objetivos en 000039.
3. Añadir pruebas específicas que confirmen que la respuesta incorrecta de 000039 queda en contexto, pero fuera de la pérdida, cuando se use el borrador.
4. Ampliar el evaluador en una versión futura con controles adicionales; no interpretar la ausencia de señales como garantía de calidad.
5. Diseñar V3 con habilidades menos representadas, cierres variados, referencias a turnos anteriores y cambios de intención.
6. Mantener la revisión de procedencia, privacidad, licencias y términos separada de la revisión lingüística.
7. No conectar estos pilotos al entrenamiento ni a una exportación comercial hasta completar las aprobaciones correspondientes.

## 8. Límites conocidos

El evaluador v1 es heurístico. No verifica hechos, no detecta contradicciones semánticas, no mide cobertura lingüística y no determina si dos ejemplos son equivalentes en intención. Las señales requieren revisión humana y pueden producir falsos positivos o pasar por alto problemas.

Los 40 registros son un piloto de curación y validación del flujo de trabajo; no son un corpus suficiente para preentrenar un LLM general ni demuestran que NOVA haya aprendido español.

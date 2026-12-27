# NOVA OWN DATA — Revisión preliminar del piloto v3

**Estado:** borrador creado; pendiente de validación local y revisión editorial.
**Archivo:** `data/own_data/pilot/nova_es_general_pilot_v3_draft.jsonl`
**IDs:** 000041–000052.
**Comparación:** V1 (000001–000020), V2 (000021–000040) y borrador de revisiones V2 (IDs repetidos deliberadamente).

## Alcance

V3 amplía habilidades conversacionales concretas: referencias, restricciones compuestas, datos faltantes, correcciones del usuario, cambio de tema, explicaciones adaptativas, incertidumbre, aclaración antes de acciones ambiguas y cierres completos. No es un corpus de programación ni de modelado 3D; esos dominios tendrán lotes y benchmarks especializados separados.

## Revisión por habilidad

| ID | Habilidad | Comprobación editorial pendiente |
|---|---|---|
| 000041 | Referencias a opciones previas | Confirmar que “el segundo” se resuelve sin ambigüedad y no se confunde con otra entidad. |
| 000042 | Restricciones múltiples | Verificar que el anuncio tiene exactamente dos oraciones y no inventa características. |
| 000043 | Datos faltantes | Comprobar que el asistente no calcula sin consumo, precio y días de uso. |
| 000044 | Corrección del usuario | Confirmar que miércoles reemplaza martes y que la plataforma no se inventa. |
| 000045 | Cambio de tema | Comprobar que se conserva el tono útil y se descarta la preferencia irrelevante de matemáticas. |
| 000046 | Explicación adaptativa | Revisar precisión técnica de la analogía y de la definición según el lenguaje de programación. |
| 000047 | Incertidumbre | Verificar que no afirma conocer el horario ni solicita dirección exacta innecesaria. |
| 000048 | Restricciones acumuladas | Confirmar jueves libre, máximo de dos horas y descansos incluidos. |
| 000049 | Aclaración antes de actuar | Comprobar que el asistente no interpreta “borra” de forma destructiva sin confirmar el alcance. |
| 000050 | Cierre natural | Confirmar que la explicación distingue proyecto editable y formato exportado sin universalizar formatos. |
| 000051 | Ausencia de fuente | Confirmar que no presenta conocimiento general como resumen del documento no proporcionado. |
| 000052 | Corrección y precisión | Revisar el cálculo y que la respuesta corrija sin atribuir al usuario una afirmación no dicha. |

## Estado y uso

- 12 registros redactados como datos sintéticos originales asistidos por IA.
- Todos están marcados `needs_revision`; ninguno está aprobado.
- Todos tienen `license_review=pending`; la procedencia sintética no equivale a una autorización legal automática.
- V3 no modifica los archivos V1/V2 ni los borradores V2.
- No exportar ni entrenar con V3 en esta etapa.

## Puerta de validación

1. Ejecutar `load_jsonl` y confirmar 12 aceptados y 0 rechazados.
2. Ejecutar `evaluate_examples` y revisar cada hallazgo; cero hallazgos automáticos no significa calidad aprobada.
3. Leer manualmente cada diálogo, especialmente precisión, consistencia de restricciones y referencias.
4. Comparar contra V1/V2 para detectar redundancia temática o de estructura.
5. Revisar privacidad y derechos; mantener ambos estados pendientes hasta que corresponda.
6. Registrar correcciones en una versión de revisión separada, nunca sobre el borrador original.

## Límites

El evaluador actual detecta algunas señales estructurales y similitud textual, pero no comprende plenamente el significado. No certifica factualidad, naturalidad, variedad humana ni licencias. Doce ejemplos sirven para ampliar el piloto y probar el flujo editorial; no constituyen datos suficientes para preentrenar un LLM.

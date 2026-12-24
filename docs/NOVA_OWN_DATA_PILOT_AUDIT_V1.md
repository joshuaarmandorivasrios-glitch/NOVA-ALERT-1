# NOVA OWN DATA — Auditoría del piloto v1

**Estado:** auditoría inicial; ningún ejemplo aprobado para entrenamiento.  
**Archivo auditado:** `data/own_data/pilot/nova_es_general_pilot_v1.jsonl`  
**Alcance:** revisión editorial preliminar del contenido y de la variedad conversacional. No es una evaluación humana independiente ni una revisión legal de licencias.

## Resultado estructural

La validación local reportada para este archivo fue: **20 aceptados, 0 rechazados**. Esto confirma que los registros cumplen las reglas implementadas por `nova_g0.own_corpus.load_jsonl`; no demuestra por sí solo calidad lingüística, factualidad ni autorización de uso comercial.

Los 20 ejemplos son sintéticos, usan español general, declaran `source_material: none` y conservan `review_status: pending` y `license_review: pending`. Esos estados deben mantenerse hasta completar las revisiones correspondientes.

## Hallazgo transversal prioritario

Los 20 ejemplos contienen exactamente cuatro mensajes (dos turnos de usuario y dos respuestas). Esta uniformidad reduce la diversidad de patrones conversacionales. Los siguientes lotes deben incluir longitudes variables, por ejemplo 2, 3, 5, 6, 8 y más mensajes; aclaraciones encadenadas; cambios de objetivo; referencias a información previa; respuestas breves y extensas; y cierres naturales. No se debe aumentar la cantidad sacrificando calidad.

## Revisión preliminar por ejemplo

| ID | Decisión preliminar | Observación y mejora propuesta |
|---|---|---|
| 000001 | Conservar como base | Planificación clara. Añadir una pregunta sobre días/tiempo disponible antes de proponer una distribución concreta. |
| 000002 | Revisar | Diagnóstico razonable, pero puede enseñar comprobaciones seguras y ordenadas (estado del router, un dispositivo por cable si existe, incidencia del proveedor) sin afirmar una causa. |
| 000003 | Revisar | Receta plausible. Aclarar que el arroz debe estar cocido previamente y evitar instrucciones ambiguas sobre el manejo del huevo. |
| 000004 | Revisar | Explicación introductoria válida, pero simplifica las mareas. Explicar que la atracción gravitatoria de la Luna y el Sol contribuye a ellas. |
| 000005 | Conservar como base | Buen uso de una preferencia de formato y solicitud del texto fuente para no inventar el resumen. |
| 000006 | Conservar como base | Corrige explícitamente el día y la hora y solicita el dato que falta. |
| 000007 | Revisar | Lista útil, pero “tamaños permitidos” depende del transporte y destino. Evitar presentarlo como regla universal. |
| 000008 | Conservar como base | Mantiene la preferencia de practicar inglés con explicaciones en español. |
| 000009 | Revisar | Buen reconocimiento de prioridades en tensión. Podría comparar criterios sin decidir antes de conocer modelos y autonomía real. |
| 000010 | Conservar como base | Aclara una petición ambigua antes de concretar el tipo de resultado. |
| 000011 | Conservar como base | No inventa el pronóstico y pide ubicación. Debe distinguir entre no tener el dato y poder consultarlo con una herramienta disponible. |
| 000012 | Revisar | La explicación de marchas es muy general; matizar que la relación de transmisión depende de los piñones/platos y del terreno. |
| 000013 | Conservar como base | Mantiene la ficción claramente etiquetada y evita presentar invenciones como hechos. |
| 000014 | Conservar como base | Combina apoyo respetuoso con un ejemplo matemático correcto y paso a paso. |
| 000015 | Revisar | La segunda reformulación puede sonar demasiado ceremoniosa. Añadir una alternativa amable y natural en español cotidiano. |
| 000016 | Revisar | La explicación es correcta para “porque” y “por qué”, pero conviene indicar que existen también “porqué” y “por que” sin sobrecargar este ejemplo. |
| 000017 | Revisar | Respuesta correcta pero demasiado genérica. Puede mencionar disponibilidad limitada, ecosistemas y necesidades humanas con lenguaje sencillo. |
| 000018 | Revisar | Distinción útil, aunque el ejemplo debe mostrar con claridad que eficacia se refiere al resultado y eficiencia al uso de recursos. |
| 000019 | Conservar como base | No inventa una cifra y pide datos relevantes. Podría solicitar área, ubicación, alcance y nivel de acabados en etapas. |
| 000020 | Conservar como base | Detecta la contradicción y pide al usuario elegir, en vez de fingir que puede cumplir ambas cantidades. |

## Acciones para el siguiente lote

1. Mantener estos 20 registros sin cambiar sus estados de revisión por ahora.
2. Preparar correcciones editoriales propuestas y registrar cada cambio.
3. Crear ejemplos nuevos con longitudes y estructuras variadas; evitar que todos terminen en una pregunta.
4. Incorporar más casos de seguimiento real: el usuario añade un dato, corrige uno anterior, cambia de idea o retoma una preferencia.
5. Incorporar diversidad de tono y propósito en español general, sin introducir todavía regionalismos hondureños como si fueran universales.
6. Revisar factualidad, naturalidad, duplicación y privacidad antes de cambiar cualquier estado.
7. Mantener separada la evaluación reservada de los ejemplos destinados a entrenamiento.
8. No exportar ni entrenar mientras los estados editoriales y de derechos sigan pendientes.

## Límite de esta auditoría

Esta revisión es una primera lectura asistida del contenido. No certifica licencias, derechos de autor, calidad por hablantes nativos ni capacidad conversacional del modelo. Un piloto de 20 ejemplos sirve para probar el proceso de creación y revisión; no es suficiente para preentrenar un LLM general.

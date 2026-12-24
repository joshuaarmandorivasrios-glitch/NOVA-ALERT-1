# NOVA OWN DATA — Auditoría editorial del piloto v2

**Estado:** auditoría editorial preliminar; ningún ejemplo aprobado para entrenamiento.  
**Archivo auditado:** `data/own_data/pilot/nova_es_general_pilot_v2.jsonl`  
**Comparación:** piloto v1 (IDs 000001–000020) y v2 (IDs 000021–000040).  
**Alcance:** calidad conversacional, seguimiento de contexto, claridad, factualidad básica, consistencia de instrucciones y preparación para entrenamiento. No es una evaluación humana independiente ni una revisión legal.

## Resultado de validación

La validación local reportada para v2 fue **20 aceptados, 0 rechazados** mediante `nova_g0.own_corpus.load_jsonl`. Esto confirma el cumplimiento de las reglas implementadas por el validador, no la calidad editorial ni la autorización comercial.

Los 20 registros siguen con `review_status=pending` y `license_review=pending`. No exportar ni entrenar con ellos hasta completar las revisiones.

## Decisiones editoriales preliminares

| ID | Decisión | Observación y acción propuesta |
|---|---|---|
| 000021 | Conservar como base | Planificación con aclaración de tiempo disponible y ajuste al descubrir que el tema ya está elegido. Buen ejemplo de actualización del plan sin reiniciar. |
| 000022 | Conservar como base; mejora opcional | El diagnóstico avanza de forma razonable y descubre una segunda conexión Bluetooth. No afirmar que todos los audífonos administran conexiones múltiples igual; mantener el lenguaje tentativo y comprobar compatibilidad del dispositivo. |
| 000023 | Conservar como base | La recomendación se adapta al objetivo web y no presenta Python como requisito. |
| 000024 | Conservar como base | Explicación clara de almacenamiento en la nube y distinción importante entre sincronización y respaldo. |
| 000025 | Conservar como base | Muestra una preferencia de formato y su aplicación posterior. Evitar que “desde ahora” implique memoria permanente fuera de la conversación. |
| 000026 | Necesita revisión | La solicitud queda sin el artefacto solicitado. Tras confirmar tono formal, fecha del viernes y ausencia de motivo, el asistente debería redactar directamente un mensaje breve con esos datos, sin inventar una razón. |
| 000027 | Conservar como base | Sigue restricciones de alimentación y tiempo, y adapta la sugerencia al ingrediente que falta. Mantener alternativas condicionales como “si lo consumes”. |
| 000028 | Conservar como base | Retoma una tarea y reconoce lo ya completado; buen patrón de continuidad. |
| 000029 | Conservar como base | Petición ambigua sin contexto suficiente; solicita el texto antes de modificarlo. |
| 000030 | Necesita revisión | “El sábado a las diez” no especifica mañana o noche. Preguntar antes de fijar la hora o conservarla como “10:00” solo si el usuario confirma el formato deseado. |
| 000031 | Conservar como base | Rechazo claro a acceso no autorizado y alternativa legítima. |
| 000032 | Conservar como base; mejora opcional | No inventa un precio. Puede orientar a revisar Ajustes > Acerca del teléfono, aclarando que el nombre exacto de los menús varía según fabricante y versión. |
| 000033 | Necesita revisión | Resuelve la prioridad entre brevedad y cobertura, pero todavía falta el tema o texto que debe resumirse. Después de acordar priorizar los diez apartados, debe pedir el material fuente. |
| 000034 | Necesita revisión | La respuesta introduce “hoy” como fecha límite aunque el usuario solo mencionó que existe una fecha límite. Debe pedir la fecha o redactar sin inventarla: “antes de la fecha de entrega”. |
| 000035 | Conservar como base | Explicación correcta y útil de “a ver” frente a “haber”. La afirmación se limita a la expresión concreta. |
| 000036 | Conservar como base | Explica RAM y almacenamiento con analogía y corrige una inferencia común sin exagerar. |
| 000037 | Conservar como base | Secuencia didáctica progresiva y matemáticamente correcta. |
| 000038 | Conservar como base | Detecta información faltante y propone empezar por prioridades cuando no hay presupuesto definido. |
| 000039 | Necesita revisión prioritaria | El primer mensaje del asistente contiene una respuesta matemática falsa (“5”) antes de corregirse. No debe tratarse como respuesta objetivo correcta. Si se conserva para enseñar autocorrección, el pipeline de entrenamiento debe poder enmascarar o excluir esa respuesta errónea de la pérdida; si no puede, reescribir el ejemplo para que la equivocación aparezca como una afirmación del usuario o en una anotación no objetivo, seguida de la corrección correcta. |
| 000040 | Conservar como base; revisión de seguridad | La recomendación general es prudente. Especificar que se debe desconectar el teclado externo o apagar el equipo antes de limpiar; no aplicar líquidos directamente y seguir las instrucciones del fabricante. En un portátil, evitar sugerir desconectar componentes internos. |

## Hallazgos al comparar v1 y v2

1. **La variedad de longitud mejoró.** V1 contiene cuatro mensajes en cada ejemplo. V2 incorpora ejemplos de 2, 4, 6 y 8 mensajes. Es un avance estructural, aunque la mayoría sigue agrupada en cuatro o seis mensajes.
2. **Hay solapamientos temáticos, no duplicados exactos.** Planificación (000001/000021), preferencias de formato (000005/000025), aclaración de peticiones (000010/000029), incertidumbre (000011/000032), adaptación de registro (000015/000034), explicaciones conceptuales (000004/000024) y restricciones (000007/000027) aparecen en ambos lotes. Se pueden conservar si cada pareja enseña una habilidad distinta; los lotes siguientes deben ampliar otras capacidades.
3. **Falta variedad de cierres.** Muchos diálogos terminan con una pregunta o una instrucción. Incorporar cierres naturales, respuestas completas sin pregunta, confirmaciones y cambios de tema.
4. **Los ejemplos deben incluir artefactos completos cuando la tarea los pide.** El caso 000026 ilustra una interacción que pregunta y confirma, pero no entrega el mensaje solicitado.
5. **La corrección de errores requiere diseño de objetivos.** No basta con que un diálogo completo sea válido como JSONL: hay que decidir qué tokens del asistente se consideran objetivos de aprendizaje. El ejemplo 000039 es una prueba de esta necesidad.

## Resumen de decisiones

- **Conservar como base:** 000021–000025, 000027–000029, 000031–000032, 000035–000038 y 000040.
- **Necesita revisión:** 000026, 000030, 000033, 000034 y 000039.
- **Aprobados para entrenamiento:** ninguno.
- **Revisión de derechos completada:** ninguna.

“Conservar como base” no equivale a aprobar para entrenamiento; significa que el contenido puede mantenerse como punto de partida editorial.

## Acciones antes de V3

1. Preparar correcciones explícitas para los cinco ejemplos marcados como `needs_revision`, conservando el original y registrando la versión corregida.
2. Definir si el formato de entrenamiento permite enmascarar respuestas erróneas o segmentos no objetivo; probarlo con 000039 antes de incorporar casos de autocorrección.
3. Comparar v1 y v2 por habilidad, no solo por etiquetas, y evitar añadir más ejemplos casi equivalentes.
4. Añadir variedad de cierres, cambios de objetivo, seguimiento de varios datos y respuestas completas.
5. Revisar privacidad, naturalidad, factualidad y derechos antes de cambiar cualquier estado a aprobado o cleared.
6. Mantener el corpus propio separado del pipeline de fuentes externas hasta diseñar una integración explícita y auditable.

## Límites

Esta es una auditoría editorial asistida, no una certificación legal, una evaluación por hablantes nativos ni una prueba de capacidad del modelo. Los 40 ejemplos sirven para probar el proceso de curación; no constituyen un corpus suficiente para preentrenar un LLM general.

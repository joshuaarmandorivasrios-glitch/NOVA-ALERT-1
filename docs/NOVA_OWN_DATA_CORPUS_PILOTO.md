# NOVA OWN DATA — especificación del corpus piloto

**Estado:** diseño aprobado para prototipo; no autoriza entrenamiento.
**Rama de trabajo:** `feat/nova-professional-experience`
**Alcance lingüístico:** español general.
**Tipo de datos:** ejemplos originales redactados para NOVA; no son conversaciones humanas reales.

## 1. Objetivo

Construir un primer lote pequeño, inspeccionable y reproducible de ejemplos lingüísticos originales. El piloto sirve para validar el esquema, la diversidad, la calidad editorial y los controles de integridad. No se presenta como corpus suficiente para preentrenar un LLM general.

## 2. Colecciones

- `nova_dialogues`: conversaciones de varios turnos con continuidad.
- `nova_context`: referencias a información previa, correcciones y resolución de referencias.
- `nova_intent`: solicitudes, preguntas, aclaraciones, rechazo, incertidumbre y cambio de objetivo.
- `nova_language`: gramática, vocabulario, reformulación, explicación y distintos registros del español general.
- `nova_quality`: ejemplos negativos controlados para detectar contradicciones, ambigüedad, repetición y respuestas no sustentadas. No mezclar automáticamente estos ejemplos con el entrenamiento generativo.

## 3. Formato JSONL del ejemplo

Cada línea representa una unidad independiente:

```json
{
  "example_id": "nova-esg-pilot-000001",
  "collection": "nova_dialogues",
  "language": "es",
  "variety": "es-general",
  "task": "multi_turn_conversation",
  "messages": [
    {"role": "user", "content": "Estoy organizando un viaje y no sé qué debo preparar."},
    {"role": "assistant", "content": "Podemos empezar por lo esencial: destino, fechas, presupuesto y documentos necesarios."}
  ],
  "context": {
    "scenario_id": "travel_planning_001",
    "turn_count": 2
  },
  "quality": {
    "review_status": "pending",
    "synthetic": true
  },
  "provenance": {
    "origin": "original_authored",
    "authoring_method": "human_and_ai_coauthored",
    "source_material": "none",
    "created_for": "NOVA",
    "license_review": "pending"
  }
}
```

El ejemplo es ilustrativo del formato, no un registro aprobado para entrenamiento. La revisión de derechos y términos aplicables debe completarse antes de declarar una licencia o redistribuir el contenido.

## 4. Reglas de autoría y procedencia

- No copiar conversaciones, respuestas, artículos ni fragmentos de datasets ajenos.
- No usar chats privados, datos de usuarios, credenciales ni información personal real.
- Registrar que cada ejemplo es sintético/original; nunca etiquetarlo como conversación humana real.
- Guardar versión del esquema, fecha, identificador del escenario y método de autoría.
- No asignar automáticamente CC0, dominio público u otra licencia. La licencia y los derechos de salida deben revisarse antes de publicar o redistribuir.
- Si una fuente externa inspira un escenario, no copiar su expresión; registrar la referencia y revisar si realmente se incorporó material protegido.
- Mantener los ejemplos de evaluación reservados en un conjunto distinto y no incluirlos en entrenamiento.

## 5. Diseño del piloto

Primera entrega objetivo: 100 ejemplos revisados, no generados en masa.

Distribución inicial orientativa:
- 30 conversaciones de 3 a 6 turnos.
- 20 ejemplos de continuidad y referencias al contexto.
- 20 ejemplos de intención y aclaración.
- 20 ejemplos de español general: explicar, resumir, reformular y responder.
- 10 ejemplos de calidad: detectar ambigüedad, contradicción o falta de información.

Las categorías pueden solaparse mediante etiquetas, pero cada ejemplo tendrá una categoría primaria. La diversidad se medirá por escenarios, estructuras y objetivos comunicativos, no solo por cambiar nombres o sustantivos.

## 6. Revisión de calidad

Cada ejemplo se revisará con estos criterios:
1. Español natural y comprensible.
2. Coherencia entre todos los turnos.
3. Respuesta pertinente a la intención del usuario.
4. Ausencia de hechos inventados presentados como ciertos.
5. Sin datos personales ni contenido copiado.
6. Variación real respecto de otros ejemplos.
7. Etiquetas correctas y consistentes.

Estados permitidos: `pending`, `approved`, `rejected`, `needs_revision`. Solo `approved` puede exportarse a un lote de entrenamiento.

## 7. Controles antes de escalar

- Validar JSONL y esquema.
- Detectar duplicados exactos y similitud alta.
- Revisar balance por colección, tarea y longitud.
- Mantener train/validation/test separados por escenario o familia de escenarios, no por mensajes individuales.
- Reservar un conjunto de evaluación creado aparte.
- Publicar un informe de calidad y procedencia sin exponer datos sensibles.
- No iniciar G3 hasta que el corpus sea suficiente, legalmente revisado y la evaluación independiente esté lista.

## 8. Próximo trabajo técnico

1. Añadir al pipeline un método de procedencia específico para datos originales sintéticos, sin fingir que proceden de un dataset público.
2. Definir un validador para este esquema JSONL.
3. Crear el lote piloto de 100 ejemplos.
4. Ejecutar auditorías de estructura, duplicación, diversidad y revisión humana.
5. Decidir si el formato puede adaptarse al pipeline de entrenamiento o si necesita un exportador SFT separado.

**Límite:** 100 ejemplos permiten probar el proceso y detectar defectos; no equivalen a un corpus de preentrenamiento ni demuestran capacidad conversacional del modelo.

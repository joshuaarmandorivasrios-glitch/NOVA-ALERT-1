# NOVA OWN DATA — piloto de español general v1

**Estado:** lote inicial creado; revisión pendiente; no autorizado para entrenamiento.
**Cantidad:** 20 ejemplos originales sintéticos.
**Idioma/variedad:** español general (es / es-general).
**Formato:** JSONL, un ejemplo por línea.

## Distribución

- 4 nova_dialogues: conversaciones de varios turnos.
- 5 nova_context: continuidad, correcciones y restricciones.
- 5 nova_intent: aclaraciones, incertidumbre, cambio de objetivo y apoyo.
- 4 nova_language: reformulación, gramática, resumen y vocabulario.
- 2 nova_quality: detección de información insuficiente y contradicciones.

## Procedencia y límites

Los ejemplos fueron redactados originalmente con asistencia de IA para NOVA. Son datos sintéticos; no representan conversaciones reales ni se presentan como datos humanos. No se incorporó material de fuentes externas en estos registros.

Todos los ejemplos tienen quality.review_status = pending y provenance.license_review = pending. Por tanto, el exportador no debe incluirlos en un conjunto listo para entrenamiento. La revisión editorial y la revisión de derechos/términos aplicables siguen pendientes; no se asigna ninguna licencia ni se afirma autorización comercial.

Este lote prueba el formato y el flujo de revisión. Veinte ejemplos no constituyen un corpus suficiente para preentrenar un LLM general ni demuestran que NOVA haya aprendido a conversar.

## Revisión siguiente

1. Validar JSONL, esquema, IDs y duplicados.
2. Revisar naturalidad, coherencia, precisión y diversidad de cada ejemplo.
3. Marcar correcciones necesarias antes de cualquier aprobación.
4. Mantener separados los ejemplos reservados para evaluación.
5. No conectar el lote al entrenamiento hasta completar las revisiones y decidir el formato de exportación.

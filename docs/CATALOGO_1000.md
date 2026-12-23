# Catálogo inicial de 1.000 ejemplos

Archivo: `datasets/alert1_intent_catalog_v1.json`

- Idioma: español.
- 50 intenciones existentes.
- 20 frases por intención.
- 1.000 ejemplos en total.
- Todos están marcados `split: train`.
- Ningún ejemplo comparte su forma normalizada con los conjuntos reservados conocidos al crear esta versión.
- Las frases se generaron como paráfrasis sintéticas y se etiquetaron por intención.

Este conjunto sirve como primer aumento de cobertura. No es un corpus de respuestas ni un conjunto de hechos. Las frases de una misma intención comparten tema y algunas estructuras de pregunta; se requiere evaluar confusiones entre clases y agregar ejemplos humanos reales antes de tratarlo como dataset definitivo.

No usar validación ni prueba para ampliar el entrenamiento. Crear nuevas particiones independientes para evaluar generalización después de ajustar el modelo.

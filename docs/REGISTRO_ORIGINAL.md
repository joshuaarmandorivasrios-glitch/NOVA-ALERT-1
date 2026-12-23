# Nova · Alert 1: registro de cambios

## Cambios
- 570 variaciones (57 intenciones x 10): 456 para entrenar, 57 de validación, 57 de prueba (variaciones.txt).
- Normalización de ortografía juvenil igual en Python y en la página (elegida por validación).
- Frases reservadas excluidas del entrenamiento (pruebas_reservadas.json).

## Errores encontrados
- La nota de 57% era de un modelo distinto del publicado. Corregido: validación y prueba se miden en el publicado.
- Preguntas como «quién descubrió América» se rechazaban aunque la red las reconocía. Corregido.

## Parámetros
337.017 antes y 337.017 ahora. Arquitectura sin cambios.

## Resultados (red / sistema)
- Prueba nueva, 57: antes 34 / 28; ahora 30 / 27.
- Validación, 57: antes 32 / 29; ahora 32 / 30.
- Examen 58, modelo sin esas frases: antes 33; ahora 44 (sistema 39). El modelo publicado sí las usa para entrenar.
- Diccionario: 26 de 34.
Las frases de prueba las escribió Claude, igual que las de entrenamiento: la nota puede ser optimista.

## Respaldo
respaldo_v3.zip y modelo_anterior.html. Pesos nuevos dentro de astro.html (const M).

## Decisión final
El modelo nuevo no superó al anterior en la prueba nueva. Se publica publicado.html: pesos anteriores + arreglo de preguntas de historia. El modelo nuevo queda en astro.html, como experimento.

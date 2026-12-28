# NOVA G0.7 — regularización y parada temprana

**Estado:** experimento diagnóstico; requiere ejecución local en Termux y CI.

## Pregunta

G0.6 mostró que más actualizaciones pueden reducir la pérdida de entrenamiento mientras la evaluación empeora. G0.7 comprueba si la regularización y la selección del mejor punto de entrenamiento reducen ese sobreajuste.

## Cuatro condiciones

- `baseline`: objetivo contextual de G0.6, sin regularización y con todas las épocas.
- `early_stopping`: detiene al dejar de mejorar la pérdida de validación y restaura los mejores pesos.
- `weight_decay`: entrenamiento completo con decay desacoplado sobre embeddings y matrices de pesos.
- `early_stopping_weight_decay`: combina ambas técnicas.

El decay no se aplica a bias ni a parámetros de LayerNorm. No se modifica la arquitectura ni los pesos predeterminados de producción.

## Separación de datos

Para cada regla conocida (excepto la reservada), los inicios 0–5 forman entrenamiento y 6–7 validación interna. La validación comprueba transferencia a inicios no usados para entrenar, pero las reglas sí son conocidas. No se presenta como prueba de regla nueva.

Cada incremento modular del 1 al 7 se reserva completo por turno para evaluación final. El conjunto reservado no interviene en la parada temprana ni en la selección de pesos. Se audita que no haya transiciones dirigidas compartidas entre entrenamiento y regla reservada.

## Ejecución en Termux

    python -m unittest tests.test_nova_g0_7_regularization -v
    python scripts/run_nova_g0_7_regularization.py
    python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v

Prueba rápida:

    python scripts/run_nova_g0_7_regularization.py --seeds 11 --epochs 2 --patience 1

## Interpretación

Comparar pérdida de validación, exactitud en regla reservada, variación entre semillas y número de actualizaciones. Si la regularización mejora validación pero no held-out, la generalización de reglas sigue sin resolverse.

**Límite:** secuencias modulares sintéticas; no miden comprensión del español, diálogo ni razonamiento general. No se entrenan datos de conversación ni se promueve ningún checkpoint.


## Resultado validado — 2026-12-28

**Validación local del usuario en Termux:**
- 5/5 pruebas específicas de G0.7 aprobadas.
- Experimento completo ejecutado con 3 semillas, 7 reglas reservadas y 4 condiciones.
- Suite G0 completa: **261 pruebas aprobadas** (10.476 s).

**GitHub Actions:** los tres workflows del commit quedaron en `success`:
- Pruebas de Nova G0 (run #165).
- Pruebas automáticas de Alert 1 (run #493).
- Evaluación independiente de Alert 1 (run #484).

**Lectura de resultados:** el promedio de exactitud held-out por regla fue aproximadamente 8.57% para baseline, 8.45% para early stopping, 7.26% para weight decay y 9.17% para la combinación. La combinación fue la mejor de las cuatro, pero la mejora es pequeña y no consistente por regla; la regla 4 permaneció en 0% en todas las condiciones. La regularización no resuelve la transferencia a reglas no vistas.

La exactitud de entrenamiento siguió siendo imperfecta (aprox. 44.6–88.3% por fila), por lo que todavía hay una mezcla de ajuste incompleto y dificultad de generalización. No aumentar parámetros ni pasos a ciegas.

**Conclusión:** G0.7 queda validado como diagnóstico, no como mejora de modelo. No cambia arquitectura ni pesos de producción. El benchmark es sintético y no mide español, diálogo ni razonamiento general.

**Siguiente bloque G0.8:** diagnóstico de capacidad y representación. Separar tres preguntas con controles comparables: (1) si el modelo puede memorizar un conjunto pequeño cuando entrenamiento y evaluación comparten ejemplos; (2) si puede transferir a inicios no vistos cuando la regla sí se conoce; y (3) cuánto cae al reservar una regla completa. Añadir exactitud de validación explícita, baselines algorítmicos/oráculo y métricas por semilla. Mantener los splits sin solapamiento, el modelo experimental pequeño y los datos sintéticos etiquetados como tales. Solo después decidir si el cuello de botella es optimización, representación o estructura de la tarea.

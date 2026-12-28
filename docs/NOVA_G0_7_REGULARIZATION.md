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

# NOVA G0.12 — Auditoría causal por intervenciones

## Propósito

G0.12 toma el mismo entorno modular sintético de G0.11 y deja de limitarse a observar métricas: interviene componentes de un modelo ya entrenado para estimar qué partes son necesarias para el rendimiento observado. No cambia el Transformer, el corpus, los pesos predeterminados ni el modelo estable.

## Diseño

- Mismas particiones de G0.11: reglas elementales e inicios separados para entrenamiento y validación; pares ordenados de reglas reservados para composición.
- Mismo presupuesto por condición: 8 épocas, 42 secuencias de entrenamiento por época y semillas 11, 29 y 41.
- Dos tamaños exploratorios: d_model 8 y 16.
- Referencia base: precisión teacher-forced de train, validation y composición.
- En composición se excluye el primer token generado bajo la segunda regla: antes de observarlo, esa regla es matemáticamente inidentificable. La evaluación empieza en el siguiente token, usando ese primer token observado como contexto.
- Intervención de posición: copia del modelo con embeddings posicionales puestos a cero.
- Intervención de atención: copia con la proyección de salida de atención anulada.
- Intervención de MLP: copia con la proyección de salida de la MLP anulada.
- Intervención de contexto: comparar predicción composicional usando el prefijo causal completo frente a una ventana de los últimos dos tokens.
- Control algorítmico: predictor-oráculo explícito de las reglas del fixture. Debe obtener 100%; comprueba que el banco y el evaluador permiten resolver la tarea, no que el Transformer deba conocer el oráculo.

Cada intervención se aplica sobre una copia profunda del modelo entrenado. Los pesos originales no se alteran. Se registran métricas por semilla, tamaños, presupuesto, huellas de particiones y tiempos.

## Cómo interpretar

- Si anular un componente reduce consistentemente composición, ese componente contribuye causalmente al resultado de este fixture. No demuestra que sea suficiente ni que sea la única causa.
- Si anularlo no cambia el resultado, puede que el componente no se esté usando, que exista redundancia o que el rendimiento ya esté cerca del azar.
- Si la ventana de dos tokens cae frente al prefijo completo, el modelo usa información anterior al par local o depende de la posición absoluta. No identifica por sí sola cuál mecanismo explica la diferencia.
- Si la ventana corta mejora, el prefijo largo puede estar introduciendo interferencia o una dependencia posicional perjudicial.
- Una versión anterior del evaluador incluía el primer token posterior al cambio de regla, que no puede predecirse sin conocer la segunda regla. El oráculo anterior reutilizaba ese token para inferir la regla y puntuarlo, por lo que su 100% no era una prueba válida. La corrección excluye ese objetivo no identificable tanto del modelo como del oráculo; los resultados anteriores deben considerarse reemplazados.
- Las ablaciones de salida no son una cirugía perfecta: anular una rama residual puede cambiar la distribución interna. Los resultados son diagnósticos, no una prueba formal de causalidad fuera de este entorno.
- El oráculo solo usa el primer token de la segunda regla como contexto observado para predecir los tokens posteriores. No puntúa ese token porque todavía no puede inferirse antes de verlo.
- El oráculo es un control algorítmico diseñado a partir de las reglas conocidas; no es un competidor neuronal ni una medida de comprensión lingüística.

## Límites

Los fixtures son reglas modulares sintéticas. No miden comprensión del español, conversación, razonamiento general ni calidad de producto. No se entrena con datos privados ni con el piloto V3 pendiente. G0.12 no selecciona ni promueve un candidato.

## Ejecución

```bash
python -m unittest tests.test_nova_g0_12_causal_intervention_audit -v
python scripts/run_nova_g0_12_causal_intervention_audit.py
```

El informe impreso resume resultados por tamaño y semilla. La función `build_report` también permite crear un informe JSON reproducible desde otros scripts.

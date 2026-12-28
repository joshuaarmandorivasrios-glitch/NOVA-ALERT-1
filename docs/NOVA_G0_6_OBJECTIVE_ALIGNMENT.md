# NOVA G0.6 — alineación del objetivo y presupuesto de entrenamiento

**Estado:** diagnóstico publicado; requiere ejecución local y CI.

## Por qué existe

G0.5 usaba secuencias que contienen siete posiciones y medía exactitud contextual desde la tercera posición. Sin embargo, el entrenamiento también penalizaba la primera transición. Esa primera predicción es ambigua: con un único token inicial no se puede saber cuál de los incrementos modulares generó la secuencia. Por tanto, el objetivo de entrenamiento no estaba completamente alineado con la métrica contextual.

## Diseño

- Compara dos objetivos: `all_targets` (comportamiento anterior) y `context_only` (omite el primer objetivo ambiguo).
- Todos los tokens siguen disponibles como contexto causal; solo cambia qué predicciones reciben pérdida.
- Evalúa ambas condiciones sobre exactamente los mismos objetivos contextuales.
- Reserva cada incremento del 1 al 7 una vez, con cero solapamiento de transiciones.
- Usa las mismas semillas e inicializaciones para comparar objetivos y presupuestos emparejados.
- Presupuestos predeterminados: 240 y 960 actualizaciones; semillas 11, 29 y 41.
- Mantiene fija la arquitectura G0. No modifica pesos de producción.

## Ejecución en Termux

    python -m unittest tests.test_nova_g0_6_objective_alignment -v
    python scripts/run_nova_g0_6_objective_alignment.py
    python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v

Se pueden probar presupuestos menores con `--budgets 20,40` para una ejecución rápida.

## Interpretación

- Si `context_only` mejora el ajuste contextual, la supervisión ambigua estaba perjudicando el aprendizaje.
- Si más actualizaciones reducen pérdida pero no elevan exactitud, el cuello de botella no se resuelve solo entrenando más.
- Si entrenamiento mejora y held-out permanece bajo, persiste el problema de composición/generalización.
- No se debe seleccionar una arquitectura de producción con este benchmark sintético.

**Límite:** son secuencias modulares artificiales; no miden comprensión del español, diálogo ni razonamiento general.

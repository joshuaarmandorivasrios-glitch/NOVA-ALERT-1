# NOVA G0.5 — generalización leave-one-rule-out

**Estado:** experimento diagnóstico añadido; pendiente de ejecución local y CI.

## Pregunta

¿El Transformer G0 puede aprender una relación modular reutilizable cuando recibe ejemplos variados de seis reglas y debe predecir una séptima regla que nunca apareció durante el entrenamiento?

G0.3 entrenó con dos incrementos y reservó un tercero. G0.5 amplía el control: repite la evaluación siete veces, reservando cada incremento del 1 al 7 en una condición independiente.

## Diseño controlado

- Vocabulario modular: 8 IDs.
- Secuencias: 7 posiciones.
- En cada condición se excluye un incremento completo.
- Entrenamiento: los otros seis incrementos, con los ocho puntos de inicio de cada uno (48 secuencias).
- Evaluación: las ocho secuencias del incremento reservado.
- Cinco semillas: 11, 29, 41, 73 y 101.
- 240 actualizaciones por semilla y regla reservada.
- Arquitectura G0 pequeña sin cambios: dimensión 8, dos cabezas, una capa, feed-forward 12.
- Exactitud contextual desde la tercera posición; el primer siguiente token no se puede inferir con un solo ID.
- Oráculo aritmético explícito como control, no como modelo neuronal.
- Auditoría de transiciones dirigidas para verificar que ninguna transición de la regla reservada aparece en entrenamiento.

## Ejecución en Termux

    python scripts/run_nova_g0_5_rule_holdout.py
    python -m unittest tests.test_nova_g0_5_rule_holdout -v
    python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v

Informe local privado opcional:

    python scripts/run_nova_g0_5_rule_holdout.py --json-output ~/nova-g0-5-rule-holdout.json

El informe se crea en modo exclusivo y no sobrescribe archivos existentes. Mantenerlo fuera del repositorio.

## Interpretación

- Si la exactitud de entrenamiento es alta y la reservada baja en la mayoría de reglas, el modelo memoriza patrones observados y no extrae la operación modular.
- Si la exactitud reservada mejora al ampliar la variedad de reglas, el problema anterior dependía en parte de la cobertura limitada del entrenamiento.
- Si el oráculo alcanza 100 % y el Transformer no, la tarea es resoluble con el contexto disponible, pero el modelo no ha aprendido el procedimiento.
- La desviación entre semillas muestra sensibilidad a la inicialización.

Este benchmark es sintético. No mide español, diálogo, programación ni razonamiento general. No utiliza corpus externos ni conversaciones privadas, no modifica pesos de producción y no cambia la arquitectura predeterminada.

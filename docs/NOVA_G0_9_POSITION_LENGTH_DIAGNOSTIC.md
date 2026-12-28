# NOVA G0.9 — diagnóstico posicional y de extrapolación de longitud

**Estado:** validado localmente y en GitHub Actions para el commit `12da039`.

## Protocolo

- Dos condiciones emparejadas: embeddings absolutos aprendidos y matriz posicional proyectada exactamente a cero después de cada actualización Adam.
- Datos modulares sintéticos de vocabulario 8. Entrenamiento con secuencias de longitud 5; validación con inicios disjuntos para reglas conocidas; extrapolación con longitud 9.
- Controles de desplazamiento: el mismo patrón se evalúa después de prefijos fijos de uno y dos tokens. Solo se puntúan objetivos que ya cuentan con dos tokens de la progresión como contexto.
- Siete folds: cada incremento modular se reserva por completo una vez y se informa aparte.
- Tres semillas predeterminadas, pérdida y exactitud por condición/fold/dimensión, fingerprints de splits y presupuesto emparejado.
- Contexto experimental 12; no cambia la configuración predeterminada ni pesos de producción.

## Validación registrada

- Pruebas específicas locales: **5/5 aprobadas**.
- Suite completa G0 local: **269 pruebas aprobadas**.
- GitHub Actions del commit `12da039`: workflow G0, Alert 1 y evaluación independiente completados con conclusión `success`.
- El usuario ejecutó el diagnóstico completo en Termux. La condición `zero_position` superó a `learned_absolute` en varias métricas de reglas conocidas y extrapolación, pero los porcentajes absolutos siguieron siendo bajos y la regla reservada continuó difícil.

## Límites e interpretación

El prefijo de desplazamiento es un control sintético, no una simulación completa de posiciones arbitrarias en lenguaje natural. Las reglas reservadas no se usan para seleccionar hiperparámetros. La condición sin posición es un diagnóstico, no una decisión para quitar embeddings posicionales del modelo real. Estos resultados no prueban comprensión del español.

Solo se usan fixtures sintéticos. No se leen conversaciones, V1/V2/V3 ni el piloto pendiente.

## Ejecución

`python -m unittest tests.test_nova_g0_9_position_length_diagnostic -v`

`python scripts/run_nova_g0_9_position_length_diagnostic.py`

El experimento y sus pruebas se ejecutan también en el workflow de G0.

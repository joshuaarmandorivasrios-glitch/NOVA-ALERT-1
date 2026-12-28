# NOVA G0.9 — diagnóstico posicional y de extrapolación de longitud

**Estado:** implementación publicada; pendiente de ejecución local y CI.

## Protocolo implementado

- Dos condiciones emparejadas: embeddings absolutos aprendidos y matriz posicional proyectada exactamente a cero después de cada actualización Adam.
- Datos modulares sintéticos de vocabulario 8. Entrenamiento con secuencias de longitud 5; validación con inicios disjuntos para reglas conocidas; extrapolación con longitud 9.
- Controles de desplazamiento: el mismo patrón se evalúa después de prefijos fijos de uno y dos tokens. Solo se puntúan objetivos que ya cuentan con dos tokens de la progresión como contexto.
- Siete folds: cada incremento modular se reserva por completo una vez y se informa aparte.
- Tres semillas predeterminadas, pérdida y exactitud por condición/fold/dimensión, fingerprints de splits y presupuesto emparejado.
- Contexto experimental 12; no cambia la configuración predeterminada ni pesos de producción.

## Límites e interpretación

El prefijo de desplazamiento es un control sintético, no una simulación completa de posiciones arbitrarias en lenguaje natural. Las reglas reservadas no se usan para seleccionar hiperparámetros. Una comparación entre condiciones no prueba por sí sola causalidad general ni comprensión del español.

Solo se usan fixtures sintéticos. No se leen conversaciones, V1/V2/V3 ni el piloto pendiente.

## Ejecución

`python -m unittest tests.test_nova_g0_9_position_length_diagnostic -v`

`python scripts/run_nova_g0_9_position_length_diagnostic.py`

**Siguiente paso:** ejecutar ambas órdenes y la suite G0 en Termux; después revisar GitHub Actions y actualizar este documento con resultados reales.

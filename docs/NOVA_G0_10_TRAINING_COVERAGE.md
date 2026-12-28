# NOVA G0.10 — cobertura de inicios con presupuesto fijo

**Estado:** implementación publicada; pendiente de ejecución local y GitHub Actions.

## Pregunta

¿La transferencia débil observada en G0.8 y G0.9 depende parcialmente de cuántos inicios distintos ve el modelo durante el entrenamiento?

## Protocolo

- Siete folds leave-one-rule-out: un incremento modular completo queda fuera de train y validation.
- Tres condiciones de cobertura: 2, 4 o 6 inicios de entrenamiento por cada regla conocida.
- Validation conserva siempre los inicios 6 y 7; held-out conserva los ocho inicios de la regla excluida.
- Todas las condiciones ejecutan exactamente 36 actualizaciones Adam por época. Cuando hay menos ejemplos únicos, se repiten de forma equilibrada para igualar el presupuesto.
- Se usan tres semillas predeterminadas (11, 29, 41), secuencias de longitud 7 y supervisión solo de objetivos con al menos dos tokens previos.
- Se registran pérdida, exactitud, métricas por semilla, fingerprints de particiones y auditorías de solapamiento.

## Interpretación

- Si más inicios mejoran validation con igual número de actualizaciones, la cobertura de ejemplos puede ser un factor importante.
- Si train mejora pero validation no, el efecto puede ser memorización o falta de transferencia.
- Si ninguna condición mejora held-out, el modelo aún no demuestra inferencia de reglas completamente nuevas.
- El experimento no prueba causalidad general ni comprensión del español; solo compara estas condiciones sintéticas y este presupuesto.

## Seguridad y límites

Solo usa secuencias modulares sintéticas. No lee conversaciones, corpus privados, V1/V2/V3 ni el piloto pendiente. No modifica arquitectura predeterminada, pesos de producción ni corpus lingüísticos. Held-out no se usa para elegir hiperparámetros.

## Ejecución

`python -m unittest tests.test_nova_g0_10_training_coverage -v`

`python scripts/run_nova_g0_10_training_coverage.py`

**Siguiente paso:** ejecutar pruebas específicas, experimento y suite completa G0 en Termux; después revisar el resultado de GitHub Actions y analizar métricas antes de elegir otro cambio.

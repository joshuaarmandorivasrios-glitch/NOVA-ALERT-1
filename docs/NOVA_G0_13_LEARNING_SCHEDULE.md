# NOVA G0.13 — Comparación controlada de estrategias de aprendizaje

## Propósito

Comparar una tasa de aprendizaje constante con un decaimiento cosenoidal en el Transformer G0, usando el fixture modular sintético de G0.11. Es el primer experimento posterior a las auditorías orientado a probar una mejora concreta del proceso de optimización.

## Condiciones

- Baseline: Adam con learning rate constante de 0.01.
- Candidato: decaimiento cosenoidal de 0.01 a 0.001 durante todo el presupuesto.
- Mismas semillas, inicialización, arquitectura, ejemplos, orden, épocas y actualizaciones.
- Semillas 11, 29 y 41; tamaños exploratorios d_model 8 y 16; 8 épocas.
- Composiciones reservadas excluidas de entrenamiento y selección.
- La selección exploratoria se basa exclusivamente en pérdida de validation.
- Se registran train, validation, composición secundaria, free-run, tiempo, fingerprints y finitud de parámetros.

## Ejecución

```bash
python -m unittest tests.test_nova_g0_13_learning_schedule -v
python scripts/run_nova_g0_13_learning_schedule.py
```

Para guardar un informe reproducible sin sobrescribir otro:

```bash
python scripts/run_nova_g0_13_learning_schedule.py --output audits/nova_g0_13_learning_schedule.json
```

## Criterio de interpretación

El decay solo será candidato a una siguiente fase si reduce la pérdida de validation de forma consistente entre semillas y no degrada la generación autoregresiva. La composición reservada sirve como comprobación secundaria, nunca como señal de selección. Una mejora en reglas sintéticas no demuestra comprensión del español. No se promueven pesos ni se altera el modelo estable.

## Límites

El experimento compara una sola política de tasa de aprendizaje y un fixture artificial pequeño. No utiliza corpus conversacional, conversaciones privadas ni el piloto V3 pendiente de aprobación. No mide calidad de respuestas en español.

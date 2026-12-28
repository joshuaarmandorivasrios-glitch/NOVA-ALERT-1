# NOVA G0.8 — diagnóstico de capacidad y representación

**Estado:** implementación publicada; pendiente de ejecución local completa y CI.

## Objetivo

G0.5–G0.7 muestran que el Transformer pequeño aprende parte de las secuencias modulares, pero transfiere mal a reglas reservadas. G0.8 separa tres causas posibles: incapacidad de memorizar/ajustar, dificultad de transferir a nuevos inicios y dificultad de inferir una regla completamente nueva.

## Protocolo implementado

1. **Memorización controlada:** al final de cada época se evalúa el mismo conjunto fijo usado para entrenar. La métrica train es una comprobación de ajuste/memorización, no una evaluación independiente.
2. **Regla conocida, inicios nuevos:** los inicios 0–5 se usan para entrenamiento y 6–7 para validación, manteniendo las mismas reglas conocidas. Se registra pérdida y exactitud tras cada época.
3. **Regla completamente reservada:** cada incremento modular se excluye por completo de entrenamiento y validación. Se consulta una sola vez al terminar el entrenamiento y se informa por regla y semilla.
4. **Oráculo algorítmico:** control determinista con exactitud esperada del 100%; no es un modelo neuronal ni una meta de calidad conversacional.

## Configuración fija

- Semillas predeterminadas: 11, 29 y 41.
- 40 épocas, Adam con tasa 0.01, sin parada temprana ni barrido de hiperparámetros.
- Modelo experimental pequeño: vocabulario 8, contexto 8, dimensión 8, 2 cabezas, 1 capa y feed-forward 12.
- Se supervisan únicamente objetivos contextuales con al menos dos tokens previos, siguiendo el criterio G0.6.
- Se reportan media y desviación estándar entre semillas para train, validation y held-out; el historial conserva métricas train/validation por época.
- Se audita cero solapamiento de transiciones dirigidas entre train y held-out.

## Criterios de interpretación

- Train bajo: no se ha demostrado capacidad de ajuste con este presupuesto; revisar optimización, gradientes, capacidad o señal.
- Train alto y validation bajo: el ajuste no se transfiere a nuevos inicios de reglas conocidas; investigar representación/cobertura.
- Train y validation altos, held-out bajo: la limitación apunta a inferir una regla no vista, no simplemente a memorizar secuencias.
- No seleccionar hiperparámetros mirando held-out ni usar este benchmark para afirmar comprensión del español.

## Límites y seguridad

El runner usa únicamente secuencias modulares sintéticas. No lee conversaciones, corpus privados ni el piloto V3 pendiente. No modifica arquitectura predeterminada, pesos de producción ni corpus lingüísticos. Ejecutar el informe completo puede tomar más tiempo que la suite unitaria en Termux.

## Ejecución

`python -m unittest tests.test_nova_g0_8_representation_diagnostic -v`

`python scripts/run_nova_g0_8_representation_diagnostic.py`

**Estado de validación:** pruebas y experimento aún pendientes en el dispositivo del usuario y en GitHub Actions.

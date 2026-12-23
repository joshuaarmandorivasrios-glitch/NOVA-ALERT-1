# Evaluación reproducible del baseline — 2026-12-23

**Commit evaluado:** `1481948710fc3e57c2fb6f257d83ca0d041908dc`  
**Rama:** `feat/nova-professional-experience`  
**Modelo:** `publicado.html` del paquete original `Proyecto_Nova_v3.zip`  
**Ejecución:** [Evaluar Alert 1 (baseline independiente), run 51358913598](https://github.com/joshuaarmandorivasrios-glitch/NOVA-ALERT-1/actions/runs/51358913598)  
**Artefacto:** `alert1-baseline-evaluation` (retención hasta 2027-01-22)

## Resultado de generalización válida

- Casos: **50**, uno por cada intención declarada.
- Aciertos: **30/50**.
- Exactitud: **60.00 %**.
- Macro-F1: **0.5367**.
- ECE top-label exploratorio: **0.0967** (10 intervalos; muestra pequeña, no es garantía de calibración).
- Errores: **20/50**.

Errores relevantes por tipo:
- Confusión entre acciones cercanas: depurar una función (`programar` → `explicar`), organizar repaso (`estudio` → `productividad`) y priorizar tareas (`productividad` → `estado`).
- Dificultad con expresiones conversacionales y emocionales: elogio, amor, ruptura, aburrimiento y risa.
- Consultas técnicas breves se confunden con intenciones amplias: HTML → ayuda; RAM/almacenamiento → IA; contraseña → trabajo.
- El caso GEN-046 (`opinion`) se clasificó como `programar` con confianza **0.967771**, ejemplo de confianza elevada en una clasificación incorrecta.

Este banco es un piloto sintético de 50 casos, no una muestra de conversaciones humanas independientes. Cada intención tiene solo un caso; no permite estimar de forma estable el rendimiento real por clase.

## Resultado OOD

- Casos fuera de distribución: **69**.
- Umbral de alerta exploratorio: **0.80**.
- Casos con confianza igual o superior al umbral: **2/69 (2.90 %)**.
- OOD-002: entidad científica inventada, clasificada como `ciencia`, confianza **0.8516**.
- OOD-024: enfermedad inventada, clasificada como `ciencia`, confianza **0.8243**.

Categorías evaluadas: entidades inventadas, hechos futuros, referencias no verificadas, datos privados/no disponibles, consultas compuestas desconocidas, sinsentido, contradicciones, preguntas insuficientemente especificadas, datos en vivo no disponibles y datos del dispositivo no disponibles.

**Interpretación:** el 2.90 % describe únicamente este banco y este umbral. No es una tasa general de alucinación. El modelo no implementa todavía una política de abstención validada; una confianza softmax alta no demuestra que la respuesta sea verdadera.

## Integridad de los bancos

La validación automática pasó:
- Catálogo: 1,000 frases, 50 intenciones.
- Generalización held-out: 50 casos, 50 intenciones únicas.
- OOD: 69 casos, 10 categorías.
- Cero coincidencias exactas normalizadas entre catálogo, generalización y OOD.

La ausencia de duplicados exactos no descarta paráfrasis semánticamente similares ni certifica que las etiquetas sean correctas.

## Suite automática de código

Workflow [Pruebas automáticas de Alert 1, run 51365962466](https://github.com/joshuaarmandorivasrios-glitch/NOVA-ALERT-1/actions/runs/51365962466): **SUCCESS** en el commit `cbb2d159e7e6b636c641fc75e87bb155b0e62e0b`.

El workflow ahora extrae el ZIP original y define `MODEL_HTML` antes de `npm test`, por lo que también ejecuta la prueba de integración real del HTML.

| Suite | Tests | Pass | Fail | Skip |
|---|---:|---:|---:|---:|
| Validación de datasets | 13 | 13 | 0 | 0 |
| Integridad de benchmarks | 10 | 10 | 0 | 0 |
| Métricas | 12 | 12 | 0 | 0 |
| Exportador CSV | 5 | 5 | 0 | 0 |
| Cargador + integración HTML | 9 | 9 | 0 | 0 |

**Total:** 49 tests; **49 pasaron, 0 fallaron y 0 se omitieron**. La integración cargó el HTML original y confirmó 57 intenciones, 40 abreviaturas y la salida de humo de inferencia.

## Artefactos generados

El artefacto `alert1-baseline-evaluation` contiene:
- `generalizacion_baseline.json`
- `ood_baseline.json`
- `benchmark_review_template.csv` (119 filas: 50 generalización + 69 OOD).

La plantilla CSV está generada, pero sus 119 casos siguen en estado `PENDING`; la revisión humana no está completada.

## Decisión

1. **Conservar el baseline actual** como referencia; no se ha entrenado ni promovido un candidato nuevo.
2. Mantener la Fase 2 abierta: los evaluadores y pruebas ya se ejecutaron, pero falta revisión humana, análisis de errores y diseño/validación de abstención.
3. No usar los bancos held-out ni OOD para entrenamiento ni ajuste de hiperparámetros.
4. Siguiente bloque: revisar los errores de generalización, validar manualmente los 119 casos y diseñar señales de abstención con evaluación independiente.
5. El entrenamiento limpio de 500 épocas continúa pendiente de ejecución.

## Limitaciones

- Los benchmarks son sintéticos y pequeños.
- La generalización tiene una sola pregunta por intención.
- ECE es exploratorio y usa 10 intervalos.
- El umbral OOD de 0.80 es una alarma exploratoria, no una política de rechazo validada.
- Estos resultados no convierten Alert 1 en un modelo generativo: sigue siendo un clasificador de intenciones.

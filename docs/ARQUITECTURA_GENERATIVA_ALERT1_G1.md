# Nova / Alert 1 — G-1: arquitectura generativa desde cero

**Decisión acordada:** la línea generativa principal de Nova se entrenará desde inicialización aleatoria, con arquitectura, tokenizer y pesos propios. No se utilizará Qwen ni otro modelo preentrenado como base, inicialización o cerebro de producción. Los modelos externos podrán servir únicamente como referencias comparativas opcionales.
**Estado:** diseño técnico aprobado para planificación; generador todavía no implementado.
**Rama:** `feat/nova-professional-experience`

## 1. Objetivo

Construir progresivamente un modelo de lenguaje pequeño que aprenda a predecir y generar texto en español. El objetivo inmediato no es igualar a asistentes grandes, sino demostrar aprendizaje lingüístico real, generación autoregresiva y mejoras medibles. La capacidad conversacional crecerá solo si los datos, el cómputo y las evaluaciones lo permiten.

Nova es el asistente completo. Alert 1 es el clasificador heredado de intenciones. El nuevo generador será un componente separado y tendrá versionado propio hasta que demuestre que puede integrarse sin degradar la experiencia.

## 2. Decisión de origen de los pesos

- Inicialización aleatoria: todos los pesos del generador comienzan sin conocimiento preentrenado.
- Tokenizer propio, entrenado sobre corpus autorizado y versionado junto al modelo.
- Arquitectura decoder-only Transformer con atención causal y objetivo de predicción del siguiente token.
- Corpus con licencia y procedencia verificadas; no usar conversaciones privadas, credenciales, benchmarks reservados ni contenido web solo por estar disponible públicamente.
- No importar pesos de Qwen, Llama, GPT, Gemma ni otros modelos preentrenados a esta línea.
- Un modelo de referencia externo puede usarse para comparar calidad, nunca para transferir sus pesos o destilarlos sin una decisión y revisión explícitas.

## 3. Escalado por etapas

Los tamaños son objetivos experimentales, no promesas de rendimiento. Los tamaños FP32 indicados representan solo almacenamiento aproximado de pesos, no RAM total de entrenamiento.

| Etapa | Parámetros objetivo | Pesos FP32 aproximados | Propósito |
|---|---:|---:|---|
| G0 | 100 mil–1 millón | 0.4–4 MB | Validar tokenizer, forward, pérdida, gradientes, checkpoint y generación |
| G1 | 1–5 millones | 4–20 MB | Aprender patrones básicos y medir sobreajuste |
| G2 | 5–10 millones | 20–40 MB | Experimento conversacional pequeño, si corpus y entorno lo justifican |
| G3 | 25–50 millones | 100–200 MB | Escalado condicionado a RAM, datos, velocidad y calidad |
| G4 | 100 millones | 400 MB | Meta futura de investigación; no entrenar hasta medir recursos reales |

El almacenamiento de 400 MB para 100M parámetros no significa que basten 400 MB de RAM. Durante entrenamiento se requieren memoria adicional para gradientes, estados del optimizador, activaciones, lotes y runtime. La cuantización reduce el tamaño para inferencia, pero no sustituye la memoria de entrenamiento.

## 4. Entorno de desarrollo

### Teléfono Android / Termux
- Preparar corpus, limpiar y deduplicar texto, entrenar tokenizer pequeño, desarrollar módulos, ejecutar pruebas unitarias y entrenamientos de humo.
- Medir consumo y estabilidad de modelos diminutos.
- No asumir que el teléfono puede entrenar de forma práctica 100M parámetros. Evitar procesos largos que provoquen cierre del sistema o pérdida de datos.

### GitHub Actions
- CI para pruebas, validación de datasets, reproducibilidad y entrenamientos diminutos de humo.
- No tratar los runners CPU gratuitos como infraestructura de preentrenamiento de un LLM útil.
- No subir datasets con licencias incompatibles ni secretos.

### Computadora futura
Una ThinkBook puede ampliar el margen, pero la viabilidad depende del modelo exacto, CPU, RAM ampliable, GPU/VRAM, refrigeración y almacenamiento. Antes de fijar G3/G4, registrar SKU, memoria y GPU y ejecutar un benchmark pequeño. Una laptop sin GPU dedicada puede entrenar experimentos pequeños, pero no garantiza velocidad razonable para 100M.

## 5. Pipeline requerido antes del primer entrenamiento real

1. Inventario de corpus y revisión de licencias/consentimiento.
2. Limpieza, normalización Unicode conservadora, deduplicación exacta y aproximada, filtrado de datos personales y registro de procedencia.
3. Separación train/validation/test por fuente o documento para evitar fugas.
4. Entrenamiento de tokenizer BPE o Unigram desde cero; conservar tildes, ñ, puntuación y español coloquial.
5. Implementación y pruebas del decoder-only Transformer.
6. Prueba de sobreajuste en un conjunto diminuto para confirmar que el pipeline aprende.
7. Entrenamiento inicial con presupuesto acotado y checkpoints reanudables.
8. Evaluación reservada: pérdida/perplexity, coherencia, repetición, diversidad, seguimiento de contexto, español, incertidumbre y RAM/velocidad.
9. Revisión humana antes de escalar o integrar.

Los bancos actuales de clasificación, generalización, OOD y triage no son corpus generativos. Permanecen reservados para evaluación de sus tareas.

## 6. Qué significará “funciona”

Un descenso de pérdida demuestra aprendizaje estadístico sobre el corpus, no comprensión humana completa. La generación inicial puede ser repetitiva, gramaticalmente débil o incoherente. No se describirá como asistente competente hasta superar pruebas humanas de conversación y contexto.

Métricas mínimas: pérdida de validación, perplexity cuando sea comparable, tokens/segundo, RAM pico, tamaño de checkpoint, repetición, coherencia local, continuidad multi-turno, respuesta a instrucciones y calibración de incertidumbre. El test reservado se ejecuta al final, no se usa para elegir hiperparámetros.

## 7. Integración reversible

Alert 1 clasificador, generador, memoria y puente web seguirán separados. El generador se mantendrá experimental y no sustituirá el baseline ni la UI hasta superar criterios de evaluación. Los datos recuperados por web no se entrenan automáticamente. La memoria privada no se usa como corpus por defecto.

## 8. Próximas tareas

- [ ] Auditar licencias y tamaño de corpus español realmente utilizable.
- [ ] Medir almacenamiento/RAM disponibles en Android antes de fijar el primer tamaño.
- [ ] Elegir framework de entrenamiento ligero y reproducible.
- [ ] Diseñar tokenizer y formato de conversación.
- [ ] Implementar G0 (modelo diminuto desde cero) con pruebas de forward/backward y checkpoint.
- [ ] Ejecutar un entrenamiento de humo y verificar que la pérdida baja en train y validation.
- [ ] Solo entonces preparar G1 y medir el presupuesto real.

**Conclusión:** la ruta oficial generativa es desde cero. Qwen3-0.6B deja de ser candidato de adopción y queda, como máximo, como referencia comparativa externa. No se ha descargado ni entrenado ningún generador en este cambio documental.

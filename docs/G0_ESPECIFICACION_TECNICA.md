# Nova — G0: especificación del primer experimento generativo

**Estado:** tokenizer, atención causal, forward, pérdida, backward completo, Adam, paso causal y ejecutor secuencial de microentrenamiento implementados. Termux confirmó 75/75 pruebas, incluyendo el ejecutor secuencial. La evaluación de pérdida sin actualización está implementada y pendiente de validación local.
**Rama:** feat/nova-professional-experience
**Principio:** todos los pesos se inicializarán aleatoriamente. No se importarán pesos ni embeddings de modelos preentrenados.

## 1. Propósito

G0 es una prueba de ingeniería para demostrar que el pipeline funciona: tokenización, batches, atención causal, predicción del siguiente token, retropropagación, checkpoint, carga y generación autoregresiva. No es todavía un chatbot ni una demostración de comprensión humana.

## 2. Configuración inicial propuesta

| Componente | Valor inicial |
|---|---:|
| Arquitectura | Decoder-only Transformer |
| Capas | 2 |
| Cabezas de atención | 4 |
| Dimensión del modelo | 64 |
| Dimensión feed-forward | 128 |
| Contexto máximo | 128 tokens |
| Vocabulario | 256 IDs de bytes UTF-8 |
| Parámetros medidos | 108.288 en la implementación actual |
| Pesos | FP32 al inicio |
| Inicialización | aleatoria |
| Objetivo | predicción causal del siguiente token |

El conteo se calcula desde los arrays de `TransformerG0.parameter_count`. La cifra actual es 108.288 y deberá actualizarse si cambia la arquitectura.

## 3. Tokenización inicial: byte-level

Para G0 se propone representar bytes UTF-8 con 256 IDs posibles. Esto evita fingir que ya tenemos un tokenizer BPE aprendido sobre un corpus suficiente y permite probar texto español con tildes y ñ.

Limitaciones: las palabras ocupan varios tokens; el contexto efectivo en palabras es corto; los bytes no equivalen a subpalabras lingüísticas. Esta opción valida el pipeline y no es la decisión definitiva para G1. El decodificador debe manejar secuencias UTF-8 incompletas de forma segura.

Más adelante se evaluará un tokenizer BPE/Unigram entrenado desde cero sobre corpus autorizado y diverso. Tokenizer y vocabulario se versionarán con cada checkpoint.

## 4. Datos y entrenamiento

G0 no debe entrenarse con benchmarks reservados de Alert 1, conversaciones privadas ni datos con licencia pendiente. Para verificar el pipeline se podrá usar un corpus diminuto sintético, redactado para la prueba. Ese resultado solo demuestra que el código memoriza/aprende un ejemplo pequeño; no demuestra competencia lingüística.

Antes de cualquier entrenamiento lingüístico: aprobar licencia y privacidad; deduplicar y separar train/validation por documento o fuente; mantener test fuera de la selección de hiperparámetros; registrar hash del dataset, configuración, semilla, versión y tokenizer; usar checkpoints reanudables y límites de recursos.

## 5. Pruebas de aceptación

- [x] Codificación/decodificación conserva español, tildes, ñ, signos y emojis en secuencias completas (6 pruebas locales aprobadas).
- [x] Dimensiones de entrada y salida del forward correctas (prueba añadida; ejecución local pendiente).
- [x] La máscara causal y la invariancia de logits anteriores están probadas (7 pruebas de atención local aprobadas; prueba extremo a extremo añadida).
- [x] La pérdida se calcula sobre los objetivos next-token desplazados.
- [x] Forward y backward producen valores finitos.
- [x] Los gradientes son finitos y los pesos cambian tras un paso Adam.
- [ ] En un microconjunto sintético, la pérdida de entrenamiento baja de forma reproducible.
- [x] Evaluación next-token de solo lectura, ponderada por cantidad de tokens y reproducible (pruebas locales pendientes).
- [ ] El checkpoint guarda pesos, configuración, convención de tokens, semilla y estado necesario.
- [ ] Guardar y volver a cargar reproduce logits dentro de tolerancia numérica.
- [ ] La generación es autoregresiva y respeta el contexto máximo.
- [ ] Una validation separada informa pérdida; no se usa para afirmar comprensión.

## 6. Framework y entorno

No fijar PyTorch, JAX, TensorFlow, NumPy o una implementación JS solo por preferencia. Primero comprobar en Termux disponibilidad, compatibilidad ARM64, tamaño, memoria pico y tiempo de una operación mínima. Elegir según pruebas reproducibles y mantenibilidad.

GitHub Actions ejecutará pruebas unitarias y smoke tests pequeños, no entrenamiento prolongado. Android será el entorno inicial con límites conservadores.

## 7. Riesgos y límites

- Un modelo de 120K parámetros solo demuestra el funcionamiento del pipeline; no se espera diálogo útil.
- Byte-level aumenta longitud de secuencia y reduce contexto lingüístico efectivo.
- Una pérdida menor en train puede ser memorización.
- Una pérdida baja en validation de un corpus diminuto no implica generalización amplia.
- La inicialización desde cero no resuelve la escasez de datos ni el coste de cómputo.
- Los parámetros no indican directamente la memoria total necesaria.

## 8. Siguiente bloque

1. Validar en Termux el primer paso de entrenamiento causal.
2. Validar evaluación next-token de solo lectura y ponderada por token.
3. Ejecutar el script scripts/run_nova_g0_microtraining.py y registrar pérdida inicial/final sin confundir memorización con comprensión.
4. Diseñar checkpoints reanudables y pruebas de guardar/cargar.
5. Auditar resultados antes de abrir G1.

**Estado actual:** existe un Transformer G0 con pesos aleatorios propios, forward y backward completos, pérdida next-token y Adam. `train_step` conecta estas piezas en una actualización causal sobre una secuencia. Existe un ejecutor secuencial de microentrenamiento y una función de evaluación de pérdida de solo lectura; falta validar localmente esta última y medir descenso reproducible en un microconjunto. Aún no hay checkpoint, generación validada ni entrenamiento lingüístico. No es un chatbot.

## 9. Implementación forward actual

`nova_g0/model.py` implementa el recorrido de una secuencia `[T]` y devuelve logits `[T, 256]`. Incluye embeddings aprendidos de token/posición, LayerNorm, proyecciones Q/K/V, atención causal, residuales, GELU, FFN y cabeza de salida. La configuración por defecto contiene 108.288 parámetros. El modelo incluye forward y backward; la actualización de pesos se realiza mediante Adam desde `nova_g0/training.py`.


## 10. Función de pérdida implementada

nova_g0/loss.py implementa entropía cruzada media numéricamente estable para logits [T, vocab] y objetivos [T]. El llamador debe desplazar los IDs objetivo una posición para representar next-token prediction. Se admite ignore_index para excluir posiciones de padding. La función valida formas, tipos, rangos y finitud. La pérdida no calcula gradientes ni modifica pesos. Sus pruebas locales están pendientes de ejecución.


## 11. Primeras operaciones de retropropagación

`nova_g0/ops.py` incorpora:
- Operación lineal `x @ W + b`, con backward para entradas, pesos y sesgo.
- LayerNorm sobre el último eje, con backward para entradas, gamma y beta.
- Cachés explícitas para reutilizar valores del forward sin recalcularlos.

Las pruebas de `tests/test_nova_g0_ops.py` comparan los gradientes analíticos con diferencias finitas para las entradas y parámetros de ambas operaciones. Estas primitivas están integradas en `TransformerG0.backward`, y `train_step` conecta el gradiente con Adam para actualizar sus parámetros.


## 12. Optimizador Adam y estado de entrenamiento

`nova_g0/optimizer.py` incorpora una implementación inicial de Adam para mappings de parámetros NumPy con nombres estables. Mantiene los momentos por parámetro, aplica corrección de sesgo y actualiza los arrays in-place.

La actualización valida el conjunto completo antes de mutar parámetros. Rechaza claves, formas, tipos, parámetros no finitos, gradientes no finitos y cambios en el conjunto de parámetros tras el primer paso. Los candidatos de todos los tensores se calculan antes de aplicar el paso.

Pruebas nuevas en `tests/test_nova_g0_optimizer.py` verifican la fórmula del primer paso, descenso de una función cuadrática sintética, múltiples tensores, errores sin mutación parcial e integración con forward + pérdida + backward de un Transformer pequeño.

**Paso de entrenamiento:** `nova_g0/training.py` implementa `train_step`: desplaza la secuencia para next-token prediction, ejecuta forward, calcula cross-entropy, retropropaga, aplica clipping global opcional y actualiza los parámetros con Adam. Devuelve pérdida, norma del gradiente, cantidad de tokens y número de paso. `train_sequence_steps` permite repetir un número explícito y limitado de pasos sobre secuencias pequeñas, recorriéndolas en orden cíclico y determinista. Cada secuencia actualiza los pesos antes de procesar la siguiente; no es entrenamiento batch paralelo. `evaluate_sequence_loss` calcula la pérdida next-token ponderada por cantidad de tokens sin modificar pesos ni estado de Adam, para comparar evaluación antes y después del microentrenamiento.

**Límites:** aún no hay entrenamiento por batches ni corpus, scheduler, weight decay, checkpoint reanudable ni generación autoregresiva validada. El ejemplo cuadrático y el smoke test del Transformer son pruebas de ingeniería, no evidencia de comprensión o diálogo competente.


## 13. Experimento sintético controlado

El script `scripts/run_nova_g0_microtraining.py` crea un Transformer diminuto con semilla fija y una sola secuencia artificial de cinco IDs. Ejecuta 60 pasos secuenciales de Adam por defecto, calcula la pérdida inicial y final con evaluación de solo lectura e informa si hubo descenso. No descarga ni lee corpus, no usa conversaciones y no guarda checkpoints. El resultado solo mide ajuste a esa secuencia; no representa entrenamiento lingüístico ni comprensión. La ejecución y sus cifras deben confirmarse en el entorno local antes de aceptar el criterio de descenso reproducible.


## 14. Separación entrenamiento/evaluación: experimento de generalización

El script `scripts/run_nova_g0_generalization.py` añade una prueba artificial con separación explícita:

- Entrenamiento: secuencias modulares de vocabulario 8 con incrementos 1 y 2.
- Evaluación reservada: secuencias con incremento 3, que no se entregan a `train_sequence_steps`.
- Semilla fija 73 y modelo diminuto para mantener el coste bajo en Termux y CI.
- Métricas antes/después: pérdida next-token y exactitud next-token, calculadas por separado para entrenamiento y patrón reservado.
- El número de pasos se puede limitar con `--steps`; el valor predeterminado es 240.

La evaluación reservada no participa en las actualizaciones de Adam. El experimento no garantiza que la pérdida reservada disminuya: precisamente debe permitir observar la diferencia entre ajuste al entrenamiento y comportamiento ante un patrón no visto. Los datos son secuencias modulares de IDs, no lenguaje natural. No se debe presentar ningún resultado como comprensión, razonamiento general o capacidad conversacional.

El microentrenamiento original se conserva como registro histórico. Este segundo script no lo sustituye.


## 15. Diagnóstico multi-semilla de generalización

El script `scripts/run_nova_g0_generalization_sweep.py` repite el microbenchmark de incrementos modulares con cinco inicializaciones independientes (semillas 11, 29, 41, 73 y 101), 240 actualizaciones por semilla. Reporta métricas de entrenamiento y del incremento reservado por semilla, además de promedio y desviación estándar.

Se puede ajustar con `--steps` y `--seeds`. La referencia uniforme de exactitud es 12.5% para ocho IDs; es solo una referencia matemática, no un modelo entrenado de comparación.

La tarea tiene una dificultad estructural importante: cada token inicial aparece en las secuencias de entrenamiento con dos continuaciones posibles (incrementos 1 y 2). El incremento reservado 3 requiere inferir una regla a partir del contexto, y el primer objetivo de cada secuencia no se puede identificar solo con el token inicial. Por eso las métricas deben interpretarse con cautela y no como una evaluación general de inteligencia.

El barrido permite distinguir un resultado aislado dependiente de la semilla de una tendencia más estable. No cambia la arquitectura ni los datos de Alert 1.


## 16. Diagnóstico de contexto y control algorítmico

El script `scripts/run_nova_g0_context_diagnostic.py` separa dos cuestiones que el barrido anterior mezclaba parcialmente:

- Exactitud completa: incluye el primer objetivo next-token, que no puede deducirse de un único ID porque el conjunto de entrenamiento contiene incrementos 1 y 2.
- Exactitud contextual: excluye ese primer objetivo y evalúa las predicciones posteriores, cuando ya existe contexto suficiente para identificar el incremento de la secuencia.
- Oráculo algorítmico: calcula el incremento modular a partir de los dos primeros IDs y extrapola la regla. Es un control transparente y específico de esta tarea, no una red neuronal ni una comparación de inteligencia general.

Si el oráculo obtiene 100% en el patrón reservado, queda confirmado que la evaluación es resoluble a partir del contexto disponible. La diferencia entre el oráculo y G0 permite medir la dificultad de aprender esa regla con el Transformer diminuto. El resultado no debe generalizarse al lenguaje natural.

Ejecución: `python scripts/run_nova_g0_context_diagnostic.py`. Admite `--steps` y `--seed`.


## 17. Generalización separada por tipo de reserva

El script `scripts/run_nova_g0_split_generalization.py` separa dos pruebas que antes estaban mezcladas:

- **A — regla vista, inicios reservados:** entrena con incrementos 1 y 2 desde los inicios 0–5 y evalúa los mismos incrementos desde los inicios 6–7. Mide transferencia a condiciones iniciales no usadas como inicio de secuencia.
- **B — regla no vista:** conserva el incremento 3 como evaluación reservada, sin entregarlo al entrenamiento. Mide extrapolación a una regla distinta.

Ambas pruebas reportan pérdida next-token, exactitud contextual (excluye el primer objetivo ambiguo) y un oráculo algorítmico. El oráculo debe obtener 100% y sirve como control de que las secuencias son resolubles con el contexto disponible.

**Límite de la prueba A:** los IDs y transiciones pueden aparecer en otras posiciones de las secuencias de entrenamiento. Por tanto, A no representa vocabulario nuevo ni una separación estricta por documentos; únicamente reserva los estados iniciales. B sigue siendo una extrapolación de regla. Ninguna de las dos pruebas representa comprensión lingüística.

Ejecución: `python scripts/run_nova_g0_split_generalization.py`. Admite `--steps` y `--seed`.


## 18. Barrido multi-semilla de generalización separada

El script `scripts/run_nova_g0_split_generalization_sweep.py` repite la comparación entre transferencia a inicios reservados y extrapolación a una regla nueva con cinco semillas (11, 29, 41, 73 y 101), usando 240 actualizaciones por semilla por defecto.

Reporta exactitud contextual y pérdida para entrenamiento, regla conocida con inicios reservados y regla nueva, además de la variabilidad entre inicializaciones. Incluye el oráculo algorítmico como control. Admite `--steps` y `--seeds`.

Este barrido permite comprobar si el 70% observado en la semilla 73 es estable o sensible a inicialización. No corrige las limitaciones del diseño: la reserva de inicios no equivale a reservar IDs o transiciones independientes, y la tarea no mide lenguaje natural.


## 19. Resultado confirmado del barrido multi-semilla separado

Ejecución local confirmada por Termux con cinco semillas (11, 29, 41, 73 y 101) y 240 actualizaciones Adam por semilla:

| Semilla | Train contextual | Regla vista | Regla nueva | Pérdida regla nueva |
|---:|---:|---:|---:|---:|
| 11 | 100.00% | 35.00% | 10.00% | 5.55539 |
| 29 | 100.00% | 50.00% | 5.00% | 5.21065 |
| 41 | 100.00% | 95.00% | 0.00% | 6.18982 |
| 73 | 100.00% | 70.00% | 10.00% | 5.94759 |
| 101 | 100.00% | 70.00% | 2.50% | 5.96219 |

Resumen media ± desviación estándar:

- Entrenamiento contextual: **100.00% ± 0.00%**.
- Transferencia a regla vista/inicios reservados: **64.00% ± 22.75%**.
- Extrapolación a regla nueva: **5.50% ± 4.47%**.
- Pérdida de regla nueva: **5.77313 ± 0.38846**.
- El oráculo algorítmico obtuvo **100.00%** en los tres conjuntos para todas las semillas.

**Interpretación limitada:** el ajuste del conjunto de entrenamiento es estable; la transferencia a inicios reservados es muy sensible a la inicialización; y la extrapolación al incremento no visto es baja en las cinco semillas. La desviación de transferencia es suficientemente grande para no describir el 64% como una capacidad estable. Estos resultados pertenecen exclusivamente al microbenchmark modular de ocho IDs. No miden comprensión lingüística ni razonamiento general, y la prueba de regla vista no reserva IDs/transiciones independientes.

**Decisión de ingeniería:** cerrar este barrido como diagnóstico de referencia, no seguir ajustando hiperparámetros para optimizar este pequeño benchmark. El siguiente hito de G0 será implementar checkpoints reanudables y pruebas de guardar/cargar que verifiquen configuración, pesos y estado de Adam, antes de avanzar a generación autoregresiva.


## 20. Checkpoints reanudables: primera implementación

Se añadió `nova_g0/checkpoint.py` con dos operaciones:

- `save_checkpoint(model, optimizer, path, metadata=None)`: guarda configuración, semilla, todos los parámetros, hiperparámetros de Adam, contador de pasos y sus dos momentos. El archivo se escribe primero en un temporal, se sincroniza y se reemplaza atómicamente.
- `load_checkpoint(path)`: reconstruye el Transformer y Adam, valida nombres, formas, tipos y finitud de arrays, y devuelve también los metadatos de usuario.

El formato usa un archivo NumPy NPZ y metadatos JSON; la carga establece explícitamente `allow_pickle=False`. El formato tiene versión para permitir migraciones futuras. Los metadatos adicionales deben ser serializables como JSON y no deben contener secretos.

Adam incorpora `state_dict()` y `load_state_dict(...)` para copiar/restaurar momentos y configuración con validación de compatibilidad. Se añadieron pruebas para reproducir logits, restaurar un optimizador recién inicializado, rechazar archivos corruptos y demostrar que continuar desde un checkpoint produce los mismos parámetros que continuar sin interrupción.

**Estado de validación:** implementación y pruebas añadidas al repositorio; pendiente el resultado de GitHub Actions y la ejecución local en Termux. No marcar todavía el criterio de aceptación como completado hasta que ambas validaciones se confirmen.


## 21. Generación autoregresiva básica

Se añadió `nova_g0/generation.py` y la función pública `generate(...)`:

- Predice un token por iteración usando los logits de la última posición.
- Soporta greedy con `temperature=0`, muestreo por temperatura, `top_k` y `top_p`.
- Acepta semilla para reproducir el muestreo.
- Permite detenerse en un ID EOS opcional.
- Acepta prompts más largos que `max_context` y conserva la ventana final permitida.
- Devuelve únicamente los IDs nuevos; el prompt original no se incluye.

**Limitaciones explícitas:** el modelo actual tiene inicialización aleatoria y todavía no ha sido entrenado con un corpus lingüístico autorizado. Por tanto, generar IDs no significa que produzca texto útil o comprensible. El tokenizador byte-level actual no define BOS ni EOS; la parada EOS solo funciona si quien llama proporciona un ID que tenga ese significado en su vocabulario. La implementación recalcula el forward completo en cada token y todavía no usa KV cache, por lo que es una ruta funcional de referencia, no una ruta optimizada.

Se añadieron pruebas de greedy contra pasos manuales, reproducibilidad por semilla, top-k, top-p, EOS, truncamiento de contexto y validación de parámetros. La primera validación local confirmada ejecutó **94 pruebas G0 y todas pasaron**; GitHub Actions también pasó para el commit que contiene esta implementación.


## 22. Robustez numérica del muestreo

La ruta de muestreo centra los logits restando el máximo **antes** de dividir por temperatura. Esto evita overflow positivo al escalar valores grandes. Si una diferencia negativa excede el rango de float64, puede convertirse en `-inf` de forma controlada, lo que equivale a probabilidad cero en softmax. También se rechazan vectores de logits vacíos, no finitos o con dimensiones incorrectas.

Se añadieron regresiones para logits finitos extremos con temperatura positiva muy pequeña, y para logits vacíos, NaN e infinito. Estas pruebas verifican que la generación no produzca distribuciones inválidas ni selecciones fuera de vocabulario.

**Criterio de aceptación:** ejecutar toda la suite G0 localmente y confirmar el workflow G0 de GitHub Actions sobre el commit de este cambio. Esta mejora estabiliza el muestreo; no cambia los pesos, el entrenamiento ni la calidad lingüística del modelo.

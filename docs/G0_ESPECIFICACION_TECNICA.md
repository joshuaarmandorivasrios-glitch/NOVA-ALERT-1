# Nova — G0: especificación del primer experimento generativo

**Estado:** diseño preliminar; pendiente de implementación y benchmark del entorno.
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
| Parámetros estimados | alrededor de 120K, sujeto a implementación |
| Pesos | FP32 al inicio |
| Inicialización | aleatoria |
| Objetivo | predicción causal del siguiente token |

La cuenta final debe calcularse desde el modelo implementado y guardarse en el informe. 120K es una estimación de diseño, no una medición.

## 3. Tokenización inicial: byte-level

Para G0 se propone representar bytes UTF-8 con 256 IDs posibles. Esto evita fingir que ya tenemos un tokenizer BPE aprendido sobre un corpus suficiente y permite probar texto español con tildes y ñ.

Limitaciones: las palabras ocupan varios tokens; el contexto efectivo en palabras es corto; los bytes no equivalen a subpalabras lingüísticas. Esta opción valida el pipeline y no es la decisión definitiva para G1. El decodificador debe manejar secuencias UTF-8 incompletas de forma segura.

Más adelante se evaluará un tokenizer BPE/Unigram entrenado desde cero sobre corpus autorizado y diverso. Tokenizer y vocabulario se versionarán con cada checkpoint.

## 4. Datos y entrenamiento

G0 no debe entrenarse con benchmarks reservados de Alert 1, conversaciones privadas ni datos con licencia pendiente. Para verificar el pipeline se podrá usar un corpus diminuto sintético, redactado para la prueba. Ese resultado solo demuestra que el código memoriza/aprende un ejemplo pequeño; no demuestra competencia lingüística.

Antes de cualquier entrenamiento lingüístico: aprobar licencia y privacidad; deduplicar y separar train/validation por documento o fuente; mantener test fuera de la selección de hiperparámetros; registrar hash del dataset, configuración, semilla, versión y tokenizer; usar checkpoints reanudables y límites de recursos.

## 5. Pruebas de aceptación

- [ ] Codificación/decodificación conserva español, tildes, ñ, signos y emojis en secuencias completas.
- [ ] Dimensiones de entrada y salida correctas.
- [ ] La máscara causal impide que un token vea posiciones futuras.
- [ ] La pérdida se calcula solo sobre objetivos válidos.
- [ ] Forward y backward producen valores finitos.
- [ ] Los gradientes son finitos y al menos una matriz de pesos cambia tras un paso.
- [ ] En un microconjunto sintético, la pérdida de entrenamiento baja de forma reproducible.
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

1. Medir el entorno Android actual sin instalar dependencias pesadas.
2. Elegir framework tras un smoke test de compatibilidad.
3. Implementar tokenizer byte-level y pruebas de ida/vuelta.
4. Implementar Transformer G0 y pruebas matemáticas.
5. Ejecutar microentrenamiento sintético acotado.
6. Auditar resultados antes de abrir G1.

**Estado final:** especificación solamente. No hay código generativo, pesos ni entrenamiento G0 publicados todavía.
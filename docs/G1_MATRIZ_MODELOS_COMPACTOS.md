# Nova / Alert 1 — G-1: matriz de modelos compactos

**Fecha de investigación:** 2026-12-23  
**Estado:** shortlist documental; ningún modelo descargado, ejecutado o aprobado para producción.  
**Objetivo:** identificar un primer modelo autoregresivo que pueda evaluarse en español y eventualmente ejecutarse offline en Android.

## Criterios

1. Decoder-only causal y disponibilidad de pesos/tokenizer.
2. Soporte multilingüe con evidencia explícita para español.
3. Licencia del repositorio de pesos claramente declarada.
4. Tamaño compatible, al menos como hipótesis, con inferencia móvil cuantizada.
5. Ruta de inferencia Android documentada.
6. Separación entre licencia del modelo, licencia del corpus de preentrenamiento y permisos del corpus que Nova aporte en un ajuste futuro.

## Candidatos

| Modelo | Parámetros | Licencia declarada | Idiomas / arquitectura | Evaluación inicial |
|---|---:|---|---|---|
| Qwen3-0.6B | 0.6B | Apache-2.0 | Causal LM; Qwen declara soporte para 100+ idiomas/dialectos; 28 capas; contexto publicado 32.768 | **Primer candidato móvil para medir.** Menor que 1.7B y con orientación multilingüe. No se ha probado en el teléfono. |
| Qwen3-1.7B | 1.7B | Apache-2.0 | Causal LM; soporte declarado 100+ idiomas/dialectos; 28 capas; contexto publicado 32.768 | Candidato de calidad comparativa, con mayor coste esperado de RAM/almacenamiento. No es la primera opción móvil sin medición. |
| SmolLM2-360M | 0.36B aprox. | Apache-2.0 | Transformer decoder; su model card indica que entiende y genera principalmente inglés | Control de tamaño, pero **no recomendado** para el objetivo principal en español. |

## Fuentes primarias

- Qwen3-0.6B: https://huggingface.co/Qwen/Qwen3-0.6B — licencia, arquitectura, parámetros, idiomas y contexto declarados por el publicador.
- Qwen3-1.7B: https://huggingface.co/Qwen/Qwen3-1.7B — licencia, arquitectura, parámetros, idiomas y contexto declarados por el publicador.
- SmolLM2-360M: https://huggingface.co/HuggingFaceTB/SmolLM2-360M — licencia y limitación de orientación principalmente inglesa.
- GGUF oficial Qwen3-1.7B: https://huggingface.co/Qwen/Qwen3-1.7B-GGUF — variante GGUF y ejemplo de ejecución con llama.cpp.
- llama.cpp Android: https://github.com/ggml-org/llama.cpp/blob/master/docs/android.md — documentación de Android.
- llama.cpp build: https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md — target Android arm64-v8a.

## Hallazgos y cautelas

- Qwen3 es la opción más prometedora de esta primera comparación porque declara soporte multilingüe amplio y publica modelos de 0.6B y 1.7B bajo Apache-2.0.
- La licencia Apache-2.0 del repositorio del modelo no certifica por sí sola la licencia de cada dato de preentrenamiento, ni resuelve obligaciones sobre datos aportados por Nova. Deben conservarse los avisos y revisar el archivo LICENSE exacto de la revisión que se descargue.
- No cambiar tokenizer ni IDs especiales al adaptar pesos. Primero inspeccionar tokenizer, chat template, variante Base frente a Instruct y compatibilidad con el runtime.
- llama.cpp documenta soporte Android arm64-v8a y existe formato GGUF oficial para Qwen3. Esto demuestra una ruta técnica disponible, no rendimiento suficiente en el teléfono del usuario.
- El contexto máximo anunciado de 32.768 tokens no debe activarse por defecto en móvil: KV cache y memoria de trabajo crecen con el contexto. La ventana inicial debe fijarse mediante pruebas de RAM y latencia.
- La cuantización reduce el tamaño de pesos, pero no elimina memoria para KV cache, buffers, runtime ni sistema operativo. No se publican aquí estimaciones de rendimiento como si fueran medidas.
- SmolLM2-360M se conserva como control experimental de tamaño, no como opción principal: su ficha declara que el modelo es principalmente inglés.
- Un modelo preentrenado adaptado con datos autorizados daría lugar a una variante de Nova basada en pesos abiertos, no a un modelo creado íntegramente desde cero. Si el objetivo de propiedad total de pesos sigue siendo prioritario, el entrenamiento desde cero se mantiene como línea educativa separada.

## Recomendación provisional

**Evaluar primero Qwen3-0.6B en formato GGUF cuantizado con llama.cpp**, comparándolo con Qwen3-1.7B si el almacenamiento y RAM lo permiten. No descargar automáticamente ni modificar el baseline. Antes de cualquier ajuste, verificar la variante exacta (Base/Instruct), licencia y tokenizer; después medir inferencia real en Android.

Esta recomendación es solo para una prueba técnica inicial. No significa que Qwen3 ya sea Nova, que tenga el estilo hondureño deseado, que esté entrenado con nuestros corpus, ni que haya sido probado en el dispositivo.

## Pruebas pendientes antes de aprobar

- [ ] Confirmar modelo exacto, revisión/commit, LICENSE y tokenizer.
- [ ] Verificar archivo GGUF oficial y cuantizaciones disponibles; registrar tamaño real y hash.
- [ ] Descargar solo después de confirmar espacio libre y procedencia.
- [ ] Ejecutar prueba de carga y conversación breve en Android sin cerrar otras aplicaciones críticas.
- [ ] Medir RAM pico, latencia del primer token, tokens/segundo, temperatura y consumo de batería.
- [ ] Preparar 100–200 prompts humanos en español general y hondureño, revisados y reservados.
- [ ] Comparar coherencia multi-turno, seguimiento de instrucciones, repetición, incertidumbre y respuestas inventadas.
- [ ] Probar recuperación de contexto y validador WB-8 por separado; todavía no están integrados al modelo.
- [ ] Revisar si hay entorno gratuito real para LoRA/QLoRA; GitHub Actions CPU no debe considerarse entrenamiento LLM viable sin una prueba de recursos.

**Conclusión:** Qwen3-0.6B es el primer candidato a medir; aún no hay decisión de adopción. Alert 1 sigue siendo el clasificador existente y no se ha creado el generador de Nova.

# Nova / Alert 1 — G-1: matriz de referencias externas

**Fecha:** 2026-12-23  
**Estado:** referencias documentales; no son candidatos de adopción ni bases de entrenamiento.
**Decisión del proyecto:** el generador principal de Nova se entrenará desde inicialización aleatoria con tokenizer y pesos propios.

## Propósito limitado

Esta matriz conserva información de modelos externos solo para entender formatos, runtimes y puntos de comparación. Ninguno de estos modelos se convertirá en el cerebro de Nova, se usará como inicialización, ni se destilará en la línea oficial sin una nueva decisión explícita del usuario.

| Referencia | Tamaño publicado | Uso permitido en este proyecto | Decisión |
|---|---:|---|---|
| Qwen3-0.6B | 0.6B | Comparación externa opcional de calidad, formato y requisitos móviles | No adoptar ni usar pesos |
| Qwen3-1.7B | 1.7B | Referencia externa opcional, probablemente costosa para móvil | No adoptar ni usar pesos |
| SmolLM2-360M | ~0.36B | Referencia de tamaño; su ficha indica orientación principalmente inglesa | No adoptar ni usar pesos |

## Regla de procedencia

Una licencia abierta de pesos no convierte esos pesos en una creación propia ni garantiza por sí sola que todo dato de preentrenamiento tenga las condiciones deseadas. La ruta propia evita depender de pesos preentrenados, pero sigue necesitando corpus con permisos compatibles y recursos de entrenamiento.

## Recursos de inferencia

La documentación de llama.cpp para Android puede servir en el futuro como referencia de despliegue local. Esto no obliga a usar Qwen ni determina el framework de entrenamiento desde cero.

- Qwen3-0.6B: https://huggingface.co/Qwen/Qwen3-0.6B
- Qwen3-1.7B: https://huggingface.co/Qwen/Qwen3-1.7B
- SmolLM2-360M: https://huggingface.co/HuggingFaceTB/SmolLM2-360M
- llama.cpp Android: https://github.com/ggml-org/llama.cpp/blob/master/docs/android.md

**Conclusión:** la matriz no recomienda descargar ningún modelo externo. El trabajo principal será crear el tokenizer, la arquitectura y los pesos de Nova desde cero.

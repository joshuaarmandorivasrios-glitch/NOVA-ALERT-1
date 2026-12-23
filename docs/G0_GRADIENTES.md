# Nova G0 — gradiente de la pérdida

## Estado

Se añade una derivada analítica de la entropía cruzada respecto a los logits. Para cada posición válida, el gradiente es softmax(logits) menos el vector one-hot del objetivo, dividido entre el número de objetivos válidos. Las posiciones con `ignore_index` reciben gradiente cero.

## Alcance

- La función `next_token_cross_entropy_with_gradient` devuelve la pérdida media y una matriz de gradientes con la misma forma que los logits.
- La implementación calcula en float64 para reducir errores numéricos.
- No modifica logits ni parámetros.
- No propaga gradientes a través de las capas del Transformer.
- No implementa optimizador ni entrenamiento.

## Validación

Se incluyen pruebas de diferencias finitas, suma cero por fila, padding ignorado y ausencia de mutación de la entrada. La validación local en Termux y CI debe confirmarse antes de marcar este bloque como aprobado.

## Operaciones de capas

El módulo `nova_g0.ops` contiene backward analítico para:

- Capa lineal: gradientes de entrada, matriz de pesos y sesgo.
- LayerNorm: gradientes de entrada, `gamma` y `beta`.
- GELU aproximada con `tanh`: gradiente respecto a la entrada.

Las pruebas de estas operaciones comparan gradientes analíticos con diferencias finitas. Estas primitivas todavía no están conectadas al backward de las capas completas del Transformer ni actualizan sus parámetros.

## Atención causal

Se implementa `causal_attention_backward`, que calcula gradientes respecto a query, key y value, respetando la máscara causal. La prueba numérica compara los tres gradientes con diferencias finitas.

## Estado pendiente

Las operaciones lineales, LayerNorm, GELU y atención causal tienen backward por separado. Aún falta conectarlas en una caché de activaciones y recorrer en orden inverso los bloques Transformer completos. Todavía no hay actualización de parámetros ni entrenamiento integral validado.

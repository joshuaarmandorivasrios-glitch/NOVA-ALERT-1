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

## Backward del Transformer completo (implementación inicial)

`TransformerG0.forward_with_cache` ejecuta el forward y conserva cachés de las capas. `TransformerG0.backward` propaga gradientes desde logits a través de la cabeza de lenguaje, LayerNorm final, los bloques MLP y atención causal, y acumula gradientes de embeddings de token y posición.

`TransformerG0.parameter_arrays` expone los parámetros con nombres estables para que el optimizador pueda consumirlos posteriormente.

### Pruebas añadidas

- Equivalencia entre `forward` y `forward_with_cache`.
- Cobertura de forma y finitud de gradiente para cada parámetro.
- Comparación de un elemento de cada tensor de parámetros con diferencias finitas en un modelo pequeño.
- Integración de la derivada de entropía cruzada con el backward del modelo.
- Rechazo de gradientes de logits con forma incorrecta o valores no finitos.

### Estado

La implementación y las pruebas están publicadas, pero aún requieren ejecución en CI y en Termux antes de considerarse verificadas. No se ha añadido optimizador ni actualización de pesos. El siguiente hito, después de validar este backward, será un optimizador pequeño con pruebas de actualización, estabilidad y descenso de pérdida en un corpus sintético de prueba.


## Optimizador Adam inicial

Se incorpora `nova_g0.optimizer.Adam`, un optimizador NumPy con momentos de primer y segundo orden, corrección de sesgo y estado independiente por nombre de parámetro.

### Contrato de seguridad

- Exige que las claves de parámetros y gradientes coincidan exactamente.
- Comprueba tipo, forma, finitud y capacidad de escritura antes de actualizar.
- Rechaza cambios en el conjunto de parámetros después de inicializar el estado.
- Calcula todos los candidatos antes de modificar cualquier parámetro, evitando actualizaciones parciales por errores de validación o desbordamiento.
- Actualiza los arrays in-place y mantiene estados FP32/FP64 del mismo tipo que cada parámetro.
- No incluye weight decay, clipping, scheduler ni persistencia del estado; se evaluarán por separado.

### Pruebas

`tests/test_nova_g0_optimizer.py` cubre el primer paso con corrección de sesgo, descenso de una función cuadrática sintética, varios tensores, validaciones y atomicidad ante gradientes inválidos. También conecta pérdida → backward completo → Adam → actualización real de parámetros de un Transformer pequeño.

Este smoke test sintético valida el mecanismo de optimización, no demuestra capacidad lingüística ni autoriza entrenamiento con corpus reales.

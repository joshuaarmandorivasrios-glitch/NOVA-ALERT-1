# Nova G2 — entrenamiento por lotes, épocas y checkpoints

## G2.1 — entrenamiento por lotes

Se añade `nova_g0.batching.train_batch_step` para realizar una actualización de Adam por lote con secuencias de longitudes variables.

- Cada secuencia se valida antes del primer forward; un lote inválido no actualiza parámetros ni el estado del optimizador.
- Cada pérdida y gradiente de secuencia se pondera por su número de tokens objetivo.
- Los gradientes se acumulan en precisión float64 y se promedian por el total de tokens del lote.
- El clipping de norma global se aplica una sola vez al gradiente agregado.
- Adam realiza exactamente una actualización por llamada.

## G2.2 — ciclo determinista por épocas

Se añade `train_epochs`, que recorre el dataset en el orden recibido y llama al entrenador por lotes.

- Conserva el último lote parcial.
- Valida el dataset completo antes de la primera actualización.
- Devuelve métricas por lote con época, índice y contador Adam.
- No baraja los ejemplos.

## G2.3 — checkpoints por época y reanudación

Se añade `train_epochs_checkpointed` en `nova_g0.checkpoint_training`.

Ejemplo de uso:

```python
from nova_g0 import Adam, TransformerG0, train_epochs_checkpointed

history = train_epochs_checkpointed(
    model,
    Adam(learning_rate=0.001),
    token_sequences,
    epochs=5,
    batch_size=8,
    checkpoint_path="checkpoints/nova-g0.npz",
)
```

Para continuar hasta un total de diez épocas, usando el mismo dataset y configuración:

```python
history = train_epochs_checkpointed(
    model,
    optimizer,
    token_sequences,
    epochs=10,
    batch_size=8,
    checkpoint_path="checkpoints/nova-g0.npz",
    resume=True,
)
```

- Guarda un checkpoint atómico al terminar cada época completa.
- Persiste pesos, configuración, semilla y estado completo de Adam.
- Guarda la época completada, SHA-256 del dataset, tamaño de lote y clipping.
- Al reanudar, comprueba identidad del dataset y compatibilidad de modelo/parámetros de entrenamiento antes de modificar el modelo recibido.
- Restaura pesos y momentos Adam y continúa desde la siguiente época.
- `epochs` representa el total de épocas objetivo, no las épocas adicionales.
- Si el proceso se interrumpe durante una época, se reanuda desde el último checkpoint completo y se repite esa época.

El checkpoint no incluye el corpus ni sus textos, solo su huella SHA-256. El usuario debe conservar el dataset original y proporcionar exactamente la misma secuencia de entrenamiento al reanudar.

## Límites y seguridad

Estos componentes procesan secuencias de IDs ya preparadas; no cargan ni autorizan por sí solos el corpus histórico de Alert 1. No incorporan scheduler ni barajado. Las pruebas sintéticas verifican la mecánica del entrenamiento y la reanudación, no la calidad lingüística del modelo. La procedencia, licencias y privacidad del corpus real requieren auditoría humana.

## Validación requerida en Termux

```bash
python -m unittest discover -s tests -p 'test_nova_g0_checkpoint_training.py' -v
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v
```

La aprobación requiere ambas ejecuciones locales y GitHub Actions en verde.

# Nova G2.1 — entrenamiento por lotes

## Alcance

Se añade `nova_g0.batching.train_batch_step` para realizar una actualización de Adam por lote con secuencias de longitudes variables.

- Cada secuencia se valida antes del primer forward; un lote inválido no actualiza parámetros ni el estado del optimizador.
- Cada pérdida y gradiente de secuencia se pondera por su número de tokens objetivo.
- Los gradientes se acumulan en precisión float64 y se promedian por el total de tokens del lote.
- El clipping de norma global se aplica una sola vez al gradiente agregado.
- Adam realiza exactamente una actualización por llamada.
- Se devuelven pérdida media ponderada por token, norma del gradiente, tokens, secuencias, número de paso y estado de clipping.

## Límites

Este bloque no incorpora padding ni máscaras para tensores de lote; procesa secuencias individualmente y acumula gradientes. No implementa barajado, epochs, scheduler, división automática de corpus, entrenamiento distribuido ni persistencia/reanudación de checkpoints. Tampoco autoriza todavía el uso del corpus histórico de Alert 1.

## Validación requerida

Ejecutar en Termux:

```bash
python -m unittest discover -s tests -p 'test_nova_g0_batching.py' -v
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v
```

La aprobación requiere que ambas ejecuciones terminen correctamente en el entorno local y que CI esté en verde. Las pruebas sintéticas validan la mecánica del lote, no la calidad lingüística del modelo.


## G2.2 — ciclo determinista por épocas

Se añade `train_epochs`, que recorre el dataset completo en el orden recibido y llama al entrenador por lotes.

- Acepta número de épocas y tamaño máximo del lote.
- Conserva el último lote parcial cuando el total de ejemplos no es divisible por batch_size.
- Valida el dataset completo antes de realizar actualizaciones.
- Devuelve métricas por lote, con época, índice de lote y contador Adam.
- No baraja los datos; el orden es reproducible.

No incluye todavía checkpoints automáticos, reanudación desde una época, scheduler ni barajado con semilla. Sigue sin consumir corpus real.

Pruebas locales requeridas:

```bash
python -m unittest discover -s tests -p 'test_nova_g0_batching.py' -v
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v
```

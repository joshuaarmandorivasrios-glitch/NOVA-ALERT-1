# NOVA G0.28 — integración pública y benchmark de KV cache

## Objetivo
Conectar la ruta incremental de G0.27 con la API pública de generación y añadir una comparación reproducible en el dispositivo objetivo.

## Cambios
- `nova_g0.generation.generate(..., use_cache=False)` conserva por defecto la ruta anterior.
- `use_cache=True` delega en `generate_cached` sin duplicar validaciones ni el muestreador.
- La importación local evita el ciclo entre `generation` e `inference`.
- Las pruebas cubren equivalencia greedy y sampling, rollover de contexto y validación estricta del flag.
- `scripts/benchmark_nova_g0_28_inference.py` compara ambas rutas con el mismo modelo, prompt, semilla y salida greedy; informa mediana, p95 y tokens/segundo.

## Límites
- El benchmark usa IDs sintéticos y no mide calidad ni comprensión del español.
- La caché consume memoria adicional. El script no mide RAM pico.
- Los tiempos deben medirse en el Android real; no se presupone una mejora universal.
- No se entrenan pesos ni se incorporan borradores o corpus pendientes.
- Se mantienen intactos checkpoints, corpus y estado de aprobación.

## Validación en Termux
```bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1
python -m unittest tests.test_nova_g0_generation tests.test_nova_g0_27_kv_cache_inference -v || exit 1
python scripts/benchmark_nova_g0_28_inference.py --repeats 3 --prompt-length 24 --new-tokens 24 || exit 1
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v || exit 1
git status --short --branch
```

## Criterios de aceptación
- La API pública genera la misma secuencia con y sin caché para las pruebas deterministas.
- El muestreo con semilla conserva reproducibilidad.
- El rollover de contexto mantiene equivalencia con el forward completo.
- La suite G0 completa no presenta regresiones.
- El resultado de benchmark se registra en el dispositivo; una mejora de velocidad solo se afirma si los datos la respaldan.

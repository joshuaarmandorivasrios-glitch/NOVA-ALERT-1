# NOVA G0.20 — paquete original de ejemplos y validadores por tarea

## Objetivo

G0.20 inicia una fuente de datos nueva, pequeña y completamente separada del corpus externo SFT-General-Spanish-50K. Incluye 18 ejemplos redactados específicamente para NOVA: matemáticas, explicación, diálogo contextual, resumen, reescritura y programación.

No se reutilizan conversaciones privadas, la muestra G0.18 ni respuestas del dataset CC BY. No se afirma que el paquete tenga una licencia de distribución definitiva: el estado de licencia queda como `TBD` y requiere decisión explícita del propietario/revisión correspondiente.

## Validación por familia

- Matemáticas: recalcula la operación y contrasta el resultado numérico.
- Explicación: exige conceptos esenciales explícitos.
- Diálogo: exige que la respuesta utilice detalles concretos del contexto.
- Resumen y reescritura: exige preservar datos declarados de la fuente y rechaza detalles prohibidos de forma explícita.
- Programación: comprueba los elementos de código esenciales para cada solución.

El validador también comprueba IDs únicos, ausencia de respuestas idénticas ante prompts distintos, roles, contenido no vacío y señales conocidas de privacidad. Estas comprobaciones son reglas mecánicas; no certifican por sí solas calidad, factualidad, estilo ni corrección semántica completa.

## Estado y límites

- Los 18 registros están pendientes de revisión editorial.
- La licencia queda `TBD`; no se asigna CC0, CC BY ni otra licencia automáticamente.
- No se generan registros aprobados.
- No se modifica el cargador de diálogos aprobados, el corpus externo, los pesos ni los checkpoints.
- No se inicia entrenamiento ni se conectan estos registros al trainer.
- La revisión humana debe comprobar utilidad, precisión, claridad, diversidad, fidelidad y condiciones de uso.

## Ejecutar en Termux

```bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1
python -m unittest tests.test_nova_g0_20_seed_pack -v || exit 1
python scripts/validate_nova_g0_20_seed_pack.py || exit 1
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v || exit 1
```

La salida esperada de la validación es 18 registros, tres por familia, cero respuestas duplicadas detectadas, cero señales de privacidad y entrenamiento bloqueado.

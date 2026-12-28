# NOVA G0.3 — auditoría de generalización

**Estado:** auditoría diagnóstica añadida; pendiente de ejecución local y CI.

## Objetivo

Separar tres resultados que no deben mezclarse:

1. Ajuste sobre secuencias usadas durante entrenamiento.
2. Transferencia de incrementos conocidos a inicios reservados.
3. Extrapolación a un incremento ausente del entrenamiento.

Los datos son secuencias modulares sintéticas de ocho IDs. No son español ni una medición de comprensión lingüística.

## Diseño

- Entrenamiento: incrementos 1 y 2, inicios 0–5.
- Reserva A: incrementos 1 y 2, inicios 6–7.
- Reserva B: incremento 3, todos los inicios.
- Cinco semillas predeterminadas: 11, 29, 41, 73 y 101.
- 240 actualizaciones Adam por semilla.
- Exactitud contextual desde la tercera posición, después de disponer de dos IDs.
- Oráculo algorítmico transparente como control de que la regla es recuperable.

El informe calcula además el solapamiento de transiciones dirigidas entre entrenamiento y cada reserva. Por eso la reserva A no se describe como completamente independiente: reserva secuencias/inicios, pero puede compartir transiciones.

## Ejecución en Termux

    cd ~/NOVA-ALERT-1
    python scripts/run_nova_g0_3_generalization_audit.py

Para guardar un informe local privado:

    python scripts/run_nova_g0_3_generalization_audit.py --json-output ~/nova-g0-3-audit.json

El archivo se crea en modo exclusivo: no sobrescribe uno existente. El informe JSON contiene configuración, resultados por semilla, medias, desviaciones y auditoría de solapamiento. Mantenerlo fuera del repositorio.

Se puede hacer una prueba rápida:

    python scripts/run_nova_g0_3_generalization_audit.py --steps 10 --seeds 11,29

## Decisión de ingeniería

Esta entrega no cambia pesos, arquitectura, optimizador, corpus ni entrenamiento conversacional. Primero hace explícitos los límites de los conjuntos de evaluación y deja un informe reproducible. Las mejoras de arquitectura o currículo se elegirán después de comparar estos resultados; no se aumentarán parámetros ni épocas a ciegas.

## Pruebas

    python -m unittest tests.test_nova_g0_3_generalization_audit -v
    python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v

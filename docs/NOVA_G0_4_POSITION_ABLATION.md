# NOVA G0.4 — ablación de embeddings posicionales

**Estado:** experimento diagnóstico implementado; requiere ejecución local y CI.

## Pregunta
¿La tabla de embeddings posicionales absolutos contribuye al fallo de generalización en esta tarea modular sintética?

## Diseño controlado
Se comparan dos condiciones con los mismos datos, semillas, arquitectura, optimizador y número de actualizaciones:
- **Baseline:** Transformer G0 sin cambios.
- **Ablación:** \`position_embedding\` se mantiene exactamente en cero después de cada actualización Adam y durante evaluación.

Conjuntos:
- Entrenamiento: incrementos 1 y 2, inicios 0–5.
- Regla vista / inicios reservados: incrementos 1 y 2, inicios 6–7.
- Regla nueva: incremento 3, todos los inicios.

Configuración: semillas 11, 29, 41, 73 y 101; 240 actualizaciones por condición y semilla.

## Ejecución
    python scripts/run_nova_g0_4_position_ablation.py
    python -m unittest tests.test_nova_g0_4_position_ablation -v
    python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v

Informe privado opcional:
    python scripts/run_nova_g0_4_position_ablation.py --json-output ~/nova-g0-4-position-ablation.json

El informe se crea en modo exclusivo y no sobrescribe archivos existentes.

## Interpretación y límites
La ablación es una intervención diagnóstica de un solo componente. Si mejora la reserva, será evidencia de que la codificación posicional absoluta afecta esta tarea concreta; no demuestra que sea la causa única ni que una arquitectura sin posiciones sea mejor para lenguaje. Si no mejora, esa hipótesis pierde apoyo en esta prueba.

Los datos son sintéticos y no miden español, diálogo ni razonamiento general. No se cambia la arquitectura predeterminada, checkpoints, corpus ni entrenamiento de producción. Ningún resultado se incorpora al entrenamiento.

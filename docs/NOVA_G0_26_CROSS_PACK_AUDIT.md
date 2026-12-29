# NOVA G0.26 — paquete conversacional y auditoría cruzada

## Objetivo
Consolidar el control de calidad de G0.24 y G0.25 antes de ampliar el corpus. La auditoría detecta IDs repetidos, respuestas idénticas, candidatos de similitud, familias y estados de revisión inconsistentes entre paquetes.

## Implementación
- Lee los dos paquetes originales y la política original-first G0.23.
- Comprueba conteos, estado de borrador y bloqueo de entrenamiento.
- Comprueba IDs únicos y procedencia pendiente entre paquetes.
- Cuenta respuestas y familias sin volcar textos al reporte.
- Detecta respuestas idénticas y candidatos aproximados con SequenceMatcher.
- La similitud aproximada solo genera señales para revisión humana; no declara plagio, duplicación semántica ni rechazo.
- Falla de forma cerrada si la política permite entrenamiento o registra elementos aprobados/elegibles.
- No modifica datos, cargadores, pesos ni checkpoints.

## Límites
La auditoría mecánica no demuestra calidad conversacional, corrección factual, originalidad jurídica, privacidad total ni titularidad. La ausencia de coincidencias no constituye aprobación.

## Ejecutar en Termux
```bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1
python -m unittest tests.test_nova_g0_26_six_turn_original_dialogue_pack -v || exit 1
python scripts/validate_nova_g0_26_six_turn_original_dialogue_pack.py || exit 1
python -m unittest tests.test_nova_g0_26_cross_pack -v || exit 1
python scripts/audit_nova_g0_26_cross_pack.py || exit 1
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v || exit 1
git status --short --branch
```

## Decisión
G0.26 entrega una auditoría agregada reproducible y un gate de seguridad. No abre el entrenamiento. La siguiente expansión debe responder a hallazgos y revisión humana real, no aumentar volumen por sí solo.


## Paquete G0.26 de seis turnos

Además de la auditoría agregada, G0.26 incorpora 16 diálogos originales asistidos por IA, dos por cada una de ocho familias. Cada diálogo contiene seis turnos completos (12 mensajes), con 96 respuestas del asistente sujetas a comprobación estructural mediante anclajes. Las familias cubren continuidad larga, restricciones acumulativas, corrección y recálculo, desambiguación, incertidumbre y evidencia, planificación multietapa, depuración iterativa y transformación fiel.

El paquete tiene validador y pruebas negativas propias. Su procedencia individual, privacidad, revisión editorial, semántica y derechos permanecen pendientes. No está conectado al entrenador y declara cero registros elegibles.

La auditoría conjunta ahora cubre G0.24, G0.25 y G0.26: 64 diálogos y 216 respuestas del asistente. Este conteo es estructural; no significa que las respuestas hayan sido aprobadas por una persona.

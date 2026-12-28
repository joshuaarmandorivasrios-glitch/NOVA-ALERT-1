# NOVA G0.22 — banco original contextual de tres turnos

## Objetivo
Añadir diálogos sintéticos originales de tres turnos para ejercitar continuidad, actualización de restricciones, desambiguación, seguimiento de estado, incertidumbre, razonamiento multidato, fidelidad y adaptación de estilo.

## Contenido
- 16 diálogos, dos por cada una de ocho familias.
- Seis mensajes por diálogo: user/assistant/user/assistant/user/assistant.
- 48 respuestas assistant comprobadas mediante anclajes literales.
- Contenido sintético original; no procede de conversaciones privadas ni del corpus externo.

## Seguridad y límites
El validador exige esquema, 16 IDs únicos, dos diálogos por familia, roles alternos, tres turnos completos, anclajes por respuesta, respuestas finales no duplicadas, ausencia de señales conocidas de privacidad y procedencia original. Los anclajes no demuestran corrección semántica ni naturalidad: hace falta revisión humana.

Todos los registros permanecen con revisión editorial pendiente y licencia TBD/pending. No se aprueban, no se conectan al cargador de entrenamiento, no modifican pesos ni checkpoints y no habilitan entrenamiento.

## Ejecutar en Termux
```bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1
python -m unittest tests.test_nova_g0_22_contextual_dialogue_seed_pack -v || exit 1
python scripts/validate_nova_g0_22_contextual_dialogue_seed_pack.py || exit 1
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v || exit 1
git status --short --branch
```

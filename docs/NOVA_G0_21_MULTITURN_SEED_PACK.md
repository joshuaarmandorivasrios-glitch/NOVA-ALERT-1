# NOVA G0.21 — banco original de diálogos multi-turno

## Objetivo
Añadir diálogos sintéticos originales de varios turnos para ejercitar continuidad contextual, correcciones, aclaraciones y seguimiento del estado de tareas. El banco no procede de conversaciones privadas ni del corpus externo.

## Contenido
- 12 diálogos, 3 por familia.
- 4 mensajes por diálogo: user/assistant/user/assistant.
- 24 respuestas del asistente comprobadas mediante anclajes explícitos por turno.
- Familias: seguimiento de contexto, corrección/actualización, aclaración de ambigüedad y estado de tarea.
- El validador comprueba roles alternos, IDs, anclajes por respuesta, duplicación de respuestas finales, señales conocidas de privacidad y procedencia.

## Seguridad y límites
Todos los registros quedan con revisión editorial pendiente y licencia TBD/pending. No se crean registros aprobados, no se conecta el paquete al cargador de diálogos aprobados, no se ejecuta entrenamiento y no se modifican pesos ni checkpoints. Los anclajes automáticos solo comprueban presencia literal; no demuestran que la respuesta sea semánticamente correcta, natural o completa. Hace falta revisión humana.

## Ejecutar en Termux
```bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1
python -m unittest tests.test_nova_g0_21_multiturn_seed_pack -v || exit 1
python scripts/validate_nova_g0_21_multiturn_seed_pack.py || exit 1
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v || exit 1
```

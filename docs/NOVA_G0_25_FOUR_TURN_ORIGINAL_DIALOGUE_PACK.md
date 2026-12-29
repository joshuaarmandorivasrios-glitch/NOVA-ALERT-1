# NOVA G0.25 — diálogos originales de cuatro turnos

## Objetivo
Ampliar el corpus original-first con conversaciones de cuatro turnos completos para probar continuidad de contexto, acumulación y cambio de restricciones, corrección de datos, desambiguación, seguimiento de tareas, razonamiento verificable, fidelidad a fuentes y depuración iterativa básica.

## Contenido
- 24 diálogos originales asistidos por IA, tres por cada una de ocho familias.
- Ocho mensajes por diálogo: user/assistant repetido cuatro veces.
- 96 respuestas del asistente comprobadas mediante anclajes literales.
- Español general neutro; sin fuentes externas ni conversaciones privadas.
- Procedencia individual alineada con la política G0.23.
- Revisión humana, semántica, similitud, privacidad y derechos pendientes.

## Límites de validación
El validador comprueba estructura, roles, distribución, procedencia, anclajes, privacidad heurística, duplicados y bloqueo de entrenamiento. No puede demostrar por sí solo que el diálogo sea natural, que el razonamiento sea semánticamente correcto en todos los contextos ni que exista exclusividad jurídica. Los anclajes son controles mecánicos, no una aprobación humana.

## Seguridad
Todos los registros siguen como borradores asistidos por IA. No se conectan al cargador ni al entrenador, no modifican pesos ni checkpoints y no habilitan entrenamiento. No se incorporan conversaciones privadas ni fuentes externas.

## Ejecutar en Termux
```bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1
python -m unittest tests.test_nova_g0_25_four_turn_original_dialogue_pack -v || exit 1
python scripts/validate_nova_g0_25_four_turn_original_dialogue_pack.py || exit 1
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v || exit 1
git status --short --branch
```

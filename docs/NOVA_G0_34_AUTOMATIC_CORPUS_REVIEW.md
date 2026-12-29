# NOVA G0.34 — preanálisis automático y triaje del corpus

G0.34 añade un revisor local para analizar los 64 borradores G0.24–G0.26 sin APIs externas ni transmisión de textos.

## Revisa
- Mensajes vacíos, cortos/largos, palabras repetidas, delimitadores y marcadores pendientes.
- Sugerencias editoriales conservadoras, sin editar automáticamente.
- Aritmética explícita sencilla.
- Señales heurísticas de privacidad sin copiar valores detectados al informe.
- Respuestas idénticas o muy similares.
- Transparencia del contenido asistido por IA y referencias de procedencia.

## Límites
No comprende toda la semántica, no verifica hechos externos, no demuestra originalidad, no detecta toda información privada ni determina derechos/licencias. La ausencia de alertas no equivale a aprobación. Cada una de las cinco puertas humanas sigue pendiente de decisión explícita. Las señales de similitud son candidatos, no declaraciones de plagio.

## Termux
```bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1
python -m unittest tests.test_nova_g0_34_auto_review -v
python scripts/auto_review_nova_original_corpus.py
```

El informe se guarda por defecto fuera del repositorio en ~/.nova/reviews/automatic-corpus-review.json. No sobrescribe un informe existente; usa --output con otro nombre para guardar otra ejecución. Para imprimir sin guardar usa --no-save.

No modifica fuentes originales, decisiones humanas, historial ni correcciones. No exporta corpus ni inicia entrenamiento. Los informes no incluyen el texto de los diálogos ni los valores detectados por privacidad.

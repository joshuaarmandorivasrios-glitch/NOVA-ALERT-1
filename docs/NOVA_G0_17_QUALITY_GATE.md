# NOVA G0.17 — control de calidad y cola editorial

## Objetivo

Convertir las señales del corpus completo en una cola de trabajo revisable, sin convertir heurísticas en aprobaciones automáticas. G0.17 analiza los tres archivos pendientes de G0.14 y usa el registro de propuestas G0.16 como prioridad humana ya revisada.

## Ejecución en Termux

~~~bash
cd ~/NOVA-ALERT-1 || exit 1
python scripts/prepare_nova_g0_spanish_dataset.py \\
  --input-dir "$HOME/nova-spanish-source" \\
  --output-dir "$HOME/nova-spanish-review-v2"
python -m unittest tests.test_nova_g0_17_quality_gate -v
python scripts/audit_nova_g0_17_quality_gate.py \
  --review-dir "$HOME/nova-spanish-review-v2" \
  --registry data/reviews/nova_g0_16_editorial_proposal.json \
  --output-dir "$HOME/nova-g0-17-quality-v1"
~~~

El directorio de revisión debe contener train.pending.jsonl, validation.pending.jsonl y test.pending.jsonl. La salida debe ser nueva y estar fuera del repositorio.

## Señales calculadas

- Mensajes con placeholders reconocibles.
- Mensajes de más de 5,000 caracteres.
- Respuestas del asistente de menos de 40 caracteres.
- Etiquetas literales prioridad: dentro de respuestas.
- Respuestas exactas repetidas cinco o más veces dentro de una partición.
- Diálogos idénticos tras normalizar espacios y mayúsculas.
- Señales heurísticas de privacidad mediante el escáner existente.
- Las 30 propuestas G0.16 se identifican en la cola para que no se pierdan.

Las señales son indicadores de revisión. Una respuesta breve o repetida puede ser perfectamente válida. Este paso no evalúa verdad factual, fidelidad semántica, coherencia contextual ni paráfrasis.

## Artefactos

- quality_report.json: agregados por partición, categorías de señales y estado de seguridad.
- train_review_queue.csv: solo IDs de train, familia, dominio, señales y propuesta G0.16; nunca incluye texto de conversación.
- manifest.json: hashes SHA-256 del informe, la cola y el registro editorial.

Validation y test se analizan para agregados; sus IDs y textos no se exportan. La cola de revisión se limita a train para evitar exponer ejemplos de evaluación.

## Protecciones

- Exige que todos los registros sigan con revisión editorial y licencia pendientes.
- Rechaza IDs duplicados, diálogos mal alternados y IDs G0.16 que no existan.
- Rechaza cualquier intento de marcar el corpus como aprobado o elegible para entrenamiento.
- No descarga datos, no modifica JSONL de entrada, no cambia pesos y no entrena.
- No escribe dentro del repositorio ni sobrescribe resultados anteriores.
- La salida no contiene contenido conversacional.

## Estado

G0.17 produce una priorización reproducible; no sustituye la revisión humana. Aprobación editorial: pendiente. Revisión de licencia: pendiente. Entrenamiento: bloqueado.

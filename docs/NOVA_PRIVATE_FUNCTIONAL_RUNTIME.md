# NOVA privada funcional — runtime conversacional propio

## Alcance de este bloque

Este bloque conecta componentes existentes de G0 en un flujo local de extremo a extremo:

1. Tokenización byte-level UTF-8 (256 IDs, compatible con los checkpoints G0).
2. Construcción de ejemplos conversacionales desde JSONL aprobado.
3. Máscara de pérdida para entrenar únicamente bytes de respuestas de NOVA; los mensajes del usuario sirven como contexto.
4. Entrenamiento por lotes con Adam, clipping de gradiente y validación reservada.
5. Checkpoint comprimido sin pickle, con pesos y estado Adam, guardado atómicamente.
6. Checkpoint más reciente y mejor checkpoint según validation loss.
7. Reanudación solo si coinciden arquitectura, tokenizer, datasets y parámetros relevantes.
8. Runtime conversacional offline que genera con el Transformer propio y caché KV.
9. Historial de conversación separado del checkpoint de conocimiento aprendido, con guardado/restauración local.

No se usa una API de ChatGPT, Claude, Qwen ni otro modelo externo para generar respuestas.

## Límite importante: el modelo todavía debe aprender

Un Transformer recién inicializado tiene pesos aleatorios. Crear el runtime no lo convierte automáticamente en un asistente útil. La calidad depende de un corpus original suficiente, revisado, diverso y aprobado, además de entrenamiento y evaluación.

En esta rama no se ha aprobado automáticamente ningún borrador. No se importan conversaciones privadas ni se entrena con los ejemplos de prueba. El entrenamiento requiere confirmación explícita y dos JSONL separados.

## Gate de datos obligatorio

Cada registro debe tener:

- schema_version: nova-own-data-v1.
- example_id: identificador único dentro de cada split.
- messages: mensajes alternados user, assistant, comenzando por user y terminando por assistant.
- quality.review_status: approved solo después de revisión editorial humana.
- quality.privacy_status: approved solo después de revisión de privacidad humana.
- provenance.license_review: approved solo después de revisar procedencia y derechos.

El cargador falla cerrado si falta cualquiera de las aprobaciones. El estado escrito en JSONL es una declaración del revisor, no una verificación automática de derechos. No marques un campo como aprobado si no has realizado esa revisión.

Ejemplo de estructura (texto ilustrativo; no es un corpus aprobado):

~~~json
{
  "schema_version": "nova-own-data-v1",
  "example_id": "train-0001",
  "messages": [
    {"role": "user", "content": "Hola, ¿cómo estás?"},
    {"role": "assistant", "content": "¡Hola! Estoy lista para ayudarte."}
  ],
  "quality": {
    "review_status": "approved",
    "privacy_status": "approved",
    "synthetic": true
  },
  "provenance": {
    "license_review": "approved"
  }
}
~~~

Usa pending o needs_review mientras cualquier revisión siga incompleta. Mantén los registros de validación en un archivo separado y nunca los copies al split de entrenamiento.

## Preparación y corrección de los borradores originales

Los paquetes de borradores no se editan directamente. Antes de aprobar un registro, corrige los mensajes necesarios con el flujo local documentado en `docs/NOVA_ORIGINAL_CORPUS_HUMAN_REVIEW.md`:

```bash
python scripts/review_nova_original_corpus.py edit \
  --record-id nova-g024-001 \
  --message-index 0 \
  --editor-id josh-local \
  --replacement '¿Qué diferencia hay entre ahorrar e invertir?' \
  --reason 'Corrección gramatical'
```

Las correcciones se almacenan en `~/.nova/reviews/original-corpus-overrides.jsonl`, nunca en Git. La herramienta registra versiones y hashes, invalida las aprobaciones anteriores del registro editado y obliga a revisar otra vez el contenido vigente. El exportador usa esos mensajes corregidos y conserva su hash/versión en la procedencia. El escáner de privacidad es heurístico y no sustituye la revisión humana.

## Entrenamiento en Termux

Desde la raíz del repositorio:

~~~bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1

python scripts/nova_private.py train \
  --train data/nova_private/train.approved.jsonl \
  --validation data/nova_private/validation.approved.jsonl \
  --checkpoint models/nova-private.npz \
  --epochs 10 \
  --batch-size 1 \
  --context 128 \
  --d-model 32 \
  --layers 2 \
  --d-ff 64 \
  --confirm-training
~~~

La primera ejecución usa --batch-size 1 para limitar memoria en Android. No aumentes el tamaño del modelo ni las épocas sin medir RAM, tiempo, temperatura y batería. Si se interrumpe el entrenamiento, repite con los mismos datos y parámetros añadiendo --resume. El checkpoint .best.npz se elige por menor pérdida de validación.

Para iniciar el chat offline:

~~~bash
python scripts/nova_private.py chat \
  --checkpoint models/nova-private.best.npz
~~~

El historial se guarda localmente en ~/.nova/private-session.json. Usa /guardar, /limpiar o /salir. El checkpoint contiene los parámetros aprendidos; el archivo de sesión contiene únicamente el historial conversacional. No subas ninguno a GitHub.

## Validación técnica

~~~bash
python -m unittest tests.test_nova_g0_dialogue_data tests.test_nova_g0_private_runtime -v
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v
git status --short --branch
~~~

Las pruebas comprueban gate de confirmación, privacidad, separación train/validation, creación/reanudación de checkpoints, carga del modelo, generación local y persistencia del historial.

## Límites conocidos y siguiente salto

- El runtime actual usa ByteTokenizer para conservar compatibilidad con el vocabulario 256 de G0.
- El BPE G0.30 sigue siendo experimental y no puede conectarse a estos checkpoints sin entrenar un modelo nuevo con embeddings y cabeza de salida del tamaño del vocabulario BPE.
- El modelo pequeño es un prototipo para conversación básica, no un modelo comparable a asistentes comerciales.
- No hay todavía memoria semántica de largo plazo, uso de herramientas ni recuperación documental en este runtime. Esos son objetivos de NOVA Avanzada.
- No se declara calidad lingüística, capacidad factual ni velocidad Android sin ejecutar el entrenamiento y probarlo en el dispositivo.
- La futura edición pública/comercial se mantiene separada del modelo privado.

## Criterio de salida de NOVA funcional

La versión se considerará funcional solo después de:
1. aprobar manualmente datos originales de entrenamiento y validación;
2. entrenar y guardar un checkpoint;
3. cargarlo en el runtime sin servicios externos;
4. probar conversaciones nuevas de varios turnos;
5. guardar, cerrar y restaurar el historial;
6. evaluar ejemplos reservados que nunca entraron al entrenamiento;
7. registrar errores, pérdidas, latencia, memoria y calidad observada.

La suite de pruebas de código, por sí sola, no sustituye estos criterios.

# NOVA G0.1 — Puente de diálogos aprobados a entrenamiento

**Estado:** implementado en GitHub; pendiente de CI y validación local en Termux.  
**Prioridad de producto:** cerebro generativo propio; J2.6 queda pausado.  
**Modelo:** TransformerG0 desde inicialización aleatoria; tokenizer byte-level UTF-8 de 256 IDs.

## 1. Objetivo

Conectar el formato de diálogos de NOVA OWN DATA con el entrenador causal que ya existe en nova_g0, sin usar respuestas prefabricadas como sustituto del modelo y sin entrenar contenido que no haya pasado revisión.

Este bloque no entrena pesos. Prepara ejemplos y máscaras para que el entrenador actual pueda calcular la pérdida solo sobre los bytes de las respuestas del asistente.

## 2. Módulo nuevo

Archivo: nova_g0/dialogue_data.py

API pública:
- ApprovedDialogue: ID estable y mensajes normalizados.
- DialogueTrainingExample: IDs de bytes y máscara booleana de objetivos.
- load_approved_dialogues(path): lector JSONL con validación estricta.
- build_dialogue_training_examples(dialogues, tokenizer, max_context, target_chunk_size): serialización y fragmentación por contexto.
- to_training_arrays(examples): conversión a listas compatibles con train_batch_step() y train_epochs().

La API se exporta desde nova_g0/__init__.py.

## 3. Puerta de aprobación

Cada registro debe cumplir:
- schema_version igual a nova-own-data-v1.
- example_id no vacío y único.
- mensajes alternos user/assistant, empezando por user y terminando por assistant.
- contenido textual no vacío.
- quality.review_status igual a approved.
- provenance.license_review igual a approved.

El cargador falla cerrado: un registro pendiente, rechazado, malformado o duplicado detiene la carga. No filtra silenciosamente filas para aparentar que el resto del dataset está listo.

**Estado real:** el piloto V3 contiene 12 registros en needs_revision y license_review=pending. Por diseño, el cargador lo rechazará. No cambiar los estados para hacer pasar el pipeline; primero debe realizarse revisión editorial y de procedencia/licencia.

## 4. Formato de supervisión

Los mensajes se serializan con marcadores de rol legibles:
- Usuario: para mensajes del usuario.
- NOVA: para respuestas del asistente.

El texto del usuario y el historial previo se conservan como contexto causal. La máscara selecciona únicamente los bytes del contenido de cada respuesta assistant. Los prefijos de rol no reciben pérdida directa.

Las respuestas largas se dividen en fragmentos cuyo tamaño se limita para que cada secuencia tenga como máximo max_context + 1 IDs; por tanto, el input que recibe TransformerG0 no supera max_context. Cada fragmento conserva el sufijo de contexto disponible. El recorte evita comenzar en un byte de continuación UTF-8.

El resultado se conecta con target_masks de nova_g0.batching. No se cambia el entrenador ni se actualizan pesos al preparar datos.

## 5. Pruebas añadidas

Archivo: tests/test_nova_g0_dialogue_data.py

Cobertura:
- carga de registros completamente aprobados;
- bloqueo de revisión editorial pendiente y licencia pendiente;
- JSONL malformado, IDs duplicados y schema incorrecto;
- roles fuera de orden, diálogos incompletos y dataset vacío;
- supervisión exclusiva de respuestas assistant;
- alineación de máscara next-token;
- turnos múltiples, respuestas largas y límites de contexto;
- recorte seguro respecto a límites UTF-8;
- conversión a arrays compatibles con el entrenador.

## 6. Lo que este bloque NO hace

- No aprueba datos ni realiza revisión legal/editorial.
- No descarga corpus ni recopila conversaciones.
- No entrena el modelo ni modifica checkpoints.
- No crea memoria persistente ni mezcla recuerdos personales con el corpus.
- No demuestra que el modelo pueda conversar bien.
- No convierte datos sintéticos en conversaciones humanas.
- No toca los benchmarks reservados ni los incorpora al entrenamiento.

## 7. Validación pendiente

1. Ejecutar la suite G0 en GitHub Actions y revisar el resultado completo.
2. Sincronizar la rama en Termux.
3. Ejecutar python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v.
4. Confirmar que las pruebas nuevas pasan junto a las existentes.
5. Probar explícitamente que el piloto V3 pendiente es rechazado por load_approved_dialogues().
6. Mantener el entrenamiento deshabilitado para V1/V2/V3 hasta aprobar sus registros.

## 8. Siguiente bloque después de validar G0.1

G0.2: experimento de aprendizaje controlado y reproducible:
- microcorpus sintético original separado, aprobado solo para prueba técnica;
- train/validation separados y fingerprintados;
- sobreajuste controlado para comprobar que el modelo aprende el patrón;
- checkpoint reanudable;
- pérdida por época y comparación train/validation;
- generación inspeccionada con prompts no usados para actualizar pesos;
- informe de limitaciones, coste de memoria/tiempo y decisión de continuar o corregir.

El experimento de sobreajuste solo demuestra que el pipeline puede aprender un conjunto diminuto. No prueba comprensión general ni calidad conversacional.

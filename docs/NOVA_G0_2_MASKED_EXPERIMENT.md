# NOVA G0.2 — entrenamiento conversacional enmascarado

**Estado:** base técnica implementada; experimento end-to-end y generación de validación quedan para el siguiente subbloque.

## Qué incorpora este bloque

- Split determinista por `example_id`, manteniendo cada diálogo completo en train o validation.
- Evaluación next-token con pérdida solo sobre las posiciones marcadas como respuesta de NOVA.
- Entrenamiento por épocas con `target_masks` del puente G0.1.
- Checkpoint atómico con pesos y estado Adam; fingerprint SHA-256 conjunto de secuencias y máscaras.
- Reanudación que rechaza cambios de dataset, máscara, configuración, semilla, batch o clipping antes de copiar pesos.
- Protección contra sobrescribir un checkpoint existente si no se solicita explícitamente `resume=True`.

## Uso desde Python

```python
from nova_g0.dialogue_data import load_approved_dialogues
from nova_g0.experiment import (
    split_dialogues, build_dialogue_arrays,
    evaluate_masked_loss, train_masked_epochs_checkpointed,
)

dialogues = load_approved_dialogues("ruta/local/dialogues.approved.jsonl")
train_dialogues, validation_dialogues = split_dialogues(dialogues, seed=17)
train_x, train_masks = build_dialogue_arrays(train_dialogues, max_context=64)
validation_x, validation_masks = build_dialogue_arrays(validation_dialogues, max_context=64)
```

Después se crea `TransformerG0` y `Adam` con configuración limitada para el dispositivo, se entrena con `train_masked_epochs_checkpointed` y se mide validation con `evaluate_masked_loss`. Los archivos de corpus, informes y checkpoints deben permanecer fuera de Git.

## Límites y protección de datos

- El split es por conversación, no por fragmento; evita que turnos de un mismo diálogo aparezcan en ambos conjuntos.
- La validación no debe pasarse al entrenador ni utilizarse para actualizar pesos.
- La evaluación devuelve pérdida y cantidad de tokens supervisados; no implica comprensión semántica.
- Este módulo no aprueba datos, no descarga corpus y no autoriza uso comercial.
- El piloto V3 continúa bloqueado hasta revisión editorial y de licencia explícita.
- Usa únicamente un microcorpus sintético original para verificar la mecánica. No entrenes con datos personales ni con registros pendientes.
- Este bloque todavía no genera un informe completo ni genera texto desde un prompt de validación; esas tareas son el siguiente subbloque G0.2.

## Pruebas

`python -m unittest tests.test_nova_g0_experiment -v`

La suite cubre split determinista, ausencia de solapamiento, evaluación sin mutación, conteo de objetivos, checkpoint, reanudación exacta, rechazo de máscaras modificadas y protección contra sobrescritura.

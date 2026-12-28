# NOVA G0.19 — diagnóstico editorial dirigido

## Hallazgo de origen

G0.14 conserva los mensajes user/assistant de la fuente y elimina únicamente el mensaje system. G0.17/G0.18 priorizan revisión y seleccionan muestras, pero no corrigen ni regeneran respuestas. Por tanto, los defectos observados en la muestra G0.18 no se originan en el exportador de muestra: ya están presentes en el contenido de origen importado. El repositorio no contiene el generador upstream del dataset externo, así que esta etapa no puede reparar su generador ni atribuirle una causa interna no observada.

## Qué añade G0.19

- Busca respuestas idénticas asociadas a prompts distintos, por hash normalizado.
- Señala frases de instrucciones que aparecen literalmente dentro de respuestas.
- Prioriza revisión contextual de respuestas genéricas en tareas de diálogo.
- Obliga a revisión humana de fidelidad en resumen/reescritura.
- Señala detalles concretos potencialmente añadidos en resúmenes/reescrituras para contrastarlos con la fuente.
- Exige revisión factual/razonamiento en explicación, gramática, lógica y matemáticas.
- Prioriza relevancia y diversidad de escenas creativas.
- Genera CSV train-only con IDs, familia, dominio y señales; nunca incluye texto conversacional.

## Ejecución en Termux

~~~bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1
python -m unittest tests.test_nova_g0_19_editorial_diagnostic -v
python scripts/audit_nova_g0_19_editorial_diagnostic.py \
  --review-dir "$HOME/nova-spanish-review-v2" \
  --output-dir "$HOME/nova-g0-19-editorial-v1"
~~~

La salida debe ser una carpeta nueva fuera del repositorio. No se sobrescribe una salida anterior.

## Seguridad y límites

- Lee solo `train.pending.jsonl`; no abre validation ni test.
- Requiere revisión editorial y de licencia pendientes y CC-BY-4.0 declarado.
- No modifica registros, no crea contenido corregido, no aprueba ejemplos y no entrena.
- Las señales no son rechazos automáticos. Respuestas repetidas pueden ser válidas en algunos casos.
- Resúmenes, reescrituras, definiciones y razonamientos necesitan comparación humana con el prompt y el texto fuente.
- El diagnóstico no demuestra que el dataset sea adecuado para entrenamiento o uso comercial.

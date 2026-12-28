# NOVA G0.18 — muestra humana equilibrada y local

## Objetivo

Convertir la cola G0.17 en una muestra pequeña y reproducible para revisión editorial humana. La muestra se selecciona exclusivamente del split `train`, equilibrando progresivamente familia de tarea, dominio y señal principal. El desempate se determina con SHA-256 y una semilla configurable.

## Ejecución en Termux

Después de ejecutar G0.14 y G0.17:

~~~bash
cd ~/NOVA-ALERT-1 || exit 1
python -m unittest tests.test_nova_g0_18_human_review_sample -v

python scripts/export_nova_g0_18_human_review_sample.py \
  --review-dir "$HOME/nova-spanish-review-v2" \
  --quality-dir "$HOME/nova-g0-17-quality-v1" \
  --output-dir "$HOME/nova-g0-18-human-review-v1" \
  --sample-size 60 \
  --seed 18018
~~~

La salida debe ser una carpeta nueva, fuera del repositorio. El tamaño predeterminado es 60; se puede cambiar sin modificar los datos originales.

## Artefactos locales

- `human_review_sample.jsonl`: hasta 60 conversaciones completas seleccionadas del train, con IDs, familia, dominio, señales G0.17, propuesta G0.16 y atribución de origen.
- `summary.json`: conteos agregados de familias, dominios y señales; no contiene texto conversacional.
- `manifest.json`: hashes de la muestra, resumen, informe y cola G0.17; registra IDs seleccionados, semilla y límites de split.

**Privacidad:** el JSONL sí contiene texto de conversación. Se genera solo en el almacenamiento local, después de ejecutar el escáner de privacidad sobre todos los candidatos de la cola. No lo publiques ni lo compartas sin revisar primero su contenido. La muestra no se sube a GitHub.

## Integridad y límites

- Verifica los hashes del informe y de la cola G0.17 antes de seleccionar.
- Exige que todos los candidatos existan en train y que sus metadatos coincidan con la cola.
- Rechaza IDs duplicados, registros no pendientes, licencia distinta de CC-BY-4.0 y señales de privacidad.
- No lee ni exporta validation/test; el artefacto de origen solo aporta la cola train.
- No cambia registros originales, no aprueba ejemplos, no cambia pesos y no entrena.
- La propuesta G0.16 se conserva como contexto, no como decisión definitiva.
- La selección equilibrada ayuda a revisar variedad, pero no garantiza representatividad estadística ni calidad lingüística.

## Estado

Muestra humana local preparada para revisión. Aprobación editorial: pendiente. Revisión de licencia: pendiente. Entrenamiento: bloqueado.

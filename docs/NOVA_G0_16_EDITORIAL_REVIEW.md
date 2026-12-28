# NOVA G0.16 — Registro de propuesta editorial

## Objetivo
Convertir la primera revisión de 30 ejemplos de train en una propuesta trazable, sin tratar el análisis del asistente como aprobación del propietario ni como autorización de entrenamiento.

## Artefactos
- `data/reviews/nova_g0_16_editorial_proposal.json`: 30 IDs y decisiones propuestas con observaciones breves.
- `scripts/register_nova_g0_16_editorial_review.py`: validador estricto de estructura, IDs únicos y decisiones permitidas.
- `tests/test_nova_g0_16_editorial_review.py`: pruebas de contrato y de bloqueo.
- Informe local: solo conteos agregados; no contiene el texto de las conversaciones.

## Estado de las decisiones
Las etiquetas `ACEPTAR`, `REVISAR` y `RECHAZAR` son **propuestas editoriales iniciales**, no aprobaciones definitivas. La aprobación humana y la revisión de licencia siguen pendientes. Los 3 ejemplos propuestos como ACEPTAR tampoco se incorporan al corpus aprobado.

## Ejecución en Termux
```bash
python -m unittest tests.test_nova_g0_16_editorial_review -v
python scripts/register_nova_g0_16_editorial_review.py \
  --registry data/reviews/nova_g0_16_editorial_proposal.json \
  --output "$HOME/nova-g0-16-editorial-validation/report.json"
```

La carpeta de salida debe ser nueva. El comando valida la propuesta y genera únicamente un informe agregado.

## Puertas de seguridad
- No modifica JSONL originales ni archivos `*.pending.jsonl`.
- No crea registros `approved`.
- No modifica pesos, entrenamiento ni cargadores.
- No acepta estados de aprobación distintos de `pending`.
- No cambia revisión de licencia ni elegibilidad de entrenamiento.
- Validation y test siguen fuera de esta muestra; la muestra solo contiene train.

## Resultado inicial de la muestra
- ACEPTAR propuesto: 3
- REVISAR propuesto: 11
- RECHAZAR propuesto: 16

Estos conteos describen únicamente la muestra de 30, no el corpus completo de 50,413 registros. La evaluación requiere una segunda lectura humana y revisión de licencia antes de cualquier decisión final.

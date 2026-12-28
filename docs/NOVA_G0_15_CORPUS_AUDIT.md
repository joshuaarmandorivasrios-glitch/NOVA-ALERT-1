# NOVA G0.15 — Auditoría local del corpus español

## Objetivo
Auditar el corpus importado por G0.14 sin modificar los JSONL originales, aprobar registros ni iniciar entrenamiento. Compara cada partición original con su archivo pendiente y mantiene train/validation/test separados.

## Ejecución en Termux
\`\`\`bash
python -m unittest tests.test_nova_g0_15_corpus_audit -v
python scripts/audit_nova_g0_15_corpus.py \\
  --source-dir "$HOME/nova-spanish-source" \\
  --review-dir "$HOME/nova-spanish-review-v1" \\
  --output-dir "$HOME/nova-spanish-audit-v1" \\
  --sample-size 30 --seed 15015
\`\`\`

La salida debe ser una carpeta nueva y permanecer fuera del repositorio.

## Artefactos locales
- audit_report.json: conteos por split, familias/dominios declarados, señales de privacidad, longitudes, placeholders, duplicados exactos y repetición de respuestas. No incluye el texto de conversaciones.
- train_human_sample.csv: muestra determinista de train para inspección editorial. No exporta validation ni test.
- audit_manifest.json: hashes de informe y muestra, más IDs seleccionados.

## Interpretación y límites
Los duplicados se detectan por coincidencia exacta después de normalizar mayúsculas y espacios; no se detectan paráfrasis. Longitud, repetición y placeholders son señales para revisión, no decisiones automáticas. El escáner de privacidad es heurístico y no garantiza ausencia absoluta de datos sensibles. Las familias y dominios proceden de metadatos declarados por el publicador. La muestra es un primer control humano, no basta para aprobar el corpus completo.

## Puertas cerradas
La revisión editorial y de licencia continúan pendientes; training_ready=false y training_started=false. El auditor no crea registros aprobados ni altera el corpus. Validation y test permanecen reservados.

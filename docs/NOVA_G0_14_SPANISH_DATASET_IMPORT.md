# NOVA G0.14 — Importación segura del corpus español

## Objetivo

Preparar una copia local de revisión de \`OysterCoreAI/SFT-General-Spanish-50K\` v1.0.0 sin iniciar entrenamiento, aprobar registros ni tocar pesos.

## Fuente y licencia declaradas

- Dataset: https://huggingface.co/datasets/OysterCoreAI/SFT-General-Spanish-50K
- Release fijada: v1.0.0.
- Licencia declarada: CC BY 4.0.
- Atribución para redistribuciones/adaptaciones: SFT-General-Spanish-50K v1.0.0; authors/compilers of this release; CC BY 4.0.
- La ficha declara contenido editorial sintético original. Esa declaración no sustituye revisión independiente ni una decisión legal para uso comercial.

## Integridad y transformación

- El importador fija SHA-256 y tamaño de train, validation y test según \`release_manifest.json\`; si un archivo cambia, se detiene antes de escribir.
- Mantiene los tres splits separados.
- Verifica split, licencia, origen declarado y atribución.
- Elimina el mensaje \`system\` y conserva turnos alternos \`user\`/\`assistant\`.
- Rechaza estructura inválida, IDs y diálogos duplicados entre splits y texto detectado como sensible.
- Escribe hashes y conteos agregados sin incluir el contenido en el informe.
- Emite \`nova-own-data-v1\` con \`review_status=pending\` y \`license_review=pending\`.

## Puerta de aprobación

**No entrena. No aprueba automáticamente. No promueve pesos.**

Antes de entrenar se requiere revisión editorial humana, revisión de licencia/atribución y decisión explícita de aceptación. El cargador actual debe rechazar los registros pendientes. Validation y test permanecen reservados y nunca se agregan al entrenamiento.

## Preparación desde Termux

Descargar manualmente los tres archivos originales desde Files en Hugging Face y colocarlos en \`$HOME/nova-spanish-source\` con estos nombres:

- \`train-00000-of-00001.jsonl\`
- \`validation-00000-of-00001.jsonl\`
- \`test-00000-of-00001.jsonl\`

Después ejecutar:

\`\`\`bash
python scripts/prepare_nova_g0_spanish_dataset.py \\
  --input-dir "$HOME/nova-spanish-source" \\
  --output-dir "$HOME/nova-spanish-review-v1"
\`\`\`

La carpeta de salida no debe existir. El informe queda en \`report.json\`; los ejemplos pendientes, en tres archivos \`*.pending.jsonl\`. No copiar datos al repositorio ni subirlos a GitHub.

## Pruebas

\`\`\`bash
python -m unittest tests.test_nova_g0_spanish_dataset -v
\`\`\`

Los tests usan fixtures pequeños y desactivan la comprobación de hashes solo en memoria de prueba. La CLI real siempre exige los hashes fijados.

## Límites

El importador no certifica veracidad, naturalidad, calidad pedagógica, ausencia absoluta de datos sensibles, sesgo regional ni derechos comerciales. Es español general sintético; no sustituye una colección hondureña/centroamericana revisada por hablantes de esas variedades.

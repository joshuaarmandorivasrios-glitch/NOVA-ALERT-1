# NOVA G0.30 — tokenizador experimental de subpalabras

## Objetivo

Incorporar un candidato BPE (Byte Pair Encoding) determinista para español, manteniendo el tokenizador byte-level actual como referencia estable. BPE comienza con los 256 bytes UTF-8 y aprende fusiones frecuentes; conserva fallback para cualquier byte, por lo que puede codificar texto y emojis no vistos sin usar un token UNK.

## Implementación

- Módulo: `nova_g0/subword_tokenizer.py`.
- API: `SubwordTokenizer` y `TokenizerTrainingRecord`.
- Entrenamiento determinista: cuenta pares adyacentes, elige la frecuencia máxima y desempata por IDs de forma lexicográfica.
- Codificación: aplica las fusiones en el mismo orden aprendido.
- Decodificación: reconstruye los bytes originales y luego decodifica UTF-8; no normaliza ni elimina tildes, signos, espacios o emojis.
- Serialización JSON con versión de esquema, tamaño de vocabulario, lista de merges y fingerprint SHA-256 verificable.
- No conserva los textos de entrenamiento en el artefacto.
- Exportado desde `nova_g0` sin sustituir `ByteTokenizer`.

## Gate de datos

El constructor solo acepta objetos `TokenizerTrainingRecord` con `review_status`, `license_status` y `privacy_status` exactamente en `approved`, además de IDs de registro y procedencia no vacíos. Los registros pendientes de revisión editorial, licencia o privacidad se rechazan antes de construir merges.

Este gate es una protección de contrato dentro del código, no una verificación jurídica automática de que las aprobaciones sean verdaderas. No se incorporó ni aprobó ningún corpus durante G0.30; el usuario debe aportar/seleccionar datos autorizados y confirmar sus revisiones antes de entrenar un vocabulario real.

## Compatibilidad y límites

- El tokenizador BPE es un candidato experimental independiente. La API `generate()` continúa usando IDs del modelo existente y el `ByteTokenizer` sigue siendo la ruta compatible.
- Los checkpoints actuales tienen vocabulario 256. No se pueden reutilizar directamente con un vocabulario BPE ampliado: embeddings y cabeza de salida tienen dimensiones distintas. La integración requiere entrenar un modelo nuevo desde cero o diseñar y validar una migración explícita.
- BPE reduce la cantidad de IDs en textos repetidos, pero no demuestra comprensión, coherencia ni mejor calidad de respuestas.
- No se modifican pesos, checkpoints, corpus, cargadores de diálogos aprobados ni estado de entrenamiento.
- No se habilita entrenamiento con los paquetes pendientes.

## Pruebas añadidas

Se comprueban round-trip de español/acentos/emoji, compresión de texto repetido, determinismo, desempate estable, serialización/fingerprint, rechazo de registros pendientes, procedencia, IDs duplicados, configuración inválida y validación de IDs al decodificar.

## Validación local en Termux

```bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1
python -m unittest tests.test_nova_g0_30_subword_tokenizer -v || exit 1
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v || exit 1
git status --short --branch
```

No se debe considerar G0.30 validado hasta observar el resumen `Ran ... tests` / `OK` y el resultado de GitHub Actions.

# G1 — Pipeline local de preparación de corpus

**Estado:** primera implementación técnica; no autoriza por sí misma ninguna fuente ni inicia entrenamiento.

## Alcance

`nova_g0/corpus.py` prepara documentos locales declarados en un manifiesto JSONL. No descarga datos, no hace scraping, no consulta benchmarks y no incorpora conversaciones privadas. Cada documento debe declarar procedencia, URL HTTPS, método de colección, licencia aprobada, carácter explícitamente público y revisión de términos.

Licencias aceptadas inicialmente: `CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-4.0` y `PUBLIC-DOMAIN`. No ampliar esta lista automáticamente. Una licencia en allowlist no sustituye la revisión de derechos, privacidad, atribución ni condiciones específicas del dataset.

## Formato del manifiesto

Una entrada JSON por línea:

```json
{"document_id":"doc-001","path":"textos/doc-001.txt","license":"CC0-1.0","license_url":"https://creativecommons.org/publicdomain/zero/1.0/","collection_method":"licensed_dataset","is_public":true,"terms_reviewed":true,"terms_url":"https://example.org/terms","source_url":"https://example.org/dataset/doc-001","source_title":"Colección pública de ejemplo","collected_at":"2026-12-20T10:30:00Z","reviewed_at":"2026-12-21T12:00:00Z","reviewer_id":"reviewer:qa-01","language":"es"}
```

Los archivos deben estar dentro de la carpeta raíz, ser UTF-8 y tener extensión `.txt` o `.md`. El pipeline rechaza rutas inseguras, archivos ausentes, UTF-8 inválido, documentos muy cortos, duplicados exactos normalizados y posibles datos personales de contacto. Los rechazos se reportan con motivo; no se corrigen silenciosamente.

## Separación y secuencias

- En el CLI de preparación, la asignación train/validation/test es determinista por grupo de origen y semilla.
- Un documento completo pertenece a un único split; sus ventanas no se reparten entre conjuntos.
- El CLI usa `source_group` cuando se declara; si falta, agrupa por host de `source_url`. La API sencilla en memoria `split_documents()` conserva su comportamiento por `document_id` y está destinada a usos pequeños/pruebas.
- Las proporciones predeterminadas son 80/10/10.
- La tokenización inicial es byte-level UTF-8 (`utf8-byte-v1`), con ventanas de hasta `max_context + 1` IDs para predicción causal.
- El informe contiene conteos, IDs y tokens, pero no reproduce el texto.

## Uso desde Python

```python
from nova_g0.corpus import load_documents, split_documents, build_sequences, corpus_report

loaded = load_documents("corpus_local", "corpus_local/manifest.jsonl")
splits = split_documents(loaded["documents"], seed=17)
train_sequences = build_sequences(splits["train"], max_context=128)
report = corpus_report(loaded["documents"], splits, max_context=128)
```

Esta primera versión es una base de preparación y auditoría, no un entrenador por lotes. Antes de entrenar se debe revisar manualmente el manifiesto, la procedencia, las licencias, los rechazos y la distribución por fuente/idioma. No usar los datasets de evaluación de Alert 1 como corpus generativo.


## Ejecución desde Termux

Desde la raíz del repositorio, crea una carpeta de corpus con los textos y su manifiesto. La carpeta de salida debe ser nueva y estar fuera de la raíz del corpus:

```bash
python scripts/prepare_nova_g0_corpus.py \
  --root corpus_local \
  --manifest corpus_local/manifest.jsonl \
  --output prepared_nova_g0 \
  --seed 17 \
  --max-context 128
```

El comando produce `train.jsonl`, `validation.jsonl`, `test.jsonl` y `report.json`. Cada línea de los tres primeros archivos contiene el ID del documento y una lista de IDs de bytes; nunca copia texto original al archivo de secuencias. El informe resume rechazos, licencias, métodos de colección y métricas por split.

La salida se construye primero en un directorio temporal y se publica al final; una carpeta de salida existente nunca se sobrescribe. Si el proceso falla, se elimina el temporal. El procesamiento todavía carga los documentos aceptados en memoria: no usar corpus grandes hasta implementar y medir lectura por streaming. Esta herramienta prepara datos; no inicia entrenamiento.


## G1.1 — Preparación por streaming de documentos

El comando `scripts/prepare_nova_g0_corpus.py` usa ahora una ruta de preparación distinta de la API sencilla `load_documents()`:

- Lee el manifiesto JSONL línea por línea.
- Valida y procesa un documento cada vez; no conserva una lista global de documentos.
- Usa SQLite temporal con restricciones únicas para detectar IDs y hashes duplicados sin mantener conjuntos crecientes en RAM.
- Calcula el split determinista por ID y semilla y escribe las ventanas directamente al JSONL correspondiente.
- Actualiza contadores durante la escritura; no vuelve a tokenizar el corpus para construir el informe.
- El informe no incluye la lista completa de IDs, evitando que esa lista vuelva a crecer con el corpus.
- Conserva los archivos temporales hasta completar la escritura y publica el directorio final mediante renombrado; no sobrescribe una salida existente.

**Límite de memoria:** el modo procesa un documento a la vez, pero todavía lee el texto completo y crea sus IDs de bytes en memoria. Por tanto, la memoria depende principalmente del tamaño del documento individual, no del número total de documentos. No es todavía streaming por fragmentos dentro de un documento gigantesco. La API `load_documents()` sigue siendo una utilidad en memoria para pruebas y usos pequeños; el CLI es la ruta escalable por documento.

La base SQLite es temporal y se elimina antes de publicar el resultado. Solo se mantienen en ella los identificadores, hashes y URL de origen necesarios para la deduplicación y el conteo de fuentes. No almacena el texto del corpus.

### Verificación

Ejecutar las pruebas G0:

```bash
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v
```

Las pruebas del runner comprueban escritura de los tres splits, ausencia de IDs completos en el informe, duplicados de ID y contenido, determinismo de la semilla, rutas de manifiesto y protección contra sobrescritura. El CLI prepara datos únicamente: no inicia entrenamiento.


## G1.2 — Auditoría de distribución e integridad

El informe `report.json` incorpora métricas calculadas durante la preparación y una pasada de validación de los JSONL generados:

- `language_distribution`: conteo de documentos por etiqueta de idioma y split. Si el manifiesto no declara idioma, se registra como `und`; la etiqueta es metadato declarado, no detección automática del idioma.
- `source_distribution`: cantidad de hosts únicos por split y hasta 20 hosts con más documentos por split. Se reportan hosts, no URLs completas.
- `source_overlap`: número de hosts presentes en más de un split y hasta 20 ejemplos. Compartir dominio no prueba una fuga: puede ser una colección legítima con documentos independientes; requiere revisión.
- `integrity`: confirma que cada ID aceptado tiene una sola asignación determinista, que las ventanas se escribieron en el split calculado para su documento y que cada secuencia contiene entre 2 y `max_context + 1` IDs enteros de byte UTF-8 (0–255).
- `sequences_checked`: total de registros JSONL validados durante la auditoría posterior a la escritura.

La deduplicación de texto normalizado y la clave primaria de documento se aplican antes de escribir secuencias. Como cada documento se asigna a un único split y cada registro JSONL conserva su `document_id`, las ventanas de un mismo documento no pueden distribuirse entre conjuntos.

**Límites de esta auditoría:** la etiqueta de idioma procede del manifiesto y no se verifica lingüísticamente. La coincidencia de host es una señal de revisión, no una detección semántica de contenido duplicado. Esta fase tampoco detecta paráfrasis ni documentos casi duplicados. Antes de entrenar, se necesitará revisión de contenido y procedencia, además de una política de agrupación por fuente/dataset cuando corresponda.


## G1.3 — Separación por grupos de origen

La preparación CLI evita que documentos relacionados se distribuyan entre train, validation y test:

- Si el manifiesto declara `source_group`, todos los documentos con ese identificador se asignan juntos, incluso si sus URLs pertenecen a hosts distintos (por ejemplo, un dataset y sus espejos).
- Si `source_group` no está presente, el grupo se deriva del host de `source_url`; los documentos del mismo host permanecen en un único split.
- Los identificadores explícitos deben ser cadenas no vacías de hasta 128 caracteres y usar caracteres ASCII alfanuméricos o `._:-`. Los valores inválidos se rechazan con `invalid_source_group`.
- El split se calcula con SHA-256 sobre la semilla y la clave de grupo, manteniendo resultados reproducibles para el mismo manifiesto y semilla. Como la unidad de división es el grupo, las proporciones reales pueden apartarse de 80/10/10 cuando hay pocos grupos o grupos de tamaños muy distintos; el pipeline no divide un grupo para forzar porcentajes.
- `report.json` incorpora `grouping.strategy`, grupos únicos, grupos por split y el número de grupos que aparecen en varios splits. La auditoría de secuencias consulta la asignación persistida en SQLite.
- La auditoría de solapamiento por host se conserva. Si se declaran grupos explícitos distintos para un mismo host, el informe lo señala para revisión; un dominio compartido no demuestra por sí solo fuga de contenido.

Ejemplo de metadato para unir espejos del mismo dataset:

```json
{"document_id":"mirror-001","path":"texts/mirror-001.txt","license":"CC0-1.0","collection_method":"licensed_dataset","is_public":true,"terms_reviewed":true,"source_url":"https://mirror.example.net/data/001","source_group":"dataset:collection-v1","language":"es"}
```

Sin `source_group`, el CLI usa automáticamente `host:mirror.example.net`. No declarar el mismo grupo para fuentes que solo comparten una plataforma pero contienen colecciones independientes. La agrupación reduce una clase de fuga, pero no detecta paráfrasis, contenido casi duplicado ni relaciones semánticas entre datasets.


## G1.4 — Procedencia verificable (primera entrega)

El CLI exige ahora metadatos de procedencia adicionales antes de aceptar un documento:

- source_title: nombre legible de la obra, página o colección de origen.
- source_url: URL HTTPS de la fuente concreta.
- license y license_url: identificador de licencia de la allowlist y enlace HTTPS a su evidencia.
- collection_method: método declarado y permitido (official_api, licensed_dataset o user_provided).
- is_public y terms_reviewed: confirmaciones explícitas; deben ser booleanos true.
- terms_url: enlace HTTPS a los términos aplicables.
- collected_at: fecha/hora de incorporación del documento.
- reviewed_at: fecha/hora de revisión de procedencia y términos.
- reviewer_id: identificador pseudónimo estable de quien hizo la revisión; no usar nombres, correos ni datos personales.
- source_group y language siguen siendo opcionales, con las reglas descritas en G1.3.

Las fechas deben ser ISO 8601 con zona horaria (por ejemplo, 2026-12-21T12:00:00Z). Las URLs deben usar HTTPS y no pueden incluir credenciales. La validación comprueba estructura y presencia de evidencias; **no certifica que la licencia sea aplicable, que el contenido sea realmente público ni que la revisión legal sea correcta**. Eso sigue requiriendo revisión humana.

### Ledger de procedencia

Cada ejecución CLI publica provenance.jsonl, con un registro por documento aceptado. Conserva fuente, host, título, licencia y enlace de licencia, método de colección, estado público, enlace a términos, fechas de colección/revisión e identificador pseudónimo del revisor. No copia el texto original ni la ruta local del archivo.

report.json identifica el esquema (nova-provenance-v1), el archivo y el número de registros. Los documentos que no aporten metadatos completos se rechazan con un motivo específico y no entran en los splits ni en el ledger.

El esquema avanzado se exige en el CLI de preparación. La API sencilla en memoria load_documents() conserva la validación básica previa para usos pequeños y pruebas; no genera el ledger. Esta entrega cubre únicamente procedencia verificable: fingerprints, reproducibilidad avanzada, auditoría cruzada y endurecimiento de privacidad se desarrollarán en los siguientes bloques G1.4.


### G1.4 — Huellas digitales SHA-256 (segunda entrega)

El CLI genera `fingerprints.jsonl`, con un registro por documento aceptado. Cada registro contiene:

- `source_sha256`: SHA-256 de los bytes originales del archivo UTF-8, antes de normalizar.
- `normalized_content_sha256`: SHA-256 del texto normalizado y convertido a minúsculas mediante `casefold()`; permite detectar duplicados semánticamente idénticos bajo esa normalización.
- `source_bytes` y `normalized_utf8_bytes`: tamaños medidos en bytes.
- `schema`, `algorithm` y `document_id`: versión, algoritmo e identificador del documento.

El ledger no contiene texto original ni rutas locales. La preparación compara ambos hashes con los valores guardados temporalmente en SQLite y audita formato, unicidad, correspondencia y cantidad de registros antes de publicar la salida. La auditoría de IDs usa SQLite temporal para no crear una colección en RAM proporcional al número de documentos.

**Interpretación:** cambiar espacios, codificación o cualquier byte del archivo cambia `source_sha256`; cambios que desaparecen durante la normalización pueden conservar `normalized_content_sha256`. Los hashes detectan cambios, pero no prueban autoría, licencia, procedencia legal ni autenticidad de una fuente. SHA-256 tampoco es una firma digital: un atacante que pueda modificar simultáneamente el documento y su ledger puede recalcular ambos. La verificación externa y reproducibilidad se abordan en el siguiente bloque.


### G1.4 — Reproducibilidad (tercera entrega)

Cada preparación produce `run_manifest.json` con esquema `nova-reproducibility-v1`. El registro contiene:

- SHA-256 y tamaño en bytes del manifiesto de entrada original.
- Configuración completa que afecta la preparación: semilla, longitud de contexto, proporciones de train/validation/test y versiones de tokenizer, procedencia y fingerprints.
- SHA-256 y tamaño de cada artefacto: los tres splits, `provenance.jsonl`, `fingerprints.jsonl` y `report.json`.

El manifiesto se serializa de forma estable (claves ordenadas, UTF-8 y saltos LF). No registra rutas locales ni copia contenido documental. Los artefactos de una misma entrada y configuración deben producir los mismos bytes; una diferencia se detecta al comparar sus hashes.

Para verificar una ejecución después de moverla o copiarla:

```bash
python scripts/verify_nova_g0_run.py --output /ruta/a/prepared --input-manifest /ruta/al/corpus/manifest.jsonl
```

El comando devuelve `valid: true` solo si todos los artefactos y, cuando se proporciona, el manifiesto de entrada coinciden con sus huellas registradas. Devuelve código de salida distinto de cero si encuentra archivos ausentes, alterados o una entrada diferente.

**Límites:** el manifiesto demuestra consistencia con los hashes registrados, no quién creó la ejecución ni que el origen sea legítimo. Si alguien puede modificar los artefactos y el propio `run_manifest.json`, puede recalcular hashes; para una cadena de custodia resistente a manipulación se necesitarían firmas o almacenamiento externo inmutable. La reproducibilidad también depende de conservar exactamente los bytes del manifiesto y los documentos fuente.


### G1.4 — Auditoría cruzada de integridad (cuarta entrega)

La preparación no publica el directorio final hasta completar las comprobaciones de todos los artefactos:

- **Procedencia:** provenance.jsonl se vuelve a leer línea por línea. Se valida el esquema, los campos permitidos, las URLs y fechas, el identificador de documento y la ausencia de texto o rutas locales. Cada ID debe existir en la tabla temporal de documentos aceptados, no puede repetirse y el total debe coincidir exactamente. También se contrastan host, grupo, idioma, licencia, método de colección y confirmaciones de publicidad/términos con los metadatos aceptados. El grupo explícito debe conservar el formato seguro de G1.3 y el idioma debe ser una cadena.
- **Fingerprints:** se conserva la comprobación SHA-256 previa: formato, unicidad, correspondencia con los hashes calculados durante la lectura y coincidencia del número de registros.
- **Secuencias:** cada línea debe ser un objeto con exactamente document_id y tokens; los tokens deben ser enteros de byte UTF-8 y estar dentro del contexto permitido. Cada documento debe pertenecer al split guardado y calculado por su grupo. Un mismo ID no puede aparecer en más de un split.
- **Conteos:** el número de secuencias y documentos únicos observados se compara con las métricas acumuladas durante la escritura. Los grupos de origen deben permanecer completos en un único split.
- **Publicación:** cualquier error detiene la preparación y elimina el directorio temporal; no se presenta una salida parcial como válida.

report.json registra provenance.audit, integrity.provenance_audit, integrity.document_membership_audit, los registros/documentos revisados y las secuencias comprobadas. Los estados passed solo se escriben después de completar las respectivas verificaciones.

Las pruebas de tests/test_nova_g0_integrity.py comprueban IDs duplicados, desconocidos, esquemas incorrectos, campos de contenido/rutas no permitidos y ledgers incompletos. Las pruebas del runner comprueban que la preparación completa incluye los resultados de auditoría en el informe.

**Límites:** esta auditoría verifica estructura, correspondencia de IDs, asignaciones y consistencia de los artefactos generados. No demuestra que las licencias sean legalmente aplicables, no detecta paráfrasis ni similitud semántica entre documentos y no protege contra alguien que pueda modificar tanto los artefactos como sus hashes. La revisión humana de fuentes y el endurecimiento de privacidad siguen siendo obligatorios.


### G1.4 — Endurecimiento de privacidad (quinta entrega)

El pipeline ahora aplica un escáner local antes de aceptar el texto y antes de exportar metadatos:

- **Contacto personal:** detecta correos y patrones telefónicos.
- **Credenciales:** detecta asignaciones habituales de API keys, contraseñas, secretos y tokens, encabezados Bearer y formatos reconocibles de algunos proveedores.
- **Material de claves privadas:** detecta encabezados PEM/OpenSSH de claves privadas.
- **Metadatos exportables:** revisa identificadores, título de fuente, URLs de fuente/licencia/términos, revisor, grupo e idioma para evitar exportar correos, secretos o material de clave privada. En identificadores, títulos y revisor también busca patrones telefónicos.
- **Rechazo sin filtración:** los resultados contienen únicamente categorías estables (por ejemplo, possible_credential); nunca incluyen el fragmento detectado ni su valor. Los documentos rechazados no se escriben en los splits. El ledger y los fingerprints no reciben el texto original.

El escáner se utiliza tanto en la API sencilla `load_documents()` como en el CLI de preparación. Las pruebas cubren contacto, credenciales, tokens, claves privadas, metadatos con secretos, texto normal y la ausencia de valores detectados en los resultados.

**Límites importantes:** son patrones heurísticos, no un sistema completo de prevención de pérdida de datos. Pueden existir falsos positivos y falsos negativos; no identifican de forma fiable nombres, domicilios, datos demográficos, información médica/financiera ni todas las formas de secretos. Tampoco sustituyen una revisión humana de los documentos y sus fuentes. No incorporar información privada, confidencial o de terceros sin autorización, aunque el escáner no la detecte. La salida debe revisarse antes de cualquier entrenamiento o distribución.

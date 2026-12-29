# NOVA — Alert 1

Repositorio público del proyecto Nova y su modelo neuronal Alert 1. El código y los archivos versionados son visibles públicamente.

## Estado de recepción

Se recibió el archivo original `Proyecto_Nova_v3.zip` en la conversación y se inspeccionó su índice. El ZIP contiene 14 entradas:

- `astro_train.py` — código de entrenamiento.
- `astro.html`, `Nova_Alert1.html`, `modelo_anterior.html`, `publicado.html` — cuatro variantes HTML con pesos/modelo embebidos.
- `variaciones.txt` — variaciones de frases.
- `ejemplos60.json` — ejemplos de la tanda de 60.
- `lenguaje.json` — datos de lenguaje/diccionario.
- `memoria.json` — pares de conversación.
- `pruebas_reservadas.json` — conjuntos reservados.
- `evaluacion.json` — resultados reportados.
- `evaluar.js` — evaluador.
- `REGISTRO.md` — registro de cambios.
- `respaldo_v3.zip` — respaldo incluido dentro del ZIP original.

## Precaución de versiones

El registro del paquete dice que `publicado.html` contiene los pesos anteriores más el arreglo de preguntas de historia, mientras que `astro.html` conserva el modelo experimental. No reemplazar ni mezclar estos archivos hasta verificar el código y las métricas.

## Próximos pasos

1. Conservar intactos los originales.
2. Identificar la versión estable y las versiones experimentales.
3. Auditar el pipeline de entrenamiento, evaluación y carga en HTML.
4. Reproducir las métricas con conjuntos separados.
5. Documentar cualquier cambio en commits independientes.

No incluir secretos, tokens, claves API ni datos personales en el repositorio.


## Identidad visual de Nova

- El símbolo anterior de estrella de cuatro puntas se retiró para evitar similitud visual con otros asistentes.
- Nuevo identificador: una nova estelar abstracta con núcleo brillante, llamaradas asimétricas, órbita y partículas.
- Se conserva una animación breve y discreta; el símbolo ya no gira como una estrella.


## Prototipo del puente web (WB-1)

El núcleo inicial está en `src/web/`. Incluye una búsqueda MediaWiki/Wikipedia en español, un lector HTTPS con allowlist exacta de hosts, extracción textual sin ejecutar scripts y una fachada con modo offline por defecto.

Para ejecutar sus pruebas: `npm run test:web`. Para ejecutar toda la suite: `npm test`.

**Estado:** prototipo modular en desarrollo; todavía no está conectado a la interfaz ni al modelo original. El proveedor inicial consulta Wikipedia, no toda la web. Las pruebas usan fetch simulado; la conectividad real se validará por separado. El contenido web se trata como evidencia no confiable y nunca como instrucciones del sistema.

## Curación responsable de texto público (WB-2)

El módulo `src/web/corpus-curator.js` valida registros antes de que puedan considerarse para un corpus futuro. Exige fuente explícitamente pública, método aprobado (API oficial, dataset licenciado o texto aportado por el usuario), revisión de términos y una licencia permitida. Descarta posibles datos de contacto y duplicados exactos.

Ejecuta sus pruebas con `npm run test:corpus`. Esta herramienta no recolecta datos ni entrena el modelo. El filtro de datos personales es heurístico y no garantiza anonimización; público no equivale automáticamente a reutilizable.


## Búsqueda federada WB-3

El puente puede combinar Wikipedia en español y Crossref mediante `createDefaultSearchProvider()`. Crossref aporta metadatos bibliográficos (no abstracts ni texto completo); la búsqueda federada deduplica resultados y tolera fallos parciales. El modo por defecto del puente sigue siendo offline.

Pruebas: `npm run test:web-providers`. La suite completa se ejecuta con `npm test`.

### Prueba real de conectividad (opcional)

En GitHub Actions se puede ejecutar manualmente **Prueba real controlada del puente web**. Consulta Wikipedia y Crossref con un límite pequeño, no descarga artículos ni guarda datos. La CI normal no hace llamadas externas.


## WB-4 — normalización de evidencias y análisis de discrepancias

El módulo `src/web/evidence-engine.js` organiza metadatos recuperados sin presentarlos como verdad verificada:

- Normaliza título, URL HTTPS, proveedor, tipo de fuente, DOI y fechas; conserva fechas desconocidas como `null`.
- Canonicaliza URLs eliminando fragmentos y parámetros de seguimiento.
- Agrupa URLs idénticas y posibles duplicados cercanos solo cuando coinciden tanto el título como el fragmento con umbrales conservadores; mantiene todas las fuentes del grupo.
- Compara afirmaciones estructuradas explícitas por sujeto y predicado. Si sus valores difieren, marca `conflicting_evidence` sin decidir cuál es correcta.
- Distingue afirmación única y repetición; repetir una afirmación no cuenta como corroboración independiente.
- Conserva la etiqueta de contenido externo no confiable y declara que no hay decisión automática de verdad ni entrenamiento automático.

Pruebas: `npm run test:evidence`; integradas en `npm test`.

**Límites WB-4:** todavía no extrae afirmaciones automáticamente de páginas ni está conectado al generador de respuestas o a Alert 1. La comparación solo funciona con afirmaciones explícitas que otro módulo le entregue. Los grupos similares son heurísticos y deben revisarse; no representan verificación factual.


## WB-5 — extracción estructurada de afirmaciones

El módulo `src/web/claim-extractor.js` realiza una extracción conservadora mediante patrones superficiales en español. Puede reconocer algunas estructuras sujeto-predicado-valor y conservar:

- Afirmaciones textuales frente a opiniones marcadas explícitamente («creo que», «me parece que», etc.).
- Negaciones simples, sin eliminar ni invertir silenciosamente el contenido.
- Atribución explícita («Según la OMS, ...»).
- Algunas referencias temporales, sin validarlas como fechas ciertas.
- URL de origen, método de extracción, fragmento original y necesidad de revisión.

Las frases que no coinciden con los patrones se conservan en `unparsedSentences`; el extractor no intenta completar huecos por intuición. Limita cada entrada a 20.000 caracteres y 100 oraciones analizadas.

La lectura del puente web (`web-bridge.read()`) ahora devuelve las afirmaciones extraídas junto con el texto original y las limitaciones del extractor. La API se exporta desde `src/web/index.js`.

Pruebas: `npm run test:claims`; también integradas en `npm test`.

**Límites:** esto no es comprensión semántica ni verificación factual. `assertion` solo indica que el texto parece formular una afirmación; no significa que sea verdadera. Los patrones pueden equivocarse, omitir contenido o perder matices. Todas las salidas requieren revisión humana y no alimentan automáticamente el entrenamiento.


## WB-6 — reconciliación de afirmaciones entre fuentes

Se añadió `src/web/claim-reconciler.js` para comparar afirmaciones ya extraídas y conservar contexto:

- Compara solo coincidencias normalizadas de sujeto, predicado, tipo de afirmación y marcadores temporales.
- Señala valores distintos o polaridades opuestas como `conflicting_evidence`, sin elegir cuál es verdadero.
- Mantiene opiniones separadas de afirmaciones.
- Evita mezclar fechas/contextos distintos o datos con periodo desconocido.
- Conserva atribución, URL, ID de evidencia y metadatos disponibles de publicación/consulta.
- Clasifica la antigüedad de publicación como reciente (hasta 30 días), en envejecimiento (31–365), antigua (más de 365), futura o desconocida. Esta categoría no mide exactitud.
- Cuenta URLs canónicas distintas, pero no afirma que sean fuentes editorialmente independientes.

La API está disponible como `reconcileClaims()` y también mediante `bridge.reconcile(claims, sources, options)`. Pruebas: `npm run test:reconciliation`, integradas en `npm test`.

**Límites WB-6:** la comparación usa coincidencia textual normalizada, no comprensión semántica. No resuelve sinónimos, alias, referencias pronominales o entidades equivalentes. El informe no verifica hechos, no elige ganadores y no inicia entrenamiento. La integración con Alert 1 y el compositor de respuestas sigue pendiente.


## WB-7 — paquete de contexto para respuestas fundamentadas

El módulo `src/web/answer-context.js` prepara un paquete `nova_answer_context_v1` para un futuro generador. Combina resultados de búsqueda y páginas leídas, deduplica URLs HTTPS, asigna citas locales `[S1]`, `[S2]`, enlaza afirmaciones a sus fuentes y separa contradicciones, opiniones, posibles duplicados y datos desconocidos.

También conserva errores parciales, lecturas fallidas, afirmaciones sin estructura comparable y recuentos de truncamiento. Aplica límites máximos de 20 fuentes y 200 afirmaciones (por defecto 12 y 100). No incluye el cuerpo completo de las páginas.

API: `buildAnswerContext()` desde `src/web/index.js` o `bridge.buildAnswerContext(input)`. Pruebas: `npm run test:answer-context`, integradas en `npm test`.

**Límites WB-7:** organiza evidencia, no redacta respuestas ni verifica hechos. Los IDs de fuente solo son referencias locales del paquete. Alert 1 sigue siendo un clasificador de intenciones y todavía no consume este paquete. No hay entrenamiento automático.


## G0.33 — correcciones de corpus sin modificar los paquetes originales

Se incorporó `nova_g0/review_overlays.py` y el subcomando `edit` en `scripts/review_nova_original_corpus.py`. Las correcciones se guardan localmente, fuera del repositorio, como eventos JSONL versionados y encadenados por hashes. La revisión y la exportación consumen el contenido efectivo corregido; cualquier aprobación anterior del registro editado se invalida y debe repetirse. Los paquetes fuente G0.24/G0.25/G0.26 permanecen intactos.

La exportación conserva el hash del diálogo y la versión del override en la procedencia. No se aprueba automáticamente ningún texto, no se suben overrides/decisiones al repositorio y no se inicia entrenamiento.

Pruebas focalizadas: `python -m unittest tests.test_nova_g0_original_corpus_review -v`.

## NOVA privada funcional — runtime generativo local

Se añadió un flujo experimental de entrenamiento conversacional supervisado y chat offline propio:
- nova_g0/private_training.py: entrena solo JSONL con aprobación editorial, de privacidad y licencia.
- nova_g0/private_runtime.py: genera respuestas desde un checkpoint propio, sin API externa.
- scripts/nova_private.py: CLI de entrenamiento y conversación.
- docs/NOVA_PRIVATE_FUNCTIONAL_RUNTIME.md: formato de datos, comandos, límites y criterios de validación.

**Estado:** código publicado; validación local/CI y entrenamiento con datos aprobados todavía pendientes. El runtime no debe usarse con un checkpoint aleatorio ni se considera un asistente útil hasta completar la curación de datos, entrenamiento y evaluación reservada.

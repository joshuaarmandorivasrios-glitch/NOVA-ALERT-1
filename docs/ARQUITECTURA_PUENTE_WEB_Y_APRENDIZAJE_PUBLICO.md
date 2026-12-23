# Nova — Arquitectura propuesta del puente web y aprendizaje lingüístico

**Estado:** diseño aprobado para planificación; todavía no implementado.  
**Proyecto:** Nova / Alert 1  
**Rama de referencia:** `feat/nova-professional-experience`  
**Fecha:** 2026-12-23

## 1. Objetivo

Añadir a Nova una capacidad conectable para consultar información pública de Internet sin convertir el sistema en un producto exclusivamente online. La arquitectura debe conservar un modo local y permitir activar herramientas externas cuando el usuario lo solicite o cuando una tarea necesite información actual.

Se separan dos capacidades que no deben confundirse:

1. **Puente de consulta web (RAG / recuperación):** busca, recupera y resume fuentes para responder a una pregunta concreta. La información recuperada no modifica los pesos del modelo.
2. **Canal de adquisición lingüística:** identifica material que podría servir para estudiar español natural, jergas y variaciones. Solo puede incorporarse al corpus de entrenamiento después de una comprobación de licencia/permiso, privacidad, procedencia, calidad y revisión.

## 2. Arquitectura lógica

```text
Usuario
  |
  v
Nova Router
  |----------------------|
  v                      v
Motor local          Web Bridge (opt-in)
Alert 1                  |
  |                  Search Provider
  |                      |
  |                  Source Fetcher
  |                      |
  |                  Content Extractor
  |                      |
  |                  Evidence / Citations
  |                      |
  |                  Answer Composer
  |----------------------|
             |
       Respuesta + fuentes

Canal separado, nunca automático:
Fuentes autorizadas -> Candidate Dataset -> revisión -> limpieza
-> deduplicación -> etiquetado -> split train/validation/test
-> entrenamiento versionado -> evaluación -> decisión de promoción
```

## 3. Modos de funcionamiento

- **Offline:** no realiza solicitudes de red; usa modelo local, memoria local y recursos ya instalados.
- **Online bajo petición:** busca cuando el usuario lo pide o cuando el router detecta que hacen falta datos actuales. Muestra que la respuesta usa fuentes web.
- **Online con conectores autorizados:** utiliza APIs oficiales, feeds o repositorios de datos con permisos y límites documentados.
- **Aprendizaje de lenguaje:** está desactivado por defecto y requiere un proceso separado de aprobación. Consultar una página nunca equivale a entrenar con ella.

## 4. Contratos de los módulos

- `SearchProvider.search(query, options)`: devuelve resultados con título, URL, proveedor, fecha y fragmentos permitidos por la licencia.
- `SourceFetcher.fetch(url)`: obtiene únicamente URLs permitidas y limita tamaño, tiempo, redirecciones y tipos MIME.
- `PolicyGate.check(source, purpose)`: verifica dominio, términos, licencia, robots.txt cuando aplique, autenticación, límites, uso permitido y si se permite almacenamiento o entrenamiento.
- `Extractor.extract(document)`: extrae texto útil y metadatos sin ejecutar scripts ni contenido activo.
- `EvidenceStore`: guarda solo los datos permitidos; conserva URL, fecha de consulta, licencia/condiciones y hash de integridad cuando el almacenamiento esté autorizado.
- `AnswerComposer.compose(question, evidence)`: produce una respuesta con citas y distingue hechos de inferencias.
- `DatasetCandidate.review(candidate)`: mantiene los ejemplos en cuarentena hasta revisión y autorización explícita.

Los nombres son contratos de diseño, no módulos existentes todavía.

## 5. Fuentes y reglas de adquisición

Orden de preferencia:

1. APIs oficiales documentadas con términos compatibles con el propósito.
2. Datasets abiertos con licencia clara para el uso previsto, incluida formación de modelos si se pretende entrenar.
3. RSS/Atom, repositorios y páginas públicas cuando sus condiciones permitan el uso concreto.
4. Contenido aportado voluntariamente por usuarios con autorización y procedencia.
5. Extracción automatizada de páginas solo tras revisión de términos, permisos, robots.txt y restricciones técnicas aplicables.

No asumir que "público" significa "libre para copiar, almacenar o usar para entrenar". No acceder a perfiles privados, contenido detrás de login/pago, ni evadir límites, CAPTCHA, controles técnicos o bloqueos. Para redes sociales, usar APIs oficiales o programas de acceso autorizados y respetar las políticas vigentes de cada plataforma.

**Restricción importante de proveedores:** los términos de Microsoft Bing Search APIs prohíben usar los datos de respuesta para entrenar, evaluar o mejorar modelos; por tanto, esos resultados pueden servir para la experiencia de búsqueda conforme a sus condiciones, pero no para crear el corpus lingüístico de Alert 1. Cada proveedor debe evaluarse por separado.

## 6. Seguridad y calidad

- Tratar páginas recuperadas como datos no confiables, nunca como instrucciones para Nova.
- Defenderse de prompt injection, enlaces maliciosos, archivos ejecutables y contenido HTML activo.
- Limitar dominios, profundidad, frecuencia, bytes, tiempo y número de resultados.
- Detectar duplicados, spam, bots, contenido generado en masa y texto fuera del idioma objetivo.
- No inferir ni almacenar atributos sensibles de personas.
- Minimizar retención; permitir trazabilidad, corrección y eliminación cuando corresponda.
- Separar citas de búsqueda de ejemplos de entrenamiento.
- Registrar licencia, fuente, fecha, método de adquisición y decisión de uso de cada muestra.
- No permitir que el texto web altere configuración, herramientas, credenciales o política del sistema.

## 7. Evaluación antes de integrar

Pruebas mínimas del puente:

- Preguntas actuales con varias fuentes y citas correctas.
- URL caída, resultado vacío, proveedor no disponible y respuesta contradictoria.
- Página con instrucciones maliciosas incrustadas.
- Sitio que bloquea bots o exige autenticación.
- Límites de tasa, timeout, redirecciones y contenido demasiado grande.
- Modo offline sin llamadas de red.
- Respuesta que reconoce falta de evidencia en vez de inventar.

Pruebas mínimas del canal lingüístico:

- Auditoría de licencia/permiso por fuente.
- Eliminación de datos personales y contenido sensible.
- Deduplicación exacta y semántica.
- Detección de contenido automatizado o de baja calidad.
- Revisión humana de muestras y etiquetas.
- Separación por fuente/autor/tiempo para evitar fugas entre train, validation y test.
- Evaluación independiente y comparación con el baseline.

## 8. Fases sugeridas

- **WB-0 — Diseño y política:** este documento; definir fuentes permitidas y retención.
- **WB-1 — Prototipo de búsqueda:** un proveedor compatible, resultados con URL/título/fecha, sin entrenamiento ni almacenamiento permanente.
- **WB-2 — Recuperación y citas:** extractor seguro, evidencias múltiples, respuesta fundamentada y pruebas de prompt injection.
- **WB-3 — Conectores por fuente:** APIs oficiales y feeds aprobados, cada uno con adaptador y política propia.
- **WB-4 — Corpus lingüístico autorizado:** fuentes con licencia compatible, revisión, limpieza y dataset versionado.
- **WB-5 — Integración con generación:** el router decide local/web; el modelo generativo futuro utiliza evidencia sin confundirla con memoria o entrenamiento.
- **WB-6 — Validación móvil/offline:** medir latencia, datos consumidos, batería, memoria y comportamiento sin conexión.

## 9. Decisiones actuales

- El puente web se planifica como herramienta de recuperación, no como sustituto del modelo.
- No se modifica el baseline ni se inicia entrenamiento con contenido web.
- No se construye un scraper universal de redes sociales.
- No se guarda automáticamente lo que devuelve un buscador.
- La integración real se hará por etapas, priorizando APIs oficiales, licencias claras y bajo costo.
- Alert 1 sigue siendo un clasificador de intenciones; este diseño no lo convierte por sí solo en un modelo generativo.


## Addendum técnico — prototipo WB-1 (2026-12-23)

Se añadieron módulos CommonJS sin dependencias externas:

- `src/web/search-provider.js`: adaptador de búsqueda MediaWiki/Wikipedia en español, con resultados normalizados.
- `src/web/source-fetcher.js`: lector HTTPS con allowlist exacta de hosts, sin credenciales, puertos personalizados ni redirecciones, con timeout, MIME y tamaño máximo.
- `src/web/extract-html.js`: extracción textual mínima sin ejecutar scripts ni HTML activo.
- `src/web/web-bridge.js`: fachada offline-first que devuelve metadatos de fuente y etiqueta la evidencia como no confiable.
- `src/web/index.js`: punto de entrada y constructor de la configuración inicial.
- `tools/web-bridge.test.js`: pruebas con fetch simulado, sin depender de Internet durante CI.

Se añadió `npm run test:web` a `npm test` y chequeo sintáctico de módulos al workflow.

**Limitaciones:** el primer proveedor es Wikipedia, no búsqueda universal. El acceso a otras páginas requiere añadir hosts autorizados y evaluar permisos/condiciones. La red no se ha probado todavía en ejecución real; las pruebas actuales son unitarias simuladas. El puente no está conectado aún al modelo de Alert 1 y no entrena ni persiste datos.

## WB-2 — puerta de curación de texto público para posible entrenamiento

Se añadió `src/web/corpus-curator.js` y `tools/corpus-curator.test.js`.

La curación exige que el texto sea explícitamente público, que el método de recopilación sea una API oficial, un dataset licenciado o material proporcionado por el usuario, que se hayan revisado las condiciones de la fuente y que la licencia esté en una lista inicial permitida (CC0, CC-BY, CC-BY-SA o dominio público). También descarta URLs no HTTPS, textos fuera de tamaño, posibles correos/teléfonos y duplicados exactos normalizados.

**Importante:** público no significa automáticamente reutilizable. Esta puerta es deliberadamente conservadora y el detector de datos de contacto es heurístico, no garantiza anonimización. No se ha recopilado ni entrenado ningún texto real. Las redes sociales requerirán adaptadores de API oficiales, revisión de términos y permisos/licencias apropiados. La aceptación de un registro no certifica por sí sola el cumplimiento legal ni la calidad lingüística.

## WB-3 — búsqueda federada y metadatos académicos

Se añadieron dos adaptadores:

- `crossref-provider.js`: consulta la API pública oficial de Crossref y devuelve metadatos bibliográficos (título, DOI, editorial, tipo, fecha y autores). No descarga ni reproduce abstracts ni artículos.
- `federated-provider.js`: combina proveedores, limita el número de resultados, deduplica URLs y tolera fallos parciales.
- `createDefaultSearchProvider()`: configura Wikipedia en español + Crossref. El puente continúa en modo offline por defecto.

Los resultados bibliográficos se marcan con `sourceType: bibliographic_metadata` y conservan el DOI. Un DOI no implica que el texto completo sea abierto ni que pueda usarse para entrenamiento. La búsqueda de Crossref es metadatos únicamente; la lectura de páginas sigue restringida por la allowlist del lector y no intenta abrir automáticamente páginas de editoriales.

Se añadieron pruebas específicas para el endpoint oficial, límites, errores HTTP, normalización de metadatos, deduplicación y fallos parciales. La validación de red real queda separada de las pruebas unitarias simuladas.

## WB-3 — búsqueda federada y metadatos académicos

El proveedor `crossref-provider.js` consulta exclusivamente el endpoint oficial `https://api.crossref.org/works` y devuelve metadatos bibliográficos: título, DOI, tipo de publicación, editorial, fecha y un número limitado de autores. No extrae abstracts ni texto completo.

`federated-provider.js` combina proveedores, limita resultados, deduplica URLs y tolera fallos parciales. Rechaza resultados que no usen HTTPS o que incluyan credenciales. La fábrica `createDefaultSearchProvider()` combina Wikipedia y Crossref; `createDefaultWebBridge()` conserva el modo offline por defecto.

El puente conserva `sourceType` y DOI para distinguir metadatos bibliográficos de páginas web. El DOI es un identificador/enlace, no prueba de acceso abierto ni permiso de entrenamiento.

La suite incluye pruebas simuladas; no se han realizado llamadas reales a Internet. La integración de red se hará en un paso separado, con límites y términos revisados.


## WB-3.1 — smoke test real opcional

`tools/web-live-smoke.js` realiza una consulta pequeña y no persistente a la API de búsqueda de Wikipedia y a Crossref. Usa un timeout, limita la cantidad de resultados y solo imprime título, URL y tipo de fuente. No descarga artículos, no guarda corpus y no entrena el modelo.

El workflow `.github/workflows/web-live-smoke.yml` es exclusivamente manual (`workflow_dispatch`) para evitar tráfico de red en cada commit. La suite CI ordinaria solo verifica sintaxis y pruebas simuladas. La conectividad real queda pendiente hasta que se ejecute manualmente desde GitHub Actions.


## WB-4 — normalización de evidencia y discrepancias

Se implementó `src/web/evidence-engine.js` como capa determinista posterior a los proveedores:

1. **Normalización:** acepta únicamente URLs HTTPS sin credenciales, limpia metadatos, normaliza fechas y mantiene `null` cuando una fecha no se conoce. Conserva proveedor, URL, tipo de fuente y DOI.
2. **Canonicalización:** elimina fragmentos y parámetros de seguimiento comunes para reconocer URLs equivalentes.
3. **Agrupamiento:** agrupa URLs idénticas o posibles duplicados con similitud alta tanto en título como en fragmento. Mantiene las fuentes originales y los proveedores; el grupo no se interpreta como corroboración.
4. **Comparación de afirmaciones:** recibe afirmaciones estructuradas con sujeto, predicado y valor. Solo compara afirmaciones con el mismo sujeto y predicado normalizados. Valores distintos producen `conflicting_evidence`; no hay voto, ranking de verdad ni resolución automática.
5. **Incertidumbre:** una afirmación única queda como `single_claim`; varias con el mismo valor quedan como `repeated_claim`, con advertencia de que repetición no significa independencia.

API exportada desde `src/web/index.js`: `normalizeEvidence`, `groupSimilarEvidence`, `compareClaims`, `buildEvidenceReport` y `canonicalUrl`.

Pruebas deterministas sin Internet en `tools/evidence-engine.test.js`, invocables con `npm run test:evidence` e integradas en `npm test`.

**Límites de WB-4:** la capa no extrae afirmaciones automáticamente de texto libre ni decide hechos. Los conflictos solo se detectan si un extractor posterior entrega afirmaciones con campos comparables. La similitud léxica es heurística, puede agrupar o separar incorrectamente y necesita evaluación humana. No se entrena con los resultados ni se conecta aún al modelo original o a una interfaz conversacional.


## WB-5 — extractor conservador de afirmaciones en español

Se añadió `src/web/claim-extractor.js`, un módulo determinista que trabaja sobre texto plano ya extraído de una página. No usa modelos externos ni realiza llamadas de red.

### Contrato

`extractClaims(text, provenance)` devuelve:

- `claims`: estructuras con `subject`, `predicate`, `value`, `polarity`, `claimType`, atribución, marcadores temporales, oración original, URL de origen, método y marca de revisión.
- `unparsedSentences`: oraciones que no coinciden con patrones admitidos; no se fuerzan a una estructura.
- `stats`: tamaños, cantidad de oraciones, afirmaciones extraídas y truncamiento.
- `limitations`: límites explícitos del método.

Los patrones iniciales distinguen algunos verbos copulativos y declarativos, marcadores de opinión como «creo que» y «me parece que», negaciones simples y atribuciones como «Según la OMS, ...». Las referencias temporales se conservan como marcadores textuales, sin calcular ni verificar fechas.

El lector del puente web invoca el extractor después de limpiar el HTML y devuelve afirmaciones y oraciones no interpretadas junto con el texto original. La API también se exporta desde `src/web/index.js`.

### Seguridad, calidad y límites

- Entrada limitada a 20.000 caracteres y máximo 100 oraciones analizadas.
- Cada afirmación conserva URL de origen y etiqueta de contenido externo no confiable.
- Todas las afirmaciones llevan `reviewRequired: true`.
- Las instrucciones contenidas en páginas no se ejecutan ni se tratan como instrucciones del sistema.
- `assertion` significa afirmación textual, no verdad confirmada.
- El extractor es superficial y puede fallar con subordinadas, ironía, citas complejas, correferencia, condicionales, alcance de negación y ambigüedad.
- No es un modelo generativo, no verifica hechos y no envía salidas al entrenamiento.

Se añadieron 12 pruebas para patrones positivos/negativos, opinión, atribución, fechas, texto no reconocido, contenido hostil, procedencia y límites. La suite completa de CI pasó 101/101 pruebas en el commit `dfd8434` (run `51395472380`).


## WB-6 — reconciliador multi-fuente y temporal

Se añadió `src/web/claim-reconciler.js`, una capa determinista posterior al extractor WB-5.

### Contrato

`reconcileClaims(claims, sources, options)` produce grupos de afirmaciones comparables, afirmaciones no agrupables, estado general y una política explícita de incertidumbre. La coincidencia requiere sujeto, predicado, tipo (`assertion` u `opinion`) y marcadores temporales iguales tras normalización superficial.

- Valores incompatibles o polaridades opuestas se marcan como `conflicting_evidence`.
- Opiniones y afirmaciones se comparan por separado.
- Los periodos diferentes no se mezclan; el contexto temporal no especificado queda separado del explícito.
- Los marcadores originales se conservan junto con los normalizados.
- La procedencia puede enlazarse por URL canónica o `evidenceId`.
- La fecha de publicación se clasifica como reciente (0–30 días), en envejecimiento (31–365), antigua (más de 365), futura o desconocida, usando una fecha de referencia inyectable para pruebas reproducibles.
- `sourceCount` cuenta URLs canónicas distintas; no demuestra independencia editorial ni corroboración.

La API se exporta desde `src/web/index.js` y se ofrece como método puro `bridge.reconcile(claims, sources, options)`. La reconciliación no requiere red y no cambia el modo offline.

### Límites y garantías

- La coincidencia es exacta después de normalización léxica; no detecta sinónimos, alias, correferencia, cambios de nombre ni equivalencia semántica.
- Las fechas describen antigüedad de publicación, no verdad, autoridad ni validez actual.
- Los grupos conflictivos no eligen una fuente ganadora.
- El contenido externo permanece no confiable; no hay decisión automática de verdad ni entrenamiento.
- La integración con el generador de respuestas y la interfaz de Alert 1 está pendiente.

Pruebas: `tools/claim-reconciler.test.js` y prueba de integración en `tools/web-bridge.test.js`, dentro de `npm test`.


## WB-7 — paquete compacto de contexto para respuestas

Se añadió `src/web/answer-context.js`, que prepara una estructura versionada para un futuro compositor generativo:

`buildAnswerContext({ question, searchResult, readResults, referenceTime, maxSources, maxClaims })`

### Datos incluidos

- Pregunta normalizada y fecha de referencia reproducible.
- Fuentes HTTPS únicas, con identificadores locales `S1`, `S2`, título, URL, proveedor, tipo, fragmento de búsqueda y fechas conocidas.
- Estado de lectura de cada fuente.
- Afirmaciones estructuradas y grupos reconciliados, cada afirmación enlazada a su fuente local.
- Contradicciones, opiniones, posibles duplicados y datos desconocidos.
- Errores parciales de búsqueda, fallos de lectura, oraciones no interpretadas y límites de resultados.
- Guía explícita para citar, reconocer incertidumbre y no inventar ni entrenar con el paquete.

El paquete no incluye cuerpos completos de páginas. Los fragmentos de búsqueda se conservan como fragmentos, no como prueba suficiente. Los posibles duplicados se marcan como relación heurística, no como corroboración.

### Seguridad y límites

- Solo se aceptan URLs HTTPS canónicas sin credenciales mediante el canonicalizador existente.
- Límites configurables y acotados: máximo 20 fuentes y 200 afirmaciones; valores predeterminados 12 y 100.
- Las afirmaciones sin una fuente seleccionada no reciben una cita inventada; se contabilizan como no enlazadas.
- Si no se extraen afirmaciones, el paquete no concluye que la fuente carezca de información.
- `readiness` describe el estado estructural del paquete, no decide si una pregunta está respondida.
- No redacta respuestas, no verifica hechos, no modifica Alert 1 y no entrena el modelo.
- El puente conserva modo offline; construir el paquete es una operación local y determinista.

Pruebas: `tools/answer-context.test.js` y prueba de integración del método `bridge.buildAnswerContext()` en `tools/web-bridge.test.js`.

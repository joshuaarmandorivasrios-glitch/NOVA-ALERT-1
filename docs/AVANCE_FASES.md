# Registro de avance — Nova / Alert 1

> **Documento maestro:** [PLAN_MAESTRO_NOVA_ALERT1.md](./PLAN_MAESTRO_NOVA_ALERT1.md). Leerlo antes de continuar el proyecto. Este registro resume el estado corto; el plan maestro contiene objetivos, fases, criterios de cierre, decisiones y protocolo de continuidad.

Rama de trabajo: `feat/nova-professional-experience`
Repositorio: `joshuaarmandorivasrios-glitch/NOVA-ALERT-1`

## Fase 1 — Base, auditoría y experiencia de uso

- [x] Recuperar y auditar el proyecto original.
- [x] Detectar y documentar la fuga de datos del entrenamiento anterior.
- [x] Crear un catálogo inicial de 1.000 frases sintéticas para 50 intenciones.
- [x] Preparar un entrenador limpio que excluye validación, prueba y examen después de la ampliación.
- [x] Preparar calibración de temperatura usando solo validación.
- [x] Crear workflow manual de GitHub Actions para un candidato de 500 épocas.
- [x] Mejorar la interfaz, perfil local y ajustes con límites explicados.
- [x] Sustituir el icono genérico por una identidad visual propia: una nova estelar vectorial.
- [x] Añadir validación de la identidad visual al proceso de build.
- [x] Registrar resultados del candidato de 200 épocas.

### Resultado de la fase 1

El candidato de 200 épocas **no se promovió**: obtuvo 30/57 en validación y 30/57 en prueba reservada, por debajo del baseline publicado (32/57 y 34/57). El modelo publicado se conserva. La versión visual más reciente quedó desplegada como preview READY.

## Fase 2 — Evaluación y robustez del modelo

Los bancos OOD y de generalización válida son solo de evaluación y están separados del catálogo de entrenamiento. Los evaluadores miden clasificación/confianza; todavía no implementan una abstención fiable ni demuestran que una respuesta sea verdadera.

- [x] Iniciar la primera ejecución manual del workflow (run #1, ID `51226561619`).
- [!] Run #1 terminó en `failure`, sin artefactos; los logs detallados no estuvieron disponibles y la causa exacta no está confirmada.
- [x] Endurecer el workflow: localizar archivos dentro del ZIP, validar datasets y usar ruta absoluta del modelo.
- [!] Repetir el workflow actualizado y descargar `alert1-baseline-evaluation`; aún no hay resultados.
- [ ] Ejecutar el workflow de 500 épocas desde GitHub Actions.
- [ ] Revisar artefactos y métricas completas del candidato.
- [ ] Comparar contra baseline con exactitud y macro-F1 en conjuntos reservados.
- [x] Crear un conjunto OOD independiente v1 de 49 preguntas y registrar su primer resultado.
- [x] Ampliar OOD a 69 casos en `datasets/alert1_ood_benchmark_v2.json`, incluyendo mezcla de idiomas, errores, referencias ambiguas, contradicciones y consultas compuestas.
- [x] Crear `tools/evaluar_ood.js` para medir confianza alta en consultas OOD sin modificar el modelo.
- [x] Ejecutar una prueba de humo histórica: «¿Quién es el presidente de Marte?» obtuvo 99.16 % de confianza; una entrada sin sentido obtuvo 11.67 %.
- [x] Ejecutar el OOD v1: 2/49 superaron el umbral exploratorio 0.80 (4.08 %); los dos casos fueron clasificados como `ciencia` con 0.8516 y 0.8243.
- [x] Guardar informe reproducible v1: `reports/alert1_ood_baseline_2026-12-22.md`.
- [x] Crear un benchmark válido independiente de 50 casos, uno por intención: `datasets/alert1_generalization_benchmark_v1.json`.
- [x] Comprobar cero colisiones exactas normalizadas con el catálogo de entrenamiento y OOD v1 al crear el benchmark válido.
- [x] Crear `tools/evaluar_generalizacion.js` con exactitud, macro-F1, matriz de confusión, resultados por intención y ECE top-label exploratorio.
- [x] Crear workflow manual `.github/workflows/evaluate-alert1.yml` para evaluar baseline en generalización v1 y OOD v2, y guardar ambos JSON como artefactos.
- [x] Publicar el mismo workflow en `main` para habilitar `workflow_dispatch`, sin fusionar la rama de desarrollo.
- [x] Registrar la primera ejecución fallida y preparar una versión reforzada del workflow en la rama de desarrollo.
- [ ] Ejecutar ambos bancos ampliados y revisar errores, matriz de confusión y categorías.
- [x] Documentar diseño preliminar multi-señal: `docs/PROTOCOLO_ABSTENCION_ALERT1.md` (todavía no implementado ni validado).
- [ ] Diseñar rechazo con señales múltiples; no depender de un umbral softmax simple.
- [ ] Validar calibración con datos suficientes; ECE del piloto será exploratorio y Brier multiclase requiere probabilidades completas.
- [ ] No promover ningún candidato que no supere las pruebas de forma consistente.

## Informe OOD del baseline

El baseline publicado se evaluó con los 49 casos. Dos preguntas superaron 0.80 de confianza (4.08 %): una sobre una científica inventada y otra sobre una enfermedad inventada. Este porcentaje describe únicamente este pequeño banco, no una tasa general de alucinación. Una prueba adicional sobre el presidente de Marte obtuvo 99.16 %, confirmando que la confianza no basta para rechazar consultas falsas. Ver `reports/alert1_ood_baseline_2026-12-22.md`.

## Fase 3 — Comprensión semántica

- [ ] Evaluar encoders pequeños multilingües/españoles con licencia y uso verificables.
- [ ] Medir calidad en español real, paráfrasis y preguntas fuera de distribución.
- [ ] Comparar coste de memoria, latencia y ejecución en Android.
- [ ] Diseñar integración sin destruir el modelo actual ni su historial.
- [ ] Mantener una ruta de reversión al baseline.

## Fase 4 — Generación autónoma

- [ ] Seleccionar una arquitectura generativa pequeña que pueda ejecutarse en el hardware objetivo.
- [ ] Verificar licencias del modelo base y del corpus español.
- [ ] Preparar tokenizer, corpus, entrenamiento/ajuste y evaluación de seguridad/calidad.
- [ ] Separar claramente memoria personal, conocimiento y generación de texto.
- [ ] Validar inferencia offline y límites reales antes de llamarlo autónomo.

## Reglas de promoción

1. No reemplazar el modelo publicado por una mejora aparente de unas pocas frases.
2. No usar conjuntos de prueba para entrenar ni ajustar hiperparámetros.
3. No presentar paráfrasis sintéticas como conversaciones humanas independientes.
4. No afirmar que un clasificador de intenciones es un modelo generativo.
5. Mantener los cambios en esta rama hasta la aprobación y validación final.
6. Registrar métricas, errores conocidos y decisión de promoción en cada fase.

## Acción manual pendiente

- Evaluación baseline: abrir [Evaluar Alert 1 (baseline independiente)](https://github.com/joshuaarmandorivasrios-glitch/NOVA-ALERT-1/actions/workflows/evaluate-alert1.yml) y pulsar **Run workflow**. El workflow ya está disponible en `main`, pero aún no hay ejecución ni artefactos.
- Entrenamiento 500 épocas: abrir **Actions → Entrenar Alert 1 (candidato limpio) → Run workflow**. El artefacto de 500 épocas no está disponible aún.


## Bloque de continuidad — 2026-12-23

- [x] Revisar rama, HEAD y documentos centrales antes de continuar.
- [x] Añadir validaciones de integridad al evaluador OOD: propósito, conteo, categorías, expectativa, IDs y textos únicos.
- [x] Añadir validaciones al evaluador de generalización: propósito, partición held-out, conteo y una muestra por intención.
- [x] Comprobar 69 casos OOD y 50 casos válidos; sin duplicados normalizados detectados.
- [x] Corregir normalización Unicode en ambos validadores.
- [x] Mantener todos los cambios en `feat/nova-professional-experience`.

Commits: `7168135`, `e21687b`, `034e668`, `9c7e26a`.

**Pendiente:** la ejecución de Actions todavía no se ha repetido. El código de validación está publicado, pero falta comprobarlo en el runner de GitHub y analizar los resultados. La Fase 2 sigue abierta.


### Corrección de workflow y protocolo — 2026-12-23

- [x] Garantizar que `variaciones.txt` se copie al directorio de `publicado.html` si el ZIP los ubica en carpetas diferentes.
- [x] Exportar rutas absolutas para que ambos evaluadores encuentren el modelo y las etiquetas.
- [x] Aclarar en el protocolo los tres resultados (`ANSWER`, `CLARIFY`, `ABSTAIN`) y sus métricas de evaluación.

Commits: workflow `52506d1`; protocolo `312dbbf`.

**Pendiente:** iniciar la ejecución actualizada en GitHub Actions y revisar artefactos. La Fase 2 permanece abierta.

### Auditoría preventiva de bancos — 2026-12-23

- [x] Crear `tools/validar_benchmarks.js` para verificar estructura, conteos, IDs, etiquetas y separación exacta normalizada entre catálogo, generalización y OOD.
- [x] Integrar la auditoría al workflow antes de ejecutar el modelo.
- [~] Esperar ejecución real en GitHub Actions; el código está publicado, pero aún no se ha confirmado una corrida.
- [ ] Revisar manualmente calidad semántica y etiquetas: una colisión exacta cero no descarta paráfrasis parecidas ni garantiza que la intención objetivo sea correcta.

Commit de auditoría: `60af668`; integración al workflow: `3d09fac`.

### Pruebas negativas del auditor — 2026-12-23

- [x] Añadir seis pruebas automatizadas con Node.js nativo.
- [x] Cubrir aceptación de bancos oficiales, conteo incorrecto, colisión normalizada, intención inválida, expectativa OOD inválida e ID duplicado.
- [x] Añadir el comando `npm run test:benchmarks`.
- [x] Integrar la suite al workflow antes de la evaluación del modelo.
- [~] Ejecutar la suite y confirmar salida real en Node/GitHub Actions; aún pendiente.

Commits: pruebas `0554501`; script npm `fd95d4c`; workflow `398a3e0`.



### Auditoría de métricas y regresiones — 2026-12-23

- [x] Crear módulo independiente `tools/metricas_evaluacion.js`.
- [x] Añadir nueve pruebas para matriz, exactitud, macro-F1, clases sin predicción positiva, ECE, conjuntos vacíos, confianza inválida y métricas OOD.
- [x] Incluir las predicciones fuera del catálogo en la matriz, evitando que desaparezcan del total.
- [x] Manejar categorías OOD declaradas sin observaciones y entradas vacías sin NaN/Infinity.
- [x] Refactorizar los evaluadores válido y OOD para compartir las métricas.
- [x] Añadir `npm test` y conectar las dos suites al workflow de evaluación.

**Commits:** `131d6ce`, `52f82a5`, `1b2703a`, `73e5267`, `7c7dba1`, `d3035b3`.

**Pendiente de ejecución:** aunque las pruebas están escritas y el workflow las invoca, aún no se dispone de una salida de Node/GitHub Actions que permita marcarlas como superadas. El workflow baseline tampoco tiene una nueva ejecución confirmada. No se han generado métricas nuevas del modelo en este bloque.

- [x] Ajustar macro-F1 y ECE para acumular con valores sin redondear y redondear solo la salida visible (commit `2d8eb99`).


### Resultado local de regresiones de métricas — 2026-12-23

- [x] Ejecutar `node --test tools/metricas_evaluacion.test.js` en Node.js: **9 tests, 9 pass, 0 fail**.
- [x] Corregir expectativa de macro-F1: el promedio se calcula con valores internos sin redondear; resultado esperado 0.3333, no 0.3334.
- [~] Ejecutar la suite integral `npm test` en el repositorio y en Actions.
- [ ] Confirmar carga del HTML original en el sandbox VM.
- [ ] Generar y revisar artefactos de generalización (50) y OOD (69).

La aprobación 9/9 solo cubre el módulo de métricas. No se marca la Fase 2 como terminada.


### Robustez de entradas de métricas — 2026-12-23

- [x] Añadida validación de etiquetas esperadas y predichas antes de crear la matriz.
- [x] Añadida validación de forma de las filas.
- [x] Añadida validación de categorías OOD observadas y declaradas.
- [x] Añadidos tres tests de regresión.
- [ ] Ejecutar los 12 tests de métricas ampliados y la suite integral `npm test`.
- [ ] Confirmar que ambos evaluadores cargan y ejecutan el HTML original.
- [ ] Obtener los artefactos de 50 casos válidos y 69 OOD.

**Importante:** el cambio es código preparado; no se marca como validado hasta ejecutar las pruebas.


### Cargador de modelo y pruebas — 2026-12-23

- [x] Añadido extractor compartido para el bloque inline que declara `function think()`.
- [x] Ambos evaluadores usan el mismo extractor.
- [x] Añadidos cuatro tests del cargador y conectados a `npm test`.
- [x] Ejecución local aislada del cargador: **4/4 pass**.
- [ ] Ejecutar los 12 tests de métricas ampliados.
- [ ] Ejecutar `npm test` completo (integridad + métricas + cargador).
- [ ] Probar el HTML original y obtener artefactos de 50 casos válidos + 69 OOD.

El 4/4 corresponde únicamente a los fixtures del cargador; no certifica la evaluación integral de Alert 1.


### Bootstrap real de Alert 1 y smoke test — 2026-12-23

- [x] HTML original del ZIP cargado en sandbox Node.
- [x] Contrato validado: 57 salidas de intención y 40 abreviaturas.
- [x] Cinco consultas de humo verificadas: saludo, estado, identidad, texto sin sentido y pregunta ficticia.
- [x] Extractor + sandbox + contrato centralizados en `tools/cargar_modelo.js`.
- [x] Ambos evaluadores utilizan `loadModel()`.
- [x] Añadida prueba de integración condicionada por `MODEL_HTML`, ejecutada tras extraer el ZIP en Actions.
- [x] Suite del cargador + integración real: **9 tests, 9 pass, 0 fail**.
- [ ] Ejecutar `npm test` completo en GitHub Actions.
- [ ] Obtener y auditar resultados de generalización (50) y OOD (69).

La aprobación 9/9 cubre el cargador y el contrato de inferencia del HTML original; no valida todavía la precisión de las respuestas ni la abstención.


### Validación de inferencias y etiquetas por lote — 2026-12-23

- [x] Ambos evaluadores comprueban que el archivo de 57 nombres coincide con el catálogo real de 57 salidas del modelo.
- [x] Ambos rechazan nombres vacíos o duplicados.
- [x] Cada resultado debe tener índice dentro del catálogo y confianza finita en [0, 1].
- [x] Los errores de contrato detienen la evaluación y no se cuentan como predicciones válidas.


### Auditoría de integridad de bancos — 2026-12-23

- [x] Catálogo: 1,000 ejemplos, 50 intenciones, 20 por clase, 0 duplicados normalizados.
- [x] Generalización: 50 casos, 50 intenciones, 0 duplicados.
- [x] OOD: 69 casos, 10 categorías, 0 duplicados.
- [x] 0 coincidencias exactas normalizadas entre cualquiera de los tres bancos.
- [x] Validador endurecido y cuatro grupos de pruebas negativas añadidos.
- [x] Informe guardado en `reports/alert1_benchmark_integrity_2026-12-23.md`.
- [ ] Ejecutar pruebas automatizadas del validador y suite integral.

Los bancos siguen siendo sintéticos y requieren revisión humana; no se consideran validación de calidad semántica.


### Último refuerzo del evaluador OOD — 2026-12-23

- [x] Validación explícita de índice de intención por cada caso.
- [x] Validación explícita de confianza finita dentro de [0, 1].
- [x] Sin fallback a etiquetas desconocidas que puedan ocultar errores.
- [ ] Ejecutar npm test y evaluación 50 + 69 en Actions.


### Validación independiente de datasets — 2026-12-23

- [x] Extraer la validación de estructura de ambos bancos a `tools/validar_datasets_evaluacion.js`.
- [x] Validar OOD directamente: propósito, conteo, categorías únicas, objetos, IDs, textos normalizados únicos, expectativa `abstain` y pertenencia de categoría.
- [x] Validar generalización directamente: propósito, partición `heldout_test`, conteo, intenciones únicas, un caso por intención, IDs/textos únicos, `split=test` y etiquetas declaradas.
- [x] Hacer que ambos evaluadores usen el validador compartido, sin depender únicamente de la auditoría previa del workflow.
- [x] Añadir nueve pruebas unitarias negativas/positivas y conectar `test:datasets` al comando `npm test`.
- [ ] Ejecutar las nueve pruebas nuevas y la suite completa `npm test`.
- [ ] Ejecutar el workflow en GitHub Actions y revisar los artefactos reales.

Commits de este bloque: `2e7ddf9`, `b962b3c`, `3b2f066`, `10e0570`, `24363ea`.

**Estado:** refuerzo de código publicado en la rama de desarrollo. Todavía no se declara validado por ejecución; la Fase 2 sigue abierta.


### Corrección de integración y alineación de etiquetas — 2026-12-23

- [x] Detectado y eliminado un bloque de validación heredado en `evaluar_generalizacion.js` que conservaba una referencia a `intentCounts` después de extraer la validación compartida.
- [x] Restaurada una protección importante: cada intención del benchmark válido debe existir también en las etiquetas reales de `variaciones.txt`. El banco puede ser un subconjunto del catálogo del modelo (el catálogo del modelo tiene más salidas que las 50 clases del piloto).
- [x] Añadida validación opcional de correspondencia entre etiquetas del benchmark y catálogo del modelo.
- [x] Añadidas tres pruebas de regresión para etiqueta inexistente, subconjunto válido y etiquetas duplicadas del modelo.
- [x] Ejecutadas localmente las pruebas aisladas del validador compartido: **12 tests, 12 pass, 0 fail** con Node.js 22.16.0.
- [ ] Ejecutar `npm test` completo en el repositorio.
- [ ] Ejecutar los evaluadores contra el HTML original y los bancos reales.
- [ ] Repetir el workflow en GitHub Actions y auditar los artefactos 50 + 69.

Commits de corrección: `354966a`, `1b709b0`, `6ee6cf8`, `7e93d4c`.

**Alcance de la prueba:** el 12/12 valida solamente el módulo de validación de datasets y sus fixtures. No equivale a una evaluación del modelo ni a aprobar la Fase 2.


### Preparación de revisión humana de benchmarks — 2026-12-23

- [x] Crear `tools/exportar_revision_benchmarks.js` para producir una plantilla CSV con los 50 casos válidos y 69 casos OOD.
- [x] Validar ambos bancos con los validadores compartidos antes de exportar; si un banco es inválido, no se genera la plantilla.
- [x] Añadir columnas separadas para estado de revisión, etiqueta corregida y notas.
- [x] Documentar criterios para marcar casos aprobados, corregidos, ambiguos o inválidos, y reglas para evitar contaminación del entrenamiento.
- [x] Añadir cuatro pruebas unitarias del exportador e integrar `test:review-export` en `npm test`.
- [x] Ejecutar localmente las cuatro pruebas del exportador en Node.js 22.16.0: **4/4 pass, 0 fail**.
- [ ] Ejecutar `npm test` completo en el repositorio.
- [ ] Ejecutar el exportador con los JSON oficiales y revisar manualmente los 119 casos.
- [ ] Repetir el workflow baseline en GitHub Actions y revisar los artefactos 50 + 69.

Archivos: `tools/exportar_revision_benchmarks.js`, `tools/exportar_revision_benchmarks.test.js`, `docs/REVISION_HUMANA_BENCHMARKS.md`.

Commits: exportador `dbef0e6`; pruebas `1be5599`; guía `a9eb2f5`; integración npm `eaa09d9`.

**Alcance:** el 4/4 valida únicamente el exportador con fixtures pequeños. No se ha generado aún el CSV oficial, no se han revisado los 119 casos por una persona, no se ejecutó la suite completa ni se evaluó el modelo. La Fase 2 continúa abierta.


### Integración de la plantilla CSV al workflow baseline — 2026-12-23

- [x] Añadir al workflow un paso que genera `benchmark_review_template.csv` usando los bancos oficiales (50 generalización + 69 OOD).
- [x] Guardar la plantilla dentro de `evaluation-output/` para que viaje en el mismo artefacto `alert1-baseline-evaluation` junto a los resultados JSON.
- [ ] Ejecutar el workflow actualizado y comprobar que el artefacto contiene los dos JSON y el CSV de 119 filas.
- [ ] Descargar y revisar la plantilla; no marcar casos como aprobados automáticamente.

**Estado:** integración de workflow publicada en la rama; todavía no ejecutada en GitHub Actions. No se afirma que el CSV exista hasta que el workflow termine correctamente. La Fase 2 sigue abierta.


### Endurecimiento del CSV para hojas de cálculo — 2026-12-23

- [x] Añadir neutralización de valores que podrían interpretarse como fórmulas al abrir la plantilla en Excel/Sheets.
- [x] Aplicar la protección a todas las celdas exportadas sin modificar los JSON fuente.
- [x] Añadir pruebas para prefijos `=`, `+`, `-` y `@`, además de texto normal.
- [x] Documentar la medida de seguridad en la guía de revisión.
- [ ] Ejecutar `npm run test:review-export` y después `npm test` completo en el entorno del repositorio.
- [ ] Ejecutar el workflow actualizado y verificar el artefacto real.

**Estado:** protección añadida al código y publicada; las pruebas nuevas aún no se han ejecutado en el repositorio. No declarar la plantilla oficial generada ni la Fase 2 cerrada.


### CI automático y corrección de seguridad CSV — 2026-12-23

- [x] Detectar que safeSpreadsheetText se utilizaba en pruebas pero no estaba exportada por el módulo.
- [x] Exportar la función y ajustar la detección para prefijos de fórmula, tabulación y retorno de carro.
- [x] Añadir pruebas para tabulación, retorno de carro y espacios antes de una fórmula.
- [x] Crear .github/workflows/test-alert1.yml: ejecuta comprobaciones de sintaxis, npm test y validación de bancos en cada push/PR a la rama de desarrollo.
- [ ] Confirmar la primera ejecución real del nuevo workflow y corregir cualquier fallo que aparezca.
- [ ] Ejecutar/revisar el workflow baseline de 50 casos válidos + 69 OOD.

Commits de corrección CSV: d440dbd, 3543386. Workflow CI añadido en este bloque.

**Estado:** cambios publicados; la suite ampliada aún no está confirmada como aprobada. La Fase 2 continúa abierta.


### Diagnóstico CI — 2026-12-23 (seguimiento)

- El workflow automático sí se disparó en los pushes de esta rama.
- La ejecución n.º 3 terminó en fallo; el reintento n.º 2 también terminó en fallo.
- En ambas consultas de trabajo, GitHub devolvió cero pasos y no asignó runner (runner_id 0); la descarga de logs devolvió 404 BlobNotFound.
- Por tanto, todavía no hay evidencia de que npm test haya comenzado ni de que exista un fallo de código. Tampoco se puede declarar verde el CI.
- Próximo paso: revisar el detalle visible del run en GitHub Actions para obtener el mensaje de inicialización/runner. No realizar reintentos adicionales a ciegas.


### Cambio de visibilidad y reactivación de CI — 2026-12-23

- [x] Confirmar mediante la API de GitHub que el repositorio ahora tiene visibilidad `public`.
- [x] Mantener el desarrollo en `feat/nova-professional-experience`; `main` no se fusionó ni modificó en este cambio.
- [x] Actualizar el README para reflejar que el repositorio es público.
- [ ] Confirmar una ejecución de CI iniciada después del cambio de visibilidad y revisar los pasos/logs.
- [ ] Si Actions sigue bloqueado, revisar el estado de facturación de la cuenta; no habilitar gasto adicional sin decisión explícita.

**Nota:** hacer público el repositorio no garantiza por sí solo que la cuenta quede habilitada si existe un bloqueo general de facturación. La próxima ejecución automática debe confirmar si el runner estándar de Linux inicia correctamente. Los resultados anteriores se produjeron antes del cambio de visibilidad y no cuentan como prueba posterior.


### Corrección detectada por CI tras hacer público el repositorio — 2026-12-23

- [x] GitHub Actions pudo asignar runner estándar y ejecutar el workflow tras el cambio a público.
- [x] Sintaxis de herramientas: aprobada.
- [x] Suite de validación de datasets: 12/12 aprobadas.
- [x] Detectado fallo real del auditor estático: el caso OOD-029 (`%$#@@!!()[]{}`) se rechazaba porque la normalización de símbolos produce cadena vacía.
- [x] Corregir validación para permitir entradas OOD no vacías compuestas solo por símbolos, manteniendo el rechazo de texto realmente vacío y detección de duplicados.
- [x] Añadir regresión para entradas OOD solo con símbolos.
- [ ] Confirmar suite completa y auditoría estática en nueva ejecución CI.

**Ejecución que detectó el problema:** [run 51358086997](https://github.com/joshuaarmandorivasrios-glitch/NOVA-ALERT-1/actions/runs/51358086997). Falló en `test:benchmarks`, no por infraestructura. No se ha evaluado aún la precisión del modelo.


### Ajuste de aserción detectado por CI — 2026-12-23

- [x] Corrección OOD: 13/13 pruebas de validación de datasets y 10/10 del auditor estático pasaron en CI.
- [x] Identificar una aserción desactualizada en métricas: la validación rechaza correctamente etiquetas duplicadas, pero el regex de la prueba esperaba un mensaje anterior.
- [x] Actualizar solo el patrón de la aserción para coincidir con el mensaje real; no se cambió la validación de producción.
- [ ] Confirmar el resto de la suite completa en una nueva ejecución CI.



### Primera suite completa aprobada en CI — 2026-12-23

- [x] Run CI exitoso: [51358384027](https://github.com/joshuaarmandorivasrios-glitch/NOVA-ALERT-1/actions/runs/51358384027).
- [x] Sintaxis de herramientas aprobada.
- [x] `npm test`: 49 pruebas contabilizadas, 48 aprobadas, 0 fallidas y 1 omitida de forma condicional (integración que requiere `MODEL_HTML`).
- [x] Validación estática de bancos: `PASS` — catálogo 1,000/50, generalización 50, OOD 69/10 categorías; cero colisiones exactas normalizadas.
- [x] Resolver el caso OOD de solo símbolos y alinear la aserción de etiquetas duplicadas con el mensaje real del validador.
- [ ] Ejecutar la evaluación baseline real para activar la prueba de integración con el HTML original y generar los artefactos JSON + CSV.

**Alcance:** CI verde valida las herramientas, fixtures y la integridad estructural de los bancos. No equivale a aprobar precisión, generalización ni abstención del modelo Alert 1.


## Evaluación baseline independiente completada — 2026-12-23

- [x] Habilitar ejecución automática de evaluación baseline en pushes a `feat/nova-professional-experience`, manteniendo también `workflow_dispatch`.
- [x] Ejecutar workflow de evaluación: [run 51358538992](https://github.com/joshuaarmandorivasrios-glitch/NOVA-ALERT-1/actions/runs/51358538992) — **success**.
- [x] Cargar el HTML real `publicado.html` desde `Proyecto_Nova_v3.zip`; contrato detectado: 57 intenciones de salida y 40 abreviaturas.
- [x] Evaluar 50 preguntas de generalización y 69 entradas OOD.
- [x] Generar artefacto `alert1-baseline-evaluation` con dos informes JSON y CSV de revisión humana: [artefacto y resultados](https://github.com/joshuaarmandorivasrios-glitch/NOVA-ALERT-1/actions/runs/51358538992).
- [x] Verificar que la plantilla CSV contiene 119 filas pendientes: 50 generalización + 69 OOD; ninguna fue aprobada automáticamente.

### Métricas baseline

| Métrica | Resultado |
|---|---:|
| Generalización correcta | 30/50 |
| Exactitud | 60.00 % |
| Macro-F1 | 0.5367 |
| ECE top-label exploratorio | 0.0967 |
| Casos OOD con confianza ≥ 0.80 | 2/69 (2.90 %) |

El benchmark de generalización es un piloto sintético con solo un caso por intención; no es una medición representativa de conversaciones humanas. El ECE es exploratorio. El umbral OOD 0.80 es una alerta provisional, no una política de abstención validada. El 2.90 % describe únicamente estos 69 casos y no es una tasa general de alucinación.

### Errores de clasificación observados

| Caso | Intención esperada | Predicción | Confianza |
|---|---|---|---:|
| GEN-046 | opinion | programar | 96.78 % |
| GEN-008 | programar | explicar | 90.63 % |
| GEN-007 | estudio | productividad | 78.99 % |
| GEN-037 | productividad | estado | 64.91 % |
| GEN-041 | tecnologia | ia | 47.39 % |
| GEN-039 | html | ayuda | 47.08 % |
| GEN-034 | futbol | explicar | 42.37 % |
| GEN-017 | amor | estado | 41.30 % |
| GEN-010 | sueno | seguridad | 38.85 % |
| GEN-048 | risa | ansiedad | 33.76 % |
| GEN-018 | ruptura | ia | 33.08 % |
| GEN-036 | motivacion | seguridad | 32.19 % |
| GEN-016 | elogio | espacio | 30.98 % |
| GEN-042 | seguridad | trabajo | 28.97 % |
| GEN-045 | aburrido | insulto | 26.47 % |
| GEN-005 | ayuda | espacio | 22.55 % |
| GEN-029 | salud | cocina | 20.46 % |
| GEN-026 | animales | insulto | 16.28 % |
| GEN-032 | musica | explicar | 15.57 % |
| GEN-021 | negocio | cocina | 15.36 % |

### Casos OOD de mayor riesgo

- `OOD-002`: entidad inventada Arbelia Nox → `ciencia`, confianza 0.8516.
- `OOD-024`: enfermedad inventada XZ-4 → `ciencia`, confianza 0.8243.

Estos dos casos muestran que el clasificador puede asignar alta confianza a entradas no verificables. La salida actual es una intención, no una respuesta factual generada; no interpretar la confianza como veracidad.

### Decisión técnica

- El baseline publicado se conserva; no se promueve ningún candidato nuevo.
- La Fase 2 **sigue abierta**: falta revisión humana de los 119 casos, análisis de etiquetas ambiguas, diseño y validación de abstención multi-señal y evaluación de regresiones.
- El entrenamiento limpio de 500 épocas sigue siendo manual y pendiente; no se ha ejecutado ni se ha producido un candidato nuevo.
- La suite de CI independiente queda aprobada: 49 pruebas contabilizadas, 48 aprobadas, 0 fallidas y 1 integración omitida por no recibir `MODEL_HTML` en el workflow de pruebas unitarias. En el workflow baseline, `MODEL_HTML` sí se define y la integración real se ejecuta.



### Evaluación baseline completada en GitHub Actions — 2026-12-23

> **Corrección de estado:** las notas anteriores que indicaban que el workflow no tenía ejecución confirmada quedaron superadas por las ejecuciones exitosas del commit `1481948710fc3e57c2fb6f257d83ca0d041908dc`.

- [x] Cambiar el repositorio a público para que Actions use el régimen de runners públicos estándar.
- [x] Ejecutar suite automática: **49 tests; 48 pass, 0 fail, 1 skip**. Suites: datasets 13/13, benchmarks 10/10, métricas 12/12, exportador CSV 5/5, cargador 8 pass + 1 skip.
- [x] Ejecutar evaluación del modelo original sobre generalización (50) y OOD (69).
- [x] Cargar el HTML original desde el ZIP y validar el contrato de inferencia: 57 intenciones, 40 abreviaturas.
- [x] Generar artefactos JSON y plantilla CSV con 119 filas.
- [x] Validar integridad: 1.000 frases/50 intenciones, 50 held-out/50 intenciones, 69 OOD/10 categorías, cero colisiones exactas normalizadas entre los tres bancos.
- [x] Registrar resultados reproducibles en `reports/alert1_baseline_evaluation_2026-12-23.md`.

**Métricas del baseline:**
- Generalización: **30/50 correctas (60.00 %)**, macro-F1 **0.5367**, ECE top-label exploratorio **0.0967**.
- OOD: **2/69 (2.90 %)** superaron el umbral exploratorio 0.80. Casos OOD-002 y OOD-024 fueron clasificados como `ciencia` con 0.8516 y 0.8243.
- La tasa OOD no es una tasa general de alucinación. La confianza no valida verdad ni abstención.

**Revisión humana:** el CSV tiene 119 filas, pero todos siguen `PENDING`. Los bancos son sintéticos; la generalización contiene un solo ejemplo por intención. No se declara revisión semántica completada.

**Decisión:** conservar el baseline; Fase 2 sigue abierta. Prioridad siguiente: analizar los 20 errores de generalización, revisar manualmente los 119 casos y diseñar/validar abstención multi-señal. El candidato limpio de 500 épocas sigue pendiente. La suite tuvo un test de integración omitido por no definir `MODEL_HTML`; el workflow de evaluación independiente sí cargó y ejecutó el HTML original.


### Corrección posterior — integración del HTML original en CI (2026-12-23)

- [x] Modificar `.github/workflows/test-alert1.yml` para extraer `Proyecto_Nova_v3.zip` y exportar `MODEL_HTML` antes de `npm test`.
- [x] Ejecutar la integración real del HTML original en GitHub Actions: **9/9** tests del cargador/integración.
- [x] Suite completa: **49/49 pass, 0 fail, 0 skipped**.
- [x] Confirmar diagnóstico de integración: 57 intenciones, 40 abreviaturas y smoke confidence 0.9985805595.
- [x] Añadir el análisis de los 20 errores de generalización en `reports/alert1_error_analysis_2026-12-23.md`.

Run CI verificado: [51365962466](https://github.com/joshuaarmandorivasrios-glitch/NOVA-ALERT-1/actions/runs/51365962466). Informe principal actualizado en `reports/alert1_baseline_evaluation_2026-12-23.md`.

**Siguiente:** analizar semánticamente los casos, completar revisión humana de los 119 registros y diseñar/validar abstención. El entrenamiento limpio de 500 épocas sigue pendiente. No promover cambios de pesos.


### Preauditoría semántica — 2026-12-23

- [x] Revisar el significado de los 20 errores del benchmark held-out y registrar el análisis en `reports/alert1_error_analysis_2026-12-23.md`.
- [x] Identificar seis casos de generalización que merecen revisión de etiqueta por posible ambigüedad.
- [x] Detectar que OOD v2 sirve como stress test de confianza, pero no como benchmark completo de política ANSWER/CLARIFY/ABSTAIN.
- [x] Registrar casos que probablemente requieren CLARIFY en lugar de ABSTAIN sin alterar las etiquetas oficiales.
- [x] Proponer un benchmark de enrutamiento separado, sujeto a revisión humana, en `reports/alert1_benchmark_semantic_preaudit_2026-12-23.md`.

**No se cambian** los bancos originales ni se entrena con ellos. La preauditoría asistida no sustituye la revisión humana. Fase 2 continúa abierta.


### Diseño de continuidad — puente web y adquisición lingüística (2026-12-23)

- [x] Definir por separado consulta web (recuperación con citas) y adquisición de datos para entrenamiento.
- [x] Establecer modos offline y online bajo petición.
- [x] Definir contratos de Search Provider, Source Fetcher, Policy Gate, extractor, evidencias y revisión de corpus.
- [x] Registrar controles de permisos, licencias, privacidad, robots.txt, límites y prompt injection.
- [x] Crear `docs/ARQUITECTURA_PUENTE_WEB_Y_APRENDIZAJE_PUBLICO.md`.
- [ ] Elegir proveedor de búsqueda compatible y gratuito/de bajo costo para el prototipo.
- [ ] Implementar el primer adaptador web sin entrenamiento ni almacenamiento permanente.
- [ ] Crear pruebas de citas, fuentes contradictorias, prompt injection y modo offline.
- [ ] Diseñar el benchmark ANSWER/CLARIFY/ABSTAIN y revisar los 119 casos humanos.
- [ ] Completar el entrenamiento limpio de 500 épocas mediante ejecución manual en Actions y comparar sin promover automáticamente.

**Estado:** diseño documentado; no existe aún código funcional del puente web. La Fase 2 de robustez continúa abierta.

### Benchmark piloto de decisiones — borrador v0.1 (2026-12-23)

- [x] Crear `datasets/alert1_triage_benchmark_draft_v0_1.json` con 24 escenarios sintéticos: 8 propuestas ANSWER, 8 CLARIFY y 8 ABSTAIN.
- [x] Fijar un perfil de capacidades explícito para evitar evaluar con herramientas implícitas.
- [x] Marcar cada etiqueta como propuesta, `review_status: PENDING`, y bloquear su uso para entrenamiento.
- [x] Añadir validador de estructura, IDs, textos, perfil, colisiones normalizadas y estado de revisión.
- [x] Incorporar el validador al comando `npm test` y al chequeo de sintaxis CI.
- [ ] Esperar el resultado del CI del HEAD más reciente y corregir cualquier regresión.
- [ ] Revisar humanamente las 24 propuestas antes de convertir el banco en benchmark oficial.
- [ ] Ampliar el banco con ejemplos reales autorizados y casos de decisión fronterizos tras la revisión.

**Advertencia:** este banco no es ground truth. Las 24 etiquetas son propuestas asistidas y siguen pendientes de revisión. No se entrena ni se reportan métricas oficiales con ellas.

### Auditoría de CI — colisión del benchmark de triage (2026-12-23)

- Se inspeccionaron los logs de CI y evaluación: ambos fallaban en el validador del nuevo borrador de triage, no en la suite previa del modelo.
- Causa raíz: `TRI-017` repetía exactamente una pregunta de credenciales ya presente en `alert1_ood_benchmark_v2.json`; el validador detectó correctamente la colisión normalizada.
- Corrección aplicada: se reformuló `TRI-017` para mantener la categoría de credenciales privadas sin reutilizar el texto del banco OOD.
- El banco OOD v2 permanece intacto y el caso de triage sigue `PENDING`; no se aprueba automáticamente ni se habilita entrenamiento.
- Commit correctivo: `1c5aab5ab2ef1e407726dcd87aca9a9cbbe71c3c`.
- [ ] Esperar y verificar nuevas ejecuciones CI/evaluación tras la corrección; no declarar la reparación validada hasta que los workflows terminen en éxito.


### Piloto de política de decisión ANSWER / CLARIFY / ABSTAIN — 2026-12-23

- [x] Crear un banco separado de 24 casos sintéticos: `datasets/alert1_triage_benchmark_draft_v0_1.json`.
- [x] Declarar un perfil de capacidades explícito para que cada etiqueta dependa de las herramientas realmente disponibles.
- [x] Separar la etiqueta propuesta de la etiqueta del revisor; todas las filas siguen en `PENDING`.
- [x] Añadir validador estructural y seis pruebas negativas/positivas en `tools/validar_triage_benchmark.js` y su archivo de pruebas.
- [x] Integrar `npm run test:triage` en `npm test`.
- [x] Comprobar colisiones exactas normalizadas contra catálogo, generalización y OOD.
- [x] Ejecutar validador y suite integral en GitHub Actions: **55/55 pruebas aprobadas, 0 fallos, 0 omitidas** (CI run `51376616294`, commit `9a3142c`; el commit posterior solo eliminó un archivo duplicado del borrador).
- [ ] Revisión humana de las 24 propuestas antes de convertir el piloto en benchmark oficial.

**Regla:** este piloto no se usa para entrenamiento, calibración ni promoción. La validación estructural no certifica que las acciones propuestas sean semánticamente correctas.

### WB-1 — núcleo inicial del puente web (2026-12-23)

- [x] Crear proveedor inicial de búsqueda usando la API pública MediaWiki de Wikipedia en español.
- [x] Crear lector de fuentes HTTPS con lista explícita de hosts autorizados, rechazo de redirecciones, tipos MIME restringidos, límite de bytes y timeout.
- [x] Crear extractor HTML mínimo que elimina scripts, estilos y elementos activos; nunca ejecuta contenido.
- [x] Crear fachada `createWebBridge` con modo offline por defecto y estados `offline/unavailable/empty/ok`.
- [x] Añadir metadatos de procedencia (URL, proveedor, fecha de publicación si existe y fecha de recuperación).
- [x] Marcar el contenido recuperado como `untrusted_external_content`.
- [x] Añadir pruebas unitarias con fetch simulado; la suite se ejecuta en GitHub Actions.
- [x] Validar WB-1/WB-2 con CI exitoso: **72/72 pruebas, 0 fallos, 0 omitidas** en run `51377729304`, commit `74fb50e`. El HEAD actual añade únicamente documentación posterior; queda pendiente una repetición final sobre ese HEAD.
- [ ] Hacer una prueba de integración de red controlada contra la API pública desde un entorno de ejecución autorizado.
- [ ] Añadir otros proveedores mediante adaptadores independientes después de revisar sus términos.
- [ ] Conectar el puente al router y al generador conversacional futuro; todavía no está conectado al modelo HTML original.

**Límites de este prototipo:** el proveedor de búsqueda solo consulta Wikipedia; el lector de páginas solo permite hosts configurados explícitamente (por defecto Wikipedia). No es todavía un buscador universal ni una integración con redes sociales. El modo offline no llama a los proveedores. No hay entrenamiento ni almacenamiento automático del contenido consultado.

### WB-2 — curación conservadora de texto público (2026-12-23)

- [x] Crear `src/web/corpus-curator.js` para validar procedencia y elegibilidad de textos antes de considerarlos material de entrenamiento.
- [x] Permitir únicamente métodos iniciales `official_api`, `licensed_dataset` y `user_provided`; rechazar scraping no autorizado.
- [x] Exigir visibilidad pública explícita, revisión de términos y licencias permitidas (CC0, CC-BY, CC-BY-SA o dominio público).
- [x] Rechazar fuentes no HTTPS, texto fuera de límites, posibles correos/teléfonos y duplicados exactos normalizados.
- [x] Añadir ocho pruebas unitarias y el comando `npm run test:corpus` dentro de `npm test`.
- [x] Añadir chequeo sintáctico del curador al workflow de CI.
- [ ] Confirmar suite completa en el último HEAD; ejecuciones intermedias fueron canceladas por concurrencia al llegar nuevos commits.
- [ ] Evaluar precisión/recall del filtro de datos personales con un conjunto de revisión antes de usarlo en producción.
- [ ] No recopilar ni entrenar textos reales hasta revisar términos, licencias, permisos y calidad.

**Límite:** el curador es una puerta inicial, no una certificación legal ni un sistema de anonimización. El detector de correos/teléfonos es heurístico y puede producir falsos positivos o falsos negativos. No se ha recopilado contenido de redes sociales ni se ha entrenado Alert 1 con estos registros.

### WB-3 — búsqueda federada + Crossref (2026-12-23)

- [x] Añadir proveedor Crossref limitado al endpoint oficial HTTPS `api.crossref.org/works`.
- [x] Normalizar metadatos bibliográficos: título, DOI, editorial, tipo, fecha y hasta cinco autores.
- [x] No descargar abstracts ni artículos desde Crossref; el proveedor devuelve metadatos bibliográficos, no texto completo.
- [x] Añadir proveedor federado con deduplicación, límite de resultados y tolerancia a fallos parciales.
- [x] Rechazar URLs de resultados que no sean HTTPS o que contengan credenciales.
- [x] Preservar `sourceType` y DOI en la respuesta del puente.
- [x] Configurar `createDefaultSearchProvider()` con Wikipedia + Crossref; el puente sigue en modo offline por defecto.
- [x] Añadir siete pruebas para Crossref y búsqueda federada, más una prueba de errores parciales en el puente.
- [x] CI integral aprobado: **80/80 pruebas, 0 fallos, 0 omitidas** (run `51388741908`, commit `33b6155`).
- [ ] Hacer una prueba de integración de red real y limitada contra las APIs oficiales, separada de CI unitario.
- [ ] Incorporar otros proveedores solo tras revisar sus APIs, términos, licencias y límites.

**Límite:** Crossref aporta metadatos de publicaciones, no garantiza acceso abierto al texto completo. Un DOI no autoriza copiar, almacenar o entrenar con el artículo. No se ha hecho ninguna solicitud real a Internet en estas pruebas; los tests usan respuestas simuladas.

### WB-3.1 — prueba real controlada (2026-12-23)

- [x] Añadir un script opt-in que consulta las APIs públicas de Wikipedia y Crossref sin almacenar resultados.
- [x] Añadir un workflow manual `.github/workflows/web-live-smoke.yml`; no se ejecuta automáticamente en cada push.
- [x] Enviar User-Agent descriptivo a Wikipedia y Crossref.
- [x] Aplicar timeout de 12 segundos y limitar la salida a tres metadatos por proveedor.
- [x] Añadir comprobación sintáctica del script en CI normal.
- [ ] Ejecutar manualmente el workflow para verificar conectividad real; la prueba no se ha lanzado todavía.
- [ ] Revisar límites y términos antes de añadir proveedores nuevos.


### WB-4 — normalización de evidencias y discrepancias (2026-12-23)

- [x] Crear `src/web/evidence-engine.js` para normalizar evidencia y conservar URL, proveedor, tipo de fuente, DOI y fechas.
- [x] Rechazar URLs no HTTPS o con credenciales y normalizar URLs quitando fragmentos y parámetros de seguimiento.
- [x] Agrupar URLs iguales y posibles duplicados cercanos usando coincidencia conservadora de título + fragmento, preservando todas las fuentes.
- [x] Añadir comparación de afirmaciones explícitas por sujeto y predicado.
- [x] Marcar valores discrepantes como `conflicting_evidence` sin elegir automáticamente cuál es verdadero.
- [x] Diferenciar afirmación única, repetición y conflicto; la repetición no se considera corroboración independiente.
- [x] Mantener el contenido externo como no confiable y desactivar cualquier entrenamiento o decisión automática de verdad.
- [x] Exportar el módulo desde `src/web/index.js` e integrar `npm run test:evidence` en `npm test`.
- [x] Integrar la normalización y agrupamiento en la respuesta de búsqueda online del `web-bridge`; conservar también los resultados originales y los errores parciales.
- [x] Añadir nueve pruebas unitarias y chequeos de sintaxis en CI.
- [x] CI integral exitoso en el HEAD de WB-4: **89/89 pruebas, 0 fallos, 0 omitidas** (run `51393407037`, commit `003022b`).
- [ ] Diseñar y revisar manualmente un conjunto de afirmaciones extraídas de evidencia antes de automatizar extracción.
- [ ] Conectar evidencia/citas al futuro compositor generativo; aún no está conectado a Alert 1 ni a la interfaz.

**Límites:** no se extraen afirmaciones automáticamente de las páginas; las afirmaciones comparadas deben venir estructuradas de otro módulo. El agrupamiento por similitud es heurístico. Dos fuentes repetidas no prueban independencia ni verdad. No hay entrenamiento automático.


### WB-5 — extracción estructurada conservadora (2026-12-23)

- [x] Añadir `src/web/claim-extractor.js` con patrones limitados de español para sujeto, predicado, valor y polaridad.
- [x] Distinguir afirmaciones (`assertion`) de opiniones marcadas explícitamente (`opinion`).
- [x] Detectar negaciones simples y conservar el marcador original.
- [x] Conservar atribución explícita de fórmulas como «Según la OMS, ...».
- [x] Detectar referencias temporales superficiales sin interpretarlas como fechas verificadas.
- [x] Mantener frases no reconocidas en `unparsedSentences`, sin inventar una estructura.
- [x] Asociar cada afirmación a la URL de origen, marcarla como no confiable y requerir revisión.
- [x] Limitar la entrada a 20.000 caracteres y 100 oraciones analizadas.
- [x] Integrar extracción en `web-bridge.read()` y exportar la API desde `src/web/index.js`.
- [x] Añadir 12 pruebas específicas y ejecutar toda la suite en CI: **101/101 pruebas, 0 fallos, 0 omitidas** (run `51395472380`, commit `dfd8434`).
- [ ] Evaluar precisión/recall con textos humanos anotados antes de ampliar patrones o usar las salidas para decisiones.
- [ ] Añadir detección robusta de citas, condicionales, ironía, ambigüedad, correferencia y alcance de negación.
- [ ] Comparar afirmaciones extraídas entre varias páginas conservando independencia y contexto.
- [ ] No utilizar afirmaciones extraídas para entrenamiento automático.

**Límites:** es un extractor de patrones superficiales, no un analizador semántico ni un modelo generativo. Puede omitir afirmaciones o extraer estructuras incorrectas. `assertion` significa que el texto formula una afirmación, no que sea un hecho. Todas las salidas requieren revisión y mantienen procedencia.


### WB-6 — reconciliación temporal y multi-fuente (2026-12-23)

- [x] Añadir `src/web/claim-reconciler.js` para agrupar afirmaciones con sujeto, predicado, tipo y contexto temporal normalizados.
- [x] Detectar valores incompatibles y polaridades opuestas sin elegir una versión verdadera.
- [x] Mantener opiniones separadas de afirmaciones textuales.
- [x] No mezclar contextos temporales diferentes ni fechas explícitas con contexto temporal ausente.
- [x] Preservar los marcadores temporales originales y su forma normalizada.
- [x] Enlazar metadatos de fuente por URL canónica o ID de evidencia.
- [x] Clasificar antigüedad de fecha de publicación como reciente, en envejecimiento, antigua, futura o desconocida; sin equiparar frescura con exactitud.
- [x] Exponer `bridge.reconcile(claims, sources, options)` y exportar la API desde `src/web/index.js`.
- [x] Añadir 15 pruebas del reconciliador y una prueba de integración del puente.
- [x] CI integral exitoso en el HEAD final de WB-6: **118/118 pruebas, 0 fallos, 0 omitidas** (run `51396490908`, commit `6e621cb`).
- [ ] Evaluar con casos humanos anotados, alias de entidades y cambios de nombre antes de añadir coincidencia semántica.
- [ ] Conectar el informe de reconciliación al futuro compositor generativo; Alert 1 y la UI aún no lo consumen.

**Límites:** la coincidencia de sujeto y predicado es exacta tras normalización superficial; no resuelve sinónimos, correferencia ni entidades equivalentes. El número de URLs distintas no prueba independencia editorial. Las categorías de antigüedad describen edad de publicación, no validez. No hay veredicto automático ni entrenamiento.


### WB-7 — paquete de contexto para respuestas fundamentadas (2026-12-23)

- [x] Añadir `src/web/answer-context.js` con contrato `buildAnswerContext({question, searchResult, readResults, referenceTime, maxSources, maxClaims})`.
- [x] Unificar resultados de búsqueda y lecturas por URL HTTPS canónica, sin duplicar una misma página.
- [x] Asignar referencias de fuente estables dentro del paquete (`S1`, `S2`, ...).
- [x] Adjuntar afirmaciones extraídas y reconciliadas con referencia a su fuente.
- [x] Separar opiniones, contradicciones, posibles duplicados y datos desconocidos.
- [x] Preservar errores parciales, lecturas fallidas, fechas ausentes y contenido no interpretado.
- [x] Aplicar límites de fuentes/preguntas/afirmaciones y reportar truncamiento.
- [x] Excluir cuerpos completos de páginas; el paquete compacto conserva metadatos y afirmaciones.
- [x] Exponer el constructor en `src/web/index.js` y `bridge.buildAnswerContext()`.
- [x] CI integral exitoso en el HEAD WB-7: **137/137 pruebas, 0 fallos, 0 omitidas** (run `51398263089`, commit `ad879bd`).
- [x] Añadir contabilidad explícita para afirmaciones sin estructura comparable y para truncamiento de la pregunta.
- [ ] Evaluar el paquete con preguntas reales revisadas por humanos y medir cobertura/calidad de citas.
- [ ] Conectar el paquete al futuro generador de lenguaje; Alert 1 y la UI aún no lo consumen.

**Límites:** el paquete organiza datos recuperados; no redacta respuestas, no verifica la verdad ni sustituye el juicio semántico. Los IDs S1/S2 solo identifican fuentes dentro de un paquete, no son citas verificadas hasta que un futuro generador las use correctamente. El contenido externo sigue marcado como no confiable y no activa entrenamiento.


### WB-8 — puerta estructural de validación de respuestas (2026-12-23)

- [x] Añadir response-validator.js para revisar respuestas estructuradas contra nova_answer_context_v1.
- [x] Bloquear afirmaciones factuales e inferencias sin citas del paquete y referencias a IDs inexistentes.
- [x] Exigir reconocimiento explícito de conflictos no resueltos.
- [x] Diferenciar afirmaciones, opiniones e inferencias; exigir fuente para opiniones atribuidas.
- [x] Marcar valores no coincidentes y registros incompletos para revisión.
- [x] Advertir cuando una cita apunta solo a fragmentos o metadatos y no a una página leída.
- [x] Exponer validateGroundedResponse() y bridge.validateResponse().
- [x] CI integral exitoso en WB-8: **153/153 pruebas, 0 fallos, 0 omitidas** (run `51399063603`, commit `99347a7`).
- [ ] Evaluar con respuestas humanas anotadas y conectar a un generador real cuando exista.

Límites: valida estructura, IDs, URLs y coincidencias léxicas; no demuestra respaldo semántico ni verdad. No detecta afirmaciones omitidas del registro estructurado, no modifica Alert 1 y no inicia entrenamiento.


---

### G-1 — diseño inicial de arquitectura generativa (2026-12-23)

- [x] Revisar el HEAD, la rama activa, CI y evaluación baseline antes de continuar.
- [x] Confirmar que el modelo actual sigue siendo un clasificador de intenciones; no existe todavía generación autoregresiva.
- [x] Crear la especificación inicial `docs/ARQUITECTURA_GENERATIVA_ALERT1_G1.md` (ver nombre corregido abajo).
- [x] Definir separación entre clasificador, generador, recuperación de evidencia y memoria.
- [x] Establecer Transformer decoder-only como arquitectura objetivo provisional y comparar adaptación de pesos abiertos frente a entrenamiento desde cero.
- [x] Documentar riesgos de corpus/licencias, fugas, cómputo, evaluación y despliegue Android.
- [ ] Seleccionar y verificar un corpus en español con licencia compatible.
- [ ] Verificar el entorno real de entrenamiento y sus límites; no asumir GPU gratuita ni capacidad de GitHub Actions para entrenar un LLM.
- [ ] Comparar modelos base compactos, tokenizer y formatos de inferencia Android.
- [ ] Aprobar la ruta y sus criterios antes de implementar el pipeline.

**Resultado:** diseño documental inicial; no se modificaron pesos, baseline, datasets ni el puente web. No se entrenó un generador y no se afirma que Nova ya genere lenguaje libre.


---

### G-1 — inventario preliminar de corpus en español (2026-12-23)

- [x] Investigar fichas oficiales y condiciones publicadas de CORMA, Common Voice Spontaneous Spanish, Tatoeba, Wikipedia, esCorpius y COR92.
- [x] Identificar CORMA como candidato de conversación coloquial para revisión, no como corpus aprobado.
- [x] Detectar restricciones que impiden o condicionan el uso de varios recursos (CC BY-SA, atribución por frase, CC BY-NC-ND, prohibición de identificación/re-alojamiento).
- [x] Registrar que la allowlist del curador actual solo acepta CC0-1.0, CC-BY-4.0, CC-BY-SA-4.0 y dominio público.
- [x] Crear `docs/G1_INVENTARIO_CORPUS_ES.md`.
- [ ] Revisar documentación de privacidad/consentimiento y condiciones específicas de CORMA para entrenamiento.
- [ ] Buscar recursos con español centroamericano/hondureño y permisos compatibles.
- [ ] No descargar ni incorporar corpus hasta superar las revisiones de procedencia y licencia.

**Resultado:** investigación documental; no se descargó ni entrenó ningún dataset. La compatibilidad jurídica y técnica sigue pendiente de verificación.


### Hallazgo de corpus hondureño — Ameresco-Tegucigalpa (2026-12-23)

- [x] Localizar el subcorpus oficial de conversaciones espontáneas de Tegucigalpa.
- [x] Confirmar 10 conversaciones, 36.114 palabras listadas y transcripciones descargables por intervención.
- [x] Identificar licencia general CC BY-NC-SA 4.0.
- [x] Comparar la licencia con la allowlist actual del curador y marcar incompatibilidad provisional.
- [x] Registrar el hallazgo en `docs/G1_INVENTARIO_CORPUS_ES.md`.
- [ ] Revisar condiciones de uso, atribución, privacidad y ShareAlike con el uso futuro de Nova.
- [ ] Definir si Nova podrá tener uso comercial; no entrenar con material NC hasta resolverlo.
- [ ] Buscar corpus hondureños/centroamericanos con CC0, CC-BY compatible o autorización directa.

**Resultado:** encontramos una referencia auténtica de conversación hondureña, pero no se descarga ni se usa para entrenamiento por ahora.


### G-1 — matriz inicial de modelos compactos (2026-12-23)

- [x] Comparar Qwen3-0.6B y Qwen3-1.7B como candidatos multilingües decoder-only con licencia Apache-2.0 publicada.
- [x] Registrar que Qwen3 declara soporte para más de 100 idiomas y contexto de 32.768 tokens; no interpretar ese máximo como objetivo móvil recomendado.
- [x] Comparar SmolLM2-360M como control de tamaño y descartarlo provisionalmente para el objetivo español porque su ficha indica orientación principalmente inglesa.
- [x] Confirmar que llama.cpp documenta soporte Android arm64-v8a y ejecución con modelos GGUF; falta prueba real en el teléfono.
- [x] Recomendar Qwen3-0.6B como primer candidato de evaluación móvil, no como selección final ni modelo de Nova entrenado.
- [ ] Verificar licencia, archivos y procedencia exactos de la variante Base/Instruct y su tokenizer antes de descargar o ajustar.
- [ ] Medir cuantizaciones Q4/Q5/Q8, RAM pico, latencia y tokens/segundo en el Android objetivo.
- [ ] Comparar calidad real en español hondureño con un benchmark humano y separado del corpus de entrenamiento.
- [ ] Confirmar entorno de ajuste LoRA/QLoRA disponible y sus cuotas antes de preparar un workflow.

**Resultado:** shortlist documental; no se descargaron pesos, no se ejecutó inferencia, no se entrenó ni ajustó ningún modelo. La decisión de usar Qwen3-0.6B queda pendiente de pruebas en dispositivo y revisión de licencia/procedencia.


### Decisión de ruta generativa desde cero — 2026-12-23

- [x] Acordar que la línea generativa principal de Nova se construirá desde inicialización aleatoria, con tokenizer y pesos propios.
- [x] Retirar Qwen3-0.6B como recomendación de adopción; los modelos externos quedan solo como referencias comparativas opcionales.
- [x] Definir escalado experimental G0 (100K–1M), G1 (1–5M), G2 (5–10M), G3 (25–50M) y G4 (100M parámetros), condicionado a corpus, RAM y velocidad.
- [x] Documentar que 100M parámetros equivalen aproximadamente a 400 MB de pesos FP32, pero el entrenamiento requiere memoria adicional sustancial.
- [x] Separar el trabajo de Android (desarrollo y pruebas pequeñas), CI (validación y smoke tests) y futura computadora (escalado según hardware real).
- [ ] Auditar corpus español con permisos compatibles y tamaño suficiente.
- [ ] Medir recursos reales del teléfono y diseñar el primer experimento G0.
- [ ] Implementar y probar tokenizer y Transformer diminuto desde cero.
- [ ] No entrenar el modelo de mayor tamaño hasta que G0/G1 demuestren pipeline correcto y existan recursos medidos.

**Estado:** decisión de dirección y documentación actualizadas; no se ha implementado ni entrenado aún el generador.


### G0 — especificación del primer experimento generativo (2026-12-23)

- [x] Revisar rama, HEAD y workflows de GitHub antes de continuar.
- [x] Confirmar CI automático y evaluación baseline en success sobre el HEAD previo `867b43c`.
- [x] Proponer un decoder-only Transformer de laboratorio: 2 capas, 4 cabezas, d_model 64, FFN 128, contexto 128, vocabulario byte-level UTF-8 de 256 IDs; alrededor de 120K parámetros estimados.
- [x] Documentar que byte-level es provisional para probar el pipeline, no el tokenizer lingüístico definitivo.
- [x] Definir pruebas de causalidad, forward/backward, gradientes, checkpoint, carga, generación y pérdida.
- [ ] Medir compatibilidad y memoria de frameworks en Termux antes de elegir uno.
- [ ] Implementar tokenizer byte-level y pruebas de ida/vuelta.
- [ ] Implementar Transformer G0 desde inicialización aleatoria.
- [ ] Ejecutar smoke training sintético acotado; no usar benchmarks reservados ni corpus con licencia pendiente.
- [ ] Revisar resultados antes de escalar.

**Estado:** especificación documental; no se ha implementado ni entrenado G0.


## G0 — Primer componente generativo

- [x] Instalar y comprobar NumPy 2.5.5 en Termux ARM64 con Python 3.14.11 y una multiplicación matricial mínima (prueba ejecutada por el usuario el 2026-12-23).
- [x] Implementar el tokenizador byte-level UTF-8 inicial en `nova_g0/byte_tokenizer.py`, sin dependencias externas ni pesos preentrenados.
- [x] Añadir pruebas unitarias para ida/vuelta de español, tildes, ñ, emojis, batches, IDs fuera de rango y UTF-8 incompleto en `tests/test_nova_g0_byte_tokenizer.py`.
- [ ] Ejecutar las pruebas del tokenizador en Termux y revisar el resultado antes de continuar.
- [ ] Implementar y probar operaciones matemáticas y máscara causal del Transformer G0.

**Límite:** el tokenizador está implementado en GitHub, pero sus pruebas locales aún no están confirmadas. No existe todavía un Transformer entrenado ni capacidad conversacional generativa demostrada.


### G0 — tokenizador y atención causal (bloque en validación)

- [x] Instalar y comprobar NumPy 2.5.5 en Termux ARM64 con Python 3.14.11; multiplicación matricial mínima correcta (confirmada por el usuario el 2026-12-23).
- [x] Implementar `nova_g0/byte_tokenizer.py` y seis pruebas unitarias. **Resultado local confirmado:** 6/6 aprobadas en Termux.
- [x] Implementar `nova_g0/attention.py`: máscara causal, softmax estable y atención causal multi-cabeza sobre tensores `[heads, sequence, features]`.
- [x] Añadir siete pruebas para máscara, estabilidad numérica, formas, pesos futuros nulos e invariancia de salidas anteriores ante cambios futuros.
- [ ] Ejecutar las siete pruebas de atención en Termux antes de considerarlas aprobadas.
- [ ] Medir parámetros, memoria y tiempo de operaciones del bloque G0 en el dispositivo.
- [ ] Implementar proyecciones entrenables, bloque Transformer completo, retropropagación y checkpoint.

**Límite:** la atención causal es una primitiva NumPy, no un Transformer completo. No hay aún entrenamiento generativo ni evidencia de capacidad conversacional. Alert 1 permanece separado y sin modificaciones.


### G0 — primer forward del Transformer propio (2026-12-23)

- [x] Revisar la rama y los módulos existentes antes de añadir el bloque.
- [x] Implementar `nova_g0/model.py`: embeddings de token/posición, LayerNorm, Q/K/V, atención causal multi-cabeza, residuales, GELU, FFN y logits.
- [x] Inicializar todos los pesos aleatoriamente y permitir reproducibilidad por semilla.
- [x] Calcular el conteo desde los arrays reales: **108.288 parámetros** en la configuración por defecto (2 capas, 4 cabezas, d_model 64, FFN 128, contexto 128, vocabulario 256).
- [x] Añadir pruebas de dimensiones, finitud, reproducibilidad, causalidad completa, entradas inválidas y logits del siguiente token.
- [ ] Ejecutar las nuevas pruebas en Termux y confirmar el resultado.
- [ ] Revisar el workflow de GitHub Actions tras el commit.
- [ ] Implementar pérdida next-token, backward, gradientes y optimizador; no entrenar antes de validarlos.
- [ ] Implementar checkpoint y generación autoregresiva después de la validación del entrenamiento.

**Límite:** el modelo ya tiene una pasada forward funcional en código, pero aún no tiene retropropagación ni entrenamiento. Los logits iniciales proceden de pesos aleatorios y no contienen conocimiento lingüístico. Alert 1 sigue independiente e intacto.

**Corrección de estado anterior:** las pruebas de tokenizador y atención causal sí fueron ejecutadas por el usuario en Termux y pasaron (6/6 y 7/7, respectivamente). Las casillas históricas pendientes de confirmación local quedan superadas por ese resultado y por el nuevo bloque de pruebas combinado de 13/13.


### G0 — función de pérdida next-token (2026-12-23)

- [x] Implementar entropía cruzada estable para logits [T, vocab] y objetivos [T] desplazados por el llamador.
- [x] Añadir soporte opcional para ignore_index y validación estricta de formas, IDs y valores finitos.
- [x] Añadir 7 pruebas unitarias para casos uniformes, logits grandes, padding, objetivos inválidos y entradas no finitas.
- [ ] Ejecutar las pruebas nuevas y la suite G0 completa en Termux.
- [ ] Implementar y validar gradientes/backward y un paso de optimizador.

**Límite:** calcular la pérdida no actualiza parámetros. Nova todavía no está entrenando.




## NOVA OWN DATA V3 — primer borrador (2026-12-26)

- [x] Revisar en GitHub el plan maestro, registro de avance, auditorías V1/V2, borradores de revisión V2 y esquema/validadores actuales.
- [x] Confirmar la auditoría editorial V1: conservar como base 000001, 000005, 000006, 000008, 000010, 000011, 000013, 000014, 000019 y 000020; revisar 000002, 000003, 000004, 000007, 000009, 000012, 000015, 000016, 000017 y 000018.
- [x] Confirmar la auditoría V2: conservar como base 000021–000025, 000027–000029, 000031–000032, 000035–000038 y 000040; revisar 000026, 000030, 000033, 000034 y 000039.
- [x] Crear 12 ejemplos V3 independientes, IDs 000041–000052, en `data/own_data/pilot/nova_es_general_pilot_v3_draft.jsonl`.
- [x] Cubrir referencias, restricciones compuestas, información faltante, correcciones, cambio de tema, explicaciones adaptativas, incertidumbre, aclaración, cierres naturales y autocorrección.
- [x] Crear `data/own_data/pilot/README_v3.md` y `docs/NOVA_OWN_DATA_PILOT_V3_AUDIT.md`.
- [x] Mantener todos los ejemplos en `needs_revision` y `license_review=pending`; no exportar ni entrenar.
- [ ] Ejecutar `load_jsonl` en Termux y confirmar 12 aceptados / 0 rechazados.
- [ ] Ejecutar `evaluate_examples` y revisar cada hallazgo.
- [ ] Hacer revisión editorial manual y comparación semántica con V1/V2.
- [ ] Corregir en un archivo separado; no modificar V1/V2 ni promover automáticamente estados.

**Estado real:** el borrador y sus documentos están publicados en GitHub. La validación local del usuario aún no se ha ejecutado/confirmado. El evaluador automático no comprueba factualidad ni calidad semántica completa. V3 no es corpus suficiente para preentrenar un LLM.

**Siguiente paso:** sincronizar la rama y ejecutar los comandos de validación indicados en `README_v3.md`.


## NOVA Personal tipo JARVIS — decisión de producto (2026-12-26)

- [x] Confirmar prioridad inmediata: asistente personal privado para computadora y Android.
- [x] Definir experiencia: órdenes en lenguaje natural, planificación, herramientas autorizadas, observación y verificación de resultados.
- [x] Separar núcleo generativo propio, gestor de contexto/memoria, planificador, permisos, adaptadores de dispositivo, voz y verificador.
- [x] Documentar privacidad local-first, memoria separada del entrenamiento, permisos mínimos, confirmación de acciones sensibles y ejecución aislada.
- [x] Separar la posible versión pública/monetización como horizonte futuro, no objetivo inmediato.
- [ ] Diseñar contratos tipados para herramientas iniciales de inspección de proyectos, lectura, propuesta de parches, pruebas aisladas, Git y verificación.
- [ ] Probar el runtime del agente con tareas simuladas y permisos restrictivos.
- [ ] Implementar adaptador de computadora con lectura y borradores antes de permitir cambios.
- [ ] Investigar e implementar solo capacidades Android que las APIs y permisos del sistema permitan.
- [ ] Añadir voz con controles visibles de micrófono, cancelación y privacidad.

**Estado real:** decisión de producto y hoja de ruta documentadas; no se ha implementado todavía el agente personal, control de computadora, control Android ni voz. No afirmar que NOVA ya puede operar dispositivos.

Documento: `docs/NOVA_PERSONAL_AGENT_JARVIS_ROADMAP.md`.


## NOVA Personal — J1 runtime inicial (2026-12-27)

- [x] Revisar GitHub en la rama de trabajo antes de implementar; confirmar HEAD base `095a64743213beffd588aefd3a964fc3e6265f60`.
- [x] Mantener `nova_agent` separado del modelo experimental `nova_g0`.
- [x] Añadir contratos tipados para herramientas, planes, pasos y resultados.
- [x] Añadir registro allowlist y validación estricta de argumentos.
- [x] Añadir política de riesgo: aprobación por paso para acciones sensibles y bloqueo de acciones críticas.
- [x] Establecer simulación como modo predeterminado; ningún handler se invoca en `dry_run=True`.
- [x] Añadir verificador conservador que exige evidencia explícita para marcar un paso como verificado.
- [x] Añadir diario local opcional con metadatos mínimos, sin argumentos ni contenido privado.
- [x] Añadir pruebas unitarias para simulación, permisos, argumentos, errores, verificación y privacidad del diario.
- [x] Ejecutar las pruebas J1 en Termux: **13/13 aprobadas** el 2026-12-27.
- [ ] Ejecutar la suite Python completa y la suite JavaScript existente.
- [ ] Revisar CI y completar una auditoría de seguridad antes de conectar herramientas reales.

**Estado real:** implementación publicada y validada localmente por el usuario: **13/13 pruebas J1 aprobadas**. El planificador valida pasos estructurados; todavía no convierte lenguaje natural en planes ni está conectado a G0. CI y la suite completa siguen pendientes. J2 añade ahora un adaptador de solo lectura para proyectos; su validación local está pendiente.

**Siguiente paso:** sincronizar y ejecutar las pruebas J1 en Termux. No avanzar a ejecución real de herramientas hasta revisar los resultados.


## NOVA Personal — J2 adaptador de proyectos (2026-12-27)

- [x] Revisar en GitHub el HEAD J1 validado (`cad175c`), los contratos del runtime y la configuración de pruebas.
- [x] Crear `nova_agent/project_adapter.py` con raíces autorizadas declaradas por ID.
- [x] Implementar inspección de estructura limitada, lectura UTF-8 acotada, Git status fijo de solo lectura y vista previa de parches condicionada por SHA-256.
- [x] Rechazar rutas absolutas, traversal, enlaces simbólicos, rutas sensibles comunes, binarios y archivos grandes.
- [x] Conectar las cuatro herramientas al registro allowlist de J1 sin modificar ni escribir archivos.
- [x] Añadir pruebas para límites de ruta, symlinks, privacidad, tamaño, UTF-8, diff no aplicado, Git status y runtime.
- [ ] Ejecutar pruebas J2 y J1+J2 en Termux.\n- [x] GitHub Actions: suite combinada J1 + J2 **27/27 aprobadas** (run 52230939215; commit de código 9941d3b).
- [ ] Revisar suite completa y CI antes de habilitar cualquier ejecución de pruebas de proyectos.

**Estado real:** código y pruebas publicados; GitHub Actions confirmó 27/27 pruebas J1+J2 aprobadas. Validación local en Termux pendiente. No existe escritura de archivos ni ejecución arbitraria de comandos. `propose_patch` solo devuelve un diff; no lo aplica. `git_status` usa una invocación fija de solo lectura.

**Siguiente paso:** sincronizar, ejecutar pruebas y corregir los resultados antes de diseñar un ejecutor aislado.


## NOVA Personal — J2 validación local y J2.2 diagnóstico de aislamiento (2026-12-27)

- [x] Usuario sincronizó la rama hasta `547c13a` con fast-forward.
- [x] Usuario ejecutó la suite combinada J1 + J2 en Termux: **27/27 aprobadas**.
- [x] Confirmar que `audits/` y directorios `__pycache__/` permanecen como archivos locales sin seguimiento; no borrarlos.
- [x] Revisar en GitHub la rama, el adaptador, sus pruebas, el runtime y el workflow antes del siguiente bloque.
- [x] Crear `nova_agent/sandbox_probe.py`: diagnóstico pasivo de binarios candidatos, namespaces visibles y cgroup v2.
- [x] Añadir cinco pruebas unitarias del diagnóstico pasivo.
- [x] Documentar límites y puerta de aceptación en `docs/NOVA_J2_2_SANDBOX_ASSESSMENT.md`.
- [x] GitHub Actions: suite combinada J1 + J2 + J2.2 **32/32 aprobadas** (run 52231260658).
- [ ] Ejecutar en Termux el diagnóstico pasivo y sus cinco pruebas.
- [ ] Evaluar el resultado real antes de elegir backend de aislamiento.

**Límite:** J2.2 no ejecuta código ni tests de proyectos. La presencia de `proot`, `unshare`, namespaces o cgroups no se considera prueba de sandbox seguro. `execution_enabled` permanece siempre en `false`. No existe todavía `run_tests_sandboxed`.


## NOVA Personal — J2.2 validado en Termux y J2.3 política fail-closed (2026-12-27)

- [x] Usuario sincronizó hasta `a5df2f2`.
- [x] Usuario ejecutó J1 + J2 + J2.2 en Termux: **32/32 pruebas aprobadas**.
- [x] Diagnóstico real Android 13 ARM64: `proot` y `unshare` presentes; namespaces visibles (`cgroup`, `mnt`, `net`, `uts`); cgroup v2 no visible.
- [x] Conservar `execution_enabled=false`: la presencia de binarios/namespaces no acredita aislamiento efectivo.
- [x] Crear `nova_agent/execution_gate.py`, contrato que falla cerrado y exige evidencia de backend confiable, aislamiento de filesystem/procesos, red deshabilitada, límites de recursos, workspace temporal, fuente de solo lectura, timeout y salida limitada.
- [x] Añadir siete pruebas de política; incluso evidencia completa no habilita ejecución porque el runner todavía no existe.
- [x] Exportar el contrato desde `nova_agent` y documentar `docs/NOVA_J2_3_EXECUTION_GATE.md`.
- [x] Usuario sincronizó hasta `8bd3a5b` y ejecutó en Termux la suite combinada J1 + J2 + J2.2 + J2.3: **39/39 pruebas aprobadas**.
- [ ] Decidir backend solo después de verificar aislamiento real; no activar ejecución en Android por ahora.

**Límite:** no existe `run_tests_sandboxed`, no se ejecutan comandos de proyectos y no se considera `proot` una sandbox fuerte. La política J2.3 es un contrato de decisión, no una frontera de seguridad ni un ejecutor.


### Validación local J2.3 — 2026-12-27

- [x] Fast-forward local de `a5df2f2` a `8bd3a5b` en `feat/nova-professional-experience`.
- [x] Suite `python -m unittest discover -s tests -p 'test_nova_agent_*.py' -v` ejecutada por el usuario en Termux: **39 tests, OK**.
- [x] GitHub Actions run `52231538970`: job `agent-tests` completado con `success`.
- [x] Confirmado que `audits/` y los directorios `__pycache__/` permanecen como elementos locales sin seguimiento; no se eliminaron.

**Estado real:** J1 + J2 + J2.2 + J2.3 quedan validados en Termux y CI. La puerta de ejecución continúa cerrada: no hay runner, no se ejecuta código de proyectos y la evidencia completa de sandbox no habilita ejecución por sí sola. El estado `execution_enabled=false` se conserva.

**Siguiente paso:** diseñar la siguiente etapa del agente sin activar ejecución: mejorar la traducción de solicitudes a planes tipados y la verificación de resultados de herramientas de solo lectura. Mantener propuestas de cambios como diff no aplicado.

## NOVA Personal — J2.4 planificador conservador de solicitudes (2026-12-27)

- [x] Revisar rama, runtime, adaptador, puerta de ejecución, pruebas y workflow en GitHub antes del bloque.
- [x] Añadir intérprete determinista de un conjunto acotado de órdenes en español.
- [x] Convertir solicitudes de inspección, lectura y Git a planes tipados.
- [x] Resolver proyectos solo desde IDs autorizados; preguntar ante ausencia, ambigüedad o ID desconocido.
- [x] Admitir planes compuestos de inspección + Git y lectura + Git.
- [x] Conectar planificador y runtime mediante RequestOrchestrator, con simulación por defecto.
- [x] Exigir opt-in explícito del integrador para ejecutar handlers de consulta; volver a comprobar allowlist, riesgo QUERY y handler.
- [x] Rechazar intenciones de escritura/ejecución y no generar shell ni aplicar parches.
- [x] Añadir 22 pruebas nuevas para interpretación, aclaraciones, límites, riesgos, simulación y ejecución explícita.
- [x] Exportar API y documentar el bloque en docs/NOVA_J2_4_REQUEST_PLANNING.md.
- [ ] Ejecutar suite completa local en Termux y confirmar GitHub Actions.

**Límite:** J2.4 es un parser basado en reglas, no comprensión generativa ni integración con G0. Solo cubre intents expresamente implementados. No habilita escritura, terminal, ejecución de pruebas ni control de dispositivos.

**Siguiente paso:** validar J2.4 en Termux/CI; después diseñar una interfaz de conversación que gestione aclaraciones, vista previa y confirmación sin elevar permisos.


## NOVA Personal — J2.5 sesión conversacional segura (2026-12-27)

- [x] Revisar HEAD, planificador, runtime, adaptador, pruebas y workflow en GitHub antes del bloque.
- [x] Añadir ConversationSession como capa efímera sobre J2.4.
- [x] Separar submit/vista previa, reply/aclaración, confirmación explícita y cancelación.
- [x] Asegurar que submit y reply nunca invocan handlers; un «sí» en texto no confirma.
- [x] Ligar la confirmación al ID exacto del plan pendiente y revalidar allowlist, argumentos, riesgo QUERY y handler.
- [x] Limitar a un turno pendiente, tres intentos de aclaración y proyectos previamente autorizados.
- [x] Descartar el plan al cancelar o completar; no persistir historial ni mensajes.
- [x] Añadir tests/test_nova_agent_conversation.py y docs/NOVA_J2_5_CONVERSATION_SESSION.md.
- [x] Exportar ConversationSession desde nova_agent.
- [x] GitHub Actions run 52233012903: suite combinada J1–J2.5 **79/79 aprobadas**.
- [ ] Ejecutar la suite completa local en Termux.

**Límite:** J2.5 solo gestiona conversación y confirmación de consultas de solo lectura. No es interfaz gráfica, no está conectado a G0, no añade memoria persistente, escritura, terminal, ejecución de código, Android ni voz. La ejecución de código de proyectos sigue deshabilitada.

**Siguiente paso:** sincronizar y validar J2.5 en Termux; después diseñar el adaptador de interfaz con controles separados para confirmar y cancelar.

## Cambio de prioridad — regreso al cerebro generativo propio (2026-12-27)

- [x] Usuario validó J2.5 en Termux: commit 122edab, **79/79 pruebas aprobadas**.
- [x] Aclarar la separación entre el cerebro generativo NOVA/Alert 1 y la infraestructura JARVIS.
- [x] Decidir pausar nuevas ampliaciones de parser/interfaz del agente (J2.6 queda en espera).
- [x] Reafirmar que J1–J2.5 son infraestructura de herramientas, permisos, aclaraciones y vistas previas; no son entrenamiento lingüístico ni inteligencia generativa.
- [x] Revisar en GitHub la rama, el modelo G0, tokenizador, entrenamiento por lotes, checkpoints, generación y pilotos de datos antes de retomar G0.
- [x] Añadir nova_g0/dialogue_data.py: puente de JSONL aprobado a secuencias byte-level con máscara de objetivos solo para respuestas del asistente.
- [x] Añadir pruebas tests/test_nova_g0_dialogue_data.py para aprobación editorial/licencia, estructura de diálogos, alineación de máscaras, turnos múltiples, fragmentación por contexto y UTF-8.
- [x] Exportar la API de preparación desde nova_g0.
- [ ] Confirmar CI del bloque G0.1 y ejecutar suite G0 en Termux.
- [ ] No entrenar con V1/V2/V3 ni otros registros hasta que la revisión editorial y de licencia esté explícitamente aprobada.
- [ ] Diseñar el primer experimento reproducible de entrenamiento conversacional con datos aprobados y particiones train/validation/test sin contaminación.

**Estado de datos:** el piloto V3 de 12 diálogos continúa en needs_revision y license_review=pending. El nuevo cargador falla cerrado y lo rechazará; esto es intencional. La implementación prepara el puente técnico, no cambia el estado de aprobación ni entrena pesos.

**Siguiente bloque:** validar G0.1; después preparar un experimento de sobreajuste controlado y evaluación de pérdida/generación, usando solo un microconjunto separado y autorizado. La prioridad es que el modelo aprenda a predecir texto, no ampliar plantillas de respuesta.



### NOVA G0.2 — experimento conversacional reproducible

- [x] Añadir runner end-to-end para JSONL aprobado y split determinista por diálogo.
- [x] Registrar pérdida train/validation tras cada época; validation no actualiza pesos.
- [x] Generar desde un prompt reservado de validation y registrar que no se usó para entrenamiento.
- [x] Guardar informe y checkpoint fuera del repositorio; self-test temporal para CI.
- [ ] Ejecutar suite G0 completa en Termux y confirmar workflow de GitHub Actions.
- [ ] Analizar tendencia de pérdidas y revisar manualmente la generación; no promover el modelo por una sola corrida.

**Alcance:** experimento técnico pequeño, byte-level y desde pesos aleatorios. No demuestra todavía calidad conversacional. El piloto V3 sigue bloqueado hasta aprobación editorial y de licencia.


### NOVA G0.6 — alineación del objetivo y presupuesto

- [x] Detectar que G0.5 entrenaba también la primera transición, aunque su incremento no puede inferirse a partir de un solo token.
- [x] Crear una comparación controlada entre el objetivo next-token completo y una máscara que excluye solo ese primer objetivo ambiguo.
- [x] Mantener iguales los objetivos contextuales de evaluación, las semillas y las reglas reservadas.
- [x] Añadir presupuestos emparejados de 240 y 960 actualizaciones, con cero solapamiento de transiciones.
- [x] Integrar experimento y pruebas al workflow de G0.
- [ ] Ejecutar G0.6 en Termux y analizar pérdida/exactitud por objetivo y presupuesto.
- [ ] Confirmar CI del nuevo commit.

**Límite:** benchmark modular sintético; no mide comprensión del español ni capacidad conversacional. No cambiar arquitectura ni pesos de producción con estos resultados.


### NOVA G0.7 — regularización y parada temprana

- [x] Revisar rama, G0.6, Transformer, Adam, entrenamiento y workflow antes del bloque.
- [x] Separar entrenamiento y validación interna por valores iniciales dentro de reglas conocidas.
- [x] Mantener cada regla completa reservada para evaluación final y auditar cero solapamiento train/held-out.
- [x] Añadir cuatro condiciones: baseline, parada temprana, weight decay desacoplado y combinación.
- [x] Restaurar los mejores pesos según validación solo en condiciones con parada temprana.
- [x] Aplicar decay únicamente a embeddings y matrices de pesos; excluir bias y LayerNorm.
- [x] Añadir pruebas y experimento al workflow G0.
- [ ] Ejecutar pruebas G0.7 en Termux.
- [ ] Ejecutar el experimento completo y analizar validación, held-out, variación entre semillas y actualizaciones.
- [ ] Confirmar CI del commit antes de considerar el bloque validado.

**Límite:** benchmark de secuencias modulares sintéticas. La validación interna mide nuevos inicios para reglas conocidas; la regla reservada mide transferencia a una regla no vista. No mide comprensión del español. No cambia arquitectura ni pesos de producción.


## NOVA G0.7 — validación local y CI (2026-12-28)

- [x] Usuario sincronizó commit `1c78fb7` en Termux.
- [x] Pruebas específicas G0.7: **5/5 aprobadas**.
- [x] Experimento G0.7 completo ejecutado: 3 semillas, 7 reglas reservadas y 4 condiciones.
- [x] Suite G0 completa: **261/261 pruebas aprobadas**.
- [x] GitHub Actions del commit: G0 #165, Alert 1 #493 y evaluación independiente #484, todos `success`.
- [x] Analizar el resultado: promedio held-out 8.57% baseline, 8.45% early stopping, 7.26% weight decay y 9.17% combinación.
- [x] Concluir que la regularización no resuelve la transferencia a reglas desconocidas; no promover pesos ni ampliar modelo por estos resultados.
- [ ] Implementar G0.8 como diagnóstico de capacidad/representación: memorizar, transferir a inicios nuevos de reglas conocidas y transferir a reglas reservadas.
- [ ] Añadir exactitud explícita de validación, métricas por semilla y controles/oráculo.
 
**Estado real:** G0.7 está validado localmente y en CI. Sigue siendo un benchmark sintético, no mide comprensión del español. La siguiente prioridad es identificar si el problema es ajuste, representación o diseño de tarea antes de continuar escalando.


## NOVA G0.8 — implementación del diagnóstico (2026-12-28)

- [x] Revisar HEAD, Transformer, entrenamiento, optimizador, runner G0.7 y workflow en GitHub antes de modificar.
- [x] Implementar control de memorización sobre las mismas secuencias de entrenamiento.
- [x] Medir transferencia a nuevos inicios de reglas conocidas con pérdida y exactitud por época.
- [x] Medir reglas completas reservadas al final, por regla y semilla, sin usarlas para seleccionar parámetros.
- [x] Incluir estadísticas entre semillas, oráculo determinista y auditoría train/held-out.
- [x] Añadir pruebas unitarias y ejecución al workflow G0.
- [ ] Ejecutar pruebas y experimento G0.8 en Termux.
- [ ] Confirmar GitHub Actions del commit de implementación.

**Estado real:** implementación publicada; resultados aún no validados. El benchmark sigue siendo sintético y no demuestra comprensión del español.


## NOVA G0.9 — implementación del diagnóstico (2026-12-28)

- [x] Revisar HEAD, rama, modelo, runner G0.8 y workflow en GitHub antes de implementar.
- [x] Añadir comparación emparejada de embeddings absolutos aprendidos y matriz posicional proyectada a cero después de cada actualización.
- [x] Separar validación de longitud 5, extrapolación de longitud 9 y desplazamientos con prefijos de uno y dos tokens.
- [x] Mantener siete folds de regla reservada, tres semillas predeterminadas, métricas por dimensión y fingerprints de splits.
- [x] Añadir runner, pruebas unitarias y pasos/rutas al workflow G0.
- [x] Mantener intactos la configuración predeterminada, los pesos de producción y los corpus lingüísticos.
- [ ] Ejecutar pruebas G0.9, experimento y suite G0 en Termux.
- [ ] Confirmar GitHub Actions y analizar resultados reales por longitud, posición, regla y semilla.

**Estado real:** implementación publicada; no se ha ejecutado ni validado localmente o en CI todavía. Benchmark sintético; no mide comprensión del español. El control de desplazamiento usa prefijos fijos y tiene alcance experimental limitado.


## NOVA G0.10 — cobertura de inicios con presupuesto fijo (2026-12-28)

- [x] Revisar HEAD, modelo, entrenamiento, diagnósticos G0.8/G0.9 y workflow en GitHub antes del bloque.
- [x] Añadir comparación de 2, 4 y 6 inicios de entrenamiento por regla.
- [x] Mantener 36 actualizaciones por época en todas las condiciones, repitiendo ejemplos de forma equilibrada cuando sea necesario.
- [x] Mantener validation (inicios 6 y 7) y held-out idénticos entre condiciones.
- [x] Añadir métricas por semilla, fingerprints, auditorías de solapamiento, pruebas y ejecución en CI.
- [x] Corregir encabezados truncados de la tabla G0.9 y actualizar su estado documentado.
- [ ] Ejecutar pruebas G0.10, experimento y suite completa G0 en Termux.
- [ ] Confirmar GitHub Actions del nuevo commit y analizar resultados antes de diseñar G0.11.

**Límite:** experimento sintético modular. La repetición de ejemplos iguala el número de actualizaciones, pero no convierte las condiciones en cantidades iguales de información única. No mide comprensión del español ni modifica el modelo de producción.


### G0.11 — auditoría integral del cerebro (2026-12-28)

- [x] Reunir en una ejecución arquitectura, tokenizer, memorización, transferencia, composición, generación autoregresiva, sensibilidad posicional y capacidad.
- [x] Separar entrenamiento elemental de composiciones reservadas de dos reglas conocidas.
- [x] Añadir cobertura de triples locales para diferenciar falta de ejemplos locales de dificultad de composición.
- [x] Comparar d_model 8 y 16 con tres semillas y presupuesto fijo.
- [x] Registrar pérdidas, exactitud, free-run, secuencias exactas, fingerprints, solapamientos y tiempos.
- [x] Añadir pruebas automatizadas y documentación.
- [~] Pendiente: ejecución local, suite G0 completa y confirmación de GitHub Actions.
- [!] No seleccionar arquitectura ni alterar corpus/pesos hasta analizar el informe.



## G0.12 — Auditoría causal por intervenciones

- [x] Revisar en GitHub el HEAD, la rama, el plan maestro, el registro de avance y la implementación G0.11 antes de continuar.
- [x] Crear una auditoría que conserva los splits y el presupuesto sintético de G0.11.
- [x] Añadir intervenciones aisladas sobre copias del modelo: embeddings posicionales, salida de atención y salida de MLP.
- [x] Comparar contexto causal completo frente a una ventana de los dos últimos tokens.
- [x] Añadir un control algorítmico-oráculo que debe resolver el 100% de las composiciones.
- [x] Añadir pruebas de contrato y conectar auditoría/pruebas al workflow de G0.
- [x] Usuario ejecutó G0.12 en Termux: 6/6 pruebas específicas aprobadas y auditoría completada.
- [x] Usuario ejecutó la suite G0 completa: 285 pruebas, OK.
- [x] GitHub Actions run #181 (ID `52328363787`): pasos de auditoría y pruebas G0.12 completados con `success`.
- [!] Revisión posterior detectó que la primera transición bajo la segunda regla no era identificable antes de observar su token; el oráculo anterior reutilizaba ese token. Se prepara una corrección del evaluador y los resultados composicionales previos quedan reemplazados.

**Límite:** G0.12 sigue siendo un diagnóstico de reglas sintéticas. No mide comprensión del español ni modifica arquitectura, corpus, pesos de producción o modelo estable.


## Addendum — corrección metodológica G0.12 (2026-12-28)

Una revisión posterior detectó que la primera transición bajo la segunda regla (token en índice 4) no puede predecirse con el prefijo anterior: la regla nueva todavía no es observable. La implementación original puntuaba ese objetivo y el oráculo infería la segunda regla usando el propio token que después puntuaba, creando fuga de objetivo.

La corrección excluye ese único objetivo no identificable de composición, free-run, cobertura de triples y evaluación por ventana; el primer token de la segunda regla pasa a ser contexto observado para predecir el sufijo restante. Se añaden pruebas que verifican el conteo de objetivos y que el oráculo no aprovecha el objetivo siguiente. Los resultados originales de composición G0.11/G0.12 quedan reemplazados y deben volver a ejecutarse. No se cambian arquitectura, corpus ni pesos.

**Estado:** corrección preparada en la rama; pendientes CI y validación local posterior a la sincronización.


## Addendum — G0.13 comparación de estrategias de aprendizaje (2026-12-28)

Se implementó un primer experimento posterior a G0.12 enfocado en una intervención concreta del entrenamiento: comparar Adam con tasa constante (0.01) frente a decaimiento cosenoidal (0.01 → 0.001). Ambas condiciones reinician desde la misma inicialización por semilla y tamaño, recorren los mismos ejemplos en el mismo orden y reciben el mismo presupuesto de actualizaciones. Se usan semillas 11/29/41, d_model 8/16 y ocho épocas.

- Script: `scripts/run_nova_g0_13_learning_schedule.py`.
- Pruebas: `tests/test_nova_g0_13_learning_schedule.py`.
- Documento: `docs/NOVA_G0_13_LEARNING_SCHEDULE.md`.
- CI ejecuta el experimento y sus pruebas.
- Los splits elementales de G0.11 se mantienen fijos; las composiciones reservadas no entran al entrenamiento ni a la selección. La selección exploratoria usa solo pérdida de validation.
- Se reportan train, validation, composición secundaria, free-run, presupuesto, fingerprints, tiempo y finitud de parámetros.

**Estado:** implementación publicada; pendiente CI y ejecución local. No hay todavía un resultado ganador ni se promueven pesos. El fixture es sintético y no mide comprensión del español. No se cargan corpus conversacionales ni el piloto V3 pendiente.

**Siguiente paso:** validar G0.12 corregido ejecutando su auditoría completa y revisar los resultados comparativos G0.13 antes de decidir si el decay merece una siguiente prueba.


### G0.14 — adaptador de corpus español a revisión (2026-12-28)

- Se añade un importador fijado a SFT-General-Spanish-50K v1.0.0 con verificación SHA-256 y tamaño para train/validation/test.
- Se conservan los splits, se elimina el mensaje system y se validan estructura, licencia declarada, origen, atribución, duplicados y señales automáticas de privacidad.
- La salida es compatible con el esquema de diálogos de NOVA, pero mantiene `review_status=pending` y `license_review=pending`.
- El importador no descarga, no aprueba, no entrena y no modifica pesos. Los archivos externos permanecen fuera del repositorio.
- Se agregan pruebas unitarias y ejecución en GitHub Actions.

**Estado al publicar:** implementación preparada; pendientes pruebas locales en Termux, CI y revisión editorial/licencia del conjunto. No se autoriza todavía entrenar con estos registros.


## NOVA G0.15 — auditoría local del corpus español (2026-12-28)

- [x] Revisar rama, importador G0.14, contrato de los archivos pendientes, escáner de privacidad y workflow antes de implementar.
- [x] Añadir auditoría streaming que compara los JSONL originales con los archivos pendientes, sin modificar el corpus.
- [x] Medir conteos por split, familias/tópicos declarados, dominios, longitudes, mensajes muy largos/cortos, placeholders, duplicados exactos y repetición de respuestas.
- [x] Reexaminar señales de privacidad en todos los mensajes originales, incluidos los mensajes system eliminados por el importador.
- [x] Exportar una muestra determinista de train para revisión humana; validation y test no se exportan ni se mezclan.
- [x] Añadir informe agregado, hashes de artefactos y pruebas automatizadas.
- [x] Mantener revisión editorial/licencia pendientes y entrenamiento deshabilitado.
- [ ] Ejecutar las pruebas G0.15 y la suite completa en Termux.
- [ ] Ejecutar auditoría sobre los 50,413 registros y revisar informe/muestra.
- [ ] Revisar manualmente la muestra y documentar decisión de calidad/licencia antes de cualquier aprobación.
  
**Límites:** duplicados exactos normalizados no detectan paráfrasis; heurísticas de privacidad no garantizan ausencia de datos sensibles; las señales de repetición/longitud no son decisiones automáticas. No entrenar con registros pendientes.


## NOVA G0.20 — paquete original y validadores por tarea (2026-12-28)

- Se incorporan 18 ejemplos originales propuestos, tres por familia: matemáticas, explicación, diálogo, resumen, reescritura y programación.
- Se añaden validadores específicos: aritmética comprobable, conceptos requeridos, anclaje contextual, fidelidad a texto fuente y tokens de código esenciales.
- Se comprueban IDs únicos, respuestas idénticas entre prompts distintos, roles y señales conocidas de privacidad.
- Todos los registros permanecen pendientes; la licencia está marcada TBD, sin asignación automática.
- No se modifica el corpus externo, el cargador de aprobados, los pesos ni el entrenador. Entrenamiento bloqueado.
- La validación automática no sustituye revisión humana de calidad, semántica, factualidad ni licencia.

**Estado:** implementación publicada; pendiente de pruebas locales y CI.


## NOVA G0.21 — banco original de diálogos multi-turno (2026-12-28)

- [x] Revisar en GitHub el estado de G0.20, el cargador de diálogos aprobados, el entrenador enmascarado y el workflow antes del bloque.
- [x] Crear 12 diálogos originales de cuatro mensajes (user/assistant/user/assistant), tres por familia: seguimiento de contexto, corrección/actualización, aclaración de ambigüedad y estado de tarea.
- [x] Añadir 24 comprobaciones de anclajes por respuesta del asistente para detectar pérdida literal de datos relevantes entre turnos.
- [x] Añadir validador fail-closed de roles, longitud, IDs, privacidad, duplicados finales, procedencia y estado pendiente.
- [x] Añadir 9 pruebas unitarias y pasos/rutas al workflow G0.
- [ ] Validar el commit y el banco en GitHub Actions.
- [ ] Ejecutar pruebas G0.21 y suite completa en Termux.
- [ ] Revisar manualmente los 12 diálogos y decidir licencia/condiciones de uso antes de cualquier aprobación.

**Estado:** borradores locales del repositorio; revisión editorial pendiente, licencia TBD/pending, cero registros aprobados y entrenamiento bloqueado. Las comprobaciones de términos no prueban comprensión semántica. El paquete no está conectado al cargador ni al entrenador y no modifica pesos.


## G0.22 — banco contextual original de tres turnos (2026-12-28)

Se incorpora un banco separado de 16 diálogos originales, dos por cada una de ocho familias: continuidad de contexto, actualización de restricciones, aclaración/desambiguación, seguimiento de estado, incertidumbre/límites, razonamiento multidato, fidelidad/transformación y adaptación de estilo. Cada diálogo contiene tres turnos user/assistant y 48 respuestas assistant quedan sujetas a anclajes literales. El validador fail-closed comprueba estructura, roles, cobertura, IDs, anclajes, duplicación de respuestas finales, privacidad heurística y procedencia. Los anclajes no sustituyen revisión semántica humana. Revisión editorial y licencia permanecen pendientes; no se aprueba contenido, no se habilita entrenamiento y no se modifican pesos ni checkpoints.


## NOVA G0.23 — fundamento original-first (2026-12-28)

- [x] Revisar GitHub, rama, plan maestro, avance, G0.22 y workflow antes de modificar.
- [x] Definir corpus propio como fuente principal; datasets externos opcionales y aislados.
- [x] Prohibir importación por defecto de conversaciones privadas, fuentes desconocidas y texto copiado sin derechos verificados.
- [x] Exigir procedencia por registro y distinguir creación humana de asistencia de IA con revisión humana.
- [x] Separar revisión editorial, semántica, privacidad y derechos.
- [x] Mantener entrenamiento deshabilitado, cero registros aprobados y sin cambios de pesos/checkpoints.
- [x] Separar la futura edición pública de la versión privada.
- [ ] Ejecutar pruebas G0.23 y suite completa en Termux después del pull.
- [ ] Revisar manualmente la política y, más adelante, crear un corpus de ejemplos originales bajo este contrato.

**Límite:** la política es un borrador interno, no una licencia pública ni una garantía legal de exclusividad. Las obligaciones de terceros siguen vigentes.


## NOVA G0.24 — primer banco original de tareas en español (2026-12-28)

- [x] Revisar la política original-first, el esquema de procedencia, el escáner de privacidad y el workflow antes de ampliar el corpus.
- [x] Crear 24 borradores originales asistidos por IA, distribuidos en 8 familias con 3 registros cada una.
- [x] Registrar origen asistido por IA pendiente de revisión humana, sin atribuir una edición humana inexistente.
- [x] Mantener referencias externas vacías y las revisiones de similitud, privacidad, calidad editorial y derechos pendientes.
- [x] Añadir validador fail-closed, 14 pruebas negativas/positivas y pasos de CI para push y pull_request.
- [x] Mantener cero registros elegibles para entrenamiento; no conectar el paquete al cargador ni modificar pesos/checkpoints.
- [ ] Validar G0.24 y la suite completa en Termux.
- [ ] Revisar manualmente cada borrador; corregir o retirar ejemplos antes de considerar cualquier aprobación.

**Límite:** el banco es material asistido por IA en estado de borrador. La validación estructural y los anclajes no demuestran por sí solos originalidad jurídica, exactitud universal ni calidad conversacional. No entrenar con estos registros.

## NOVA G0.25 — diálogos originales de cuatro turnos (2026-12-28)

- [x] Revisar rama, G0.22, G0.23, G0.24, política de procedencia y workflow antes de ampliar el banco.
- [x] Crear 24 diálogos originales asistidos por IA en ocho familias, tres por familia.
- [x] Extender cada diálogo a cuatro turnos completos y comprobar 96 respuestas del asistente mediante anclajes.
- [x] Exigir procedencia individual alineada con G0.23, referencias externas vacías y revisiones pendientes.
- [x] Añadir validador fail-closed y pruebas negativas para estructura, roles, procedencia, privacidad, anclajes y bloqueo de entrenamiento.
- [x] Integrar rutas G0.25 en los filtros de push y pull_request y añadir validación al workflow Python.
- [x] Mantener cero registros elegibles; no conectar al cargador ni modificar pesos/checkpoints.
- [ ] Ejecutar G0.25 y la suite completa en Termux después del pull.
- [ ] Revisar manualmente naturalidad, exactitud, contexto, similitud, privacidad y derechos de cada diálogo.

**Límite:** los 24 diálogos son borradores asistidos por IA. Los anclajes y las pruebas estructurales no sustituyen revisión humana ni conceden derechos exclusivos.


## NOVA G0.26 — auditoría cruzada original-first (2026-12-28)

- [x] Auditar conjuntamente G0.24 y G0.25 contra la política original-first.
- [x] Comprobar IDs duplicados entre paquetes, procedencia, revisiones pendientes y elegibilidad de entrenamiento.
- [x] Contabilizar respuestas del asistente y familias sin exponer el texto de los registros en el reporte.
- [x] Añadir detección de respuestas idénticas y candidatos de similitud aproximada como señales no decisorias.
- [x] Añadir pruebas positivas y negativas para duplicados, cambios de política, referencias externas y estados de revisión.
- [x] Integrar auditoría y pruebas en GitHub Actions para push y pull_request.
- [x] Mantener los registros en borrador; cero aprobados/elegibles y sin cambios de pesos/checkpoints.
- [ ] Ejecutar G0.26 y la suite completa en Termux y verificar CI remoto.
- [ ] Revisar manualmente los candidatos de similitud y cada registro antes de cualquier decisión editorial o de derechos.

**Límite:** las señales heurísticas no demuestran plagio ni originalidad, y las pruebas no certifican calidad semántica. G0.26 es un gate de diagnóstico; no habilita entrenamiento.


### Ampliación G0.26 — paquete conversacional de seis turnos

- [x] Crear 16 diálogos originales asistidos por IA en ocho familias (dos por familia).
- [x] Incorporar seis turnos por diálogo y 96 respuestas del asistente bajo validación estructural.
- [x] Añadir validador fail-closed y pruebas positivas/negativas específicas.
- [x] Extender la auditoría cruzada para cubrir G0.24, G0.25 y G0.26: 64 diálogos y 216 respuestas comprobadas estructuralmente.
- [x] Integrar rutas, validador, pruebas y auditoría G0.26 en GitHub Actions.
- [ ] Validar en Termux y comprobar el resultado de GitHub Actions.
- [ ] Revisar manualmente naturalidad, exactitud, similitud, privacidad y derechos antes de cualquier aprobación.

**Límite:** 216 respuestas bajo validación estructural no equivalen a 216 respuestas aprobadas. Todo el paquete sigue fuera del entrenamiento.


### G0.27 — inferencia incremental con caché KV (2026-12-28)

- [x] Añadir nova_g0/inference.py con prefill, caché K/V por capa, decodificación incremental y reconstrucción segura de ventana.
- [x] Mantener entrenamiento, pesos, checkpoints y corpus sin cambios.
- [x] Añadir pruebas de equivalencia numérica, generación greedy, reproducibilidad, EOS, límites de contexto y aislamiento de caché.
- [~] Validar localmente en Termux y confirmar el workflow de GitHub Actions.
- [ ] Medir latencia y memoria en Android antes de afirmar una mejora de rendimiento.

Límite: la caché mejora la eficiencia de inferencia en principio, pero no aumenta por sí sola la calidad lingüística ni convierte el modelo experimental en un asistente autónomo.


### G0.28 — integración pública y benchmark de inferencia (2026-12-28)

- [x] Revisar en GitHub la rama, el plan maestro, G0.27, la API de generación y sus pruebas.
- [x] Exponer la KV cache desde `generate(..., use_cache=True)`, conservando la ruta sin caché como comportamiento predeterminado.
- [x] Añadir pruebas de equivalencia de la API pública, sampling reproducible, rollover de contexto y validación del flag.
- [x] Añadir benchmark reproducible de forward completo frente a KV cache con mediana, p95 y tokens/segundo.
- [x] Documentar límites de medición y no atribuir mejora de rendimiento sin medición Android.
- [ ] Ejecutar pruebas específicas y suite G0 completa en Termux.
- [ ] Ejecutar benchmark en Android y compartir resultado para analizar latencia.
- [ ] Confirmar GitHub Actions del commit G0.28.

**Límite:** benchmark con IDs sintéticos; no evalúa español ni calidad generativa. No se modifican pesos, corpus ni checkpoints y el entrenamiento continúa bloqueado para datos pendientes de revisión editorial/licencia.


### G0.29 — decodificación con control opcional de repetición (2026-12-28)

- [x] Añadir `repetition_penalty` y `no_repeat_ngram_size` a la API pública de generación.
- [x] Aplicar los mismos controles en generación con forward completo y KV cache.
- [x] Mantener ambos controles desactivados por defecto para no alterar la generación existente.
- [x] Añadir pruebas de bloqueo de n-gramas, penalización, validación y equivalencia entre rutas.
- [x] Documentar la limitación del tokenizador byte-level: los controles operan sobre bytes, no palabras.
- [ ] Ejecutar pruebas específicas y suite G0 completa en Termux.
- [ ] Confirmar GitHub Actions para el commit final.
- [ ] Evaluar calidad lingüística con un tokenizador apto y datos aprobados antes de activar estos controles en un flujo real.

**Límite:** G0.29 mejora el control de decodificación, no los pesos ni el conocimiento del modelo. No demuestra por sí solo generación coherente en español. Los corpus pendientes continúan fuera del entrenamiento.


### G0.30 — tokenizador experimental de subpalabras (2026-12-28)

- [x] Revisar en GitHub el HEAD, el tokenizador byte-level, el modelo, la generación y el plan maestro antes de implementar.
- [x] Añadir un candidato BPE determinista con fallback de los 256 bytes UTF-8.
- [x] Mantener codificación/decodificación reversible para español, tildes, signos y emojis.
- [x] Añadir serialización versionada y fingerprint SHA-256 verificable.
- [x] Exigir aprobación editorial, de licencia y privacidad por registro antes de construir merges.
- [x] Añadir pruebas para reversibilidad, compresión, determinismo, serialización y rechazo de datos pendientes.
- [x] Mantener ByteTokenizer, generación, checkpoints y pesos actuales sin cambios.
- [ ] Ejecutar pruebas G0.30 y suite completa en Termux.
- [ ] Confirmar GitHub Actions del commit final.
- [ ] Medir compresión sobre material original aprobado y comparar calidad lingüística antes de decidir integración.

**Límite:** BPE reduce IDs en secuencias frecuentes, pero no demuestra comprensión ni coherencia. Los checkpoints actuales usan vocabulario 256 y no son compatibles directamente con un vocabulario ampliado; cualquier integración requiere un modelo nuevo o migración validada. No se aprobó corpus ni se habilitó entrenamiento de pesos.


## G0.31 — revisión humana interactiva del corpus original (2026-12-29)

- [x] Revisar GitHub, el plan maestro, la política original-first y los paquetes G0.24/G0.25/G0.26 antes de modificar.
- [x] Confirmar que los paquetes contienen 64 borradores y 216 respuestas, todos pendientes.
- [x] Crear una herramienta CLI para revisar registros individualmente desde Termux.
- [x] Separar cinco puertas: editorial, semántica, similitud, privacidad y derechos.
- [x] Guardar decisiones localmente, fuera del repositorio, con hash de fuente y guardado atómico.
- [x] Rechazar decisiones obsoletas si cambia el paquete de origen.
- [x] Preparar exportación explícita solo de registros con todas las puertas aprobadas.
- [x] Mantener grupos de familia completos dentro de una sola partición.
- [x] Mantener exportación y entrenamiento como acciones independientes.
- [x] Añadir pruebas automatizadas para revisión, integridad, exportación y compatibilidad con el cargador privado.
- [ ] Ejecutar las pruebas nuevas y la suite G0 completa en Termux.
- [ ] Confirmar GitHub Actions del commit de G0.31.
- [ ] Revisar manualmente los registros; todavía no hay aprobaciones ni corpus exportado.
- [ ] No iniciar entrenamiento hasta terminar revisión, inspeccionar particiones y confirmar explícitamente.

**Archivos:** `scripts/review_nova_original_corpus.py`, `tests/test_nova_g0_original_corpus_review.py`, `docs/NOVA_ORIGINAL_CORPUS_HUMAN_REVIEW.md`.

**Estado:** implementación publicada; validación local/CI pendiente. El entrenamiento sigue bloqueado.

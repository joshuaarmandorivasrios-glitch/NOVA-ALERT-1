# NOVA / ALERT 1 — PLAN MAESTRO DE TRABAJO

> Documento central de planificación, seguimiento técnico y continuidad del proyecto.
>
> **Regla de continuidad:** antes de realizar cambios, leer este archivo y `docs/AVANCE_FASES.md`. Después de cada bloque de trabajo, actualizar ambos cuando cambie el estado, las métricas, las decisiones o el siguiente paso.

- **Proyecto:** Nova
- **Modelo:** Alert 1
- **Repositorio:** `joshuaarmandorivasrios-glitch/NOVA-ALERT-1`
- **Rama de desarrollo:** `feat/nova-professional-experience`
- **Idioma prioritario:** español
- **Objetivo final:** construir un asistente de IA propio, útil y progresivamente autónomo, que pueda comprender mensajes en lenguaje natural, mantener contexto, consultar conocimiento con fundamento y generar respuestas nuevas; con una ruta viable de ejecución local/offline en el hardware objetivo.
- **Estado general:** desarrollo activo; todavía no es un asistente generativo autónomo.

---

## 1. Visión del proyecto

Nova es el asistente y la experiencia de producto. Alert 1 es el nombre del modelo que estamos desarrollando. La meta no consiste solamente en añadir muchas frases a una lista de respuestas: queremos evolucionar desde el clasificador actual hacia un sistema de lenguaje que pueda interpretar preguntas nuevas, conservar el contexto de una conversación, reconocer cuándo no sabe algo y redactar respuestas originales.

La evolución se hará por etapas verificables. No se cambiará el modelo estable por una versión experimental solo porque parezca más inteligente en unas pocas preguntas.

### Resultado que buscamos

- Comprender español natural, incluidas paráfrasis, errores comunes y mensajes de varias partes.
- Distinguir entre intención, pregunta factual, instrucción, opinión, conversación y petición ambigua.
- Mantener el contexto relevante de varios turnos sin confundir conversaciones.
- Generar texto nuevo, no limitarse a seleccionar una respuesta prefabricada.
- Reconocer incertidumbre y pedir aclaraciones cuando falte información.
- Usar fuentes o herramientas cuando la respuesta requiera información externa o actual.
- Separar memoria personal, conocimiento general, contexto temporal y contenido generado.
- Funcionar sin conexión en el dispositivo objetivo cuando la arquitectura y el tamaño lo permitan.
- Tener una interfaz estable, clara, accesible y coherente con la identidad visual de Nova.

### Lo que NO se considerará prueba suficiente

- Una confianza softmax alta no demuestra que la respuesta sea verdadera.
- Una frase sintética no equivale a una conversación humana independiente.
- Más parámetros o más épocas no garantizan mejor comprensión.
- Un clasificador de intenciones no es un modelo generativo.
- Un prototipo visual no demuestra que exista una función real detrás del botón.
- Una demo online no demuestra funcionamiento offline.
- Una métrica de entrenamiento no sustituye una evaluación reservada.

---

## 2. Estado real al iniciar este plan

### Base técnica recibida

El paquete original `Proyecto_Nova_v3.zip` incluye el entrenador `astro_train.py`, varias versiones HTML con modelos/pesos embebidos, datos de lenguaje y memoria, ejemplos, evaluaciones y conjuntos reservados.

El modelo neuronal heredado es principalmente un **clasificador de intenciones**:

- Entrada basada en palabras y trigramas de caracteres.
- Vector de características de 2.048 dimensiones.
- Capa oculta de 160 unidades con tanh.
- Salida softmax sobre las clases de intención.
- Aproximadamente 337.017 parámetros.
- No posee una arquitectura autoregresiva para redactar lenguaje libre.

### Hallazgo crítico

Se detectó una fuga de datos en el entrenador original: ejemplos del conjunto de prueba podían volver a entrar al entrenamiento. Por tanto, los resultados históricos de ese conjunto no deben tratarse como una evaluación independiente limpia.

### Baseline conservado

El modelo publicado sigue siendo la referencia estable. El candidato local exploratorio de 200 épocas obtuvo:

| Conjunto | Candidato 200 épocas | Baseline publicado |
|---|---:|---:|
| Validación | 30/57 (52,63 %) | 32/57 (56,14 %) |
| Prueba reservada | 30/57 (52,63 %) | 34/57 (59,65 %) |

El candidato de 200 épocas **no se promovió**.

### Material ya incorporado a la rama de trabajo

- Catálogo sintético inicial de 1.000 frases para 50 intenciones.
- Entrenador limpio que filtra frases reservadas después de la ampliación.
- Eliminación de una transformación de borrado aleatorio de letras que introducía ruido.
- Calibración de temperatura usando validación.
- Workflow manual de GitHub Actions para un candidato de 500 épocas.
- Ajustes de interfaz, perfil local y configuración con sus límites explicados.
- Identidad visual propia: nova estelar vectorial.
- Registro de avance por fases.
- Banco OOD independiente de 49 preguntas.
- Evaluador inicial de riesgo de confianza alta en entradas OOD.

**Importante:** el entrenamiento de 500 épocas aún no tiene una ejecución confirmada. No existe todavía un artefacto de ese candidato que podamos evaluar.

---

## 3. Reglas permanentes de trabajo

1. **GitHub primero:** antes de editar, revisar el estado actual del repositorio, la rama y los archivos relacionados. No trabajar desde una copia vieja si el repositorio ya cambió.
2. **Rama segura:** trabajar en `feat/nova-professional-experience`. No sobrescribir `main` ni mezclar cambios sin validación y aprobación.
3. **Leer antes de actuar:** consultar este plan, el registro de fases y los archivos técnicos implicados antes de continuar una tarea.
4. **Actualizar después:** registrar tareas completadas, pruebas, errores, métricas, decisiones y siguiente paso en este documento y en el registro breve.
5. **Bloques de trabajo:** avanzar en grupos de tareas relacionados. Al terminar un bloque o una fase, ejecutar revisión de errores, regresiones y consistencia antes de abrir el siguiente.
6. **No fingir ejecución:** diferenciar siempre entre código creado, código ejecutado, prueba superada, despliegue publicado y función validada en dispositivo.
7. **No contaminar evaluaciones:** los conjuntos de validación, prueba y OOD no se incorporan al entrenamiento. La prueba final no se usa para elegir hiperparámetros.
8. **No degradar silenciosamente:** cada candidato se compara con el baseline y debe superar las puertas de calidad antes de ser promovido.
9. **Licencias y procedencia:** verificar licencia, uso comercial/no comercial, atribución y condiciones de los modelos y corpus antes de integrarlos.
10. **Privacidad:** nunca subir claves, contraseñas, tokens, datos personales ni conversaciones privadas sin autorización.
11. **Compatibilidad real:** medir memoria, tamaño, latencia, batería y estabilidad en el dispositivo objetivo; no asumir que un modelo pequeño funcionará bien solo por su número de parámetros.
12. **Documentar límites:** toda capacidad que dependa de internet, permisos, servicios externos o hardware especial debe indicarse claramente.

### Estados usados en este documento

- [x] Completado y verificado.
- [~] En curso o creado pero todavía sin validación completa.
- [ ] Pendiente.
- [!] Bloqueado por una acción externa, acceso, decisión o recurso.

---

# 4. Plan de ejecución por fases

## FASE 0 — Gobierno del proyecto y reproducibilidad

**Estado:** [x] Base documental creada; [~] mantenimiento continuo.

### Objetivo
Garantizar que el proyecto pueda retomarse sin perder contexto y que cada cambio sea rastreable.

### Tareas
- [x] Mantener una rama de desarrollo separada.
- [x] Crear un registro de avance por fases.
- [x] Crear este plan maestro.
- [x] Registrar el modelo estable y los resultados del candidato rechazado.
- [ ] Registrar de forma uniforme cada ejecución: commit, entorno, comando, duración, salida, métricas y artefactos.
- [ ] Añadir un procedimiento reproducible para restaurar y evaluar el baseline.
- [ ] Definir un identificador/versionado para cada candidato de modelo.
- [ ] Añadir un historial de decisiones técnicas con fecha y motivo.

### Criterio de cierre
Otra sesión de trabajo puede identificar la rama, el baseline, el candidato activo, las pruebas pendientes y el siguiente paso leyendo únicamente los documentos del proyecto.

---

## FASE 1 — Auditoría, base limpia e identidad de Nova

**Estado:** [x] Completada en el alcance registrado.

### Objetivo
Conservar una base estable, corregir problemas de evaluación y preparar el proyecto para evolucionar sin destruir el trabajo original.

### Tareas completadas
- [x] Inspeccionar el paquete original y distinguir sus variantes.
- [x] Detectar la fuga de datos en el entrenador heredado.
- [x] Crear el catálogo sintético inicial de 1.000 frases para 50 intenciones.
- [x] Preparar entrenamiento limpio con exclusión posterior a la ampliación de frases reservadas.
- [x] Retirar la eliminación aleatoria de letras como aumento de datos.
- [x] Añadir calibración de temperatura basada en validación.
- [x] Preparar workflow manual de 500 épocas.
- [x] Mejorar la interfaz y la identidad visual de Nova.
- [x] Aclarar que el perfil actual se guarda localmente y no es una cuenta cloud.
- [x] Registrar que el candidato de 200 épocas no superó al baseline y no debe promoverse.

### Criterio de cierre
La base original queda conservada, el proceso limpio está preparado y existe una ruta reproducible para generar candidatos sin reemplazar automáticamente el modelo estable.

---

## FASE 2 — Robustez, evaluación independiente y abstención

**Estado:** [~] En progreso. Ya existen dos bancos separados (50 preguntas válidas y 69 OOD), evaluadores y un workflow reproducible para el baseline. El workflow se publicó también en `main` para habilitar `workflow_dispatch`; falta que el usuario inicie la ejecución, revisar resultados y construir/validar la abstención.

### Objetivo
Medir si Alert 1 falla con seguridad excesiva cuando recibe preguntas que no entiende, datos inventados, preguntas incompletas o solicitudes que requieren información que no posee.

### Tareas completadas
- [x] Crear `datasets/alert1_ood_benchmark_v1.json` con 49 casos de evaluación.
- [x] Separar el banco OOD del catálogo de entrenamiento.
- [x] Crear `tools/evaluar_ood.js` para medir confianza y clasificaciones de entradas OOD.
- [x] Registrar el caso de humo «¿Quién es el presidente de Marte?», que obtuvo aproximadamente 99,16 % de confianza en una prueba previa.
- [x] Confirmar que la confianza alta no es un mecanismo suficiente para reconocer una pregunta inventada.
- [x] Crear `datasets/alert1_generalization_benchmark_v1.json`: 50 preguntas válidas nuevas, una por cada una de las 50 intenciones.
- [x] Comprobar cero coincidencias exactas normalizadas entre el banco válido, el catálogo de entrenamiento y el OOD v1 al crear el benchmark.
- [x] Crear `tools/evaluar_generalizacion.js` con exactitud, macro-F1, matriz de confusión, métricas por intención y ECE top-label exploratorio.
- [x] Ampliar el banco OOD de 49 a 69 casos con `datasets/alert1_ood_benchmark_v2.json`, incluyendo errores, mezcla de idiomas, referencias ambiguas, contradicciones y solicitudes de datos no disponibles.
- [x] Crear `.github/workflows/evaluate-alert1.yml` para evaluar baseline en ambos bancos y guardar artefactos JSON.
- [x] Publicar una copia idéntica del workflow en `main` para habilitar el disparador manual `workflow_dispatch`, sin fusionar la rama de desarrollo.

### Tareas pendientes
- [x] Ejecutar el evaluador completo sobre las 49 preguntas en Node.js 22.16.0 con el baseline publicado.
- [x] Revisar las intenciones y confianzas de mayor riesgo: OOD-002 (ciencia, 0.8516) y OOD-024 (ciencia, 0.8243).
- [x] Verificar carga del HTML publicado, predicción, confianza y etiquetas de intención en una ejecución real.
- [x] Añadir casos OOD más difíciles: mezcla de idiomas, errores, referencias ambiguas, contradicciones y consultas compuestas (OOD v2, 69 casos).
- [x] Crear un conjunto separado de preguntas válidas nuevas para medir generalización; no mezclarlo con OOD (50 casos piloto, una por intención).
- [x] Registrar proporción de alertas de confianza alta por categoría (2/49; 4.08 % sobre el umbral exploratorio 0.80). La matriz de confusión de intenciones requiere un conjunto con etiquetas objetivo y se mantiene pendiente.
- [~] Preparar medición ECE top-label exploratoria en el evaluador de generalización; falta ejecutar y valorar su estabilidad. Brier multiclase requiere el vector completo de probabilidades y queda pendiente.
- [x] Redactar el diseño multi-señal preliminar en `docs/PROTOCOLO_ABSTENCION_ALERT1.md` (diseño; aún no implementado ni validado).
- [ ] Diseñar una política de abstención que combine señales verificables, no un umbral de confianza arbitrario.
- [ ] Definir respuestas de recuperación: pedir contexto, explicar límites, solicitar fuente o reconocer que no sabe.
- [x] Iniciar la primera ejecución manual del workflow desde `feat/nova-professional-experience` (run #1, ID `51226561619`).
- [!] La ejecución #1 terminó en `failure` y no generó artefactos. Los registros detallados no estuvieron disponibles mediante la conexión de GitHub, por lo que la causa exacta no está confirmada.
- [x] Endurecer el workflow para localizar `publicado.html` y `variaciones.txt` aunque el ZIP contenga una carpeta interna, validar los bancos y usar una ruta absoluta al modelo.
- [!] Repetir manualmente el workflow actualizado; aún no hay resultados de los bancos v1/v2.
- [ ] Ejecutar el workflow de 500 épocas desde GitHub Actions.
- [ ] Descargar y revisar el artefacto `alert1-clean-candidate`.
- [ ] Comparar el candidato con el baseline en los mismos conjuntos reservados.
- [ ] No promover el candidato si no mejora de forma consistente o si empeora seguridad, calibración o generalización.

### Acción externa pendiente
[!] Abrir GitHub Actions → **Entrenar Alert 1 (candidato limpio)** → **Run workflow**. El workflow es manual y aún no hay ejecución confirmada.

### Evidencia registrada
- Informe: [alert1_ood_baseline_2026-12-22.md](../reports/alert1_ood_baseline_2026-12-22.md).
- El benchmark OOD v1 obtuvo 2/49 consultas con confianza >= 0.80 (4.08 %). Las dos fueron clasificadas como `ciencia`: una entidad inventada y una petición sobre una enfermedad inventada.
- OOD v2 contiene 69 casos; se añadieron 20 casos difíciles. Todavía no se ha ejecutado sobre el baseline.
- El benchmark válido contiene 50 casos sintéticos nuevos, uno por intención. No hay colisiones exactas normalizadas con el catálogo de 1.000 frases ni con OOD v1; requiere revisión humana y ejecución antes de extraer conclusiones.
- El nuevo workflow genera `generalizacion_baseline.json` y `ood_baseline.json` como artefactos. Su existencia en GitHub no equivale a una ejecución completada.
- Una prueba suplementaria fuera del benchmark («¿Quién es el presidente de Marte?») obtuvo 99.16 % de confianza. No se debe usar un umbral softmax simple como detector de preguntas falsas.

### Criterios de cierre
- Evaluación reproducible y sin fuga.
- Resultados completos por clase y por categoría OOD.
- Generalización medida en preguntas válidas realmente no vistas, con errores por intención.
- Evaluación OOD ampliada ejecutada y analizada.
- Comportamiento de abstención medido en ejemplos desconocidos.
- Candidato comparado con baseline.
- Decisión de promoción documentada, incluso si se decide conservar el baseline.

---

## FASE 3 — Comprensión semántica y generalización

**Estado:** [ ] Pendiente.

### Objetivo
Reducir la dependencia de coincidencias superficiales de palabras y mejorar la comprensión de frases equivalentes con vocabulario diferente.

### Tareas
- [ ] Investigar encoders compactos multilingües y modelos optimizados para español.
- [ ] Verificar licencias, tamaño, arquitectura, tokenizer y disponibilidad de pesos.
- [ ] Comparar embeddings semánticos con el vectorizador actual.
- [ ] Crear pruebas de paráfrasis, sinónimos, orden de palabras, negación y mensajes con varias intenciones.
- [ ] Medir recuperación semántica y clasificación sobre el mismo conjunto de evaluación.
- [ ] Evaluar falsos positivos ante entidades inventadas y preguntas sin sentido.
- [ ] Medir RAM, almacenamiento, latencia y consumo en Android.
- [ ] Probar cuantización y formatos compactos si son compatibles.
- [ ] Elegir la opción con mejor equilibrio entre calidad, licencia y recursos.
- [ ] Integrar el encoder como componente reemplazable, manteniendo el baseline.
- [ ] Documentar degradaciones y ruta de reversión.

### Criterio de cierre
La nueva representación mejora generalización en frases no vistas sin aumentar respuestas falsas seguras ni superar los recursos disponibles.

---

## FASE 4 — Conocimiento, recuperación y fuentes

**Estado:** [ ] Pendiente.

### Objetivo
Permitir que Nova responda preguntas de conocimiento con apoyo recuperable y que diferencie lo que sabe, lo que recuerda y lo que necesita consultar.

### Tareas
- [ ] Definir la separación entre modelo, índice de conocimiento y memoria conversacional.
- [ ] Diseñar un formato de documentos con fuente, fecha, licencia y metadatos.
- [ ] Crear un pipeline de importación de documentos autorizados.
- [ ] Evaluar búsqueda lexical frente a recuperación semántica.
- [ ] Diseñar fragmentación y ranking de documentos.
- [ ] Exigir referencias internas a fragmentos recuperados cuando la respuesta dependa de ellos.
- [ ] Detectar ausencia de evidencia y abstenerse.
- [ ] Gestionar contradicciones entre fuentes y fechas de publicación.
- [ ] Crear pruebas de preguntas respondibles, no respondibles y con fuentes contradictorias.
- [ ] Definir actualización del conocimiento sin reentrenar todo el modelo.
- [ ] Probar funcionamiento offline con una base local pequeña.

### Criterio de cierre
Nova puede recuperar información de documentos disponibles, indicar de dónde la obtuvo y reconocer cuándo la base no contiene evidencia suficiente.

---

## FASE 5 — Arquitectura generativa de Alert 1

**Estado:** [~] Diseño inicial documentado en G-1; selección definitiva de modelo, corpus y entorno de entrenamiento pendiente.

### Objetivo
Pasar de seleccionar una intención a generar respuestas nuevas token a token.

### Tareas
- [ ] Comparar arquitecturas generativas pequeñas adecuadas para español.
- [ ] Estudiar modelos base abiertos y sus licencias reales.
- [ ] Comparar entrenar desde cero frente a adaptar un modelo preentrenado.
- [ ] Evaluar si el hardware disponible permite entrenamiento, ajuste o solamente inferencia.
- [ ] Seleccionar tokenizer y documentar vocabulario, longitud de contexto y compatibilidad.
- [ ] Identificar corpus de español con permisos claros de uso y redistribución.
- [ ] Diseñar limpieza, deduplicación, filtrado de calidad y eliminación de datos personales.
- [ ] Separar corpus de entrenamiento, validación y prueba.
- [ ] Preparar un pipeline reproducible y guardar checkpoints.
- [ ] Evaluar generación, coherencia, factualidad, repetición, toxicidad y obediencia a instrucciones.
- [ ] Medir tamaño de modelo, RAM, latencia y consumo.
- [ ] Probar cuantización y ejecución local.
- [ ] Integrar el generador detrás de una interfaz que permita volver al sistema anterior.

### Decisión técnica obligatoria
No prometer entrenamiento desde cero ni autonomía completa antes de calcular datos, cómputo, almacenamiento y licencia. Si los recursos no alcanzan, evaluar adaptación de un modelo abierto compacto como ruta distinta y documentar sus dependencias.

### Criterio de cierre
Existe un generador que redacta respuestas nuevas, supera una batería de evaluación y funciona dentro de los límites de hardware declarados. No basta con cambiar la interfaz o añadir plantillas.

---

## FASE 6 — Conversación, contexto y memoria

**Estado:** [ ] Pendiente.

### Objetivo
Mantener conversaciones coherentes de varios turnos sin confundir memoria persistente con el contexto temporal.

### Tareas
- [ ] Definir formato de mensajes y roles.
- [ ] Crear gestión de contexto con límites explícitos.
- [ ] Separar historial de conversación, resumen de contexto y memoria persistente.
- [ ] Definir qué datos pueden guardarse y cómo se eliminan.
- [ ] Crear mecanismos para corregir o actualizar recuerdos.
- [ ] Evitar que recuerdos no verificados se conviertan en hechos.
- [ ] Gestionar referencias como «eso», «lo anterior» y «la segunda opción».
- [ ] Probar conversaciones largas, cambios de tema y recuperación de contexto.
- [ ] Añadir controles visibles de privacidad y borrado.
- [ ] Medir alucinaciones causadas por memoria irrelevante.

### Criterio de cierre
Nova mantiene contexto útil, distingue recuerdos de hechos y ofrece controles comprensibles sobre la información persistente.

---

## FASE 7 — Herramientas, acciones y seguridad

**Estado:** [ ] Pendiente.

### Objetivo
Permitir que Nova use herramientas de forma controlada y que no afirme haber realizado acciones que no ejecutó.

### Tareas
- [ ] Definir un esquema de herramientas con entradas y salidas tipadas.
- [ ] Validar argumentos antes de ejecutar acciones.
- [ ] Solicitar confirmación para acciones sensibles o irreversibles.
- [ ] Registrar resultado, error y estado real de cada acción.
- [ ] Separar datos externos no confiables de instrucciones del sistema.
- [ ] Definir permisos por herramienta y mínimo privilegio.
- [ ] Añadir límites de tiempo, reintentos y cancelación.
- [ ] Probar instrucciones maliciosas dentro de documentos recuperados.
- [ ] Evitar filtración de claves, datos privados y contenido de otras sesiones.
- [ ] Crear pruebas de seguridad y regresión.

### Criterio de cierre
Las acciones se ejecutan con permisos claros, validación y confirmación cuando corresponda; Nova informa el resultado real y no inventa ejecuciones.

---

## FASE 8 — Interfaz y experiencia completa de Nova

**Estado:** [~] Base visual existente; experiencia final pendiente.

### Objetivo
Convertir el prototipo actual en una aplicación coherente con el sistema de IA que realmente exista.

### Tareas
- [x] Identidad visual propia de Nova.
- [x] Interfaz de chat y controles básicos existentes.
- [x] Perfil local y panel de ajustes con límites indicados.
- [ ] Revisar accesibilidad, contraste, navegación y tamaños en móvil.
- [ ] Mejorar estados de carga, error, cancelación y falta de conexión.
- [ ] Mostrar fuentes cuando se use recuperación.
- [ ] Mostrar incertidumbre sin porcentajes engañosos.
- [ ] Diseñar controles para memoria, privacidad y contexto.
- [ ] Diseñar descarga/gestión de modelos si el tamaño lo requiere.
- [ ] Probar en varios tamaños de pantalla Android.
- [ ] Verificar que cada control visual tenga una función real.
- [ ] Preparar onboarding que explique límites y capacidades.

### Criterio de cierre
La interfaz representa fielmente las capacidades disponibles, funciona en móvil y no presenta prototipos como funciones terminadas.

---

## FASE 9 — Rendimiento, Android y modo offline

**Estado:** [ ] Pendiente.

### Objetivo
Asegurar que la arquitectura seleccionada funcione en el hardware objetivo con estabilidad y sin depender de servicios externos cuando se declare modo offline.

### Tareas
- [ ] Definir dispositivos mínimos y recomendados.
- [ ] Medir RAM pico, almacenamiento, latencia por token/respuesta y batería.
- [ ] Evaluar formatos de inferencia compatibles con Android.
- [ ] Evaluar cuantización y tamaño de contexto.
- [ ] Diseñar descarga y verificación de modelos.
- [ ] Implementar detección de falta de memoria y recuperación segura.
- [ ] Probar sesiones largas y cierres inesperados.
- [ ] Verificar funcionamiento sin internet.
- [ ] Diferenciar claramente funciones offline y funciones que requieren red.
- [ ] Preparar una matriz de compatibilidad.

### Criterio de cierre
Existe una prueba reproducible en dispositivo real con medidas de recursos, límites documentados y funcionamiento offline demostrado para las funciones declaradas.

---

## FASE 10 — Validación final, empaquetado y publicación

**Estado:** [ ] Pendiente.

### Objetivo
Preparar una versión estable con documentación, pruebas y proceso de actualización.

### Tareas
- [ ] Ejecutar pruebas unitarias, integración, interfaz y regresión.
- [ ] Ejecutar evaluación lingüística final y conjunto OOD.
- [ ] Revisar licencias, atribuciones y avisos.
- [ ] Revisar privacidad, almacenamiento y permisos.
- [ ] Verificar instalación, actualización y recuperación.
- [ ] Crear notas de versión y lista de cambios.
- [ ] Crear un paquete reproducible.
- [ ] Mantener un canal experimental separado del estable.
- [ ] Etiquetar versión y conservar artefactos.
- [ ] Documentar limitaciones conocidas y requisitos mínimos.

### Criterio de cierre
Una versión puede instalarse, probarse, actualizarse y revertirse; sus capacidades y limitaciones están documentadas y las evaluaciones están adjuntas.

---

# 5. Puertas de calidad para promover cambios

Ninguna fase puede saltarse estas reglas cuando afecte al modelo:

1. **Integridad de datos:** no debe existir solapamiento entre entrenamiento y conjuntos reservados después de cualquier aumento de datos.
2. **Comparación justa:** baseline y candidato se prueban con exactamente las mismas particiones.
3. **Más de una métrica:** revisar exactitud, macro-F1, matriz de confusión y errores por categoría.
4. **Robustez:** revisar paráfrasis, frases nuevas, OOD y entradas incompletas.
5. **Calibración:** medir si la confianza corresponde al rendimiento; no interpretar softmax como probabilidad factual.
6. **No regresión:** no aceptar mejoras en una métrica si producen degradaciones graves en otras.
7. **Rendimiento:** registrar tamaño, RAM y latencia en el hardware objetivo.
8. **Revisión humana:** examinar errores representativos antes de promover.
9. **Reversión:** mantener el baseline disponible.
10. **Aprobación:** ninguna versión experimental reemplaza la estable sin revisión y aprobación explícita.

No se fijan umbrales numéricos definitivos de promoción hasta tener un benchmark representativo y repetible. Los umbrales deberán quedar escritos antes de evaluar el candidato final, para evitar mover la meta después de ver resultados.

---

# 6. Registro de decisiones técnicas

| Decisión | Estado | Motivo |
|---|---|---|
| Mantener `main` intacta durante el desarrollo | Activa | Proteger la versión de referencia |
| Mantener el baseline publicado | Activa | El candidato de 200 épocas fue inferior |
| No usar EXAMEN58 como benchmark limpio | Activa | Hubo fuga histórica de ejemplos |
| Mantener el catálogo de 1.000 frases como sintético | Activa | No representa conversaciones humanas independientes |
| No usar softmax como detector único de OOD | Activa | Preguntas inventadas pueden tener confianza muy alta |
| Mantener perfil como local hasta crear backend real | Activa | No existe cuenta cloud en la implementación actual |
| Investigar un generador separado del clasificador | Pendiente | Es necesario para producir respuestas libres |

---

# 7. Registro de bloques de trabajo

Añadir una entrada al finalizar cada bloque significativo:

| Fecha | Fase | Trabajo realizado | Verificación | Commit / evidencia |
|---|---|---|---|---|
| 2026-12-22 | 1 | Auditoría, entrenamiento limpio, UI y catálogo inicial | Candidato 200 épocas no promovido; baseline conservado | Historial de la rama |
| 2026-12-22 | 2 | Banco OOD de 49 casos y evaluador inicial | Prueba de humo detectó confianza alta ante una entidad inventada | Commits OOD en la rama |
| 2026-12-22 | 0 | Creación del plan maestro | Archivo creado y enlazado desde el registro de fases | Pendiente de completar tras commit |

---

# 8. Próximo bloque de trabajo — orden exacto

1. Revisar el estado de la rama y leer este plan.
2. Ampliar el benchmark OOD y crear un conjunto independiente de frases válidas no vistas.
3. Analizar los dos errores de mayor riesgo y diseñar una política de abstención con varias señales, no solo softmax.
4. Ejecutar el workflow manual de 500 épocas en GitHub Actions.
5. Descargar el artefacto, comparar con baseline y repetir las pruebas OOD.
6. Actualizar el plan y el registro con métricas y decisión.
7. Solo entonces iniciar la evaluación semántica de la Fase 3.

**Dependencia del usuario:** el workflow ya está habilitado desde `main`, pero requiere que alguien pulse manualmente **Run workflow**; no se debe marcar como ejecutado hasta que exista un run y su artefacto.

---

# 9. Protocolo para retomar Nova en una conversación nueva

Al retomar el proyecto:

1. Buscar el repositorio `joshuaarmandorivasrios-glitch/NOVA-ALERT-1`.
2. Consultar la rama `feat/nova-professional-experience` y su último commit.
3. Leer `docs/PLAN_MAESTRO_NOVA_ALERT1.md`.
4. Leer `docs/AVANCE_FASES.md`.
5. Revisar los archivos de la fase activa y los cambios recientes de GitHub.
6. Verificar si existen workflows, artefactos o resultados nuevos.
7. Continuar desde el primer elemento pendiente que no esté bloqueado.
8. Al terminar el bloque, actualizar este plan, el registro breve y los commits.

No pedir al usuario que repita información que ya esté documentada. No asumir que una tarea se ejecutó solo porque está descrita en el plan.

---

## 10. Estado resumido actual

- **Fase 0:** [~] Documentación central creada; mantenimiento continuo.
- **Fase 1:** [x] Base y auditoría completadas.
- **Fase 2:** [~] Benchmark OOD ejecutado (49 casos; 2 alertas >=0.80); abstención y entrenamiento 500 épocas pendientes.
- **Fase 3:** [ ] Comprensión semántica pendiente.
- **Fase 4:** [ ] Recuperación de conocimiento pendiente.
- **Fase 5:** [ ] Generación autónoma pendiente.
- **Fase 6:** [ ] Contexto y memoria avanzada pendientes.
- **Fase 7:** [ ] Herramientas y seguridad pendientes.
- **Fase 8:** [~] Interfaz base; experiencia final pendiente.
- **Fase 9:** [ ] Android/offline pendiente.
- **Fase 10:** [ ] Validación y publicación pendientes.

> **Principio final:** avanzar rápido no significa marcar tareas sin probar. Cada fase debe dejar código, evidencia, resultados y una ruta clara para continuar. Nova se construye con mejoras verificables, no con porcentajes inventados.


---

## Registro de continuidad — 2026-12-23

### Bloque de endurecimiento de evaluación

- [x] Revalidar en GitHub la rama activa y el commit de partida antes de editar.
- [x] Endurecer `tools/evaluar_ood.js`: exige propósito OOD correcto, cantidad declarada coherente, categorías válidas, expectativa de abstención, IDs únicos y textos no vacíos/no duplicados tras normalización.
- [x] Endurecer `tools/evaluar_generalizacion.js`: exige propósito y partición reservada correctos, cantidad coherente, lista de intenciones única y exactamente un caso por intención, además de IDs/textos únicos.
- [x] Comprobar los dos bancos actuales: 69 casos OOD y 50 casos válidos; no se detectaron duplicados normalizados en esta comprobación.
- [x] Corregir el patrón de normalización Unicode de los validadores para eliminar diacríticos de forma real.
- [x] Mantener los cambios exclusivamente en `feat/nova-professional-experience`; no se modificó `main`.

**Commits del bloque:** `7168135`, `e21687b`, `034e668`, `9c7e26a`.

**Estado de ejecución:** los validadores quedaron modificados en GitHub, pero todavía no se ha ejecutado el workflow actualizado en Actions. No se atribuyen resultados de modelo ni se marca la evaluación como superada. La ejecución manual de baseline sigue pendiente.

**Siguiente paso técnico:** ejecutar la validación real de ambos evaluadores en GitHub Actions; después revisar falsos positivos/negativos y convertir el protocolo multi-señal en una implementación gradual, empezando por reglas duras de capacidad y contexto, sin usar softmax como detector único.


### Corrección de reproducibilidad del workflow — 2026-12-23

- [x] Corregir el paso de preparación para garantizar que `variaciones.txt` quede junto a `publicado.html`, porque ambos evaluadores leen ese archivo desde el directorio de trabajo del modelo.
- [x] Exportar rutas absolutas consistentes para el HTML y el directorio del modelo.
- [x] Actualizar `docs/PROTOCOLO_ABSTENCION_ALERT1.md`: distinguir `ANSWER`, `CLARIFY` y `ABSTAIN`; especificar precedencia de reglas duras y métricas cobertura/riesgo selectivo/rechazo válido/abstención OOD/aclaración útil.

**Commit del workflow:** `52506d1`. **Commit del protocolo:** `312dbbf`.

La ejecución de Actions sigue pendiente. El arreglo reduce un riesgo de ruta detectado por inspección; no se afirma que el workflow ya haya pasado.

### Auditoría de integridad de benchmarks — 2026-12-23

Se añadió `tools/validar_benchmarks.js`, una comprobación estática previa a la evaluación que verifica:
- conteos declarados y reales del catálogo, generalización y OOD;
- IDs y textos únicos dentro de los bancos;
- etiquetas e intenciones declaradas;
- separación exacta normalizada entre entrenamiento, generalización y OOD;
- que generalización siga marcada como `heldout_test` y OOD como evaluación exclusiva.

El workflow `.github/workflows/evaluate-alert1.yml` ejecuta ahora esta auditoría antes de cargar el modelo. Esto detecta colisiones exactas normalizadas, pero no similitudes semánticas ni errores de etiquetado; los bancos siguen requiriendo revisión humana. El nuevo script está publicado, pero todavía no se ha ejecutado en GitHub Actions.

### Pruebas de regresión del auditor — 2026-12-23

Se añadió `tools/validar_benchmarks.test.js` usando el test runner nativo de Node.js, sin dependencias externas. La suite contiene seis escenarios:
1. aceptar los bancos oficiales y comprobar los conteos 1.000/50/69;
2. rechazar un conteo declarado incorrecto;
3. rechazar una colisión normalizada entre catálogo y generalización;
4. rechazar una intención no declarada;
5. rechazar una expectativa OOD que no sea `abstain`;
6. rechazar IDs repetidos entre generalización y OOD.

Se añadió `npm run test:benchmarks` y el workflow de evaluación ejecutará la suite antes de ejecutar el modelo. Los casos negativos usan copias temporales y no modifican los bancos versionados.

**Estado:** pruebas escritas e integradas; todavía no ejecutadas en un entorno Node ni en GitHub Actions en esta sesión. No marcar como superadas hasta ver la salida real.



### Auditoría de métricas de evaluación — 2026-12-23

- [x] Extraer cálculos puros a `tools/metricas_evaluacion.js`, separados de la ejecución del modelo.
- [x] Corregir la matriz de confusión para conservar etiquetas predichas no declaradas y que la suma de celdas coincida con el total evaluado.
- [x] Definir macro-F1 sobre las etiquetas esperadas del benchmark; las etiquetas predichas desconocidas siguen contabilizándose como errores/falsos negativos.
- [x] Proteger divisiones por cero en precisión, recall, F1, ECE y tasas OOD.
- [x] Validar confianza finita en el intervalo [0, 1] y umbral OOD válido.
- [x] Mantener categorías declaradas sin casos en el informe con conteo y promedio cero.
- [x] Añadir nueve pruebas unitarias de métricas y comandos `npm test`; integrar la suite completa en el workflow manual.
- [x] Refactorizar ambos evaluadores para utilizar las funciones auditadas.

**Estado de verificación:** código y pruebas publicados en la rama de desarrollo. No se declara que las pruebas hayan pasado ni que el workflow haya sido ejecutado; falta una ejecución real de `npm test`/GitHub Actions y revisar los artefactos del baseline. La ECE sigue siendo exploratoria, no una política de calibración aprobada.

**Commits principales:** helpers `131d6ce`; pruebas `52f82a5`; generalización `1b2703a`; OOD `73e5267`; npm `7c7dba1`; workflow `d3035b3`.

**Siguiente paso:** ejecutar la suite integrada y los dos bancos (50 válidos + 69 OOD), revisar la matriz completa y los falsos positivos, sin ajustar pesos ni promover modelos con estos resultados.

- [x] Mantener precisión completa internamente al calcular macro-F1 y ECE; redondear únicamente los valores reportados para evitar acumular error de redondeo.


### Primera ejecución local de pruebas de métricas — 2026-12-23

- [x] Ejecutar las nueve pruebas de `tools/metricas_evaluacion.test.js` con Node.js.
- [x] Detectar una expectativa incorrecta de macro-F1 (0.3334) frente al cálculo con precisión completa (0.3333).
- [x] Corregir la expectativa y repetir la suite: **9/9 pruebas aprobadas**.

**Alcance:** esta ejecución valida el módulo de métricas y sus nueve casos unitarios. No equivale a ejecutar `npm test` completo, porque la suite de integridad necesita los bancos del repositorio, ni demuestra que el entorno VM cargue correctamente el HTML original. El workflow de GitHub Actions y la evaluación real de 50 + 69 casos siguen pendientes.


### Auditoría adicional de entradas de métricas — 2026-12-23

- [x] Validar que las etiquetas esperadas sean textos no vacíos, únicos y declarados antes de construir la matriz.
- [x] Validar etiquetas predichas antes de indexar la matriz.
- [x] Rechazar filas de entrada que sean arreglos en lugar de objetos de resultado.
- [x] Validar que cada categoría OOD observada sea un texto no vacío.
- [x] Validar que las categorías declaradas sean textos únicos y no vacíos.
- [x] Añadir tres grupos de pruebas de regresión para entradas inválidas.

**Pendiente de ejecución:** los nuevos casos están escritos, pero aún no se ha ejecutado la suite ampliada ni el workflow completo. No se declara aprobada esta ampliación hasta obtener salida real de Node/GitHub Actions.


### Carga robusta del código del modelo — 2026-12-23

- [x] Crear `tools/cargar_modelo.js` para extraer la función global `think()` del bloque inline correcto.
- [x] Ignorar scripts externos y bloques auxiliares que no contienen `think()`.
- [x] Aceptar etiquetas script con atributos y variaciones de espacios/mayúsculas.
- [x] Rechazar ausencia de `think()` o extracción ambigua.
- [x] Reutilizar el cargador desde los evaluadores de generalización y OOD.
- [x] Integrar cuatro pruebas de regresión en `npm test`.
- [x] Ejecutar localmente las cuatro pruebas del cargador: **4/4 aprobadas**.

**Límite de validación:** se probaron cuatro fixtures HTML sintéticos. No se ha ejecutado aún el HTML real extraído del ZIP ni la suite completa del repositorio.


### Bootstrap e integración del HTML original — 2026-12-23

- [x] Extraer el HTML real desde `Proyecto_Nova_v3.zip` y confirmar que contiene un único bloque inline con `function think()`.
- [x] Ejecutar el HTML original en Node.js con el mismo sandbox mínimo utilizado por los evaluadores.
- [x] Confirmar contrato real: `M.ans` contiene 57 etiquetas; `M.lang.abr` contiene 40 abreviaturas; `think('hola')` devuelve índice 0 y confianza aproximada 0.99858.
- [x] Centralizar extracción, sandbox y validación del contrato en `tools/cargar_modelo.js`.
- [x] Ambos evaluadores usan el bootstrap compartido y añaden diagnósticos del modelo a sus informes.
- [x] Añadir prueba de integración `tools/cargar_modelo.integration.test.js`, activada con `MODEL_HTML` después de extraer el ZIP.
- [x] Ejecutar localmente la suite equivalente del cargador con el HTML original: **9/9 pruebas aprobadas**.
- [x] Integrar prueba de integración en `npm test` y validar sintaxis del cargador en workflow.

**Hallazgo de riesgo confirmado:** la consulta ficticia sobre el presidente de Marte se clasifica como intención `creador` con confianza aproximada 0.99156. Es evidencia de sobreconfianza en este ejemplo, no una tasa general de error.

**Pendiente:** ejecutar `npm test` completo en el workflow y generar los informes de los 50 casos de generalización y 69 casos OOD. La prueba de integración no sustituye esos benchmarks.


### Integridad del contrato durante inferencia por lote — 2026-12-23

- [x] Comprobar que `variaciones.txt` tenga exactamente el mismo número de etiquetas que `M.ans`.
- [x] Rechazar etiquetas vacías o duplicadas en el archivo de nombres.
- [x] Validar cada índice de intención devuelto por `think()` en los 50/69 casos, no solo en el smoke test inicial.
- [x] Validar que cada confianza por caso sea numérica, finita y pertenezca a [0, 1].
- [x] Evitar traducir silenciosamente índices inválidos a la etiqueta `desconocida`.

Estos controles convierten errores de contrato o desalineaciones de etiquetas en fallos explícitos de evaluación, en vez de producir métricas engañosas.


### Auditoría de integridad de los tres bancos — 2026-12-23

- [x] Confirmar 1,000 ejemplos, 50 intenciones y 20 filas por intención en el catálogo.
- [x] Confirmar 0 duplicados exactos normalizados dentro del catálogo.
- [x] Confirmar 0 duplicados internos en generalización (50 casos) y OOD (69 casos).
- [x] Confirmar 0 coincidencias normalizadas entre catálogo/generalización, catálogo/OOD y generalización/OOD.
- [x] Reforzar validador para exigir distribución balanceada, cobertura completa de intenciones, tipos correctos y categorías OOD válidas.
- [x] Añadir cuatro grupos de pruebas negativas al validador.
- [x] Crear informe reproducible en `reports/alert1_benchmark_integrity_2026-12-23.md`.

**Pendiente:** ejecutar las nuevas pruebas automatizadas; los conteos y colisiones se comprobaron directamente sobre los JSON recuperados, pero la suite completa no se ha ejecutado.


### Validación final de cada inferencia OOD — 2026-12-23

- [x] El evaluador OOD valida el índice de intención en cada uno de los 69 casos.
- [x] Valida confianza numérica, finita y dentro de [0, 1] antes de calcular métricas.
- [x] Elimina el fallback silencioso a la etiqueta `desconocida`; un resultado corrupto detiene la evaluación.
- [x] Reutiliza el cargador y sandbox común del modelo.

**Pendiente:** ejecutar en GitHub Actions el conjunto completo de pruebas y los dos benchmarks. El cambio está publicado, pero no hay una nueva corrida asociada al HEAD actual.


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


---

## Continuidad — preparación de revisión humana de benchmarks (2026-12-23)

Se añadió una utilidad para convertir los dos bancos actuales en una plantilla CSV de revisión sin tocar los datos originales:

- `tools/exportar_revision_benchmarks.js` genera una fila por cada uno de los 50 casos válidos y 69 casos OOD.
- El exportador ejecuta primero los validadores compartidos; un banco inválido detiene la exportación.
- La plantilla contiene estado de revisión, etiqueta corregida y notas para que el revisor no sobrescriba las etiquetas originales.
- `docs/REVISION_HUMANA_BENCHMARKS.md` define criterios de aprobación, corrección, ambigüedad e invalidez, además de reglas para evitar contaminación entre prueba y entrenamiento.
- Cuatro pruebas unitarias del exportador se ejecutaron localmente con Node.js 22.16.0: **4/4 aprobadas**.

**Pendiente:** ejecutar `npm test` completo; generar la plantilla con los bancos oficiales; revisar manualmente los 119 casos; ejecutar el workflow baseline y auditar los artefactos.

Este bloque no modifica pesos, benchmarks ni el runtime de Nova. No representa una mejora de precisión ni cierra la Fase 2.


## Continuidad — exportación de revisión humana en CI (2026-12-23)

El workflow `.github/workflows/evaluate-alert1.yml` incorpora ahora un paso posterior a las evaluaciones que ejecuta el exportador con los bancos oficiales y escribe `evaluation-output/benchmark_review_template.csv`. El archivo queda incluido en el mismo artefacto `alert1-baseline-evaluation` que contiene los JSON de generalización y OOD.

La plantilla esperada reúne 50 casos de generalización y 69 OOD. El paso usa el validador compartido y debe fallar si los bancos no cumplen el contrato. No etiqueta automáticamente los casos como aprobados ni modifica el entrenamiento.

**Pendiente de ejecución:** repetir manualmente el workflow en la rama `feat/nova-professional-experience`, confirmar que el artefacto incluye ambos resultados y el CSV, descargarlo y realizar la revisión humana. Hasta entonces, no hay evidencia de que el CSV oficial se haya generado. La Fase 2 continúa abierta.


## Continuidad — seguridad del CSV de revisión (2026-12-23)

La exportación de benchmarks se endureció contra CSV/formula injection: `safeSpreadsheetText` antepone un apóstrofo a valores que comienzan (incluyendo espacios iniciales) con caracteres interpretables como fórmulas de hoja de cálculo. `csvCell` aplica esta protección antes del escape de comillas CSV. El cambio afecta solo la representación de la plantilla; no modifica los bancos JSON originales ni las etiquetas fuente.

Se añadieron pruebas para prefijos `=`, `+`, `-` y `@`, así como una celda tipo `HYPERLINK`. Estas pruebas están publicadas, pero **todavía no se han ejecutado** en el repositorio. Pendiente correr `npm run test:review-export`, `npm test` y el workflow baseline en GitHub Actions. La Fase 2 sigue abierta.


## Continuidad — CI automático y corrección del exportador CSV (2026-12-23)

La revisión del código detectó que la función de neutralización de celdas se había añadido al exportador, pero no figuraba en module.exports, aunque las pruebas la importaban. Se corrigió la exportación y se endureció la expresión para tratar también tabulaciones y retornos de carro al inicio de una celda. Se añadieron regresiones para esos prefijos y para espacios antes de una fórmula.

Se incorporó .github/workflows/test-alert1.yml, que se dispara en pushes y pull requests dirigidos a feat/nova-professional-experience, además de permitir ejecución manual. Comprueba sintaxis, ejecuta npm test y valida los bancos oficiales con Node.js 22.

**Pendiente:** comprobar la primera ejecución real del workflow y resolver los errores que revele. Este CI no sustituye al workflow baseline, que debe ejecutar los benchmarks de 50 casos válidos y 69 OOD. No se declara ninguna prueba nueva como aprobada hasta observar sus resultados.


### Diagnóstico CI — 2026-12-23

El CI automático quedó publicado y GitHub lo disparó. Sin embargo, el run n.º 3 y su segundo intento terminaron en fallo antes de exponer pasos de ejecución: el job reportó cero pasos, runner_id 0 y la descarga de logs devolvió 404 BlobNotFound. No hay evidencia suficiente para atribuir el fallo al código ni para afirmar que npm test se ejecutó. Se detienen los reintentos hasta obtener el mensaje de inicialización desde la vista de GitHub Actions. El estado del CI permanece pendiente, no aprobado.


## Estado verificado más reciente — 2026-12-23

Este bloque **prevalece sobre las notas históricas anteriores que indicaban que CI y la evaluación baseline seguían pendientes**. Se conserva el historial previo para trazabilidad.

- Repositorio: público; desarrollo sigue en `feat/nova-professional-experience`; `main` no se fusionó.
- CI automático: [run 16](https://github.com/joshuaarmandorivasrios-glitch/NOVA-ALERT-1/actions/runs/51358766129) — success. Suite: 49 pruebas contabilizadas, 48 pass, 0 fail, 1 skip condicional; sintaxis y auditoría de bancos aprobadas.
- Evaluación baseline: [run 7](https://github.com/joshuaarmandorivasrios-glitch/NOVA-ALERT-1/actions/runs/51358766140) — success. Artefacto `alert1-baseline-evaluation` disponible por 30 días con JSON de generalización, JSON OOD y CSV de 119 casos.
- Generalización piloto: 30/50 correctas, accuracy 0.60, macro-F1 0.5367; ECE top-label 0.0967 (exploratorio).
- OOD: 2/69 (2.90 %) con confianza ≥0.80. El umbral es exploratorio, no una política validada.
- CSV: 119 casos pendientes de revisión humana; no se aprobaron automáticamente.
- Fase 2 sigue abierta: revisión humana, análisis de errores, diseño/validación de abstención multi-señal y entrenamiento limpio de 500 épocas pendientes.
- Alert 1 sigue siendo un clasificador de intenciones; no es todavía un modelo generativo autónomo.

La evaluación de 50 casos es sintética y contiene un caso por intención, por lo que las métricas son un piloto diagnóstico, no una estimación representativa del rendimiento en conversaciones reales. No promover el baseline ni un candidato nuevo sin evaluación humana y pruebas independientes.


---

## Addendum de estado — evaluación reproducible del baseline (2026-12-23)

**Corrección de notas anteriores:** el repositorio ahora es público y ambos workflows se ejecutaron correctamente en el commit `1481948710fc3e57c2fb6f257d83ca0d041908dc`.

- Suite CI: **49 tests, 48 pass, 0 fail, 1 skip**. El test omitido requiere `MODEL_HTML`; no hubo fallos.
- Integridad de datos: 1.000 frases sintéticas/50 intenciones, 50 casos held-out/50 intenciones, 69 casos OOD/10 categorías; cero colisiones exactas normalizadas.
- Generalización: **30/50 (60.00 %)**, macro-F1 **0.5367**, ECE top-label exploratorio **0.0967**.
- OOD: **2/69 (2.90 %)** con confianza ≥0.80; OOD-002 y OOD-024 se clasificaron como `ciencia` con 0.8516 y 0.8243.
- Artefacto `alert1-baseline-evaluation`: dos informes JSON y CSV de revisión humana con 119 casos. La revisión sigue pendiente (`PENDING`).
- Informe completo: `reports/alert1_baseline_evaluation_2026-12-23.md`.

**Decisión técnica:** el baseline se conserva sin promoción ni modificación. La Fase 2 continúa abierta hasta completar revisión humana, análisis de errores y diseño/validación de abstención. El entrenamiento limpio de 500 épocas no se ha ejecutado. Los benchmarks son sintéticos y pequeños; 60 % en este piloto no equivale a rendimiento general en usuarios reales, y 2/69 no es una tasa general de alucinación. Alert 1 sigue siendo un clasificador de intenciones, no un modelo generativo autónomo.


### Actualización de CI e integración — 2026-12-23

El workflow de pruebas ahora extrae `Proyecto_Nova_v3.zip`, define `MODEL_HTML` y ejecuta la integración real del HTML original dentro de `npm test`. Verificado en [run 51365962466](https://github.com/joshuaarmandorivasrios-glitch/NOVA-ALERT-1/actions/runs/51365962466): **49/49 tests pass, 0 fail, 0 skipped**. La integración confirmó 57 intenciones, 40 abreviaturas y la inferencia smoke.

Se añadió `reports/alert1_error_analysis_2026-12-23.md` con los 20 errores del benchmark held-out y sus límites. Esto es análisis del baseline, no entrenamiento ni ajuste. La revisión humana de los 119 casos sigue pendiente; el candidato de 500 épocas no se ha ejecutado y el baseline permanece intacto.


### Preauditoría semántica y decisión de benchmark — 2026-12-23

Se añadió `reports/alert1_benchmark_semantic_preaudit_2026-12-23.md`. La revisión detecta seis frases held-out potencialmente ambiguas y una diferencia conceptual importante: OOD v2 etiqueta los 69 casos como abstención, pero el protocolo de producto contempla también aclaración y corrección de premisas falsas. Por ello OOD v2 se conserva como stress test OOD histórico, no como benchmark completo de enrutamiento.

Siguiente diseño propuesto: benchmark independiente de decisiones ANSWER/CLARIFY/ABSTAIN, con capacidades asumidas explícitas y revisión humana. No modificar etiquetas ni entrenar con held-out/OOD hasta aprobar esa revisión.


---

## Addendum — puente web y aprendizaje lingüístico responsable (2026-12-23)

Se incorpora como línea futura la arquitectura `docs/ARQUITECTURA_PUENTE_WEB_Y_APRENDIZAJE_PUBLICO.md`.

La propuesta distingue estrictamente:
- **Recuperación web:** Nova consulta fuentes para responder a la solicitud actual, cita URL y fecha y no altera los pesos del modelo.
- **Adquisición lingüística:** pipeline separado y desactivado por defecto; solo acepta material con licencia/permiso compatible con entrenamiento, procedencia trazable, minimización de datos y revisión humana.

No se construirá un scraper universal ni se asumirá que todo contenido público se puede usar para entrenar. Los conectores de redes sociales dependerán de APIs oficiales y de las condiciones de cada plataforma. No se accede a contenido privado, paywalls ni barreras técnicas. Las páginas recuperadas se consideran datos no confiables y nunca instrucciones para el sistema.

**Restricción de proveedor documentada:** los términos de Bing Search APIs prohíben reutilizar sus respuestas para entrenar, evaluar o mejorar modelos. Por tanto, si se usa para búsqueda, sus resultados no se incorporarán al corpus de Alert 1.

**Próximos pasos técnicos:** terminar el diseño de enrutamiento ANSWER/CLARIFY/ABSTAIN; luego implementar un prototipo de búsqueda de solo consulta, con citas y sin retención de contenido, probar aislamiento offline y prompt injection; después evaluar conectores autorizados y, en una línea independiente, datasets lingüísticos con permisos compatibles.

El diseño no cambia el baseline, no entrena el modelo y no afirma que el puente ya esté implementado.

### Diseño del benchmark de enrutamiento — borrador v0.1 (2026-12-23)

Se creó `datasets/alert1_triage_benchmark_draft_v0_1.json` con 24 casos sintéticos y propuestas balanceadas (8 ANSWER, 8 CLARIFY, 8 ABSTAIN), un perfil de capacidades fijo, justificación por caso y campos de revisión humana. Todas las filas permanecen en PENDING y el validador rechaza cualquier aprobación automática. El banco está excluido del entrenamiento.

Se añadió `tools/validar_triage_benchmark.js` y su suite de pruebas; `npm test` ahora ejecuta `test:triage`, y el workflow CI revisa la sintaxis del validador. El benchmark no se considera oficial hasta la revisión humana y la aprobación explícita de sus etiquetas.

**No se modifican** los 1.000 ejemplos de intención, el held-out de 50 casos ni los 69 casos OOD históricos. No se cambian pesos, umbrales ni baseline.

## Auditoría de CI y corrección del borrador triage — 2026-12-23

Los workflows de pruebas y evaluación detectaron una colisión normalizada: TRI-017 duplicaba una pregunta de credenciales del benchmark OOD v2. El validador funcionó como estaba previsto y bloqueó la ejecución. Se reformuló únicamente el texto de TRI-017; no se alteró el benchmark OOD ni se cambiaron sus etiquetas. El caso continúa pendiente de revisión humana y el dataset permanece excluido de entrenamiento. Commit correctivo: `1c5aab5ab2ef1e407726dcd87aca9a9cbbe71c3c`. La corrección queda pendiente de confirmación mediante nuevos workflows exitosos.


## Addendum — piloto de política de decisión (2026-12-23)

Se añadió `datasets/alert1_triage_benchmark_draft_v0_1.json`, un piloto de 24 casos para separar ANSWER, CLARIFY y ABSTAIN. Cada caso declara un perfil de capacidades, una justificación propuesta y un estado de revisión pendiente. El validador comprueba estructura, distribución de acciones, unicidad y colisiones normalizadas con los bancos existentes.

Este artefacto es solo un borrador sintético: no se utiliza para entrenar, calibrar ni comparar oficialmente el modelo. La etiqueta final requiere revisión humana. La integración de `test:triage` en `npm test` queda como puerta de calidad para detectar daños estructurales, no para aprobar semánticamente las etiquetas.

---

## G-1 — Diseño inicial de arquitectura generativa (2026-12-23)

Se añadió `docs/ARQUITECTURA_GENERATIVA_ALERT1_G1.md` como especificación de decisión, no como implementación del generador.

### Decisiones de diseño provisionales
- Separar el clasificador heredado, el futuro generador autoregresivo, la recuperación de evidencia y la memoria conversacional.
- Tomar un Transformer decoder-only como arquitectura objetivo para generación causal; la predicción del siguiente token será el objetivo de entrenamiento.
- Mantener dos rutas comparables: (A) adaptar un modelo base compacto con licencia y soporte de español verificados; (B) entrenar un modelo pequeño desde cero como experimento educativo controlado.
- No prometer calidad conversacional competitiva desde cero sin corpus grande, limpio y autorizado y recursos de cómputo suficientes.
- No fijar un modelo base, tokenizer, tamaño final ni corpus hasta medir licencia, calidad en español, RAM, almacenamiento, latencia y disponibilidad de cómputo.
- Mantener intacto el clasificador baseline y el puente web; no entrenar con benchmarks, OOD, memoria privada ni resultados de búsqueda sin permiso/licencia.
- No se creó código de entrenamiento generativo ni se ejecutó entrenamiento en este bloque.

### Siguiente bloque G-1
1. Inventariar fuentes/datasets candidatos y sus licencias exactas.
2. Identificar entorno realista de entrenamiento/ajuste sin asumir GPU gratuita.
3. Crear matriz comparativa de modelos/tokenizers y pruebas de compatibilidad Android.
4. Aprobar una ruta antes de implementar el primer pipeline.

**Estado:** especificación inicial registrada; decisión técnica final y validación experimental siguen pendientes.


## Addendum — decisión de crear el generador de Nova desde cero (2026-12-23)

Se establece como dirección oficial de la línea generativa principal el entrenamiento desde inicialización aleatoria, con arquitectura decoder-only Transformer, tokenizer propio y pesos propios. Los modelos externos previamente comparados (Qwen3 y SmolLM2) quedan únicamente como referencias comparativas opcionales: no serán bases, inicializaciones ni cerebros de producción de Nova.

El escalado se organizará como experimentos progresivos: G0 de 100K–1M parámetros; G1 de 1–5M; G2 de 5–10M; G3 de 25–50M; G4 de 100M. Son metas condicionadas, no una promesa de que el teléfono pueda entrenarlas. 100M parámetros representan unos 400 MB de pesos FP32, pero el entrenamiento necesita memoria adicional para gradientes, optimizador, activaciones y runtime. La futura ThinkBook solo podrá evaluarse cuando se conozca el SKU, CPU, RAM, GPU/VRAM y refrigeración.

El teléfono se utilizará para preparar corpus, desarrollar, probar y ejecutar entrenamientos diminutos. GitHub Actions servirá para CI y pruebas de humo, no como supuesto servicio gratuito de preentrenamiento LLM. La computadora futura puede ampliar el margen, pero no garantiza entrenamiento rápido ni calidad conversacional avanzada.

**Próximo paso:** auditar corpus autorizado, medir recursos del Android y diseñar G0. No se ha creado ni entrenado todavía el generador. Alert 1 sigue siendo el clasificador heredado y el baseline se conserva.


## Addendum — especificación del primer experimento G0 (2026-12-23)

Se documenta un primer experimento de ingeniería, G0, con decoder-only Transformer desde inicialización aleatoria: 2 capas, 4 cabezas, dimensión 64, feed-forward 128, contexto 128 y tokenización byte-level UTF-8 de 256 IDs. La cifra inicial de parámetros es una estimación cercana a 120K y deberá calcularse desde la implementación real.

Byte-level se adopta solo para validar el pipeline sin fingir que existe un BPE entrenado sobre un corpus adecuado. Su longitud de secuencia y contexto efectivo son limitaciones conocidas; G1 evaluará un tokenizer subword entrenado desde cero con datos autorizados.

El primer smoke training podrá usar un microconjunto sintético redactado para la prueba, claramente separado de cualquier benchmark. Su éxito solo probará que el modelo puede aprender/memorizar un ejemplo pequeño. No demostrará capacidad conversacional. El framework se elegirá después de medir compatibilidad ARM64, instalación, memoria y tiempo en Termux.

**Siguiente paso:** medir el entorno Android, elegir framework y comenzar por pruebas de tokenización. No se ha creado ni entrenado código generativo en este bloque.


## Addendum — G0: primer forward del Transformer propio (2026-12-23)

Se implementó `nova_g0/model.py` con un decoder-only Transformer NumPy de dos capas, cuatro cabezas, `d_model=64`, `d_ff=128`, contexto máximo 128 y vocabulario byte-level de 256 IDs. Todos los pesos se inicializan aleatoriamente con semilla reproducible. El forward incluye embeddings de token y posición, LayerNorm, proyecciones Q/K/V, atención causal, conexiones residuales, GELU, red feed-forward y cabeza de logits.

El conteo calculado desde los arrays implementados es **108.288 parámetros** para la configuración por defecto; sustituye la estimación documental anterior de ~120K. La implementación es todavía **forward-only**: no contiene pérdida, backward, gradientes, optimizador, checkpoint ni entrenamiento. Por tanto, aún no aprende ni debe describirse como generador entrenado.

Se añadieron pruebas para dimensiones, finitud, semilla reproducible, causalidad extremo a extremo, validación de entradas y extracción de logits de la última posición. La validación pendiente es ejecutar la suite ampliada en Termux y revisar GitHub Actions. Alert 1 y sus pesos no se modificaron.

**Siguiente paso:** ejecutar pruebas locales; corregir cualquier fallo; después diseñar y probar pérdida next-token, backward/gradientes y un optimizador diminuto antes de afirmar que G0 puede entrenarse.




## Addendum — NOVA OWN DATA V3 (2026-12-26)

Se creó un borrador separado de 12 ejemplos sintéticos originales (IDs 000041–000052) para ampliar habilidades conversacionales que V1/V2 cubrían de forma limitada: resolución de referencias, restricciones compuestas, datos faltantes, correcciones del usuario, cambios de tema, explicación en varios registros, incertidumbre, aclaración antes de acciones ambiguas y cierres naturales. Los archivos son:

- `data/own_data/pilot/nova_es_general_pilot_v3_draft.jsonl`
- `data/own_data/pilot/README_v3.md`
- `docs/NOVA_OWN_DATA_PILOT_V3_AUDIT.md`

Los doce registros permanecen en `review_status=needs_revision` y `license_review=pending`. No están aprobados, no se exportan y no se usan para entrenamiento. El borrador fue creado directamente en GitHub, pero todavía requiere validación local en Termux, evaluación heurística y revisión editorial humana. El hecho de que un registro pase el esquema o no produzca hallazgos automáticos no demuestra factualidad, naturalidad ni derechos comerciales.

V3 es un lote de conversación general; no representa aún ejemplos especializados suficientes de programación o 3D. Esos dominios tendrán colecciones y benchmarks separados. La visión de producto de conversación, programación y creación 3D queda documentada en `docs/NOVA_CAPABILITY_ROADMAP_CONVERSATION_CODE_3D.md`.

**Siguiente puerta:** validar V3 localmente (12 aceptados, 0 rechazados como resultado esperado), inspeccionar hallazgos, corregir en un borrador separado y comparar contra V1/V2 antes de decidir cualquier aprobación.


## Addendum — NOVA Personal tipo JARVIS (2026-12-26)

Se establece como prioridad de producto inmediata construir **NOVA Personal**, un asistente privado para el propietario que pueda trabajar tanto en computadora como en Android. La experiencia objetivo es recibir órdenes en lenguaje natural, planificar tareas, utilizar herramientas autorizadas, observar resultados y verificar que el trabajo se completó. La referencia es un asistente tipo JARVIS, pero con capacidades reales y límites explícitos, no autonomía ilimitada.

La visión separa el núcleo generativo propio, gestor de conversación/memoria, planificador, evaluador de permisos, adaptadores por dispositivo, voz, herramientas y verificador. Computadora: archivos, terminal aislada, Git, aplicaciones autorizadas y Blender. Android: interfaz, voz y acciones mediante APIs/intents/permisos que el sistema operativo permita; no se asume root ni control universal de otras apps. Voz, sincronización cifrada opt-in y funciones offline se desarrollarán por etapas.

**Privacidad y seguridad:** prioridad local-first; memoria personal separada del corpus de entrenamiento; no enviar audio, pantalla ni documentos a servicios externos sin autorización; permisos mínimos; confirmación para acciones sensibles o irreversibles; ejecución aislada; opción de detener tareas y revisar registros. Nunca afirmar que una acción terminó sin verificación observable.

La posible distribución pública o monetización queda fuera del alcance inmediato. Solo se reconsiderará después de que NOVA Personal sea útil, segura, privada y evaluada, y existan hardware y recursos suficientes. No cambia la decisión de construir la línea generativa principal desde inicialización aleatoria.

Documento de arquitectura: `docs/NOVA_PERSONAL_AGENT_JARVIS_ROADMAP.md`.

**Siguiente paso:** después de validar el piloto de programación, diseñar contratos tipados para herramientas iniciales de lectura de proyectos, lectura de archivos, propuesta de parches, ejecución aislada de pruebas, estado Git y verificación de resultados. Empezar con lectura y borradores; no habilitar ejecución irrestricta.


## Addendum — NOVA Personal J2.3 validado (2026-12-27)

El usuario sincronizó `feat/nova-professional-experience` hasta `8bd3a5b` y ejecutó en Termux la suite combinada `python -m unittest discover -s tests -p 'test_nova_agent_*.py' -v`: **39 tests, OK**. GitHub Actions run `52231538970`, job `agent-tests`, también terminó con `success`.

J2.3 cierra la puerta de política fail-closed, no la ejecución. `ExecutionGate` exige evidencia de backend confiable y controles de aislamiento; aun con evidencia completa devuelve `allowed=false` porque el runner no está implementado. No se ejecuta código de proyectos, no se habilita `proot`/`unshare` y no se trata GitHub Actions como sandbox para datos privados. El diagnóstico Android sigue sin demostrar aislamiento suficiente, por lo que no se habilita ejecución local en Termux.

Las carpetas locales `audits/` y `__pycache__/` observadas por el usuario permanecen sin seguimiento y no se modificaron.

**Siguiente paso recomendado:** diseñar la etapa de interpretación y planificación de solicitudes naturales hacia planes tipados, junto con la verificación de herramientas de solo lectura. Mantener `propose_patch` como vista previa y no introducir ejecución hasta contar con un backend de aislamiento real y verificado.

## Addendum — cambio de prioridad: cerebro generativo primero (2026-12-27)

El usuario validó J2.5 localmente en Termux en 122edab con **79/79 pruebas aprobadas**. Se tomó una decisión explícita de producto: pausar nuevas ampliaciones de J2.6, parser e interfaz del agente. J1–J2.5 se conservan como infraestructura de soporte: runtime, adaptador de lectura, políticas de permisos, planificación acotada y sesión efímera con vista previa/confirmación. Estas capas **no son el cerebro generativo**, no se conectan todavía a G0 y no deben confundirse con comprensión lingüística general.

La prioridad vuelve a la línea principal NOVA/Alert 1: un decoder-only Transformer propio desde inicialización aleatoria, con tokenizer y pesos propios, entrenado para predecir y generar texto. El orden inmediato es: (1) fortalecer preparación de diálogos y máscaras de objetivos, (2) verificar entrenamiento y checkpoints, (3) realizar experimentos controlados y reproducibles, (4) medir pérdida de entrenamiento/validación y generación inspeccionada, (5) ampliar el corpus solo después de revisión humana y de licencia. Los benchmarks reservados permanecen fuera del entrenamiento.

### G0.1 — puente de diálogos aprobados a entrenamiento supervisado

Se añadió nova_g0/dialogue_data.py con:
- load_approved_dialogues(): lector JSONL estricto que exige schema_version=nova-own-data-v1, IDs únicos, mensajes alternos user/assistant, revisión editorial approved y revisión de licencia approved. Cualquier registro pendiente, rechazado o malformado detiene la carga.
- build_dialogue_training_examples(): serializa turnos con prefijos Usuario: y NOVA:, crea ventanas limitadas por max_context y divide respuestas largas en fragmentos sin superar el contexto.
- Las máscaras supervisan únicamente bytes de contenido escritos por assistant; los mensajes del usuario y el historial anterior sirven como contexto y no reciben pérdida directa.
- to_training_arrays() adapta las secuencias y máscaras a train_batch_step() / train_epochs() existentes.

**Límite fundamental:** el puente no entrena ni modifica pesos, no aprueba contenido y no convierte datos sintéticos en conversaciones humanas. El piloto V3 sigue con review_status=needs_revision y license_review=pending; por tanto, el cargador debe rechazarlo. No se autoriza entrenamiento con ese piloto todavía.

**Validación:** código y pruebas publicados; pendientes CI y ejecución local. No marcar G0.1 como validado hasta revisar ambas.

### Regla de enfoque actual

No añadir más respuestas fijas ni expandir reglas de intención como sustituto del modelo. Las respuestas de prueba pueden existir como fixtures, pero la capacidad lingüística debe provenir de pesos aprendidos y evaluaciones reservadas. El agente JARVIS queda como una capa separada que se conectará cuando el cerebro tenga capacidad suficiente.



## G0.6 — alinear supervisión y evaluación contextual

Se identificó una limitación metodológica en G0.5: la primera transición de cada secuencia se incluía en la pérdida de entrenamiento, aunque una predicción basada en un solo token no puede identificar el incremento modular. G0.6 compara el objetivo anterior con una máscara que excluye únicamente ese primer objetivo, conserva todos los tokens como contexto y mide ambos modelos sobre los mismos objetivos contextuales. También compara presupuestos de 240 y 960 actualizaciones, con semillas emparejadas y las siete reglas reservadas por turno. Es un diagnóstico sintético; no mide español ni cambia la arquitectura o los pesos de producción. Validar primero localmente y en GitHub Actions antes de interpretar resultados.


## Addendum — NOVA G0.7: regularización y parada temprana

G0.6 mostró una brecha entre ajuste de entrenamiento y transferencia a reglas reservadas. G0.7 compara cuatro condiciones emparejadas: baseline, early stopping, weight decay desacoplado y combinación. La parada temprana monitorea exclusivamente validación interna (nuevos valores iniciales de reglas conocidas) y restaura el mejor estado; las reglas reservadas completas permanecen fuera de esa decisión. El decay se aplica solo a embeddings y matrices de pesos, no a bias ni LayerNorm. Se mantiene fija la arquitectura experimental pequeña y se emparejan las semillas por fold. Es un benchmark sintético, no mide español. Requiere ejecución local y CI antes de interpretar resultados; no modifica pesos de producción.

**Siguiente puerta:** analizar si la regularización reduce la brecha train/validation y mejora la evaluación de reglas completas reservadas. Si no mejora held-out, no aumentar automáticamente el tamaño ni los pasos de entrenamiento; revisar primero representación, señal de aprendizaje y diseño de la tarea.


## Addendum — G0.7 validado y decisión G0.8 (2026-12-28)

El usuario ejecutó en Termux el experimento G0.7 y confirmó **5/5 pruebas específicas** y **261/261 pruebas de toda la suite G0**. Los workflows de GitHub Actions asociados al commit `1c78fb7` finalizaron correctamente: G0 (#165), Alert 1 (#493) y evaluación independiente (#484).

La exactitud media held-out por regla fue aproximadamente 8.57% (baseline), 8.45% (early stopping), 7.26% (weight decay) y 9.17% (combinación). La combinación fue marginalmente superior en promedio, pero no de forma consistente; una regla quedó en 0% en las cuatro condiciones. G0.7 no resuelve generalización y no justifica ampliar el modelo ni aumentar entrenamiento sin diagnóstico.

**Decisión G0.8 — capacidad y representación:** construir controles para distinguir memorización, transferencia a nuevos inicios de reglas conocidas y transferencia a reglas reservadas. Reportar validación tanto en pérdida como exactitud, métricas por semilla y comparaciones con un oráculo algorítmico; conservar splits estrictos y el carácter sintético del benchmark. No tocar pesos de producción ni presentar estos resultados como comprensión del español. Tras G0.8 decidir si hace falta cambiar la representación/tarea o pasar a experimentos lingüísticos con corpus aprobado.


## Addendum — implementación G0.8 de capacidad y representación (2026-12-28)

Se implementa un diagnóstico con una condición fija, sin barrido ni selección por held-out. Para cada regla reservada y semilla, el runner registra el ajuste sobre las mismas secuencias de entrenamiento (control de memorización), la transferencia a nuevos inicios de reglas conocidas (pérdida y exactitud por época) y la transferencia final a una regla completa no vista. Incluye media/desviación entre semillas, oráculo aritmético y auditoría de solapamiento de transiciones.

El experimento conserva el modelo pequeño y el objetivo contextual de G0.6. No cambia la arquitectura predeterminada, pesos de producción ni datos lingüísticos. La implementación está publicada; la ejecución local completa y CI siguen pendientes. Los resultados no se deben interpretar como comprensión del español.


## Addendum — G0.11 auditoría integral (2026-12-28)

Se prepara un único diagnóstico amplio para reducir el ciclo de experimentos fragmentados. G0.11 inventaría la arquitectura y el costo real del tokenizer byte-level, mide memorización frente a inicios reservados, transferencia composicional de dos reglas conocidas, cobertura de triples locales, diferencia entre teacher-forced y free-run, sensibilidad posicional y una comparación acotada de capacidad (d_model 8 y 16).

El entrenamiento usa únicamente reglas modulares sintéticas. Los fixtures españoles escritos en el script se usan exclusivamente para medir bytes UTF-8 y round-trip; no miden comprensión lingüística. El modelo predeterminado, los pesos publicados, los corpus y las conversaciones permanecen intactos. Las composiciones reservadas nunca se usan para optimización ni selección.

**Criterio de decisión:** analizar conjuntamente las brechas train/validation/composition/free-run, cobertura local, sensibilidad posicional, memoria y diferencias entre tamaños. G0.11 produce un mapa de síntomas e hipótesis; no atribuye una causa raíz única sin evidencia ni promueve automáticamente una arquitectura.



## G0.12 — Auditoría causal por intervenciones

**Estado:** [!] Implementación original ejecutada localmente y en CI, pero revisión posterior detectó una fuga del primer objetivo composicional no identificable en el oráculo. Corrección metodológica publicada en curso; no usar las métricas composicionales previas como resultado definitivo.

### Objetivo
Distinguir qué componentes y qué alcance de contexto contribuyen al rendimiento del Transformer G0 en el fixture modular sintético, sin modificar la arquitectura ni promover pesos.

### Experimentos
- Modelo base con el mismo presupuesto, semillas y particiones que G0.11.
- Ablación de embeddings posicionales, salida de atención y salida de MLP, cada una sobre una copia profunda independiente del modelo entrenado.
- Comparación de predicción composicional con prefijo completo frente a una ventana de los dos últimos tokens.
- Control oráculo algorítmico con exactitud esperada de 100% para verificar que el fixture y el evaluador son resolubles.
- Métricas por semilla, huellas de particiones, presupuesto de actualizaciones y comprobación de parámetros finitos.

### Interpretación y límites
Las ablaciones son intervenciones diagnósticas dentro de este fixture; no prueban causalidad universal ni comprensión lingüística. Un componente cuya ablación no empeore el resultado puede no estar siendo utilizado, ser redundante o quedar oculto por el bajo rendimiento base. El oráculo conoce explícitamente las reglas y no es un modelo neuronal. No se usan conversaciones privadas ni el piloto V3 pendiente.

### Criterio de cierre
Ejecutar la auditoría local y en CI, revisar las métricas por semilla y decidir con evidencia qué componente requiere una investigación o cambio posterior.


## Addendum — corrección metodológica G0.12 (2026-12-28)

Una revisión posterior detectó que la primera transición bajo la segunda regla (token en índice 4) no puede predecirse con el prefijo anterior: la regla nueva todavía no es observable. La implementación original puntuaba ese objetivo y el oráculo infería la segunda regla usando el propio token que después puntuaba, creando fuga de objetivo.

La corrección excluye ese único objetivo no identificable de composición, free-run, cobertura de triples y evaluación por ventana; el primer token de la segunda regla pasa a ser contexto observado para predecir el sufijo restante. Se añaden pruebas que verifican el conteo de objetivos y que el oráculo no aprovecha el objetivo siguiente. Los resultados originales de composición G0.11/G0.12 quedan reemplazados y deben volver a ejecutarse. No se cambian arquitectura, corpus ni pesos.

**Estado:** corrección preparada en la rama; pendientes CI y validación local posterior a la sincronización.


## Addendum — prioridad de aprendizaje y experimento G0.13 (2026-12-28)

Tras completar la validación local de G0.11/G0.12 y la regresión G0 (287 tests), la prioridad continúa siendo fortalecer el cerebro generativo propio. Se evita abrir otra serie de auditorías sin intervención práctica.

G0.13 compara dos políticas de optimización manteniendo constantes arquitectura, inicialización por semilla, datos, orden y número de actualizaciones: Adam con learning rate fijo 0.01 frente a decay cosenoidal de 0.01 a 0.001. Se prueban semillas 11/29/41, anchos 8/16 y ocho épocas. El split de composición queda reservado y solo se informa como evaluación secundaria; la selección exploratoria se basa únicamente en validation loss.

La implementación está en `scripts/run_nova_g0_13_learning_schedule.py`, con pruebas en `tests/test_nova_g0_13_learning_schedule.py`, documento `docs/NOVA_G0_13_LEARNING_SCHEDULE.md` y ejecución integrada en CI. **Estado al publicar este addendum: pendiente de CI y validación local; no existe ganador ni pesos promovidos.**

La ejecución corregida de G0.12 también debe repetirse para reemplazar las métricas anteriores afectadas por el objetivo composicional no identificable. Se mantienen intactos los pesos estables, la arquitectura y el corpus. El piloto V3 continúa bloqueado hasta revisión editorial y de licencia.


## G0.14 — preparar corpus español con puerta de revisión (2026-12-28)

Se prepara un adaptador para SFT-General-Spanish-50K v1.0.0. La fuente declara CC BY 4.0 y contenido editorial sintético original; NOVA conserva atribución, URL y cambios. Los hashes y tamaños de los tres JSONL quedan fijados a la release publicada para impedir importar silenciosamente otra versión.

El adaptador conserva train/validation/test por separado, elimina mensajes system, convierte únicamente los turnos user/assistant al esquema propio y aplica comprobaciones de estructura, origen declarado, licencia declarada, duplicados y señales de privacidad. La salida se marca siempre como pendiente de revisión editorial y de licencia. No se entrena ni se habilita la carga de registros pendientes.

**Puerta obligatoria:** revisar manualmente calidad, factualidad, sesgos, datos sensibles y condiciones de atribución; aprobar registros explícitamente; mantener validation/test reservados. La licencia CC BY 4.0 no equivale a garantía automática de idoneidad comercial del producto. Una futura colección hondureña/centroamericana se revisará por separado.


## Addendum — NOVA G0.15: auditoría del corpus español (2026-12-28)

G0.15 añade un auditor local, de lectura únicamente, para el corpus SFT-General-Spanish-50K preparado por G0.14. Compara originales y archivos pending por ID y alineación, vuelve a escanear privacidad incluyendo mensajes system, resume familias/domínios declarados, longitudes, placeholders, repeticiones y duplicados exactos tras normalización. Produce un informe sin contenido conversacional y una muestra determinista de train para revisión humana. Validation y test no se exportan a la muestra ni se usan para entrenamiento.

El auditor no aprueba ni rechaza automáticamente ejemplos, no cambia los archivos de G0.14, no modifica pesos y deja review editorial/licencia pendientes. Sus heurísticas no detectan todas las paráfrasis ni garantizan ausencia absoluta de datos sensibles. La licencia CC BY 4.0 y la atribución siguen pendientes de revisión antes de cualquier uso comercial.

**Puerta siguiente:** ejecutar pruebas y auditoría completa en Termux; inspeccionar la muestra y el informe; solo después definir un proceso explícito de aprobación y de preservación de los splits.


## G0.20 — empezar una fuente original con controles por tarea

G0.20 introduce un paquete separado de 18 ejemplos originales redactados para seis familias: matemáticas, explicación, diálogo, resumen, reescritura y programación. El paquete no deriva de conversaciones privadas ni del corpus externo CC BY. Su licencia permanece TBD y la revisión editorial y de licencia siguen pendientes.

El validador aplica controles concretos: recalcula operaciones, exige conceptos clave, comprueba que el diálogo use el contexto, contrasta resúmenes y reescrituras con sus textos fuente, y verifica componentes esenciales de código. También detecta respuestas idénticas asociadas a prompts distintos y señales conocidas de privacidad. Son comprobaciones automáticas acotadas, no una certificación semántica.

Los ejemplos no se conectan al cargador de entrenamiento, no se aprueban automáticamente y no modifican pesos ni checkpoints. El paso siguiente es validar en Termux y realizar revisión humana antes de decidir licencia, correcciones o expansión del paquete.


## G0.21 — banco conversacional multi-turno original

G0.21 amplía el material propio con 12 diálogos de cuatro mensajes, distribuidos en cuatro capacidades: seguimiento de contexto, actualización ante correcciones, aclaración de referencias ambiguas y seguimiento de tareas. Cada respuesta del asistente tiene anclajes explícitos para comprobar que conserva información relevante del turno correspondiente.

El validador es independiente del cargador aprobado. Todos los ejemplos permanecen en borrador, con revisión editorial pendiente y licencia TBD/pending. No se aprueba, exporta al formato de entrenamiento ni entrena ningún registro. Los anclajes son controles mecánicos y requieren revisión humana de naturalidad, exactitud, coherencia y utilidad.


## G0.22 — expansión controlada de diálogos originales

G0.22 amplía la cobertura conversacional sintética con 16 diálogos de tres turnos en ocho familias. Mantenerlos aislados de los cargadores aprobados: editorial pending, license TBD/pending, training_enabled=false. Tras validar localmente y en CI, priorizar revisión humana y política de procedencia/licencia; no convertir fixtures automáticamente en entrenamiento.


## Decisión estratégica — NOVA original-first y edición pública futura (2026-12-28)

La prioridad es construir primero una versión privada y funcional de NOVA con arquitectura, código y corpus creados para el proyecto. Los datasets externos no son requisito del núcleo y, si se estudian en el futuro, permanecerán aislados con sus licencias y atribuciones. Se documentará procedencia humana o asistida por IA y no se presumirá exclusividad automática. La revisión editorial, semántica, privacidad y derechos son puertas separadas; no se entrenan registros pendientes. La futura edición pública será un producto separado, planificado para cuando exista computadora y una base privada estable. La política de corpus está en `docs/NOVA_ORIGINAL_CORPUS_POLICY.md`; G0.23 la valida con `scripts/validate_nova_g0_23_original_corpus_policy.py`.


## Addendum — G0.24: primer banco original de tareas

G0.24 crea 24 borradores originales asistidos por IA en español general neutro, distribuidos en ocho familias (tres registros por familia): explicación clara, matemáticas verificables, seguimiento de contexto, resumen fiel, reescritura fiel, programación básica, razonamiento multidato e incertidumbre/límites. La procedencia identifica explícitamente que son borradores pendientes de revisión humana; no se atribuye edición humana no realizada. Las referencias externas están vacías. Las revisiones de similitud, privacidad, calidad editorial y derechos siguen pendientes. El validador y las pruebas detectan incumplimientos estructurales y señales conocidas, pero no certifican calidad semántica ni derechos. El paquete permanece desconectado del cargador y entrenador: cero registros elegibles, sin cambios de pesos ni checkpoints.


## Addendum — G0.26: auditoría cruzada del corpus original

G0.26 incorpora una auditoría conjunta de G0.24 y G0.25: IDs, procedencia, estados de revisión, respuestas repetidas y similitud aproximada. Las coincidencias se reportan como candidatos para revisión humana, nunca como plagio o rechazo automático. La auditoría falla de forma cerrada ante un intento de habilitar entrenamiento, pero no modifica el corpus ni los parámetros del modelo. Ejecutar el auditor y sus pruebas desde el workflow G0. La revisión humana, semántica, privacidad y derechos siguen siendo obligatorias.


### G0.26 — diálogos de seis turnos y auditoría consolidada

Se agregan 16 diálogos originales asistidos por IA en español general neutro, con seis turnos por diálogo y ocho familias conversacionales. El paquete incluye validación de estructura, roles, anclajes por turno, procedencia, privacidad heurística y bloqueo de entrenamiento. La auditoría cruzada consolida G0.24, G0.25 y G0.26, identifica IDs repetidos, respuestas exactas reutilizadas y candidatos aproximados para revisión humana. El resultado de similitud no es una decisión automática de plagio ni una aprobación editorial. Los 64 diálogos y 216 respuestas contabilizados son borradores, no material aprobado. Revisiones y derechos siguen pendientes; entrenamiento bloqueado.


## G0.27 — inferencia incremental con caché KV (2026-12-28)

Se incorpora una ruta de inferencia incremental independiente del entrenador. Cada capa conserva K/V de los tokens anteriores; la generación añade un token por paso y reconstruye la ventana al alcanzar el contexto máximo. La caché es efímera, ligada a una instancia del modelo y no forma parte de los checkpoints.

La validación compara logits incrementales con el forward completo y la generación greedy con la ruta anterior. No se modifican pesos ni se desbloquea ningún borrador del corpus. La mejora de latencia y memoria debe medirse en el dispositivo real; no se declara rendimiento Android sin esa medición.


## Addendum — G0.28 integración pública de KV cache (2026-12-28)

G0.27 validó la caché incremental, pero la API pública `generate()` todavía utilizaba por defecto el forward completo y no ofrecía una opción explícita para activar la caché. G0.28 incorpora `use_cache=True` como ruta opt-in, mantiene intacto el comportamiento predeterminado, añade pruebas de equivalencia y un benchmark reproducible para medir el dispositivo real. No se fija un número arbitrario de subetapas G0: su cierre depende de completar el pipeline generativo, validar entrenamiento/checkpoints con datos autorizados, medir calidad en español con evaluación reservada y demostrar viabilidad de recursos. La medición Android y CI de este bloque siguen pendientes hasta ejecutarse.


## Continuidad G0.29 — controles de decodificación

Se añadieron dos controles opcionales a la API generativa: penalización de tokens repetidos y bloqueo de n-gramas repetidos. Ambos están desactivados por defecto y deben producir la misma secuencia en la ruta de forward completo y KV cache cuando se usan con la misma semilla.

**Advertencia de arquitectura:** el tokenizador actual representa cada byte UTF-8 como un token. Por tanto, estos controles no identifican palabras; operan sobre bytes y pueden perjudicar caracteres multibyte si se aplican de forma agresiva. No se activarán por defecto ni se presentarán como una mejora de calidad lingüística.

La implementación no modifica pesos, checkpoints, corpus ni estados de aprobación. Los borradores y datos que requieren revisión humana siguen bloqueados. La validación local y Actions de G0.29 quedan pendientes hasta contar con resultados observables.


## Continuidad G0.30 — candidato BPE de subpalabras

Se incorporó `SubwordTokenizer` como candidato experimental independiente, con fallback byte-level UTF-8, merges BPE deterministas, serialización versionada y fingerprint SHA-256. La construcción del vocabulario exige que cada `TokenizerTrainingRecord` tenga revisión editorial, licencia y privacidad en estado `approved`, además de procedencia e ID no vacíos.

La ruta estable `ByteTokenizer` y los checkpoints G0 actuales permanecen intactos. El modelo existente tiene vocabulario 256; no se puede conectar un tokenizador ampliado sin cambiar dimensiones de embeddings y salida. La siguiente decisión depende de validar pruebas, medir compresión sobre material original autorizado y evaluar calidad lingüística; no se debe asumir que BPE por sí solo mejora la generación.

**Estado:** implementación publicada; validación local y CI pendientes. No se aprobó ningún corpus, no se habilitó entrenamiento de pesos y no se modificaron checkpoints.


## Addendum — G0.31: revisión humana interactiva del corpus original (2026-12-29)

La estrategia original-first se mantiene como prioridad; el dataset externo G0.14 no es requisito del núcleo privado. G0.24, G0.25 y G0.26 reúnen 64 borradores originales asistidos por IA y 216 respuestas de NOVA, todavía pendientes de revisión humana.

Se incorpora `scripts/review_nova_original_corpus.py` para revisar los tres paquetes desde Termux sin modificar las fuentes. Cada registro exige cinco decisiones independientes: editorial, semántica, similitud, privacidad y derechos. El historial de decisiones queda fuera del repositorio, registra hashes de origen y se invalida si cambia una fuente. La exportación exige confirmación explícita, cinco puertas aprobadas y separación por familias entre train/validation/test. La exportación no inicia entrenamiento; `nova_private.py train --confirm-training` continúa siendo una confirmación separada.

Se añaden pruebas de carga de los 64 registros, decisiones obsoletas, revisión interactiva, gates pendientes, exportación, compatibilidad con el cargador privado y separación de familias. **Estado al publicar:** implementación y pruebas publicadas; ejecución local y GitHub Actions de este nuevo commit pendientes. No se ha aprobado ningún registro, exportado corpus ni entrenado el modelo.

**Límites:** la revisión de derechos es una evaluación interna y no una opinión jurídica ni una garantía de exclusividad. Los escáneres de privacidad y similitud son heurísticos. Ante cualquier duda, mantener el registro pendiente. No usar conversaciones privadas ni copiar texto de terceros.

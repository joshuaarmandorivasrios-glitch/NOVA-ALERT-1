# NOVA — Hoja de ruta de capacidades: conversación, programación y 3D

**Estado:** diseño de producto y arquitectura por etapas; no implica que estas capacidades ya estén implementadas.
**Rama:** `feat/nova-professional-experience`
**Decisión de modelo:** la línea generativa principal continúa desde inicialización aleatoria, con tokenizer y pesos propios. Ningún modelo preentrenado externo será el cerebro de producción.

## 1. Visión del producto

NOVA será un asistente propio con tres áreas principales:

1. **Conversación:** comprender español general, mantener contexto entre turnos, seguir instrucciones compuestas, detectar información faltante, corregirse y expresar incertidumbre.
2. **Programación:** explicar, escribir, revisar, depurar y modificar código; comprender la estructura de un proyecto; ejecutar pruebas en un entorno controlado y explicar resultados.
3. **Creación 3D:** convertir una petición en una escena 3D editable, incluyendo modelado, modificadores, materiales, iluminación, cámaras, escultura cuando las herramientas lo permitan, interiores, vehículos y animación.

No se considerará que una capacidad funciona solo porque NOVA genere una respuesta convincente. Cada área tendrá herramientas, pruebas y criterios de aceptación propios.

## 2. Arquitectura: un cerebro propio y herramientas especializadas

La arquitectura objetivo separa componentes para que puedan probarse y sustituirse sin confundir sus responsabilidades:

- **Núcleo generativo NOVA:** modelo autoregresivo propio que interpreta el contexto y genera texto. Se entrena desde cero con datos cuya procedencia y permisos estén revisados.
- **Gestor de conversación:** organiza turnos, instrucciones, contexto temporal y memoria explícita. La memoria no se mezcla automáticamente con el corpus de entrenamiento.
- **Enrutador de tareas:** determina si la petición requiere conversación, programación, herramientas 3D o una combinación. Una clasificación no se toma como prueba de que la tarea se completó.
- **Capa de herramientas:** contratos tipados, validación de argumentos, permisos, límites de ejecución, manejo de errores y registro de resultados.
- **Verificador:** inspecciona salidas reales (tests, archivos, escenas, renders y métricas) antes de afirmar que una tarea terminó.
- **Interfaz NOVA:** presenta el plan, el progreso, las confirmaciones necesarias y los artefactos producidos.

El núcleo propio seguirá siendo independiente. Las herramientas no sustituyen al modelo: amplían lo que puede hacer y devuelven observaciones verificables al contexto.

## 3. Capacidad A — conversación

### Habilidades objetivo
- Comprender paráfrasis y español natural, comenzando por español general.
- Resolver referencias a mensajes anteriores sin mezclar conversaciones.
- Seguir instrucciones con varias condiciones y prioridades.
- Preguntar cuando falte un dato esencial, sin inventarlo.
- Cambiar de tema conservando solo el contexto pertinente.
- Explicar una idea de varias maneras.
- Corregir errores de forma explícita y no repetir una respuesta incorrecta como objetivo de aprendizaje.
- Reconocer incertidumbre y abstenerse cuando no haya base suficiente.
- Variar respuestas y cierres de forma natural.

### Evaluación
Conjuntos separados de entrenamiento, validación y prueba; pruebas multi-turno; seguimiento de restricciones; factualidad; calibración de incertidumbre; naturalidad y revisión humana. Los benchmarks reservados nunca se incorporan al entrenamiento.

## 4. Capacidad B — programación

### Habilidades objetivo
- Explicar código y conceptos con distintos niveles de detalle.
- Crear funciones, módulos y pruebas a partir de especificaciones.
- Leer un repositorio antes de proponer cambios.
- Detectar errores, explicar la causa probable y preparar una corrección acotada.
- Respetar APIs, versiones, licencias y convenciones reales del proyecto.
- Ejecutar pruebas en un entorno aislado cuando exista un ejecutor disponible.
- Revisar diffs y reportar con honestidad qué se ejecutó y qué no.

### Herramientas previstas
- Lector de archivos y estructura de repositorio con permisos explícitos.
- Búsqueda local de símbolos y documentación versionada.
- Ejecutor de comandos/tests aislado, con límites de tiempo, memoria y acceso a red.
- Aplicador de parches que muestra el diff antes de cambios importantes.
- Integración Git con estado, rama, diff, commit y rollback verificables.

### Seguridad y aceptación
No ejecutar comandos destructivos ni código arbitrario con acceso irrestricto. Empezar con lectura y pruebas de bajo riesgo. Para declarar una tarea terminada, mostrar los archivos modificados, el resultado real de las pruebas y los errores pendientes. Nunca inventar una ejecución.

## 5. Capacidad C — creación 3D

### Habilidades objetivo
- Interpretar requisitos visuales y técnicos antes de modelar.
- Crear objetos con proporciones, topología y escala coherentes.
- Construir vehículos e interiores con piezas diferenciadas, no solo primitivas colocadas al azar.
- Usar operaciones de malla, extrusión, bevel, subdivisión, modificadores y herramientas de escultura cuando la API y el entorno lo soporten.
- Crear materiales, UV cuando corresponda, iluminación, cámaras y composición.
- Preparar rigs y animaciones con keyframes, curvas y pruebas de reproducción.
- Guardar escenas editables y producir renders de revisión.

### Integración prevista
Blender será el primer backend 3D por su API de Python y su formato editable. NOVA necesitará un adaptador con operaciones de alto nivel (por ejemplo: crear componente, editar malla, aplicar modificador, asignar material, configurar cámara, animar y renderizar), además de acceso controlado a operaciones de bajo nivel cuando sea necesario.

El adaptador debe consultar el estado de la escena, ejecutar una acción, comprobar el resultado y devolver un resumen estructurado. No basta con que el servidor MCP indique «conectado»: cada operación debe verificarse dentro de Blender.

### Flujo de creación
1. Convertir la petición en una especificación de escena con dimensiones, estilo, componentes y entregables.
2. Identificar datos faltantes y preguntar solo lo necesario.
3. Crear un plan de construcción por componentes.
4. Modelar y revisar geometría, escala y topología.
5. Aplicar materiales, iluminación y cámaras.
6. Crear animación si se solicita.
7. Ejecutar validaciones (objetos esperados, mallas no vacías, transformaciones, materiales, cámaras, keyframes y render).
8. Guardar el archivo editable y presentar capturas/renders y limitaciones.

### Criterios de calidad
Una escena de coche debe tener carrocería, ruedas, ventanas, luces, detalles y proporciones revisables; un interior debe tener estructura, distribución, mobiliario y materiales; una animación debe contener keyframes y movimiento comprobable. Añadir cubos o esferas sin cumplir la especificación no cuenta como tarea completada.

## 6. Estrategia de datos y entrenamiento

Las tres áreas requieren ejemplos distintos y evaluación especializada:

- Conversación: diálogos multi-turno, seguimiento, aclaraciones, incertidumbre y explicaciones.
- Programación: problemas, especificaciones, fragmentos de código con procedencia compatible, tests, errores y correcciones verificables.
- 3D: instrucciones, especificaciones de escena, operaciones Blender, scripts, resultados observables y revisiones de calidad.

No mezclar código o scripts de terceros sin revisar licencia y procedencia. No usar archivos privados, credenciales ni datos personales. Los datos sintéticos deben marcarse como sintéticos y revisarse: no equivalen a experiencia real ni garantizan que el modelo pueda ejecutar una tarea.

El corpus conversacional V1/V2 permanece intacto y en estado pendiente. V3 será un lote separado y se diseñará primero para ampliar habilidades conversacionales. Los ejemplos especializados de programación y 3D se incorporarán en lotes separados para poder medir cada capacidad.

## 7. Orden de implementación y puertas de calidad

| Etapa | Trabajo | Puerta para avanzar |
|---|---|---|
| A0 | Cerrar auditoría y preparar corpus conversacional V3 | Validación estructural, revisión editorial y procedencia separadas |
| A1 | Fortalecer tokenizer, modelo y pipeline generativo propio | Pruebas reproducibles y sobreajuste controlado en un conjunto diminuto |
| A2 | Entrenar primer modelo lingüístico experimental | Pérdida de validación, generación inspeccionada y límites documentados |
| B0 | Definir benchmark y datos de programación | Casos separados y pruebas objetivas |
| B1 | Crear herramientas de lectura, edición y tests con permisos | Ejecución aislada y resultados reproducibles |
| C0 | Definir contrato del adaptador Blender y escenas de prueba | Lectura/escritura de escena y operaciones verificadas |
| C1 | Construir flujos 3D por componentes | Geometría, materiales, cámara y guardado comprobados |
| C2 | Añadir escultura, interiores y animación | Resultados visibles y verificaciones específicas |
| D0 | Integrar conversación, código y 3D en NOVA | Enrutamiento correcto, fallos recuperables y pruebas end-to-end |

Las etapas pueden desarrollarse parcialmente en paralelo, pero la integración no debe ocultar que el modelo lingüístico y las herramientas tienen niveles de madurez distintos.

## 8. Límites y decisiones que siguen abiertas

- No fijar fecha de NOVA 1.0 sin conocer tamaño y calidad del corpus, velocidad de entrenamiento, hardware disponible y resultados de evaluación.
- No asumir que el teléfono Android puede entrenar modelos grandes; se usará para desarrollo y pruebas acotadas hasta medir recursos.
- No prometer calidad profesional de escultura, programación o conversación antes de pruebas con tareas reales.
- No conectar herramientas con permisos ilimitados.
- No entrenar con el contenido obtenido por herramientas automáticamente.
- Mantener el baseline heredado, el generador experimental y la interfaz separados hasta superar puertas de calidad.

## 9. Próximo bloque de trabajo

1. Diseñar NOVA OWN DATA V3 como un lote separado, con habilidades conversacionales menos representadas.
2. Revisar los cinco borradores de revisión de V2 sin modificar los originales.
3. Definir un benchmark pequeño y reservado para conversación multi-turno.
4. Después, diseñar lotes especializados de programación y 3D con procedencia y evaluación propias.
5. Mantener la línea generativa desde cero y medir recursos antes de escalar parámetros.

**Definición de éxito:** NOVA no solo responde sobre programación o 3D; puede producir cambios verificables mediante herramientas, comprobarlos y comunicar con precisión qué consiguió y qué no.

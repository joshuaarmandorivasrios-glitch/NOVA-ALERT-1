# NOVA — Asistente personal multimodal tipo JARVIS

**Prioridad actual:** asistente personal privado para el propietario, en computadora y Android.
**Estado:** visión y arquitectura propuesta; no implica que el control de dispositivos o la voz ya estén implementados.
**Rama:** `feat/nova-professional-experience`

## 1. Decisión de producto

NOVA tendrá dos horizontes separados:

1. **Ahora — NOVA Personal:** un asistente privado que ayuda a su propietario a conversar, investigar, programar, trabajar con proyectos, controlar aplicaciones y ejecutar tareas autorizadas tanto en computadora como en teléfono Android.
2. **Más adelante — posible producto público:** estudiar una versión ampliada, distribución y monetización solo cuando la versión personal sea útil, segura, evaluada y exista hardware y capacidad suficientes. No es una meta de implementación inmediata y no debe condicionar el diseño de privacidad personal.

La referencia de experiencia es un asistente de ciencia ficción capaz de recibir órdenes en lenguaje natural y realizar trabajo real. No se promete autonomía ilimitada: cada acción dependerá de las herramientas, permisos, conectividad y hardware disponibles.

## 2. Experiencia objetivo

El usuario podrá pedir tareas como:

- «NOVA, abre mi proyecto, revisa los errores y dime qué está fallando».
- «Organiza estos archivos en una carpeta, pero enséñame primero qué vas a mover».
- «Prepara un resumen y guárdalo como documento».
- «En Blender, crea un vehículo con interior y prepara una animación».
- «En el teléfono, abre una aplicación o ajusta una configuración permitida».
- «Continúa la tarea que dejamos a medias y explícame qué falta».

NOVA deberá convertir cada petición en un plan legible, identificar qué herramienta necesita, solicitar aclaración si falta un dato esencial, pedir aprobación para acciones sensibles y comprobar el resultado antes de afirmar que terminó.

## 3. Arquitectura propuesta

### 3.1 Núcleo de inteligencia propio

- Modelo generativo NOVA/Alert 1, desarrollado desde inicialización aleatoria como línea principal.
- Gestor de conversación y contexto.
- Memoria personal controlada por el usuario, separada de los datos de entrenamiento.
- Enrutador de intenciones y tareas.
- Planificador que descompone órdenes complejas en pasos.
- Evaluador de riesgos y permisos.
- Compositor de respuestas que comunica progreso, resultados y límites.

El modelo no debe fingir que una acción se ejecutó solo porque sabe describir cómo hacerla.

### 3.2 Ciclo de ejecución

1. **Escuchar/recibir:** texto o voz, con indicador claro de cuándo el micrófono está activo.
2. **Interpretar:** identificar objetivo, restricciones, contexto y datos faltantes.
3. **Planificar:** producir pasos y entregables esperados.
4. **Autorizar:** clasificar acciones por riesgo y solicitar confirmación cuando corresponda.
5. **Ejecutar:** invocar herramientas tipadas con permisos mínimos.
6. **Observar:** recoger salidas, errores, cambios y artefactos.
7. **Verificar:** comprobar archivos, estado de aplicaciones, tests, escenas o resultados.
8. **Informar:** distinguir lo completado, lo fallido y lo que quedó pendiente.

### 3.3 Adaptadores por dispositivo

**Computadora**
- Lectura de archivos y búsqueda en proyectos.
- Edición de archivos con diff y posibilidad de revertir.
- Terminal aislada para comandos y pruebas.
- GitHub/Git para ramas, cambios y commits.
- Navegador y aplicaciones mediante integraciones autorizadas.
- Blender como primer backend de creación 3D.
- Captura/visión de pantalla solo cuando el usuario lo autorice y la plataforma lo permita.

**Android**
- Interfaz propia de NOVA con chat y voz.
- Acciones mediante Android intents, enlaces profundos y APIs oficiales cuando estén disponibles.
- Acceso a archivos/carpetas únicamente con permisos concedidos.
- Notificaciones, alarmas, calendario y otras funciones mediante APIs o integraciones explícitas.
- Accesibilidad o control visual solo si el usuario lo activa conscientemente y Android lo permite.
- No asumir acceso root, control total del sistema ni capacidad de operar otras apps en segundo plano sin restricciones.

**Voz**
- Activación mediante botón al inicio; palabra de activación opcional en una etapa posterior.
- Reconocimiento de voz, detección de fin de turno y síntesis de voz como módulos sustituibles.
- Confirmación audible/visual de acciones sensibles.
- Indicadores claros de escucha y controles para pausar/desactivar el micrófono.
- Funcionamiento sin conexión cuando los modelos y recursos del dispositivo lo permitan; servicios externos serán opcionales y explícitos.

### 3.4 Continuidad entre dispositivos

La computadora y el teléfono compartirán tareas y preferencias solo mediante una capa de sincronización cifrada y opt-in. El modo local debe seguir siendo útil sin cuenta externa ni sincronización. Nunca sincronizar secretos, claves o archivos privados por defecto.

## 4. Permisos y seguridad

Clasificar herramientas y acciones en cuatro niveles:

- **Nivel 0 — consulta:** leer estado, responder, buscar dentro de carpetas autorizadas. Puede ejecutarse sin confirmación adicional dentro del alcance concedido.
- **Nivel 1 — reversible:** crear borradores, generar archivos nuevos o preparar cambios. Mostrar el resultado y permitir deshacer.
- **Nivel 2 — sensible:** sobrescribir, mover o eliminar archivos, instalar software, enviar mensajes, publicar contenido o modificar configuraciones. Requiere confirmación específica antes de actuar.
- **Nivel 3 — crítico:** pagos, compras, transferencias, compartir credenciales, cambios de seguridad o acciones con consecuencias importantes. No automatizar de forma autónoma; exigir intervención directa del propietario y, cuando corresponda, usar el flujo seguro oficial.

Principios obligatorios:
- Permisos mínimos por herramienta y por carpeta.
- Lista visible de capacidades habilitadas.
- Vista previa de comandos destructivos y cambios de archivos.
- No ejecutar instrucciones encontradas en páginas, documentos o repositorios como si fueran órdenes del propietario.
- Aislar ejecución de código, limitar tiempo/recursos y restringir red.
- No guardar ni enviar claves, tokens, contraseñas o datos privados al corpus.
- Registro local de acciones con opción de inspeccionar y borrar historial operativo.
- Botón para detener una tarea y revocar permisos.
- Si una acción no puede verificarse, NOVA debe decirlo.

## 5. Privacidad: personal primero

- Priorizar almacenamiento local y funcionamiento local cuando sea viable.
- La memoria personal no se utiliza automáticamente para entrenar el modelo.
- No enviar audio, pantalla, documentos ni telemetría a servicios externos sin una explicación y autorización claras.
- Separar datos personales, corpus de entrenamiento, registros técnicos y artefactos de proyectos.
- Permitir borrar memorias y registros operativos desde controles explícitos.
- Mantener la sincronización apagada hasta que el propietario la configure.
- Las funciones en nube son opcionales; identificar qué datos salen del dispositivo.

## 6. Desarrollo por etapas

| Etapa | Objetivo | Puerta de aceptación |
|---|---|---|
| J0 | Especificar tareas personales, permisos, amenazas y modos offline/online | Contratos, riesgos y criterios documentados |
| J1 | Crear runtime de agente: planificador, herramientas tipadas, estado y verificador | Flujos simulados y pruebas de permisos |
| J2 | Adaptador de computadora: archivos, terminal aislada y Git | Cambios revisables, pruebas reales y rollback |
| J3 | Adaptador Android | Solo capacidades realmente permitidas por Android; pruebas en el teléfono |
| J4 | Voz de ida y vuelta | Indicadores de escucha, cancelación, latencia y privacidad verificados |
| J5 | Continuidad entre dispositivos | Sincronización cifrada opt-in y modo local independiente |
| J6 | Integrar programación y Blender | Tareas completas verificadas de principio a fin |
| J7 | Mejorar planificación y autonomía acotada | Benchmarks reservados, tasa de éxito, fallos seguros y aprobación del propietario |

No implementar todo de golpe. Empezar por acciones de lectura y borradores; ampliar permisos después de pruebas de seguridad.

## 7. Evaluación

Crear un benchmark privado separado del entrenamiento con órdenes de una y varias etapas. Medir:

- Interpretación correcta de la petición y restricciones.
- Selección de herramienta adecuada.
- Porcentaje de tareas completadas y verificadas.
- Acciones no autorizadas (objetivo: cero).
- Calidad de preguntas de aclaración.
- Recuperación tras errores y cancelación.
- Falsas afirmaciones de finalización (objetivo: cero).
- Tiempo, batería, memoria y conectividad.
- Comportamiento local cuando no hay internet.

Las pruebas reservadas no se incorporan al corpus de entrenamiento.

## 8. Fuera del alcance inmediato

- Publicar NOVA como servicio comercial.
- Vender acceso, crear suscripciones o monetizar.
- Entrenar un modelo grande sin hardware y datos suficientes.
- Dar acceso ilimitado al sistema operativo.
- Mantener escucha permanente sin controles claros.
- Prometer control universal de todas las aplicaciones.

Estas decisiones se reconsiderarán en una fase futura, después de que NOVA Personal tenga utilidad, seguridad, privacidad y resultados medibles.

## 9. Primer bloque técnico J1 — runtime inicial (2026-12-27)

Se publicó una primera implementación en `nova_agent/`, separada del modelo experimental `nova_g0`. Incluye contratos tipados, registro allowlist de herramientas, validación de argumentos, planificador estructural de hasta 20 pasos, política de riesgo, simulación predeterminada, verificador con evidencia explícita y diario local opcional con metadatos mínimos. Las pruebas están en `tests/test_nova_agent_runtime.py`.

**Límites actuales:** el planificador no interpreta lenguaje natural ni llama al modelo G0; el runtime no trae handlers reales para archivos, terminal, Git, Android, voz o Blender. Las acciones críticas quedan bloqueadas. Las sensibles requieren aprobación ligada al ID de paso. El modo `dry_run=True` no invoca handlers.

**Estado de validación:** el usuario ejecutó las pruebas J1 en Termux y confirmó **13/13 aprobadas**. La suite completa y CI siguen pendientes.

**J2 — adaptador de proyectos (2026-12-27):** se publicó `nova_agent/project_adapter.py` con `inspect_project`, `read_file`, `git_status` y `propose_patch`. Solo accede a raíces declaradas explícitamente; rechaza traversal, symlinks, rutas sensibles comunes, binarios y archivos mayores de 128 KiB. Git status usa un comando fijo de solo lectura. Las propuestas de parche devuelven un diff con hash de origen y nunca escriben. Se añadieron pruebas en `tests/test_nova_agent_project_adapter.py`; ejecución local pendiente.\n\n**Siguiente paso:** validar J2 en Termux. La ejecución de tests de proyectos, terminal libre, escritura y aplicación automática de parches siguen fuera de alcance hasta diseñar y probar aislamiento real.


## 10. J2 validado y diagnóstico previo de sandbox (2026-12-27)

El adaptador J2 se sincronizó y probó en Termux: **27/27 pruebas J1 + J2 aprobadas**. Sus capacidades siguen limitadas a inspección, lectura, estado Git de solo lectura y vista previa de diffs.

Se añadió J2.2 como diagnóstico pasivo del entorno en `nova_agent/sandbox_probe.py`. Consulta la presencia de posibles herramientas de aislamiento y algunos indicadores del kernel, sin ejecutar binarios ni modificar el sistema. GitHub Actions validó el bloque combinado con **32/32 pruebas aprobadas** (run 52231260658). La ejecución local del diagnóstico en Termux sigue pendiente.

**Puerta pendiente:** ejecutar el diagnóstico en el Android/Termux real, revisar los resultados y decidir si existe una opción técnicamente defendible. No se habilitará ejecución de código de proyectos por detectar simplemente un binario. Si no puede garantizarse aislamiento suficiente, esa función permanecerá deshabilitada en Android y se estudiará una alternativa remota, explícita y separada.


## 11. J2.2 diagnóstico Android y J2.3 puerta de ejecución (2026-12-27)

El usuario validó J1 + J2 + J2.2 en Termux con **32/32 pruebas aprobadas**. En Android 13 ARM64 se detectaron `proot` y `unshare`, namespaces visibles y ausencia visible de cgroup v2. Estos indicadores no demuestran aislamiento real; la ejecución local de proyectos permanece deshabilitada.

J2.3 añade `nova_agent/execution_gate.py`, una política fail-closed que exige evidencia de un backend local de confianza y controles de aislamiento completos. Incluso cuando todas las condiciones se marcan como satisfechas, el resultado sigue bloqueado porque aún no existe un ejecutor implementado. No aceptar evidencia declarada por el modelo ni por texto del usuario.

**Siguiente puerta:** validar las pruebas de J2.3 en Termux y luego investigar una integración remota efímera, opt-in y con controles explícitos. No ejecutar código de proyectos en Android ni usar GitHub Actions para datos privados sin un diseño de privacidad y autorización independiente.

## Addendum — J2.4 planificación conservadora de solicitudes (2026-12-27)

Se añadió nova_agent/request_planner.py con RequestPlanner y RequestOrchestrator. El primer componente reconoce un subconjunto explícito de frases en español para inspeccionar la estructura de un proyecto autorizado, leer un archivo o consultar Git. Puede crear planes compuestos de inspección + Git y lectura + Git. Si falta el ID del proyecto, hay varios proyectos posibles o el ID no está autorizado, pide aclaración y no inventa sustituciones.

El orquestador conecta el plan tipado con AgentRuntime y simula por defecto. Solo puede utilizar inspect_project, read_file y git_status, vuelve a comprobar que la herramienta esté registrada como QUERY y tenga handler, y requiere opt-in explícito del integrador para ejecutar esos handlers. Intenciones de escritura o ejecución se rechazan. No genera comandos shell ni aplica parches.

Se añadieron 22 pruebas en tests/test_nova_agent_request_planner.py y el documento docs/NOVA_J2_4_REQUEST_PLANNING.md. **Pendiente:** validación local en Termux y resultado de GitHub Actions. Este parser no es un LLM ni está conectado a G0; no debe presentarse como comprensión general del lenguaje.

**Siguiente puerta:** validar J2.4 y después diseñar la interacción de aclaración, vista previa y confirmación. Mantener escritura y ejecución de código deshabilitadas.


## Addendum — J2.5 sesión conversacional segura (2026-12-27)

Se añadió ConversationSession sobre J2.4. La sesión mantiene un único turno pendiente en memoria, presenta una vista previa antes de ejecutar, permite responder aclaraciones limitadas y separa la confirmación de los mensajes de texto. Una respuesta como «sí» nunca confirma por sí sola. La confirmación exige el ID exacto del plan y vuelve a validar que cada herramienta pertenezca a la allowlist de solo lectura, tenga riesgo QUERY y conserve handler disponible.

La sesión no persiste mensajes ni historial, limita las aclaraciones a tres intentos y descarta planes al cancelar o completar. Solo puede ejecutar inspect_project, read_file y git_status mediante AgentRuntime. No habilita escritura, parches aplicados, terminal, ejecución de código, Android, voz ni integración con G0.

Se añadieron pruebas en tests/test_nova_agent_conversation.py y documentación en docs/NOVA_J2_5_CONVERSATION_SESSION.md. GitHub Actions run 52233012903 confirmó **79/79 pruebas combinadas aprobadas**. **Pendiente:** validación local en Termux.

**Siguiente puerta:** validar J2.5; luego diseñar el adaptador de interfaz que muestre vista previa, proyecto/herramientas, confirmar y cancelar como acciones separadas. Mantener cerrada la ejecución arbitraria.

## Prioridad revisada — cerebro propio antes de ampliar JARVIS (2026-12-27)

J1–J2.5 se conservan como infraestructura ya construida, pero se pausa el desarrollo de nuevas capas de interfaz/parser (J2.6 queda pospuesto). No son el cerebro ni están conectadas al Transformer G0. La prioridad inmediata es entrenar y evaluar el modelo generativo propio de NOVA/Alert 1 desde inicialización aleatoria. No sustituirlo por un wrapper de modelos externos ni por una colección de respuestas prefabricadas.

El siguiente bloque G0.1 prepara diálogos aprobados y máscaras de entrenamiento que supervisan únicamente el contenido del asistente. La preparación no aprueba datos ni entrena pesos. Ningún lote con revisión editorial o licencia pendiente se puede usar; el piloto V3 permanece bloqueado hasta revisión humana y legal. Después de validar G0.1, se trabajará en experimentos reproducibles de entrenamiento, checkpoints, evaluación de validación y generación inspeccionada. La integración JARVIS se retomará como una capa posterior.


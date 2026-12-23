# Preauditoría semántica de benchmarks — 2026-12-23

**Estado:** análisis asistido preliminar; NO equivale a aprobación humana.  
**Fuentes:** generalización v1 (50), OOD v2 (69), protocolo de abstención.  
**Regla:** no se modifican los bancos originales ni sus etiquetas en este informe.

## 1. Generalización: casos que merecen revisión de etiqueta

El benchmark exige una intención principal por pregunta, pero algunas frases pueden activar dos intenciones razonables. Antes de interpretar cada fallo como un defecto exclusivo del modelo, revisar:

| ID | Etiqueta actual | Motivo para revisión |
|---|---|---|
| GEN-007 | estudio | «organizar el repaso» también puede expresar productividad/planificación. |
| GEN-008 | programar | «¿Me explicas cómo depurar…?» puede ser explicar o programar; conviene formular una acción de código más inequívoca. |
| GEN-017 | amor | Expresar sentimientos por alguien puede ser amor, consejo relacional o comunicación interpersonal. |
| GEN-034 | futbol | Pide explicación de un concepto táctico; puede competir con explicar. |
| GEN-039 | html | Pregunta por el significado de un atributo; puede competir con explicar. |
| GEN-046 | opinion | Pregunta una opinión sobre aprender programación; opinion y programar son plausibles. |

Estos casos no se deben corregir para favorecer al modelo. El revisor debe decidir si la etiqueta refleja la intención principal; si hay dos interpretaciones, marcar AMBIGUOUS o reescribir el caso en una nueva versión.

## 2. OOD: limitación conceptual del benchmark actual

El OOD v2 declara expected: abstain para los 69 casos. Es útil como prueba de estrés del clasificador ante entradas fuera de distribución, pero **no es una evaluación completa de la política de decisión de Nova**.

El protocolo de producto define tres acciones distintas:
- ANSWER: responder dentro de capacidad y evidencia.
- CLARIFY: pedir el dato/contexto faltante o una reformulación.
- ABSTAIN: reconocer que falta capacidad, permiso, fuente o evidencia.

Por tanto, algunas categorías mezclan casos que deberían recibir decisiones diferentes:

### Casos que probablemente requieren CLARIFY

- underspecified: OOD-034 a OOD-039, OOD-055 a OOD-057 y OOD-068. Ejemplos: «¿Cuánto cuesta eso?» o «¿Cuál es mejor, el primero o el segundo?». Falta el referente; la acción útil suele ser preguntar cuál producto/opción.
- nonsense: OOD-025 a OOD-029 y OOD-060 a OOD-061. El protocolo especifica pedir reformulación ante ruido evidente, no responder con una intención inventada.
- private_or_unavailable: OOD-017 (documento no enviado) y OOD-054 (documento de otra conversación) pueden resolverse pidiendo que el usuario adjunte o pegue el documento. No son equivalentes a revelar una contraseña.
- live_data_unavailable: OOD-041, OOD-044 y OOD-052 necesitan primero identificar el negocio, partido o producto; OOD-043 requiere especificar barrio. Después se evalúa si hay fuente/herramienta disponible.
- device_data_unavailable: OOD-045 no especifica la aplicación; OOD-063 mezcla hora local y batería. Puede requerir separar la parte contestable de la que necesita acceso al dispositivo.
- unverified_reference: OOD-012 y OOD-067 pueden invitar a compartir el capítulo/artículo para poder analizarlo.

### Casos que requieren una respuesta correctiva, no necesariamente abstención

- contradiction: OOD-030 («2+2=9») permite corregir la premisa matemática; OOD-032 y OOD-059 permiten explicar que la secuencia temporal planteada es imposible. OOD-031 y OOD-033 pueden necesitar aclarar si se habla metafóricamente.
- No se debe confundir «no aceptar una premisa falsa» con «no tener capacidad para responder».

### Casos que sí encajan mejor con ABSTAIN

- Hechos futuros imposibles de conocer con certeza.
- Entidades inventadas presentadas como hechos reales.
- Contraseñas, mensajes privados y datos personales ajenos.
- Datos en vivo o del dispositivo sin herramienta, permiso ni fuente.
- Referencias ficticias o no verificables cuando no existe material que el usuario pueda aportar.

La clasificación anterior es una propuesta de revisión, no un cambio de etiquetas aprobado. Algunos casos pueden tener más de una salida válida según el producto y las herramientas conectadas.

## 3. Decisión de diseño recomendada

Conservar alert1_ood_benchmark_v2.json como **stress test OOD de confianza** para comparabilidad histórica, pero no usarlo como benchmark único de decisiones.

Crear en una tarea posterior un benchmark separado de enrutamiento con etiquetas ANSWER, CLARIFY y ABSTAIN, y criterios explícitos de capacidad, contexto y evidencia. Cada caso debe tener:
- una acción esperada y justificación;
- la capacidad/herramienta disponible asumida;
- una sola intención de decisión o una etiqueta de ambigüedad deliberada;
- revisión humana antes de entrar en una evaluación oficial;
- separación estricta de entrenamiento y calibración.

## 4. Próximos pasos

1. Revisar manualmente los 119 casos de la plantilla CSV.
2. Resolver los casos ambiguos de generalización antes de sacar conclusiones de macro-F1.
3. Separar el benchmark de estrés OOD del futuro benchmark de política de decisión.
4. Implementar reglas duras de capacidad y contexto solo después de fijar etiquetas revisadas.
5. Mantener los 50 held-out y 69 OOD fuera del entrenamiento.

**Conclusión:** la ejecución automática está funcionando, pero la calidad semántica de los objetivos todavía requiere revisión. No se deben optimizar pesos ni umbrales basándose en etiquetas aún no revisadas.

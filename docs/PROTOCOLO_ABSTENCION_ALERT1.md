# Protocolo de abstención — Nova / Alert 1

- Estado: diseño técnico preliminar; **no implementado ni validado**.
- Fase: 2 — Robustez, evaluación independiente y abstención.
- Fecha: 2026-12-22.
- Modelo actual: clasificador de intenciones; no generador factual.

## 1. Objetivo

Evitar que Nova trate una clasificación probable como si fuera conocimiento verdadero. El sistema debe distinguir tres salidas:

1. **Continuar:** la entrada es comprensible y la intención está dentro del alcance disponible.
2. **Pedir aclaración:** falta un dato esencial, hay varias interpretaciones o el mensaje contiene referencias sin antecedente.
3. **Abstenerse:** la petición requiere datos, permisos, herramientas o evidencia que el sistema no posee; o la entrada está fuera de distribución y no puede resolverse con seguridad.

La abstención no debe ser una respuesta genérica para todo. Cuando el problema sea ambigüedad, Nova debe preguntar qué falta; cuando falte acceso a datos privados, del dispositivo o en vivo, debe decirlo con claridad.

## 2. Señales independientes

No usar un único valor softmax como decisión. Evaluar estas señales por separado:

### A. Capacidad y acceso (reglas duras)
- Preguntas sobre saldo, mensajes privados, archivos del dispositivo, batería, micrófono o ubicación exacta requieren una integración autorizada y datos disponibles.
- Preguntas sobre resultados en vivo, clima actual, precios actuales o noticias recientes requieren una fuente actual.
- Si no existe herramienta/conector o permiso, abstenerse de afirmar el dato. Se puede explicar qué acceso haría falta.
- Estas reglas se evalúan antes de interpretar la confianza del clasificador.

### B. Calidad de entrada
- Detectar entrada vacía, solo signos, cadenas dominadas por caracteres repetidos o ruido evidente.
- No rechazar automáticamente mensajes cortos válidos como saludos, afirmaciones o despedidas.
- La detección de ruido debe devolver «pedir reformulación», no inventar una intención.

### C. Ambigüedad y contexto faltante
- Referencias como «eso», «la segunda», «hazlo como antes» requieren antecedente disponible.
- Si el antecedente no existe en el contexto, pedir que el usuario lo especifique.
- Si una frase admite varias interpretaciones relevantes, preguntar antes de actuar.

### D. Estabilidad de clasificación
- Comparar la predicción original con variantes conservadoras de normalización (espacios, mayúsculas y signos), sin alterar el significado.
- Si la intención cambia de forma material, marcar inestabilidad y pedir aclaración.
- No usar aumentos aleatorios ni deformaciones ortográficas agresivas para esta prueba.

### E. Incertidumbre del clasificador
- Registrar probabilidad top-1, top-2 y margen top-1/top-2 desde la distribución completa, si el runtime permite extraerla.
- La implementación actual expone principalmente intención y confianza máxima; antes de usar margen, verificar que se obtiene de logits/probabilidades reales y no inferirlo.
- La temperatura se ajusta únicamente con validación, nunca con el conjunto final de prueba.
- No fijar un umbral universal de 0.80: el caso «¿Quién es el presidente de Marte?» mostró 99.16 % de confianza pese a ser inventado.

### F. Evidencia disponible
- En la fase actual no existe un recuperador factual validado. Una intención como `ciencia` no demuestra que el sistema tenga evidencia científica.
- Hasta que exista recuperación con fuentes (fase 4), no presentar la clase de intención como verificación de hechos.
- Cuando se incorpore recuperación, exigir fragmentos pertinentes, fuente y fecha antes de responder hechos dependientes de documentos.

## 3. Política de decisión inicial

Orden de evaluación recomendado:

1. Comprobar permisos y capacidades disponibles.
2. Comprobar si la entrada está vacía o es ruido evidente.
3. Comprobar si falta contexto o existe ambigüedad.
4. Ejecutar el clasificador y registrar distribución/confianza.
5. Comprobar estabilidad ante normalizaciones seguras.
6. Aplicar una política calibrada usando validación y reportar cobertura frente a errores.

La decisión final será una de estas:

| Estado | Condición | Acción |
|---|---|---|
| `ANSWER_INTENT` | Entrada clara, intención estable y dentro del alcance | Continuar con la función de intención; no afirmar hechos no verificados |
| `CLARIFY` | Falta contexto, hay ambigüedad o predicciones inestables | Formular una pregunta concreta |
| `ABSTAIN_CAPABILITY` | Falta herramienta, permiso, dato privado o fuente actual | Explicar la limitación y qué acceso/fuente se necesita |
| `ABSTAIN_OOD` | Entrada desconocida/ruidosa o incertidumbre no aceptable | Reconocer que no se puede clasificar con seguridad y pedir reformulación |

Esta tabla es una especificación inicial, no una política ya entrenada ni un umbral aprobado.

## 4. Cómo validarla sin contaminar datos

- Entrenar únicamente con el conjunto de entrenamiento.
- Elegir umbrales y calibración solo con validación.
- Mantener prueba válida y OOD como conjuntos reservados.
- Medir exactitud/macro-F1 en preguntas válidas.
- Medir tasa de aceptación incorrecta en OOD y tasa de rechazo de preguntas válidas.
- Construir curvas riesgo-cobertura: cuánto baja el error cuando Nova se abstiene más.
- Medir falsos rechazos por intención y por tipo de frase.
- Reportar intervalos o advertencias por tamaño de muestra; 50 preguntas válidas y 69 OOD son pilotos sintéticos, no una evaluación de producción.
- Repetir exactamente las mismas pruebas para baseline y cada candidato.

## 5. Puertas de aceptación propuestas

No se fija todavía un umbral numérico de producción. Antes de aprobarlo se necesita:
- benchmark válido revisado por una persona y ampliado;
- OOD ampliado revisado por una persona;
- evaluación del baseline ejecutada;
- distribución completa de probabilidades o una alternativa de incertidumbre verificable;
- validación separada para calibración/selección de umbrales;
- comparación riesgo-cobertura y revisión de errores críticos.

## 6. Límites y decisiones

- La confianza softmax no mide verdad factual.
- Una regla de palabras clave puede fallar ante paráfrasis; debe medirse y no tratarse como solución semántica.
- La similitud coseno por sí sola no será aceptada como detector OOD: una prueba exploratoria previa mostró falsos positivos.
- La estabilidad de predicción es una señal auxiliar, no prueba de que una respuesta sea correcta.
- No se cambiarán los pesos del baseline al implementar el primer prototipo de abstención; se mantendrá una ruta de comparación y reversión.

## 7. Próximos pasos

1. Ejecutar `.github/workflows/evaluate-alert1.yml` sobre el baseline.
2. Revisar manualmente los falsos positivos y falsos rechazos.
3. Ampliar el conjunto válido con más de un ejemplo revisado por intención y variación lingüística.
4. Añadir extracción verificable de top-2/margen si el código del modelo lo permite.
5. Implementar primero las reglas duras de capacidad, contexto y entrada.
6. Diseñar una evaluación de riesgo-cobertura antes de fijar umbrales.
7. Ejecutar entrenamiento limpio de 500 épocas cuando el usuario dispare su workflow y evaluar el artefacto por separado.

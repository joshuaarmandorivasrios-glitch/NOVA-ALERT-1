# NOVA G0.9 — diagnóstico de extrapolación posicional y de longitud

**Estado:** especificación; no implementada ni ejecutada.

## Motivación

G0.8 mostró ajuste alto en secuencias de entrenamiento, transferencia parcial a nuevos inicios de reglas conocidas y transferencia muy baja a reglas reservadas. Antes de cambiar el Transformer, G0.9 aislará una pregunta más concreta: ¿el modelo falla cuando debe procesar posiciones o longitudes que apenas vio, incluso cuando la regla matemática sigue siendo conocida?

Este benchmark no sustituye la evaluación de reglas reservadas de G0.8. Separa extrapolación posicional/longitudinal de inferencia de reglas.

## Hipótesis y condiciones

Comparar dos representaciones bajo el mismo protocolo:

1. **Posición absoluta aprendida:** configuración experimental normal, con embeddings posicionales entrenables.
2. **Sin señal posicional aprendida:** embeddings posicionales fijados exactamente en cero durante toda la ejecución. No basta con inicializarlos en cero si el optimizador puede modificarlos.

Ambas condiciones usan la misma arquitectura pequeña, semillas, ejemplos, orden de lotes, objetivo contextual y presupuesto. Solo cambia la señal posicional. El modelo predeterminado y los pesos de producción no se modifican.

## Evaluaciones separadas

- **Longitud dentro de distribución:** secuencias de longitudes usadas en entrenamiento, con inicios reservados para evaluación.
- **Longitud extrapolada:** secuencias más largas que las vistas durante el entrenamiento, pero dentro de max_context.
- **Desplazamiento de posición:** evaluar el mismo patrón desde posiciones iniciales distintas, evitando confundir longitud con identidad de regla.
- **Control de regla conocida:** mantener fijo un incremento conocido para medir si el fallo proviene de posición/longitud y no de una regla nueva.
- **Control de regla reservada:** reportarlo por separado y nunca usarlo para elegir condición ni hiperparámetros.

## Requisitos de rigor

- Usar al menos tres semillas fijas y publicar resultados por semilla, media y desviación estándar.
- Definir y auditar splits antes de entrenar; no compartir secuencias exactas entre entrenamiento y evaluación.
- Alinear exactamente los objetivos contextuales supervisados en ambas condiciones.
- Informar pérdida y exactitud por longitud, posición, regla y semilla.
- Comprobar que los embeddings posicionales permanecen en cero en la condición sin posición.
- Validar argumentos, reproducibilidad y límites de contexto.
- No realizar búsqueda de hiperparámetros mirando held-out.
- Mantener intactos arquitectura predeterminada, pesos de producción y corpus lingüísticos.
- Usar únicamente fixtures sintéticos; no acceder a conversaciones ni al piloto V3 pendiente.

## Criterios de interpretación

- Si ambas condiciones fallan al aumentar longitud, investigar optimización, contexto y señal de entrenamiento antes de atribuirlo a embeddings.
- Si la condición absoluta funciona en longitudes vistas pero cae en longitudes extrapoladas, hay evidencia de dependencia de posiciones aprendidas que no se extrapolan.
- Si la condición sin posición mejora el desplazamiento pero empeora el orden/longitud, la posición aporta información útil y debe estudiarse una representación que generalice; no concluir que eliminar posiciones sea la solución.
- Si ambas transfieren a longitudes conocidas pero fallan en reglas reservadas, la limitación principal sigue siendo inferencia de regla, no longitud.
- Ningún resultado de este benchmark equivale a comprensión del español.

## Entregables previstos

- Runner reproducible y pruebas unitarias.
- Informe por semilla y desgloses por longitud/posición.
- Auditoría de splits y comprobación de embeddings cero.
- Integración en el workflow G0 con tiempo acotado.
- Actualización de este documento con resultados reales solo después de ejecución local y CI.

**Siguiente paso:** implementar el protocolo sin tocar la configuración predeterminada; ejecutar pruebas, runner y suite G0 en Termux, y contrastar con GitHub Actions.

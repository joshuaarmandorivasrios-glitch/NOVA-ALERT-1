# NOVA G0.8 — diagnóstico de capacidad y representación

**Estado:** especificación de trabajo; todavía no implementado.

## Objetivo

G0.5–G0.7 muestran que el Transformer pequeño aprende parte de las secuencias modulares, pero transfiere mal a reglas reservadas. Antes de cambiar arquitectura o aumentar el presupuesto, G0.8 debe separar tres causas posibles: incapacidad de memorizar/ajustar, dificultad de transferir a nuevos inicios y dificultad de inferir una regla completamente nueva.

## Experimentos y controles

1. **Memorización controlada:** entrenar y evaluar sobre el mismo conjunto pequeño, con presupuesto acotado. Sirve para comprobar si la arquitectura y el optimizador pueden ajustar la tarea cuando no se exige generalización.
2. **Regla conocida, inicios nuevos:** entrenar con algunos valores iniciales y validar con inicios disjuntos de las mismas reglas. Reportar pérdida y exactitud de validación.
3. **Regla completamente reservada:** mantener el incremento modular fuera de entrenamiento y validación. Reportar exactitud final por regla y semilla.
4. **Oráculo algorítmico:** conservar una solución determinista como control superior; no confundirla con el modelo neuronal.

## Requisitos de rigor

- Mismas semillas y configuración cuando se comparen condiciones.
- Splits explícitos y auditable cero solapamiento donde corresponda.
- Reportar train/validation/held-out por separado, con media y desviación por semilla.
- No elegir hiperparámetros mirando el conjunto held-out.
- Reproducibilidad, validación de argumentos y pruebas unitarias.
- No modificar arquitectura predeterminada ni pesos de producción.
- No introducir corpus sin aprobación editorial y de licencia.

## Criterios de decisión

- Si falla la memorización, revisar gradientes, optimización, capacidad y señal de entrenamiento antes de hablar de generalización.
- Si memoriza pero falla en inicios nuevos de reglas conocidas, investigar representación posicional/contextual y cobertura de ejemplos.
- Si transfiere a inicios nuevos pero falla en reglas reservadas, la limitación está en inferir/componer la regla; no se resuelve simplemente entrenando más.
- Si los controles son sólidos, documentar el siguiente experimento lingüístico solo con datos aprobados.

## Ejecución prevista

El runner y las pruebas se implementarán después de revisar este diseño y el estado vigente de G0 en GitHub. No se ejecuta entrenamiento con conversaciones privadas ni con el piloto V3 pendiente.

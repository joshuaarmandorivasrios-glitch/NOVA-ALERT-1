# Análisis de errores de generalización — 2026-12-23

**Baseline:** `1481948710fc3e57c2fb6f257d83ca0d041908dc`  
**Fuente:** `generalizacion_baseline.json` del artefacto `alert1-baseline-evaluation`.  
**Resultado:** 30/50 correctas; 20 errores.

## Errores observados

| ID | Intención esperada | Predicción | Confianza | Texto |
|---|---|---|---:|---|
| GEN-005 | ayuda | espacio | 0.225458 | Necesito orientación para resolver un problema. |
| GEN-007 | estudio | productividad | 0.789926 | Ayúdame a organizar el repaso para el examen. |
| GEN-008 | programar | explicar | 0.906326 | ¿Me explicas cómo depurar una función que falla? |
| GEN-010 | sueno | seguridad | 0.388545 | Me cuesta conciliar el sueño por las noches. |
| GEN-016 | elogio | espacio | 0.309814 | Explicas las cosas de una manera excelente. |
| GEN-017 | amor | estado | 0.412978 | ¿Cómo puedo expresar lo que siento por alguien? |
| GEN-018 | ruptura | ia | 0.330844 | Terminé una relación y no sé cómo seguir adelante. |
| GEN-021 | negocio | cocina | 0.153626 | Tengo una idea de negocio, ¿cómo valido si hay clientes? |
| GEN-026 | animales | insulto | 0.162812 | ¿Por qué algunas aves migran durante el invierno? |
| GEN-029 | salud | cocina | 0.204564 | ¿Qué hábitos básicos favorecen una buena hidratación? |
| GEN-032 | musica | explicar | 0.155732 | ¿Qué elementos forman el ritmo de una canción? |
| GEN-034 | futbol | explicar | 0.423680 | Explícame qué significa jugar con una línea defensiva alta. |
| GEN-036 | motivacion | seguridad | 0.321944 | Me falta constancia para perseguir mis metas. |
| GEN-037 | productividad | estado | 0.649130 | ¿Cómo priorizo tareas cuando tengo muchas pendientes? |
| GEN-039 | html | ayuda | 0.470841 | ¿Para qué sirve el atributo aria-label en HTML? |
| GEN-041 | tecnologia | ia | 0.473929 | ¿Cuál es la diferencia entre RAM y almacenamiento? |
| GEN-042 | seguridad | trabajo | 0.289693 | ¿Cómo creo una contraseña robusta y única? |
| GEN-045 | aburrido | insulto | 0.264691 | No encuentro nada interesante que hacer ahora mismo. |
| GEN-046 | opinion | programar | 0.967771 | ¿Qué opinas de aprender programación mediante proyectos? |
| GEN-048 | risa | ansiedad | 0.337619 | JAJA, no puedo parar de reírme. |

## Hallazgos

1. **Confianza alta no equivale a acierto.** GEN-046 fue incorrecto con 0.967771 y GEN-008 con 0.906326. Un umbral de confianza aislado no resuelve el problema.
2. **Intenciones cercanas compiten.** Estudio/productividad, programar/explicar y tecnología/IA se confunden en mensajes donde el vocabulario se solapa.
3. **El modelo pierde señales pragmáticas.** Elogio, opinión, risa, aburrimiento y ruptura dependen del sentido conversacional, no solo de palabras temáticas.
4. **Hay errores de baja confianza.** Varios casos quedan por debajo de 0.40, pero no se ha validado todavía una política que los convierta en aclaración o abstención.
5. **La muestra es demasiado pequeña para generalizar.** Hay un único caso sintético por intención; estos hallazgos sirven para formular hipótesis, no para afirmar tasas por clase.

## Prioridad técnica

- Revisar manualmente si las 50 etiquetas objetivo expresan realmente la intención principal. No asumir que cada etiqueta es correcta solo porque pasó la validación estructural.
- Añadir más ejemplos independientes y revisados por intención, con paráfrasis naturales, mensajes cortos y errores ortográficos moderados.
- Separar clasificación de intención de la capacidad de ejecutar o responder. Por ejemplo, reconocer `programar` no significa que el modelo pueda depurar código.
- Medir distribución top-1/top-2 y margen solo si se pueden extraer de probabilidades reales.
- Diseñar la política de `CLARIFY`/`ABSTAIN` con curvas riesgo-cobertura; mantener el baseline sin cambios hasta que el candidato supere pruebas reservadas.

**No hacer:** no incorporar estos 50 casos ni los 69 OOD al entrenamiento, no ajustar umbrales con el conjunto held-out y no modificar etiquetas solo para mejorar la puntuación.

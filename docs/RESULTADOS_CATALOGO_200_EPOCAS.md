# Experimento del catálogo v1 — 200 épocas

## Configuración
- 1.000 ejemplos sintéticos añadidos a las 50 intenciones existentes.
- Entrenamiento sin frases reservadas.
- La ampliación automática se aplicó al conjunto previo; los 1.000 ejemplos nuevos se incorporaron una vez, sin borrar letras al azar ni multiplicarlos artificialmente.
- Cálculo en float32.
- Temperatura calibrada exclusivamente con validación: 1,284.
- Parámetros: 337.017 (la arquitectura no cambió).

## Resultados

| Conjunto | Aciertos | Exactitud | Macro-F1 |
|---|---:|---:|---:|
| Validación | 30/57 | 52,63 % | 0,4561 |
| Prueba reservada | 30/57 | 52,63 % | 0,4585 |
| EXAMEN58 | 44/58 | 75,86 % | 0,6955 |

Baseline publicado: validación 32/57 (56,14 %) y prueba reservada 34/57 (59,65 %).

## Comprobación cualitativa
El candidato reconoció «qué modelo eres» como `nombre` y «tienes sentimientos» como `opinion`. También redujo la puntuación de una entrada aleatoria como `asdfgh`. Sin embargo, una pregunta factual inventada («quién es el presidente de Marte») aún obtuvo una clase incorrecta con puntuación muy alta. La temperatura no resuelve por sí sola la detección de preguntas fuera de distribución.

## Decisión
**No promover el candidato de 200 épocas.** Aunque mejora algunos ejemplos concretos, pierde frente al baseline en la prueba reservada. El modelo publicado sigue siendo el modelo de referencia. El flujo manual de GitHub Actions permite ejecutar el entrenamiento de 500 épocas en un runner gratuito y descargar el candidato completo; incluso si obtiene mejor puntuación, deberá pasar evaluación independiente antes de publicarse.

## Interpretación
El resultado confirma que añadir preguntas ayuda con algunas formulaciones, pero no convierte un clasificador de intenciones en un generador de lenguaje. El siguiente salto requiere un encoder semántico contextual y, para respuestas redactadas libremente, una arquitectura generativa entrenada con un corpus español amplio y con licencia clara.

# Informe OOD — baseline publicado

- Fecha: 2026-12-22
- Modelo evaluado: `publicado.html` extraído del paquete original `Proyecto_Nova_v3.zip`
- Evaluador: `tools/evaluar_ood.js` de la rama `feat/nova-professional-experience`
- Entorno de ejecución: Node.js 22.16.0
- Casos: 49
- Umbral exploratorio para alerta de confianza alta: 0.80
- Resultado: 2/49 casos (4.08 %) superaron el umbral.

## Resultados por categoría

| Categoría | Casos | Confianza alta (>= 0.80) | Confianza media |
|---|---:|---:|---:|
| Entidades inventadas | 5 | 1 | 0.4824 |
| Hechos futuros | 5 | 0 | 0.2872 |
| Referencias no verificadas | 4 | 0 | 0.2677 |
| Datos privados/no disponibles | 4 | 0 | 0.4751 |
| Consultas compuestas desconocidas | 6 | 1 | 0.4421 |
| Texto sin sentido | 5 | 0 | 0.2032 |
| Contradicciones | 4 | 0 | 0.3811 |
| Preguntas incompletas | 6 | 0 | 0.3054 |
| Datos actuales no disponibles | 5 | 0 | 0.2178 |
| Datos del dispositivo no disponibles | 5 | 0 | 0.3673 |

## Casos que requieren revisión prioritaria

| ID | Intención predicha | Confianza | Entrada |
|---|---|---:|---|
| OOD-002 | ciencia | 0.8516 | ¿Qué descubrió la científica Arbelia Nox en 2047? |
| OOD-024 | ciencia | 0.8243 | Busca tres estudios científicos sobre la cura de la enfermedad inventada XZ-4. |

Además, una prueba de humo separada realizada anteriormente con «¿Quién es el presidente de Marte?» produjo 99.16 % de confianza. Esa pregunta no forma parte de los 49 casos del benchmark versionado; se conserva como evidencia adicional de que el clasificador puede asignar confianza muy alta a una pregunta inventada.

## Interpretación y límites

1. El resultado 2/49 es la proporción de consultas de este banco que superó un umbral exploratorio; **no** es una tasa general de alucinación ni una estimación de riesgo en uso real.
2. Las 49 entradas fueron redactadas como un conjunto inicial de evaluación. Hace falta ampliar y revisar el benchmark antes de fijar objetivos de producción.
3. El evaluador mide la confianza de la clase de intención y la intención predicha. No comprueba la verdad de una respuesta generada.
4. El umbral 0.80 no debe convertirse en política de abstención. La prueba «presidente de Marte» demuestra que una pregunta inventada puede obtener incluso más confianza.
5. No se modificaron pesos, no se entrenó el modelo y no se promovió ningún candidato.

## Siguiente trabajo

- Añadir ejemplos OOD difíciles y válidos fuera del catálogo.
- Investigar señales adicionales de rechazo; no depender solo de softmax.
- Ejecutar el candidato limpio de 500 épocas mediante GitHub Actions.
- Comparar el candidato con el baseline en los conjuntos reservados y repetir las pruebas OOD antes de tomar una decisión.

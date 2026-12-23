# Auditoría de datos y primer reentrenamiento limpio de Alert 1

## Hallazgos reproducidos

El código original incluía esta operación:

```python
W=train(aug(entrena+[p for p in test if clave(p[0]) not in {clave(a) for a,_ in val+prueba}]))
```

El conjunto `test` se excluía de `entrena`, pero después se volvía a agregar a la llamada de entrenamiento. Por eso EXAMEN58 no era una prueba independiente.

También se comprobó una segunda fuga: la ampliación `aug()` podía generar una frase reservada. Caso encontrado: `holaa` aparece en el conjunto reservado y vuelve a aparecer al ampliar el entrenamiento. Por eso el arreglo filtra las frases reservadas después de la ampliación y tras aplicar la misma normalización.

## Comprobación de particiones

| Conjunto | Ejemplos |
|---|---:|
| Frases canónicas originales | 290 |
| Entrenamiento deduplicado antes de ampliar | 918 |
| Validación | 57 |
| Prueba de variaciones | 57 |
| EXAMEN58 | 58 |
| Candidatos ampliados | 6.426 |
| Entradas después de filtrar reservas y duplicados | 6.414 |

Se verificó que el entrenamiento ampliado no comparte claves normalizadas con validación, prueba ni EXAMEN58. Las tres particiones reservadas tampoco se solapan entre sí.

## Resultados del reentrenamiento limpio (500 épocas)

| Evaluación | Aciertos | Total | Exactitud | Macro-F1 |
|---|---:|---:|---:|---:|
| Validación | 29 | 57 | 50,88 % | 0,4386 |
| Prueba de variaciones | 31 | 57 | 54,39 % | 0,4690 |
| EXAMEN58 limpio | 44 | 58 | 75,86 % | 0,6782 |

## Comparación con el modelo publicado

- Modelo publicado: validación 32/57 (56,14 %).
- Modelo publicado: prueba de variaciones 34/57 (59,65 %).
- El 58/58 histórico en EXAMEN58 no es válido como prueba independiente: el pipeline original reincorporaba esas frases al entrenamiento.
- El reentrenamiento limpio todavía no supera al modelo publicado en validación ni en la prueba de variaciones.

## Decisión

**No promover todavía los pesos limpios a producción.** El reentrenamiento corrige la metodología, pero no demuestra una mejora general. Se conserva el HTML publicado como referencia y el modelo limpio como experimento. El siguiente trabajo debe centrarse en selección de época mediante validación, análisis por intención, normalización menos agresiva y pruebas nuevas que no se usen para ajustar hiperparámetros.

No se debe presentar EXAMEN58 como comparable con el resultado histórico contaminado.

# Auditoría de integridad de bancos — 2026-12-23

## Alcance

Auditoría estática de los tres JSON versionados en esta rama. No ejecuta Alert 1 ni modifica entrenamiento.

## Resultados observados

| Banco | Filas/casos | Clases/categorías | Duplicados normalizados internos |
|---|---:|---:|---:|
| Catálogo de intenciones | 1,000 | 50 intenciones | 0 |
| Generalización reservada | 50 | 50 intenciones | 0 |
| OOD reservado | 69 | 10 categorías | 0 |

- El catálogo tiene exactamente 20 ejemplos por cada intención.
- Generalización cubre una vez cada una de las 50 intenciones del catálogo.
- Coincidencias exactas tras normalización: 0 entre catálogo/generalización, 0 entre catálogo/OOD y 0 entre generalización/OOD.
- Los 69 casos OOD esperan abstención.
- Los bancos siguen siendo sintéticos; ausencia de duplicados exactos no descarta similitud semántica ni valida etiquetas.

## Refuerzo implementado

`tools/validar_benchmarks.js` ahora comprueba:
- textos válidos y únicos dentro del catálogo;
- distribución balanceada por intención;
- cobertura exacta de todas las intenciones en generalización;
- categorías OOD de texto, no vacías y únicas;
- IDs y textos de cada caso con tipos válidos;
- separación exacta normalizada entre los tres bancos.

Se añadieron cuatro grupos de regresión en `tools/validar_benchmarks.test.js` para duplicados del catálogo, desbalance de clases, intención omitida y categoría OOD inválida.

## Estado de ejecución

La inspección de los datos actuales se ejecutó directamente sobre los JSON recuperados del repositorio y arrojó los conteos anteriores. Los nuevos tests automatizados y `npm test` todavía deben ejecutarse en Node/GitHub Actions; no se declara la suite aprobada.

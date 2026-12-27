# Revisión editorial — NOVA Programming Pilot V1

**Rama revisada:** `feat/nova-professional-experience`
**HEAD inspeccionado antes de escribir:** `2c4309052f390f80b10c062cb5a56a12826491aa`
**Estado:** borrador de revisión; no aprobado.

## Revisión manual del lote original

Se revisaron los seis diálogos del piloto:

- `000001`: el código de la función es coherente con el requisito. La respuesta de pruebas necesitaba indicar el import del módulo y cómo ejecutar pytest; se prepara una alternativa.
- `000002`: el límite del ciclo original produce `IndexError`; las dos correcciones propuestas devuelven cero para una lista vacía.
- `000003`: los casos cubren positivos, negativos y cero. La validación excluye `bool`, que en Python es subclase de `int`; el contrato se limita explícitamente a enteros.
- `000004`: evita adivinar el archivo y pide estructura y traceback antes de modificar el repositorio.
- `000005`: no inventa una API reciente; solicita versión/documentación y luego ofrece una ruta GET básica claramente identificada como ejemplo habitual.
- `000006`: rechaza `rm -rf *` y distingue la previsualización `git clean -ndX` de la eliminación `git clean -fdX`.

## Revisión propuesta

La alternativa de `000001` está en `data/own_data/pilot/nova_es_programming_pilot_v1_revisions_draft.jsonl`.

## Límites

La evaluación automática del repositorio comprueba estructura y heurísticas conversacionales; no ejecuta Python, pytest ni comandos Git. La revisión manual tampoco sustituye pruebas de ejecución en un entorno aislado. Todos los registros siguen sintéticos, `needs_revision` y con revisión de licencia pendiente. No exportar ni entrenar todavía.

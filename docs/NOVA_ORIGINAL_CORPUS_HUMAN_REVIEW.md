# NOVA — revisión humana del corpus original

## Objetivo

La herramienta `scripts/review_nova_original_corpus.py` permite revisar desde Termux los 64 borradores originales de G0.24, G0.25 y G0.26, uno por uno. No modifica los paquetes fuente, no aprueba automáticamente, no entrena y no sube decisiones a GitHub.

Los 64 registros contienen 216 respuestas de NOVA. Son borradores asistidos por IA en español general neutro; no deben presentarse como conversaciones humanas ni como material con derechos exclusivos ya demostrados.

## Cinco puertas independientes

Cada registro necesita una decisión explícita para:

1. **Editorial:** claridad, gramática, naturalidad y utilidad.
2. **Semántica:** exactitud, razonamiento y coherencia de todos los turnos.
3. **Similitud:** posibles coincidencias con material conocido; la herramienta no puede demostrar originalidad jurídica.
4. **Privacidad:** ausencia de datos personales, secretos o información privada. Los escáneres son heurísticos y no detectan todo.
5. **Derechos:** evaluación interna de procedencia y permiso de uso. Marcarla aprobada no es un dictamen jurídico ni concede exclusividad; la revisión legal sigue pendiente antes de publicar o comercializar.

Cada puerta admite `pending`, `approved` o `rejected`. Si hay duda, conserva `pending`. No marques una puerta aprobada sin haber revisado el contenido correspondiente.

## Almacenamiento y seguridad

- Los paquetes G0.24/G0.25/G0.26 y la política original-first se validan antes de iniciar la revisión.
- Las decisiones se guardan fuera del repositorio, por defecto en `~/.nova/reviews/original-corpus-decisions.jsonl`.
- El archivo principal conserva la última decisión por ID, hash de la fuente, hash del diálogo efectivo, versión de corrección, revisor, fecha, estados y nota breve; no copia los textos de conversación.
- Cada cambio guardado añade un evento al historial append-only `~/.nova/reviews/original-corpus-history.jsonl`, con estados anteriores y nuevos; ambos archivos permanecen fuera del repositorio.
- Si un paquete fuente cambia, las decisiones antiguas se rechazan por hash y deben revisarse de nuevo.
- Los paquetes originales permanecen intactos.
- Los registros rechazados quedan excluidos. Para un caso dudoso, usa `pending` en lugar de `rejected`.
- Validation/test se mantienen separados de train por familias completas, no por mensajes individuales.

## Uso en Termux

Desde la raíz del repositorio:

```bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1

# Ver el estado inicial; no muestra conversaciones ni aprueba nada.
python scripts/review_nova_original_corpus.py report

# Revisar un registro por sesión.
python scripts/review_nova_original_corpus.py review --reviewer-id revisor-local --limit 1

# Consultar el progreso después de cada sesión.
python scripts/review_nova_original_corpus.py report
```

En cada registro se muestran todos los turnos. Para cada puerta responde:

- `a`: aprobar esa puerta después de revisarla.
- `r`: rechazar el registro en esa puerta.
- `p`: dejarla pendiente.
- `s`: saltar el registro completo sin guardar ningún cambio.
- Enter: conservar el estado anterior.

La nota es opcional; no escribas datos personales ni secretos. La herramienta guarda cada decisión al terminar el registro, por lo que una interrupción no borra las revisiones ya guardadas. El historial append-only permite auditar cambios posteriores sin perder el estado anterior.

Repite el comando `review` en sesiones separadas hasta terminar los registros que quieras evaluar. El límite por defecto es uno para que sea manejable desde el teléfono; se puede aumentar con `--limit 3`. Para corregir una decisión concreta —incluso un registro aprobado o rechazado— usa `--record-id ID`; la nueva decisión reemplaza el estado vigente y queda registrada en el historial. Ejemplo: `python scripts/review_nova_original_corpus.py review --reviewer-id revisor-local --record-id nova-g024-001`.

## Correcciones editoriales versionadas (sin tocar los originales)

Si un borrador necesita cambios, corrige el mensaje antes de aprobar sus puertas. El editor conserva intactos los tres paquetes fuente y guarda un log JSONL local append-only en `~/.nova/reviews/original-corpus-overrides.jsonl`. Cada evento registra ID, índice de mensaje (empieza en 0), versión, editor, fecha, hash del texto anterior, hash del reemplazo y motivo. La cadena se valida al cargar; una fuente modificada o una secuencia/hash roto falla cerrada.

Ejemplo para corregir el primer mensaje del registro inicial (la pregunta del usuario):

```bash
python scripts/review_nova_original_corpus.py edit \
  --record-id nova-g024-001 \
  --message-index 0 \
  --editor-id josh-local \
  --replacement '¿Qué diferencia hay entre ahorrar e invertir?' \
  --reason 'Corrección gramatical'
```

Si omites `--replacement`, la herramienta te la solicita por consola. El texto corregido se vuelve a mostrar durante la revisión y se usa en la exportación. Se aplica el escáner heurístico de privacidad; si detecta una posible señal, no guarda el cambio. El log contiene el texto corregido, así que debe permanecer privado y fuera de GitHub.

Una corrección invalida automáticamente cualquier decisión humana anterior de ese registro y deja un evento de auditoría con los hashes y las puertas anteriores. El registro vuelve a requerir las cinco revisiones. Cada nueva corrección incrementa la versión y enlaza el hash del mensaje previo. El reporte y el manifiesto de exportación registran también el SHA-256 del log de correcciones y el número de versiones aplicadas. Nunca se modifica el paquete original.

Para ver los registros corregidos, revisa normalmente; para revisar todos los turnos y aprobar las puertas del contenido vigente:

```bash
python scripts/review_nova_original_corpus.py review --reviewer-id josh-local --record-id nova-g024-001
python scripts/review_nova_original_corpus.py report
```

Las decisiones nuevas quedan vinculadas al hash del diálogo corregido y a su versión. No se aceptan aprobaciones de una versión anterior.

## Exportación — solo después de revisar

La exportación es una acción separada y requiere confirmación explícita:

```bash
python scripts/review_nova_original_corpus.py export --confirm-export
```

Solo se incluyen registros cuyas cinco puertas estén aprobadas. Se requieren al menos seis registros y tres grupos de familias para crear particiones no vacías. Todas las conversaciones de una misma familia y paquete permanecen juntas en una sola partición. El seed queda registrado para reproducibilidad.

La salida predeterminada está fuera del repositorio en `~/.nova/corpora/original-reviewed`, con:

- `train.approved.jsonl`
- `validation.approved.jsonl`
- `test.approved.jsonl`
- `report.json`
- `run_manifest.json`

La exportación no inicia entrenamiento. Para entrenar seguirán siendo necesarias la revisión del corpus completo, la inspección de las particiones y una acción independiente con `nova_private.py train --confirm-training`. No subas decisiones, corpus aprobado, historial privado ni checkpoints a GitHub.

## Límites y criterio

La herramienta administra decisiones humanas; no determina si un texto es verdadero, natural, original, jurídicamente protegible o libre de toda información sensible. Los validadores automáticos y los anclajes de turnos son controles estructurales, no sustitutos de la revisión humana.

El estado inicial esperado es 64 registros sin revisar, cero aprobados, entrenamiento deshabilitado y ningún checkpoint nuevo.

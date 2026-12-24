# NOVA OWN DATA — Borradores de revisión del piloto v2

**Estado:** propuestas editoriales pendientes de revisión humana.  
**Archivo candidato:** `data/own_data/pilot/nova_es_general_pilot_v2_revisions_draft.jsonl`  
**Original preservado:** `data/own_data/pilot/nova_es_general_pilot_v2.jsonl`

## Alcance y reglas

Este archivo contiene únicamente cinco candidatos revisados (IDs 000026, 000030, 000033, 000034 y 000039). No reemplaza ni modifica el JSONL v2 original. Los IDs se repiten intencionalmente porque cada registro es una propuesta alternativa para el mismo ejemplo; no se deben concatenar ambos archivos ni mezclarlos como si fueran ejemplos independientes.

Todos los candidatos conservan `review_status=needs_revision` y `license_review=pending`. No están aprobados para entrenamiento ni para distribución comercial. La revisión editorial y la revisión de derechos son procesos distintos y siguen pendientes.

## Cambios propuestos

| ID | Ajuste |
|---|---|
| 000026 | Entrega el mensaje formal solicitado, con extensión hasta el viernes y sin inventar un motivo. |
| 000030 | Incorpora el patio del colegio en la invitación y pregunta si las 10:00 son de la mañana o de la noche antes de cerrarla. |
| 000033 | Solicita el texto fuente después de acordar priorizar la cobertura de los diez apartados. |
| 000034 | Mantiene el tono amable y menciona la fecha de entrega sin inventar un día concreto. |
| 000039 | Conserva la respuesta incorrecta como contexto con `train_target=false`; la respuesta corregida permanece como objetivo de entrenamiento. |

## Cómo validar el borrador

Desde la raíz del repositorio, después de actualizar la rama:

```bash
python - <<'PY'
from nova_g0.own_corpus import load_jsonl

path = "data/own_data/pilot/nova_es_general_pilot_v2_revisions_draft.jsonl"
result = load_jsonl(path)
print("Aceptados:", len(result["examples"]))
print("Rechazados:", len(result["rejected"]))
for item in result["rejected"]:
    print(item)
PY
```

El resultado estructural esperado es cinco aceptados y cero rechazados. Esto solo comprueba el esquema y las reglas del validador; no demuestra calidad editorial, exactitud independiente ni derechos comerciales.

## Verificación especial del ejemplo 000039

`encode_conversation` debe mantener todos los mensajes en el contexto causal y excluir de la pérdida el contenido de la primera respuesta del asistente. La respuesta de autocorrección sí queda seleccionada como objetivo. La prueba de integración de entrenamiento con máscaras comprueba el mecanismo general; este archivo aún debe pasar la validación local y una revisión del ejemplo concreto.

## Próxima decisión editorial

Una persona debe revisar los cinco candidatos y decidir si cada uno puede pasar a `approved`. No cambiar automáticamente estados ni exportar estos datos. La revisión de derechos continúa pendiente incluso si el contenido supera la revisión editorial.

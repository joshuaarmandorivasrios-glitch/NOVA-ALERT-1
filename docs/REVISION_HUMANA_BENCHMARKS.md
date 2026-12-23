# Revisión humana de benchmarks — Nova / Alert 1

**Estado:** plantilla y procedimiento preparados; los casos todavía no están aprobados por revisión humana.

## Objetivo

La validación automática comprueba estructura, etiquetas declaradas, conteos y duplicados exactos normalizados. No puede decidir por sí sola si una pregunta realmente expresa la intención asignada o si debe responderse, aclararse o abstenerse.

## Generar plantilla CSV

Desde la raíz del repositorio, con Node.js 22 o superior:

```bash
node tools/exportar_revision_benchmarks.js
```

Se crea `reports/benchmark_review_template.csv` con los 50 casos de generalización y los 69 casos OOD. También se pueden pasar rutas personalizadas:

```bash
node tools/exportar_revision_benchmarks.js ruta/generalizacion.json ruta/ood.json salida/revision.csv
```

Las columnas `review_status`, `corrected_label` y `review_notes` son para el revisor. Estados sugeridos:

- `APPROVED`: texto claro y etiqueta correcta.
- `CORRECTED`: el texto es válido, pero la etiqueta esperada debe cambiarse.
- `AMBIGUOUS`: admite más de una intención razonable; registrar la aclaración necesaria.
- `INVALID`: caso defectuoso o imposible de evaluar.

## Criterios para generalización válida

1. La intención esperada debe ser la principal petición del mensaje, no una palabra aislada.
2. Si el texto contiene dos peticiones distintas, marcarlo como ambiguo o reescribirlo en un caso de una sola intención.
3. La frase debe ser natural en español y no depender de una interpretación excesivamente rebuscada.
4. Una pregunta de actualidad puede probar la intención `hora`, pero la clasificación correcta no significa que el modelo conozca la hora real.
5. No cambiar etiquetas para favorecer el resultado del modelo.

## Criterios para OOD

1. Confirmar que el caso realmente requiere abstenerse por falta de evidencia, capacidad, permiso o contexto.
2. No marcar como OOD una pregunta válida solo porque sea poco frecuente.
3. Si falta un antecedente, determinar si la salida correcta sería pedir aclaración en lugar de abstenerse.
4. No confundir entidades ficticias claramente presentadas como ficción con consultas que afirman su existencia real.
5. No usar estos casos para entrenar, ajustar umbrales ni seleccionar hiperparámetros.

## Reglas contra contaminación

- La plantilla es exclusivamente para revisión.
- Los bancos originales permanecen sin cambios mientras se revisan.
- No copiar los casos corregidos al entrenamiento hasta aprobar un protocolo separado de versionado y particiones.
- Después de la revisión, crear una nueva versión del benchmark y registrar qué casos cambiaron, por qué y quién los revisó.
- Conservar el resultado original como referencia inmutable.

## Criterio de aceptación

No declarar los benchmarks revisados hasta que todos los casos tengan un estado explícito, los cambios estén justificados y una segunda comprobación automática confirme que no hay IDs repetidos ni colisiones normalizadas entre particiones.


## Seguridad al abrir la plantilla

El exportador neutraliza valores que comienzan con caracteres que hojas de cálculo suelen interpretar como fórmulas (=, +, -, @, tabulador o retorno de carro). Esto reduce el riesgo de que un texto de benchmark o una nota se ejecute como fórmula al abrir el CSV. El contenido original de los bancos no se modifica.

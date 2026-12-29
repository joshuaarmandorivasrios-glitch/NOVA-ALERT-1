# Política interna de datos originales de NOVA

**Estado:** borrador interno; no es una licencia pública ni una concesión de derechos.

1. El corpus principal se redacta específicamente para NOVA; datasets externos no son requisito.
2. Cada ejemplo conserva procedencia, método de creación, fecha, responsable de revisión, idioma, tema y estado de cada revisión.
3. Se permiten registros humanos originales y registros asistidos por IA que hayan recibido revisión humana. Se debe registrar la asistencia; no se presume exclusividad jurídica automática.
4. Se prohíbe por defecto importar conversaciones privadas, material de origen desconocido, texto copiado de terceros o datasets cuya licencia no se haya verificado.
5. Revisión editorial, semántica, privacidad y derechos son puertas independientes. Ningún test estructural las sustituye.
6. Ningún registro entra al entrenamiento mientras todas las revisiones aplicables no estén aprobadas explícitamente.
7. Las fuentes externas, si se aceptan más adelante, permanecen aisladas y conservan sus licencias, atribuciones y restricciones.
8. El código, modelo, dataset y dependencias pueden tener condiciones distintas. La futura licencia propietaria de NOVA solo cubrirá aquello sobre lo que el proyecto tenga derechos suficientes.
9. La edición pública se desarrollará por separado, después de disponer de computadora y completar revisión de seguridad, privacidad, calidad y licencias.
10. La política se revisará antes de cualquier distribución pública, comercialización o acuerdo con terceros.

La revisión jurídica puede posponerse mientras el proyecto sea privado y experimental. Debe realizarse antes de publicar o comercializar. Esta política no constituye asesoría legal.


## Origen adicional para borradores asistidos (G0.24)

Se admite el valor `ai_assisted_original_pending_human_review` únicamente para identificar material asistido por IA que todavía no ha recibido revisión humana. No equivale a `ai_assisted_original_human_reviewed`, no permite afirmar autoría humana, no concede derechos exclusivos y nunca habilita entrenamiento. El registro debe permanecer pendiente hasta que una persona revise el contenido, documente su intervención y complete por separado las revisiones editorial, de privacidad, similitud y derechos.

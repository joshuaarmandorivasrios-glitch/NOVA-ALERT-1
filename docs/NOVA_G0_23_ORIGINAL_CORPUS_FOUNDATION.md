# NOVA G0.23 — fundamento del corpus original-first

## Decisión
El núcleo lingüístico de NOVA se construirá primero con contenido original creado específicamente para el proyecto. Ningún dataset externo será requisito para entrenar el núcleo. Las fuentes externas podrán evaluarse en el futuro, siempre aisladas, con procedencia y licencia verificadas y sin mezclarse silenciosamente con el corpus propio.

## Alcance de esta entrega
- Define una política interna de corpus original-first.
- Establece 14 campos obligatorios de procedencia por registro.
- Distingue contenido redactado por personas y contenido asistido por IA con revisión humana.
- Prohíbe por defecto importar conversaciones privadas, fuentes desconocidas, texto copiado o datasets sin verificar.
- Separa revisión editorial, semántica, privacidad y derechos.
- Mantiene el entrenamiento deshabilitado: cero registros aprobados y cero cambios en pesos/checkpoints.
- Prepara una futura edición pública separada de la versión privada de desarrollo.

## Qué significa «propio»
«Propio» significa que NOVA crea y controla su arquitectura, código original y material redactado específicamente para el proyecto, sujeto a la determinación real de autoría y derechos. El uso de IA como apoyo debe registrarse; no se presume que toda salida asistida tenga automáticamente derechos exclusivos. Las obligaciones de cualquier dependencia, librería, runtime o fuente externa siguen vigentes.

## Licencia y comercialización
La intención futura es redactar términos propietarios para los materiales de NOVA cuyos derechos realmente correspondan al proyecto. Esta política es un borrador interno, no una licencia concedida ni asesoría jurídica. No hace falta pagar una revisión legal para seguir desarrollando en privado; antes de publicar, vender, distribuir pesos/datasets o firmar acuerdos comerciales, habrá que revisar los términos aplicables. Los derechos de terceros no se sustituyen por una licencia de NOVA.

## Procedencia obligatoria
Cada registro futuro debe guardar:
1. ID estable y fecha de creación.
2. Origen y método de creación (humano o asistido por IA).
3. Responsable de edición humana.
4. Idioma/variedad, tema y familia de tarea.
5. Referencias de fuentes (vacío si es completamente original).
6. Revisión de similitud, privacidad, calidad editorial y derechos.
7. Elegibilidad de entrenamiento, que solo puede activarse tras todas las aprobaciones.

## Reglas de corpus
- No usar conversaciones privadas del usuario ni de terceros sin autorización explícita, específica y documentada.
- No copiar respuestas de ChatGPT, sitios, libros o repositorios como si fueran originales.
- No importar automáticamente fixtures de pruebas al entrenamiento.
- No usar validación ni prueba para optimizar el entrenamiento.
- No permitir que un validador de estructura apruebe calidad semántica o derechos.
- Mantener el español general como primer objetivo; las variedades hondureñas y centroamericanas se añadirán después con diversidad contextual y sin asumir que una expresión representa a toda una comunidad.

## Verificación
En Termux:
```bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1
python -m unittest tests.test_nova_g0_23_original_corpus_policy -v || exit 1
python scripts/validate_nova_g0_23_original_corpus_policy.py || exit 1
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v
git status --short --branch
```

La prueba automatizada valida que la política no se pueda activar, que no se salten puertas de revisión y que el entrenamiento permanezca bloqueado. No certifica derechos de autor ni calidad semántica de registros futuros.

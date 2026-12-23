# Nueva etapa de comprensión de Alert 1

## Diagnóstico del comportamiento observado

Alert 1, en la versión recibida, es principalmente un clasificador de intenciones: convierte palabras y trigramas de caracteres en un vector de 2.048 valores, procesa ese vector con una capa oculta de 160 unidades y selecciona una de sus clases. No es un modelo generativo de lenguaje.

El porcentaje mostrado anteriormente era la probabilidad softmax de la clase ganadora. No estaba calibrado y podía ser alto incluso cuando la clase elegida era incorrecta. Además, la memoria conversacional heredada se consultaba con similitud coseno > 0,75, umbral demasiado permisivo para respuestas de corpus genérico.

## Cambios incorporados en esta rama

- Catálogo inicial de 1.000 frases en español, 50 intenciones y 20 ejemplos por intención.
- Las 1.000 frases están marcadas como datos sintéticos de entrenamiento; no se mezclan con validación, prueba ni EXAMEN58.
- El proceso de entrenamiento las integra en las clases existentes.
- Se excluye la eliminación aleatoria de letras durante la ampliación, porque introducía ruido ortográfico sin control.
- Se filtran las frases reservadas después de ampliar el conjunto.
- Se ajusta una temperatura con el conjunto de validación, nunca con el conjunto de prueba.
- La interfaz deja de mostrar el porcentaje softmax sin calibrar.
- La recuperación de memoria heredada se vuelve mucho más estricta para reducir coincidencias engañosas.
- Se añade un flujo manual de GitHub Actions para entrenar un candidato sin reemplazar el modelo publicado.
- La identidad visual usa una nova estelar vectorial: núcleo brillante, llamaradas asimétricas, órbita y partículas; se evita el monograma N y la estrella de cuatro puntas.
- Se agregan perfil local y ajustes; se indica claramente que aún no existe una cuenta en línea.

## Límites importantes

Las 1.000 frases son paráfrasis sintéticas iniciales. Mejoran cobertura lingüística de las intenciones actuales, pero no representan 1.000 conversaciones humanas independientes ni añaden conocimiento factual. Una clasificación de intención sigue seleccionando respuestas asociadas a clases; no genera lenguaje libre.

Para que Alert 1 redacte respuestas nuevas de manera autónoma se necesitaría una arquitectura generativa (por ejemplo, un pequeño modelo autoregresivo), un corpus de texto amplio y legal, tokenización, entrenamiento por lotes, validación de calidad y recursos de cómputo. No se debe afirmar que ya tiene esa capacidad.

## Entrenamiento candidato

En GitHub, abrir **Actions** → **Entrenar Alert 1 (candidato limpio)** → **Run workflow**. Al terminar, descargar el artefacto `alert1-clean-candidate`.

No publicar el candidato automáticamente. Comparar validación, prueba reservada, macro-F1, calibración, rechazo de entradas desconocidas, memoria y rendimiento móvil. El modelo publicado se conserva como baseline.

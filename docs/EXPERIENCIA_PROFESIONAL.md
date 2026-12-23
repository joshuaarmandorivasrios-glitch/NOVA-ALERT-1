# Nova · experiencia profesional

## Estrategia
La aplicación se genera desde `Proyecto_Nova_v3.zip` para conservar el modelo y su lógica. El build extrae `publicado.html`, aplica una capa de presentación y publica el resultado en `dist/index.html`.

## Principios
- No sobrescribir el ZIP original ni los HTML históricos.
- Mantener Alert 1 y su identidad; cambiar presentación sin reemplazar el modelo.
- Iconografía SVG vectorial, sin emojis como sustitutos de logotipos.
- Diseño adaptable a Android, escritorio y tablet.
- Respetar `prefers-reduced-motion`.
- No presentar respuestas simuladas como salidas del modelo.

## Antes del lanzamiento
1. Corregir la fuga de datos del pipeline y congelar conjuntos de prueba.
2. Reentrenar desde un split limpio y comparar contra el baseline.
3. Ejecutar regresiones de chat, memoria, historial, calculadora y exportación 3D.
4. Revisar accesibilidad, almacenamiento local y rendimiento móvil.
5. Publicar solo después de que las pruebas del modelo y de la aplicación pasen.

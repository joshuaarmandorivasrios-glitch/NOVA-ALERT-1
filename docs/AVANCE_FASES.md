# Registro de avance — Nova / Alert 1

Rama de trabajo: `feat/nova-professional-experience`
Repositorio: `joshuaarmandorivasrios-glitch/NOVA-ALERT-1`

## Fase 1 — Base, auditoría y experiencia de uso

- [x] Recuperar y auditar el proyecto original.
- [x] Detectar y documentar la fuga de datos del entrenamiento anterior.
- [x] Crear un catálogo inicial de 1.000 frases sintéticas para 50 intenciones.
- [x] Preparar un entrenador limpio que excluye validación, prueba y examen después de la ampliación.
- [x] Preparar calibración de temperatura usando solo validación.
- [x] Crear workflow manual de GitHub Actions para un candidato de 500 épocas.
- [x] Mejorar la interfaz, perfil local y ajustes con límites explicados.
- [x] Sustituir el icono genérico por una identidad visual propia: una nova estelar vectorial.
- [x] Añadir validación de la identidad visual al proceso de build.
- [x] Registrar resultados del candidato de 200 épocas.

### Resultado de la fase 1

El candidato de 200 épocas **no se promovió**: obtuvo 30/57 en validación y 30/57 en prueba reservada, por debajo del baseline publicado (32/57 y 34/57). El modelo publicado se conserva. La versión visual más reciente quedó desplegada como preview READY.

## Fase 2 — Evaluación y robustez del modelo

- [ ] Ejecutar el workflow de 500 épocas desde GitHub Actions.
- [ ] Revisar artefactos y métricas completas del candidato.
- [ ] Comparar contra baseline con exactitud y macro-F1 en conjuntos reservados.
- [ ] Construir un conjunto OOD independiente: preguntas factuales no cubiertas, entidades inventadas, preguntas compuestas y entradas sin sentido.
- [ ] Medir falsas respuestas seguras y diseñar rechazo cuando el modelo no tenga evidencia.
- [ ] Probar frases nuevas que no estén copiadas del catálogo.
- [ ] No promover ningún candidato que no supere las pruebas de forma consistente.

## Fase 3 — Comprensión semántica

- [ ] Evaluar encoders pequeños multilingües/españoles con licencia y uso verificables.
- [ ] Medir calidad en español real, paráfrasis y preguntas fuera de distribución.
- [ ] Comparar coste de memoria, latencia y ejecución en Android.
- [ ] Diseñar integración sin destruir el modelo actual ni su historial.
- [ ] Mantener una ruta de reversión al baseline.

## Fase 4 — Generación autónoma

- [ ] Seleccionar una arquitectura generativa pequeña que pueda ejecutarse en el hardware objetivo.
- [ ] Verificar licencias del modelo base y del corpus español.
- [ ] Preparar tokenizer, corpus, entrenamiento/ajuste y evaluación de seguridad/calidad.
- [ ] Separar claramente memoria personal, conocimiento y generación de texto.
- [ ] Validar inferencia offline y límites reales antes de llamarlo autónomo.

## Reglas de promoción

1. No reemplazar el modelo publicado por una mejora aparente de unas pocas frases.
2. No usar conjuntos de prueba para entrenar ni ajustar hiperparámetros.
3. No presentar paráfrasis sintéticas como conversaciones humanas independientes.
4. No afirmar que un clasificador de intenciones es un modelo generativo.
5. Mantener los cambios en esta rama hasta la aprobación y validación final.
6. Registrar métricas, errores conocidos y decisión de promoción en cada fase.

## Acción manual pendiente

Abrir **Actions → Entrenar Alert 1 (candidato limpio) → Run workflow** en GitHub. El workflow todavía no tiene una ejecución registrada para el commit de referencia; el artefacto de 500 épocas no está disponible aún.

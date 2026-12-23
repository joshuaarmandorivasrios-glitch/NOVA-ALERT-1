# Registro de avance — Nova / Alert 1

> **Documento maestro:** [PLAN_MAESTRO_NOVA_ALERT1.md](./PLAN_MAESTRO_NOVA_ALERT1.md). Leerlo antes de continuar el proyecto. Este registro resume el estado corto; el plan maestro contiene objetivos, fases, criterios de cierre, decisiones y protocolo de continuidad.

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

El banco OOD es solo de evaluación y está separado del catálogo de entrenamiento. El evaluador actual mide la confianza del clasificador; todavía no implementa una abstención fiable ni demuestra que una respuesta sea verdadera.

- [ ] Ejecutar el workflow de 500 épocas desde GitHub Actions.
- [ ] Revisar artefactos y métricas completas del candidato.
- [ ] Comparar contra baseline con exactitud y macro-F1 en conjuntos reservados.
- [x] Crear un conjunto OOD independiente de 49 preguntas: entidades inventadas, hechos futuros, referencias no verificadas, preguntas compuestas, contradicciones, entradas sin sentido, datos no disponibles y preguntas incompletas.
- [x] Crear `tools/evaluar_ood.js` para medir confianza alta en consultas OOD sin modificar el modelo.
- [x] Ejecutar una prueba de humo del evaluador con el modelo publicado: «¿Quién es el presidente de Marte?» obtuvo 99.16 % de confianza; una entrada sin sentido obtuvo 11.67 %. Esto confirma que la confianza sola no permite detectar preguntas inventadas.
- [x] Ejecutar el evaluador sobre las 49 preguntas: 2/49 superaron el umbral exploratorio 0.80 (4.08 %). Los dos casos de mayor riesgo se clasificaron como `ciencia` con 0.8516 y 0.8243.
- [x] Guardar informe reproducible: `reports/alert1_ood_baseline_2026-12-22.md`.
- [ ] Diseñar rechazo con señales múltiples: el umbral softmax simple no es fiable. Una prueba adicional «¿Quién es el presidente de Marte?» obtuvo 99.16 % de confianza.
- [ ] Probar frases nuevas que no estén copiadas del catálogo.
- [ ] No promover ningún candidato que no supere las pruebas de forma consistente.

## Informe OOD del baseline

El baseline publicado se evaluó con los 49 casos. Dos preguntas superaron 0.80 de confianza (4.08 %): una sobre una científica inventada y otra sobre una enfermedad inventada. Este porcentaje describe únicamente este pequeño banco, no una tasa general de alucinación. Una prueba adicional sobre el presidente de Marte obtuvo 99.16 %, confirmando que la confianza no basta para rechazar consultas falsas. Ver `reports/alert1_ood_baseline_2026-12-22.md`.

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

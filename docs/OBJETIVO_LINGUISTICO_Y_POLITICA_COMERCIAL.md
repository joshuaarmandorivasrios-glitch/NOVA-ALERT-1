# NOVA — objetivo lingüístico y política comercial

**Estado:** decisión de producto vigente; no autoriza corpus ni inicia entrenamiento.
**Rama:** `feat/nova-professional-experience`

## 1. Estrategia lingüística por etapas

La prioridad inicial de NOVA es desarrollar una base funcional sólida en **español general**. Para evitar retrasos y mantener el alcance controlado, el primer ciclo de entrenamiento y evaluación se concentrará en ese idioma y variedad general.

### Etapa 1 — Español general (prioridad actual)

- Vocabulario y gramática del español general.
- Comprensión de instrucciones, preguntas y contexto.
- Redacción clara, resumen, explicación y conversación natural.
- Coherencia entre turnos, intención comunicativa y adaptación del registro.
- Capacidad de responder tanto en español formal como informal, sin depender inicialmente de regionalismos específicos.

### Etapa 2 — Variedades regionales del español

Después de validar una base funcional en español general, ampliar con conjuntos de datos y evaluaciones separados para:
- Español hondureño y centroamericano.
- Español de otras regiones y países.
- Regionalismos, expresiones coloquiales, abreviaciones y diferencias de uso, documentados con contexto y procedencia cuando sea posible.

No se asumirá que una expresión es universal en un país o región ni que una sola fuente representa a todos sus hablantes.

### Etapa 3 — Inglés y evaluación multilingüe

Una vez consolidada la etapa inicial, incorporar inglés de forma planificada y evaluar comprensión, generación, cambio de idioma y consistencia. La arquitectura deberá permitir añadir otros idiomas posteriormente sin convertirlos en requisito para completar la primera etapa.

### Regla de alcance

La arquitectura puede prepararse desde ahora para ampliaciones lingüísticas, pero los corpus, objetivos de entrenamiento y pruebas de la primera etapa deben priorizar español general. Las investigaciones regionales ya realizadas se conservan como trabajo preparatorio para etapas futuras; no bloquean el avance de la etapa 1.

## 2. Objetivo de distribución

El proyecto contempla la posibilidad de publicar NOVA y generar ingresos en el futuro. Por ello, la selección de corpus, código, herramientas y dependencias debe priorizar compatibilidad con uso comercial, redistribución y adaptación del modelo.

Esta intención no equivale a una autorización legal automática. Antes de incorporar cualquier fuente se revisarán la licencia concreta, términos del dataset, derechos sobre las transcripciones, privacidad, atribución, obligaciones de compartir adaptaciones y restricciones sobre modelos entrenados.

### Política conservadora de corpus

- Mantener la allowlist actual del pipeline: CC0-1.0, CC-BY-4.0, CC-BY-SA-4.0 y PUBLIC-DOMAIN.
- La presencia de una licencia en la allowlist no sustituye la revisión humana de cada fuente y sus condiciones.
- No incorporar material con cláusulas NoComercial mientras el proyecto contemple monetización, salvo revisión específica y decisión documentada que demuestre compatibilidad.
- No usar conversaciones privadas, contenido cerrado, credenciales, datos personales innecesarios ni scraping indiscriminado.
- Registrar procedencia, versión, licencia, términos, método de obtención y revisión para cada documento.
- Mantener validation, test y benchmarks reservados fuera del entrenamiento.

**Caso conocido:** Ameresco-Tegucigalpa se conserva como referencia de investigación para una posible etapa regional, pero CC BY-NC-SA 4.0 no es compatible de forma clara con el objetivo comercial previsto. No descargar ni entrenar con ese corpus bajo la política actual.

## 3. Acceso del propietario y privacidad

NOVA debe contemplar un rol de propietario/administrador con control técnico del proyecto: versiones del modelo, configuración, despliegues, permisos, métricas operativas, checkpoints y gestión del servicio.

Ese control administrativo no debe convertirse en acceso indiscriminado al contenido privado de los usuarios. Las conversaciones se tratarán como datos privados; cualquier revisión de soporte o seguridad deberá tener una finalidad legítima, permisos restringidos, registro de acceso, retención definida y mecanismos de consentimiento o reporte cuando corresponda.

Separar desde el diseño:
- Administración de infraestructura y modelos.
- Datos de cuenta y facturación.
- Conversaciones privadas.
- Métricas agregadas y telemetría minimizada.
- Datos de entrenamiento, que no recibirán conversaciones de usuarios automáticamente.

Los datos de usuarios no se usarán para entrenar NOVA por defecto. Cualquier programa futuro de mejora con conversaciones requerirá información clara, consentimiento válido, controles de exclusión y revisión de privacidad.

## 4. Separación técnica

- NOVA será el asistente completo.
- El generador lingüístico seguirá siendo un componente independiente y entrenado desde inicialización aleatoria, según la decisión arquitectónica vigente.
- Alert 1 seguirá siendo el clasificador heredado e independiente.
- Memoria, contexto, autenticación, administración, facturación y herramientas se integrarán como componentes separados, con permisos explícitos.
- La arquitectura deberá permitir incorporar nuevas variedades e idiomas en etapas posteriores sin exigirlos para la primera versión en español general.

## 5. Criterios antes de G3

No iniciar el primer entrenamiento lingüístico real hasta que:

1. Exista un corpus suficiente para español general con uso comercial permitido y procedencia verificable.
2. Se haya revisado privacidad, atribución y condiciones de cada fuente.
3. Train, validation y test estén separados por fuente/grupo sin fugas conocidas.
4. Se documente la composición lingüística y se confirme que el alcance corresponde a español general de la etapa 1.
5. Se aprueben presupuesto de cómputo, tamaño del modelo y plan de checkpoints.
6. Se conserve una evaluación reservada independiente del entrenamiento.

La falta de corpus hondureños o centroamericanos no debe bloquear G3 de la etapa 1. Esos corpus se investigarán y aprobarán cuando corresponda a la etapa regional.

## 6. Alcance y honestidad

Esta decisión registra el objetivo del producto y los criterios de selección. No significa que NOVA ya comprenda español general, que exista un corpus aprobado, que se haya entrenado un modelo lingüístico real ni que el producto esté listo para comercializarse.

El progreso se medirá con pruebas reproducibles y evaluación humana, no por el número de frases sintéticas ni por la caída de pérdida en entrenamiento solamente.

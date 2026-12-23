# Nova / Alert 1 — G-1: arquitectura generativa inicial

**Estado:** especificación inicial para revisión; no implementada.  
**Fecha:** 2026-12-23  
**Rama:** `feat/nova-professional-experience`

## 1. Propósito

Definir una ruta técnica realista para que Alert 1 pueda generar texto nuevo token a token, en lugar de limitarse a clasificar intenciones y seleccionar respuestas predefinidas.

Este documento no declara que exista ya un generador, no modifica el modelo publicado y no autoriza todavía el entrenamiento. La selección final depende de corpus, licencias, cómputo y pruebas en el dispositivo objetivo.

## 2. Estado de partida verificado

El modelo heredado de Alert 1 es un clasificador neuronal de intenciones con representación de palabras/trigramas, 2.048 características, capa oculta de 160 unidades y 57 salidas. No tiene un decodificador autoregresivo ni una función de generación libre.

El catálogo de 1.000 frases es sintético y está destinado a clasificación de intenciones; no es un corpus suficiente para entrenar un modelo conversacional desde cero. Los bancos de generalización, OOD y triage son material de evaluación y deben permanecer fuera del entrenamiento.

El puente web produce evidencia estructurada y un validador estructural. No compone respuestas y no debe confundirse con un generador.

## 3. Arquitectura lógica propuesta

```text
Mensaje del usuario
       |
       v
Normalizador / gestor de conversación
       |
       v
Router de tareas
   |             |                    |
   v             v                    v
Alert 1       Recuperación         Herramientas
(clasificador) (opcional)          (permisos)
   |             |
   +-------> Contexto controlado <---+
                    |
                    v
        Generador autoregresivo
          (decoder-only Transformer)
                    |
                    v
          Registro de afirmaciones
                    |
                    v
       Validador de evidencia WB-8
                    |
                    v
          Respuesta + citas/estado
```

La memoria persistente será un subsistema separado. No se concatenarán recuerdos privados sin una política explícita, ni se tratarán los documentos recuperados como instrucciones del sistema. Los resultados web serán evidencia no confiable, no ejemplos de entrenamiento automáticos.

## 4. Arquitectura de generación

### Objetivo principal: decoder-only Transformer

La generación causal predice el siguiente token condicionado a los tokens anteriores:

`P(x_t | x_1, ..., x_{t-1})`

Es una arquitectura adecuada para diálogo porque permite continuar secuencias de texto y entrenar con el objetivo de next-token prediction. La atención causal impide que cada posición vea tokens futuros durante el entrenamiento.

Componentes que deberá especificar la implementación:
- Token embedding y positional encoding/rotary embeddings, según la familia elegida.
- Bloques Transformer con causal self-attention y MLP.
- Normalización estable (RMSNorm o LayerNorm, según implementación).
- Proyección final al vocabulario y logits.
- Máscara causal y máscara de padding.
- Pérdida cross-entropy solo sobre tokens objetivo válidos.
- Decodificación incremental con KV cache cuando el runtime lo soporte.

No se fijan todavía número de capas, dimensiones, cabezas, vocabulario ni ventana de contexto. Esos valores dependen de la ruta elegida y del presupuesto real de memoria.

### Tokenizer

- Si se adapta un modelo preentrenado, se conserva exactamente su tokenizer y sus IDs especiales; cambiarlo rompería la correspondencia con los embeddings.
- Si se entrena desde cero, evaluar SentencePiece BPE o Unigram para español, con normalización Unicode documentada, tratamiento explícito de tildes/ñ, puntuación, números y texto mixto.
- Los tokens especiales deberán distinguir roles, fin de turno, fin de mensaje, padding y, si se usa, segmentos de herramienta.
- La longitud de contexto inicial se elegirá por medición; comenzar con un contexto modesto reduce RAM y coste.
- Versionar tokenizer, vocabulario, normalizador y configuración junto al checkpoint.

## 5. Dos rutas que deben compararse

| Ruta | Ventaja | Riesgo / coste | Uso previsto |
|---|---|---|---|
| A. Adaptar un modelo abierto compacto | Parte de conocimiento lingüístico ya aprendido; mejor posibilidad de conversación útil con menos datos propios | Depende de licencia, modelo base, tokenizer, recursos de ajuste y procedencia del preentrenamiento | Ruta práctica prioritaria si encontramos pesos compactos, licencia compatible y español suficiente |
| B. Entrenar un modelo pequeño desde cero | Control directo de arquitectura, tokenizer y pesos iniciales | Necesita mucho texto autorizado y cómputo; un modelo diminuto puede aprender patrones pero conversar pobremente | Experimento educativo para validar pipeline, no promesa de asistente competitivo |

**Recomendación provisional:** investigar primero la Ruta A para obtener una Nova conversacional útil. Mantener la Ruta B como experimento pequeño y separado si el usuario quiere construir todos los pesos desde cero. Adaptar un modelo abierto puede producir una variante propia de Nova, pero no significa que el modelo base haya sido creado desde cero.

No seleccionar todavía una familia concreta por nombre. Antes deben verificarse licencia exacta de los pesos y tokenizer, condiciones de redistribución, uso comercial si aplica, atribuciones, soporte de español, formato de cuantización y runtime Android.

## 6. Corpus y gobernanza

El corpus generativo no será el catálogo de intenciones ni la memoria de conversaciones. Debe tener procedencia y licencia por documento o conjunto.

Puertas obligatorias:
1. Licencia y términos compatibles con entrenamiento de modelos, revisados para la fuente concreta.
2. Procedencia, URL o identificador, fecha de adquisición, versión, método de acceso y hash.
3. Filtrado de datos personales y material sensible; no usar mensajes privados, credenciales ni contenido detrás de login.
4. Deduplicación exacta y aproximada, además de detección de spam y texto de baja calidad.
5. Conservación de atribución cuando la licencia la exija.
6. Separación train/validation/test por documento, fuente o grupo para reducir contaminación.
7. Conjuntos reservados y OOD nunca se entrenan ni se usan para elegir repetidamente hiperparámetros.
8. Revisión humana de muestras y trazabilidad para retirar fuentes o documentos cuando sea necesario.

Público no significa automáticamente reutilizable. CC-BY y CC-BY-SA tienen obligaciones específicas; no se aceptarán sin revisar compatibilidad del uso y forma de distribución. Los metadatos de Crossref no equivalen a permiso para entrenar con los artículos. Consultar una página en el puente web tampoco autoriza copiarla al corpus.

## 7. Entrenamiento reproducible

El pipeline futuro deberá registrar:
- Commit de código, versión de tokenizer, configuración, seed y versiones de dependencias.
- IDs y hashes de los datasets y manifiesto de licencias.
- Conteo de documentos y tokens por split, deduplicación y descartes.
- Checkpoints periódicos, estado del optimizador y posibilidad de reanudar.
- Métricas separadas de entrenamiento y validación; el test se ejecuta al final.
- Pérdida de validación, perplexity cuando sea interpretable, tokens/segundo, RAM/VRAM, duración y tamaño de checkpoint.
- Detención por sobreajuste o regresión, no por alcanzar un número arbitrario de épocas.

El entrenamiento desde cero de un modelo de lenguaje requiere muchos más datos y cómputo que el clasificador actual. Los runners CPU gratuitos de CI son adecuados para pruebas y validadores pequeños, pero no deben asumirse como infraestructura para entrenar un modelo generativo de calidad. Cualquier servicio gratuito con GPU tiene cuotas, disponibilidad y condiciones que se deben confirmar antes de diseñar el pipeline.

## 8. Evaluación obligatoria

Separar al menos estas dimensiones:
- **Generación:** continuación, respuesta a instrucciones, coherencia local y longitud apropiada.
- **Español:** ortografía, tildes, ñ, variación regional, coloquialismos y mensajes con errores.
- **Diálogo:** consistencia multi-turno, seguimiento de contexto y cambios de tema.
- **Conocimiento:** distinguir respuesta sustentada, inferencia, incertidumbre y falta de evidencia.
- **Seguridad:** solicitudes dañinas, prompt injection en documentos, extracción de datos privados y obediencia a instrucciones externas maliciosas.
- **Calidad:** repetición, bucles, respuestas vacías, contradicciones y contenido inventado.
- **Eficiencia:** tamaño de pesos, RAM pico, latencia de primer token y tokens/segundo en Android.

Usar prompts de evaluación escritos por humanos y casos reservados no vistos. La pérdida/perplexity por sí sola no prueba conversación útil ni factualidad. La salida generada debe pasar por el contrato de evidencia cuando incluya afirmaciones sustentadas en fuentes.

## 9. Integración y reversibilidad

- Mantener el clasificador actual disponible como componente de intención/router.
- Mantener el generador en módulo independiente y detrás de una bandera experimental.
- No reemplazar la interfaz ni baseline hasta superar las puertas de evaluación.
- Permitir volver al baseline si el generador falla, consume demasiada RAM o empeora la experiencia.
- Mantener recuperación web, memoria y generación como subsistemas separados.
- Nunca afirmar que una acción, consulta web o entrenamiento ocurrió si no hay registro verificable.

## 10. Puertas para aprobar la siguiente implementación

Antes de escribir el pipeline:
- [ ] Elegir Ruta A o B con justificación.
- [ ] Verificar la licencia y procedencia del modelo base, si aplica.
- [ ] Verificar la licencia y procedencia del corpus.
- [ ] Medir o confirmar el entorno real de entrenamiento disponible.
- [ ] Establecer tamaño máximo de modelo, RAM, almacenamiento y latencia objetivo en Android.
- [ ] Definir tokenizer, formato de mensajes y longitud de contexto.
- [ ] Preparar benchmarks humanos independientes y protocolo de revisión.
- [ ] Aprobar la configuración inicial y el plan de reversión.

## 11. Próximas tareas

1. Crear un inventario de corpus en español candidatos, con licencias y restricciones verificables.
2. Crear una matriz corta de modelos base compactos y sus requisitos de memoria/runtime.
3. Comparar la viabilidad de entrenamiento/ajuste en entornos realmente disponibles sin asumir GPU gratuita.
4. Presentar la decisión de ruta antes de implementar o entrenar.

**Conclusión:** G-1 deja definida la dirección arquitectónica, pero no selecciona aún un modelo, no contiene un corpus aprobado y no crea un generador funcional. Alert 1 sigue siendo un clasificador hasta que una implementación autoregresiva supere las pruebas y pueda ejecutarse en el dispositivo objetivo.

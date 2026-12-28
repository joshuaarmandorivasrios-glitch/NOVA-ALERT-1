# NOVA G0.11 — auditoría integral del cerebro

**Estado:** implementación publicada; pendiente de ejecución local y GitHub Actions.

## Objetivo
Reunir en una sola ejecución un diagnóstico de varias fuentes posibles de limitación de G0, evitando abrir una etapa pequeña por cada síntoma. G0.11 no cambia el modelo de producción: genera evidencia para decidir qué arquitectura, entrenamiento y tokenizer investigar después.

## Dimensiones cubiertas
1. Inventario de arquitectura: configuración, parámetros, memoria FP32, grupos, inicialización y generación sin KV cache.
2. Costo del tokenizer byte-level UTF-8: fixtures de español escritos para la prueba, bytes por carácter, ausencia de BOS/EOS/PAD y contexto de 128 bytes.
3. Memorización y transferencia conocida: entrenamiento en reglas modulares elementales y evaluación en inicios no vistos.
4. Composición: evaluación de secuencias reservadas que cambian de una regla conocida a otra.
5. Cobertura de triples locales: proporción de patrones anterior-actual-siguiente vistos durante entrenamiento.
6. Generación libre: diferencia entre teacher-forced y generación autoregresiva, incluyendo exactitud de secuencia.
7. Sensibilidad posicional: evaluación composicional tras desplazar la secuencia uno y dos tokens.
8. Capacidad y estabilidad: d_model 8 y 16, tres semillas, presupuesto fijo, pérdidas, tiempos, parámetros finitos y fingerprints.

## Protocolo
- Vocabulario sintético de 8 símbolos; secuencias de 8 posiciones.
- Train: siete reglas elementales, seis inicios por regla (42 secuencias).
- Validation: dos inicios distintos por regla (14 secuencias).
- Composición reservada: 42 pares ordenados de reglas distintas, ocho inicios cada uno (336 secuencias).
- La primera regla se aplica durante tres transiciones y la segunda durante el resto.
- Tres semillas (11, 29, 41), ocho épocas y 42 actualizaciones por época/condición.
- Dos anchos pequeños, d_model 8 y 16; mismas particiones y presupuestos.
- Se conservan métricas por semilla, pérdidas, huellas SHA-256, solapamientos y tiempos.
- Los umbrales de diagnóstico son señales exploratorias; no promueven modelos.

## Interpretación
- Train alto y validation bajo: posible memorización o transferencia insuficiente.
- Validation razonable y composición baja: dificultad para combinar reglas conocidas en secuencias nuevas.
- Cobertura local alta y composición baja: patrones locales presentes, pero combinación fallida; no identifica por sí sola la causa exacta.
- Teacher-forced alto y free-run bajo: acumulación de errores cuando el modelo consume sus propias predicciones.
- Shift-1/shift-2 más bajos: sensibilidad a posiciones absolutas.
- d_model 16 mejor que 8: posible límite de capacidad en el modelo pequeño, no selección final.
- Bytes por carácter altos: el tokenizer consume contexto rápidamente; round-trip no significa comprensión.

## Límites y privacidad
Entrenamiento y evaluación usan reglas modulares sintéticas. Las frases españolas solo prueban codificación UTF-8 y están escritas dentro del script. No se cargan conversaciones privadas, corpus aprobados o pendientes, datasets de Alert 1 ni pesos publicados. Los benchmarks reservados no se entrenan. Las cifras sintéticas no miden comprensión del español.

## Ejecución
Pruebas específicas: python -m unittest tests.test_nova_g0_11_comprehensive_audit -v

Experimento: python scripts/run_nova_g0_11_comprehensive_audit.py

Suite completa: python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v

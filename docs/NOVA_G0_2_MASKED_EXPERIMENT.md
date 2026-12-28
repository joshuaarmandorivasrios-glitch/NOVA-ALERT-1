# NOVA G0.2 — experimento conversacional reproducible

**Estado:** runner end-to-end implementado; pendiente de ejecución local y CI.

## Flujo

1. Carga JSONL con load_approved_dialogues; cada registro exige revisión editorial y licencia aprobadas.
2. Divide por diálogo completo, sin repartir fragmentos de una conversación.
3. Construye secuencias byte-level y máscaras que supervisan únicamente contenido de NOVA.
4. Entrena un Transformer pequeño inicializado aleatoriamente.
5. Tras cada época calcula pérdida train y validation. La evaluación no actualiza pesos.
6. Genera desde el contexto de un diálogo reservado de validation que nunca se entrega al optimizador.
7. Guarda informe JSON y checkpoint localmente, fuera del repositorio.

## Prueba sintética

    python scripts/run_nova_g0_dialogue_experiment.py --self-test --epochs 2

El modo self-test crea ocho diálogos sintéticos originales en un directorio temporal y elimina los datos/resultados al terminar. No usa el piloto V3 ni fuentes externas.

## Ejecutar con datos revisados

    python scripts/run_nova_g0_dialogue_experiment.py \
      --dataset /ruta/local/dialogues.approved.jsonl \
      --output /ruta/local/nova-g0-run-001 \
      --seed 17 --epochs 3 --batch-size 2

La carpeta de salida debe ser nueva y estar fuera del repositorio. Contiene report.json y checkpoint.npz. No subirlos a GitHub. El tamaño del modelo y los límites de épocas/lotes están acotados.

## Interpretación

- train_loss y validation_loss son pérdidas next-token solo sobre bytes supervisados de respuestas del asistente.
- Validation se calcula tras cada época sin gradientes ni actualizaciones.
- La generación de validation demuestra la ruta de inferencia, no calidad ni comprensión.
- Una pérdida menor no garantiza respuestas correctas, útiles, seguras ni generalizables.
- El tokenizador es byte-level; no hay vocabulario subword aprendido.
- El modelo es pequeño y parte de pesos aleatorios; no es todavía el asistente completo.

## Integridad y límites

- El cargador rechaza datos pendientes o rechazados; no existe aprobación automática.
- El piloto V3 continúa bloqueado hasta revisión editorial y de licencia.
- No se admiten conversaciones privadas sin consentimiento y revisión adecuados.
- El informe contiene el prompt reservado y el texto generado; mantener toda la carpeta local y privada.
- El checkpoint guarda pesos y estado Adam; la reanudación valida fingerprints de secuencias y máscaras.
- El runner no sobrescribe carpetas de resultados existentes.

## Pruebas

    python -m unittest tests.test_nova_g0_experiment tests.test_nova_g0_experiment_runner -v

El workflow también ejecuta self-test con datos sintéticos, sin depender de corpus reales.

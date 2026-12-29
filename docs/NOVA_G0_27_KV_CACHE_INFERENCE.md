# NOVA G0.27 — inferencia incremental con caché KV

## Objetivo
Acelerar la generación autoregresiva sin cambiar la arquitectura, los pesos, el entrenamiento ni los datos. La ruta anterior recalculaba el Transformer completo para cada token nuevo.

## Implementación
- nova_g0/inference.py añade KVCache, prefill, append_token y generate_cached.
- Cada capa conserva claves y valores de atención previos en memoria.
- El prefill procesa el prompt y cada token generado se incorpora incrementalmente.
- Al alcanzar max_context, se reconstruye la caché usando únicamente la ventana reciente.
- La caché está ligada a una instancia concreta del modelo y no se serializa en checkpoints.
- La generación reutiliza la validación y el muestreo existentes (temperature, top_k, top_p, semilla y EOS).

## Seguridad y límites
- No se ejecuta entrenamiento ni se modifican parámetros.
- No se incorpora ningún borrador conversacional al corpus.
- La caché no es persistente y no debe compartirse entre modelos ni después de modificar sus pesos.
- La implementación NumPy sigue siendo experimental; no se afirma todavía una mejora de velocidad en Android. La latencia debe medirse en el dispositivo real.

## Validación en Termux
\`\`\`bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1
python -m unittest tests.test_nova_g0_27_kv_cache_inference -v || exit 1
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v || exit 1
git status --short --branch
\`\`\`

## Criterios de aceptación
- Los logits incrementales coinciden con el forward completo dentro de tolerancia numérica.
- La generación greedy coincide con la ruta de referencia, incluso al deslizar la ventana de contexto.
- El muestreo con semilla es reproducible.
- Las cachés incompatibles o fuera de contexto fallan de forma cerrada.
- La suite G0 completa no presenta regresiones.

Este bloque mejora eficiencia de inferencia; no demuestra por sí solo que el modelo ya genere lenguaje útil ni que haya aprendido español.

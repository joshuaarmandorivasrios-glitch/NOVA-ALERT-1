# NOVA G0.29 — decodificación con control opcional de repetición

## Objetivo
Añadir controles explícitos de decodificación para reducir bucles de tokens durante la inferencia, sin cambiar el comportamiento predeterminado ni entrenar pesos.

## API
`generate(...)` ahora acepta:
- `repetition_penalty=1.0`: neutral por defecto. Valores finitos mayores o iguales a 1 penalizan tokens ya presentes en la ventana de contexto.
- `no_repeat_ngram_size=0`: desactivado por defecto. Un valor positivo impide repetir un n-grama de IDs cuyo prefijo ya aparece en el contexto.
- Ambos controles funcionan tanto con forward completo como con `use_cache=True`.

## Límites importantes
- El tokenizador actual es byte-level UTF-8 (256 IDs). Por eso estos controles actúan sobre bytes, no sobre palabras ni frases. En español pueden alterar secuencias UTF-8 o perjudicar caracteres acentuados si se usan agresivamente.
- Los valores predeterminados conservan exactamente la ruta anterior. No se recomienda activar controles de repetición byte-level para producción lingüística hasta disponer de un tokenizador de subpalabras/palabras y medirlo.
- La penalización no garantiza coherencia, factualidad ni mejor calidad. Solo cambia la selección de IDs.
- No se entrenan pesos ni se incorpora ningún corpus. Los paquetes de diálogo pendientes siguen excluidos; no cambia la política de aprobación.

## Pruebas
Se añadieron pruebas para:
- bloquear unigramas ya vistos;
- modificar la preferencia de un token repetido mediante penalización;
- equivalencia entre generación normal y KV cache con ambos controles;
- rechazo de parámetros inválidos;
- error explícito si el bloqueo elimina todo el vocabulario.

## Comandos Termux
```bash
cd ~/NOVA-ALERT-1 || exit 1
git pull --ff-only origin feat/nova-professional-experience || exit 1
python -m unittest tests.test_nova_g0_generation tests.test_nova_g0_27_kv_cache_inference -v || exit 1
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v || exit 1
git status --short --branch
```

## Criterio de aceptación
Las pruebas deben pasar en Termux y GitHub Actions. La calidad lingüística se evaluará por separado con un tokenizador apropiado y datos aprobados; esta etapa no afirma que el modelo ya genere español coherente.

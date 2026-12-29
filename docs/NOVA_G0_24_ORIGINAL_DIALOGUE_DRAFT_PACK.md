# NOVA G0.24 — primer banco original de tareas en español

## Objetivo
Crear un primer conjunto propio de borradores diversos en español general, separado de fuentes externas y de conversaciones privadas. Este bloque establece cobertura y validación mecánica; no afirma que los ejemplos ya tengan calidad humana aprobada.

## Contenido
- 24 registros originales preparados como borradores asistidos por IA.
- 8 familias con 3 ejemplos cada una: explicación clara, matemáticas verificables, seguimiento de contexto, resumen fiel, reescritura fiel, programación básica, razonamiento multidato e incertidumbre/límites.
- Procedencia completa por registro; referencias externas vacías.
- Revisión humana, similitud, privacidad y derechos pendientes.
- Cero registros elegibles para entrenamiento.

## Honestidad de procedencia
Los registros se identifican como `ai_assisted_original_pending_human_review`. El campo de editor humano queda en `pending_assignment`; no se declara una revisión humana que todavía no ocurrió. El validador comprueba estructura, cobertura, anclajes y señales conocidas de privacidad, pero no certifica naturalidad, factualidad completa, originalidad jurídica ni derechos.

## Próxima revisión humana
Revisar cada ejemplo por separado: exactitud, claridad, naturalidad, contexto, posibles paráfrasis demasiado cercanas a fuentes conocidas, privacidad y derechos. Corregir o retirar los que no superen la revisión. Solo después registrar quién editó, qué cambió y las aprobaciones explícitas. No habilitar entrenamiento desde este paquete.

## Validación
```bash
python -m unittest tests.test_nova_g0_24_original_dialogue_draft_pack -v
python scripts/validate_nova_g0_24_original_dialogue_draft_pack.py
python -m unittest discover -s tests -p 'test_nova_g0_*.py' -v
```

El paquete es borrador, no dataset aprobado ni licencia pública.

# NOVA Personal — J1 Runtime inicial

**Estado:** implementación inicial propuesta en código; pendiente de ejecución local de pruebas y revisión de seguridad.
**Base:** rama `feat/nova-professional-experience`, commit de partida `095a647`.

## Alcance de este bloque

Se añade `nova_agent` separado de `nova_g0`. El runtime ofrece:

- Contratos tipados para planes, pasos, herramientas y resultados.
- Registro allowlist: solo se puede invocar una herramienta registrada explícitamente.
- Planificador estructural que valida planes de hasta 20 pasos. No interpreta todavía lenguaje natural ni utiliza el modelo G0.
- Política de riesgo: consulta y acciones reversibles permitidas; acciones sensibles requieren aprobación explícita por ID de paso; acciones críticas quedan bloqueadas.
- Modo simulación por defecto (`dry_run=True`), que nunca llama handlers.
- Verificación conservadora: éxito no equivale a tarea completada; exige evidencia declarada por el handler.
- Registro JSONL local opcional con metadatos mínimos; no guarda argumentos, salidas, rutas ni contenido privado.
- Errores de handlers resumidos sin filtrar excepciones o rutas internas. Las salidas de handlers exitosos se devuelven al llamador; nunca se copian al diario de auditoría.

## Límites deliberados

Esta entrega **no** proporciona todavía herramientas reales para archivos, terminal, Git, navegador, Android, voz o Blender. Tampoco ejecuta comandos arbitrarios, concede acceso general al dispositivo, almacena memoria personal ni conecta un LLM. Los handlers son adaptadores que deberán añadirse con permisos y pruebas independientes.

Las herramientas iniciales planeadas siguen siendo contratos para fases posteriores: `inspect_project`, `read_file`, `propose_patch`, `run_tests_sandboxed`, `git_status` y `verify_result`. No se registran como herramientas ejecutables hasta que exista una implementación segura de cada adaptador.

## Pruebas

Ejecutar:

```bash
python -m unittest discover -s tests -p 'test_nova_agent_runtime.py' -v
```

Las pruebas cubren simulación, allowlist, argumentos, aprobación sensible, bloqueo crítico, evidencia de verificación, aislamiento de excepciones y registro sin contenido privado.

**Resultado local confirmado por el usuario (2026-12-27): 13/13 pruebas J1 aprobadas en Termux.** Después, GitHub Actions ejecutó la suite combinada J1 + J2: **27/27 pruebas aprobadas** en el run 52230939215. La suite Python completa aún no está confirmada.

## Próximas puertas

1. Validar el bloque en Termux y corregir cualquier fallo.
2. J2: adaptador de proyecto con raíces permitidas, lectura limitada, diff de parches, Git status y ejecución de pruebas aislada; nunca terminal libre.
3. Añadir cancelación, límites de tiempo y un formato de aprobación ligado al hash del plan antes de operaciones sensibles reales.
4. Conectar el planificador a un modelo solo después de evaluar salidas no confiables y mantener la política fuera del modelo.

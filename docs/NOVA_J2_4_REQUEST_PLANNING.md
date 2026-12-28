# NOVA Personal — J2.4 planificación conservadora de solicitudes

**Estado:** implementación publicada; pendiente de validación local del usuario.
**Alcance:** interpretar un conjunto acotado de órdenes en español, crear planes tipados y conectarlos al runtime existente.

## Capacidades

`RequestPlanner` reconoce de forma determinista:
- Inspección de estructura: «revisa mi proyecto», «lista los archivos».
- Lectura de archivo: «lee el archivo README.md» o una ruta como `src/app.py`.
- Estado Git: «consulta el estado de git».
- Solicitudes compuestas de inspección + Git, o lectura + Git.

El identificador del proyecto debe estar autorizado. Si hay más de un proyecto y no se especifica cuál, pregunta. Si se indica uno no autorizado, no lo sustituye por otro.

`RequestOrchestrator` conecta la interpretación con `AgentRuntime`. Por defecto ejecuta `dry_run=True`. La ejecución de handlers de consulta requiere que el integrador llame explícitamente con `execute=True` después de aplicar su propio control de permisos.

## Límites y seguridad

- No es comprensión semántica de un LLM ni está conectado a G0.
- No acepta órdenes para editar, crear, borrar, instalar o ejecutar comandos.
- No genera comandos shell ni resuelve herramientas dinámicamente.
- Solo permite `inspect_project`, `read_file` y `git_status`, y vuelve a comprobar que estén registradas como `ToolRisk.QUERY` con handler disponible.
- El adaptador de proyectos conserva sus límites de rutas, tamaño, symlinks y privacidad.
- Las propuestas de parches siguen siendo una función separada, preview-only; J2.4 no aplica cambios.
- La frase del usuario no puede activar ejecución por sí sola. `execute=True` es una decisión del integrador, no un parámetro extraído del lenguaje natural.

## Validación

```bash
python -m unittest discover -s tests -p 'test_nova_agent_*.py' -v
```

La nueva suite `tests/test_nova_agent_request_planner.py` cubre reconocimiento, proyectos múltiples/no autorizados, rutas, tareas compuestas, órdenes no soportadas, herramientas ausentes o riesgosas, simulación y opt-in explícito.

## Próxima puerta

Validar la suite completa en Termux y GitHub Actions. Después diseñar la interfaz de conversación y el ciclo de aclaración/confirmación, sin presentar este parser basado en reglas como inteligencia generativa.

# NOVA Personal — J2.5 sesión conversacional segura

**Estado:** implementación publicada; GitHub Actions confirmó 79/79 pruebas combinadas J1–J2.5. Validación local en Termux pendiente.
**Base:** J2.4 (RequestPlanner + AgentRuntime).
**Alcance:** administrar una aclaración pendiente, mostrar un plan antes de actuar y exigir confirmación explícita separada.

## Flujo

1. ConversationSession.submit(request, project_ids) interpreta la solicitud y, si es válida, devuelve awaiting_confirmation con una vista previa. No invoca handlers.
2. Si faltan datos, devuelve clarification_required. reply(answer) intenta resolver solo esa aclaración; tampoco ejecuta.
3. La selección de proyecto durante una aclaración solo acepta un ID que coincida exactamente (sin distinguir mayúsculas) con la lista autorizada de esa sesión.
4. Una respuesta de texto como «sí» no confirma ni ejecuta nada. La integración debe llamar explícitamente a confirm(plan_id, approved=True).
5. La confirmación comprueba que el ID corresponde al plan pendiente y vuelve a validar allowlist, argumentos, riesgo QUERY y handler.
6. cancel() descarta el plan. Una nueva solicitud reemplaza el turno anterior. Después de completar o cancelar, el plan deja de poder reproducirse.

## Límites y privacidad

- El estado es efímero en memoria del objeto: no hay historial persistente, almacenamiento de mensajes ni telemetría.
- Una sesión mantiene como máximo un turno pendiente.
- Máximo tres intentos de aclaración.
- Solo permite inspect_project, read_file y git_status, registrados como ToolRisk.QUERY.
- No añade escritura, aplicación de parches, shell, ejecución de código, pruebas de proyectos, control Android ni voz.
- La confirmación solo autoriza las consultas de solo lectura del plan exacto; no cambia permisos ni activa J2.3.
- Los resultados se devuelven con los estados y verificaciones del runtime. Un resultado no verificado no debe presentarse como tarea completada.
- El integrador debe mantener la instancia por conversación y protegerla de accesos cruzados entre usuarios.

## API mínima

    session = ConversationSession(runtime)
    preview = session.submit("Lee README.md del proyecto demo", ("demo",))
    # La vista previa no lee el archivo.
    result = session.confirm(preview["plan_id"], approved=True)
    # Para descartar:
    session.cancel()

Para una aclaración:

    question = session.submit("Revisa mi proyecto", ("demo", "otro"))
    preview = session.reply("demo")

La API no es todavía una interfaz gráfica ni está conectada al modelo G0. El frontend deberá mostrar la vista previa, el proyecto y las herramientas involucradas, además de botones separados para confirmar y cancelar. No debe convertir texto conversacional en aprobación.

## Validación

    python -m unittest discover -s tests -p 'test_nova_agent_*.py' -v

La nueva suite tests/test_nova_agent_conversation.py comprueba que submit/reply no ejecutan, confirmación ligada al ID, cancelación, reemplazo de planes, aclaración de proyecto/ruta, límite de intentos y revalidación de riesgos.

## Próxima puerta

Validar la suite completa localmente y en CI. Después se podrá diseñar un adaptador de interfaz para esta API, manteniendo la sesión aislada por conversación y sin activar escritura o ejecución arbitraria.

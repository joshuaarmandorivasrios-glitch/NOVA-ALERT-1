# NOVA Personal — J2.2 diagnóstico pasivo de aislamiento

**Estado:** diagnóstico implementado y validado localmente por el usuario. La suite combinada J1 + J2 + J2.2 pasó **32/32 en Termux** y **32/32 en GitHub Actions** (run 52231260658). El entorno detectó `proot` y `unshare`, namespaces visibles y ausencia visible de cgroup v2. No habilita ejecución de pruebas ni comandos.
**Base:** rama `feat/nova-professional-experience`; el usuario confirmó el diagnóstico en Android 13 ARM64 el 2026-12-27.

## Propósito

Antes de diseñar un ejecutor, NOVA necesita conocer qué mecanismos existen realmente en el entorno donde corre. En Android/Termux no se debe asumir que herramientas de Linux de escritorio, namespaces, cgroups o contenedores funcionan igual.

El módulo `nova_agent/sandbox_probe.py` y el comando:

```bash
python -m nova_agent.sandbox_probe
```

recopilan, de forma pasiva:

- Presencia de `proot`, `bwrap`, `unshare`, `firejail`, `docker` y `podman`.
- Visibilidad de nombres de namespaces en `/proc/self/ns`.
- Visibilidad del archivo de controladores cgroup v2.
- Plataforma reportada por Python.

## Garantías y límites

- No inicia subprocesos ni ejecuta las herramientas detectadas.
- No modifica archivos, permisos, montajes ni configuración.
- Siempre devuelve `execution_enabled=false` y `sandbox_backend_configured=false`.
- Detectar `proot`, `unshare` o namespaces **no prueba** aislamiento efectivo.
- No verifica bloqueo de red, filesystem, procesos, privilegios ni límites de CPU/RAM.
- El resultado no autoriza ejecutar código de proyectos.

## Validación

```bash
python -m unittest discover -s tests -p 'test_nova_agent_sandbox_probe.py' -v
```

## Puerta siguiente

Con el informe real de Termux, elegir una arquitectura y diseñar pruebas negativas: escape de directorio, acceso a secretos, red, procesos secundarios, timeout y agotamiento de recursos. Si Android no ofrece aislamiento suficiente, la ejecución local seguirá deshabilitada; se evaluará una opción remota aislada y opt-in por separado.

**Estado de J2.2:** prediagnóstico solamente. No existe todavía `run_tests_sandboxed`, ni se ejecutan tests de repositorios desde el runtime.

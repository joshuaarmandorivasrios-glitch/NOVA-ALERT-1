# NOVA Personal — J2 adaptador de proyectos (solo lectura)

**Estado:** implementación publicada. GitHub Actions ejecutó la suite combinada J1 + J2: **27/27 pruebas aprobadas** en el run 52230939215 (commit de código 9941d3b). La ejecución local en Termux sigue pendiente.
**Base revisada:** rama `feat/nova-professional-experience`, HEAD J1 validado por el usuario `cad175c`.

## Capacidades

- Registro explícito de raíces de proyectos por ID; no existe exploración global del dispositivo.
- `inspect_project`: inventario limitado, sin seguir enlaces simbólicos y excluyendo directorios de dependencias/cachés y rutas sensibles.
- `read_file`: solo texto UTF-8, hasta 128 KiB, dentro de la raíz autorizada.
- `git_status`: comando fijo de solo lectura, sin shell, sin argumentos de comando aportados por el usuario, timeout de 5 segundos y sin listar archivos no rastreados.
- `propose_patch`: genera un diff de vista previa condicionado al SHA-256 actual. Nunca escribe el archivo.
- Todas las herramientas se conectan al runtime J1 y respetan su allowlist, simulación y verificador. El runtime devuelve la salida de handlers exitosos al llamador; el diario local sigue excluyendo el contenido.

## Límites de seguridad

No hay escritura, borrado, movimiento, instalación, terminal arbitraria, ejecución de tests, acceso de red ni acceso automático a `~/`. El integrador debe declarar manualmente cada raíz autorizada. Se rechazan traversal (`..`), rutas absolutas, enlaces simbólicos, archivos binarios, archivos grandes y nombres/rutas sensibles comunes.

La protección de rutas sensibles es una barrera defensiva, no un detector perfecto de secretos. No uses este adaptador para abrir carpetas que contengan claves o datos privados sin revisar primero su contenido y permisos.

## Pruebas

```bash
python -m unittest discover -s tests -p 'test_nova_agent_project_adapter.py' -v
```

Después ejecutar la prueba combinada J1 + J2:

```bash
python -m unittest discover -s tests -p 'test_nova_agent_*.py' -v
```

No declarar J2 validado hasta que el usuario ejecute las pruebas en Termux.

## Siguiente puerta

Tras validar este adaptador, diseñar ejecución de pruebas con allowlist de comandos por proyecto, timeout, límites de salida y aislamiento real. No convertir `run_tests_sandboxed` en un simple `subprocess.run` sin sandbox.

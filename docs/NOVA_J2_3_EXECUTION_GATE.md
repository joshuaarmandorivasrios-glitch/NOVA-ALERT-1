# NOVA Personal — J2.3 contrato de política de ejecución aislada

**Estado:** contrato fail-closed implementado; no ejecuta procesos ni tests.
**Validación previa:** J1 + J2 + J2.2: 32/32 pruebas aprobadas localmente en Termux y en GitHub Actions.

## Hallazgo real de Android/Termux

El diagnóstico local detectó `proot` y `unshare`, namespaces visibles (`cgroup`, `mnt`, `net`, `uts`) y ausencia visible de cgroup v2. Esto solo identifica candidatos e indicadores. No prueba que podamos crear namespaces, restringir red, aislar filesystem o imponer límites de recursos.

**Decisión:** no usar el Android actual como ejecutor de código de proyectos por ahora. `proot` no se considera aislamiento fuerte. La presencia de `unshare` tampoco demuestra que el kernel permita crear los namespaces necesarios.

## Contrato implementado

`nova_agent/execution_gate.py` evalúa evidencia declarada por un adaptador de backend confiable. Exige:

- backend identificado y presente en una allowlist local de confianza;
- verificación real del backend;
- aislamiento de filesystem y procesos;
- red deshabilitada;
- límites de recursos;
- código fuente de solo lectura y workspace temporal;
- timeout y límite de salida.

La política falla cerrada si falta una sola condición. Incluso con todos los indicadores en `true`, devuelve `allowed=false` con `policy_satisfied_but_execution_not_implemented`. Es un contrato de diseño, no una sandbox ni una frontera de seguridad por sí solo.

La evidencia debe proceder de código integrador local y verificaciones reales del backend. Nunca debe aceptarse directamente desde un plan generado por el modelo, texto del usuario o respuesta de una herramienta no confiable.

## Validación

```bash
python -m unittest discover -s tests -p 'test_nova_agent_execution_gate.py' -v
```

## No implementado

- No existe `run_tests_sandboxed`.
- No se ejecuta ningún comando o código del proyecto.
- No se activa `proot` ni `unshare`.
- No se afirma que GitHub Actions sea un backend de ejecución arbitraria seguro para datos privados.
- No hay escritura, instalación, red ni acceso a secretos del proyecto.

## Próxima puerta

Diseñar una integración de CI efímera y explícitamente autorizada, o validar un backend local real en un entorno con aislamiento de filesystem, red, procesos y recursos. Hasta entonces, la ejecución permanece bloqueada.

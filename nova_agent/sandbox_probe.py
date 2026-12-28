"""Diagnóstico pasivo de posibles mecanismos de aislamiento.

Este módulo solo consulta el entorno. Nunca inicia procesos, cambia permisos,
monta sistemas de archivos ni afirma que exista un sandbox seguro.
"""
from __future__ import annotations

import json
import platform
import shutil
from pathlib import Path
from typing import Callable, Iterable


CANDIDATE_BINARIES = ("proot", "bwrap", "unshare", "firejail", "docker", "podman")


def build_report(
    *,
    platform_name: str,
    binary_lookup: Callable[[str], str | None],
    namespace_names: Iterable[str] = (),
    cgroup_v2: bool = False,
) -> dict[str, object]:
    """Construye un informe determinista sin ejecutar ninguna herramienta."""
    binaries = {name: bool(binary_lookup(name)) for name in CANDIDATE_BINARIES}
    namespaces = sorted({
        name for name in namespace_names
        if isinstance(name, str) and name and len(name) <= 40
    })
    candidates = [name for name, present in binaries.items() if present]

    return {
        "schema": "nova_sandbox_probe_v1",
        "platform": platform_name,
        "candidate_binaries": binaries,
        "indicators": {
            "proc_namespaces_visible": bool(namespaces),
            "namespace_types": namespaces,
            "cgroup_v2_visible": bool(cgroup_v2),
        },
        "sandbox_backend_configured": False,
        "execution_enabled": False,
        "assessment": "candidate_found_but_not_verified" if candidates else "no_candidate_found",
        "available_candidates": candidates,
        "security_note": (
            "La presencia de un binario o namespace no demuestra aislamiento efectivo. "
            "Este diagnóstico no prueba restricciones de red, filesystem, procesos, "
            "privilegios ni límites de recursos. No ejecutar código con estos datos "
            "hasta validar un backend real."
        ),
    }


def probe_environment() -> dict[str, object]:
    """Lee indicadores locales de solo lectura; no lanza subprocesos."""
    namespace_names: list[str] = []
    try:
        namespace_dir = Path("/proc/self/ns")
        if namespace_dir.is_dir():
            namespace_names = [entry.name for entry in namespace_dir.iterdir()]
    except OSError:
        namespace_names = []

    try:
        cgroup_v2 = Path("/sys/fs/cgroup/cgroup.controllers").is_file()
    except OSError:
        cgroup_v2 = False

    return build_report(
        platform_name=platform.platform(),
        binary_lookup=shutil.which,
        namespace_names=namespace_names,
        cgroup_v2=cgroup_v2,
    )


def main() -> None:
    print(json.dumps(probe_environment(), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

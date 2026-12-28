"""Adaptador de proyectos J2: inspección y propuestas estrictamente de solo lectura.

No crea, modifica ni elimina archivos. No ejecuta comandos proporcionados por el usuario.
"""
from __future__ import annotations

import difflib
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from typing import Mapping

from .runtime import AgentError, ToolRegistry, ToolResult, ToolRisk, ToolSpec


PROJECT_ID_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,39}")
SKIP_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "node_modules",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".tox", ".next", "dist", "build",
}
SENSITIVE_PARTS = {
    ".ssh", ".aws", ".azure", ".gnupg", ".git", "secrets",
    "secret", "credentials", "credential", "private",
}
SENSITIVE_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".keystore"}
MAX_FILE_BYTES = 128 * 1024
MAX_PATCH_BYTES = 128 * 1024
MAX_DIFF_BYTES = 64 * 1024


class ProjectAccessError(AgentError):
    """Acceso al proyecto rechazado por la política de rutas."""


class ProjectAdapter:
    """Acceso de solo lectura a raíces declaradas explícitamente."""

    def __init__(
        self,
        projects: Mapping[str, str | Path],
        *,
        max_entries: int = 3000,
        max_depth: int = 6,
    ) -> None:
        if not isinstance(projects, Mapping) or not projects:
            raise AgentError("Debes declarar al menos un proyecto permitido.")
        if not isinstance(max_entries, int) or not 1 <= max_entries <= 10000:
            raise AgentError("max_entries debe estar entre 1 y 10000.")
        if not isinstance(max_depth, int) or not 0 <= max_depth <= 12:
            raise AgentError("max_depth debe estar entre 0 y 12.")

        roots: dict[str, Path] = {}
        for project_id, raw_root in projects.items():
            if not isinstance(project_id, str) or not PROJECT_ID_RE.fullmatch(project_id):
                raise AgentError("Identificador de proyecto inválido.")
            root = Path(raw_root).expanduser().resolve(strict=True)
            if not root.is_dir():
                raise AgentError("La raíz autorizada no es un directorio.")
            roots[project_id] = root

        self._roots = roots
        self.max_entries = max_entries
        self.max_depth = max_depth

    @property
    def project_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._roots))

    def _root(self, project_id: object) -> Path:
        if not isinstance(project_id, str) or project_id not in self._roots:
            raise ProjectAccessError("Proyecto no autorizado.")
        return self._roots[project_id]

    @staticmethod
    def _is_sensitive(relative: PurePosixPath) -> bool:
        parts = [part.casefold() for part in relative.parts]
        if any(part in SENSITIVE_PARTS for part in parts):
            return True
        name = parts[-1] if parts else ""
        if name == ".env" or name.startswith(".env."):
            return True
        if name in {"id_rsa", "id_ed25519", "known_hosts", "authorized_keys"}:
            return True
        return Path(name).suffix.casefold() in SENSITIVE_SUFFIXES

    @classmethod
    def _relative(cls, raw_path: object) -> PurePosixPath:
        if not isinstance(raw_path, str) or not raw_path or len(raw_path) > 500:
            raise ProjectAccessError("Ruta relativa inválida.")
        if "\x00" in raw_path or "\\" in raw_path:
            raise ProjectAccessError("La ruta contiene separadores no permitidos.")
        relative = PurePosixPath(raw_path)
        if relative.is_absolute() or any(part in {"", ".", ".."} for part in relative.parts):
            raise ProjectAccessError("Solo se permiten rutas relativas sin traversal.")
        if cls._is_sensitive(relative):
            raise ProjectAccessError("La ruta está protegida por la política de privacidad.")
        return relative

    def _file(self, project_id: object, raw_path: object) -> tuple[Path, Path]:
        root = self._root(project_id)
        relative = self._relative(raw_path)
        candidate = root
        for part in relative.parts:
            candidate = candidate / part
            try:
                if candidate.is_symlink():
                    raise ProjectAccessError("No se permite seguir enlaces simbólicos.")
            except OSError as exc:
                raise ProjectAccessError("No se pudo inspeccionar la ruta.") from exc
        try:
            resolved = candidate.resolve(strict=True)
            resolved.relative_to(root)
        except (OSError, ValueError) as exc:
            raise ProjectAccessError("La ruta no existe o sale del proyecto permitido.") from exc
        if not resolved.is_file():
            raise ProjectAccessError("La ruta no identifica un archivo regular.")
        return root, resolved

    def inspect_project(self, args: Mapping[str, object]) -> ToolResult:
        root = self._root(args.get("project_id"))
        files: list[str] = []
        directories: list[str] = []
        skipped = 0
        stack: list[tuple[Path, int]] = [(root, 0)]

        while stack and len(files) + len(directories) < self.max_entries:
            current, depth = stack.pop()
            try:
                entries = sorted(os.scandir(current), key=lambda item: item.name.casefold(), reverse=True)
            except OSError:
                skipped += 1
                continue
            for entry in entries:
                if len(files) + len(directories) >= self.max_entries:
                    break
                if entry.is_symlink():
                    skipped += 1
                    continue
                if entry.is_dir(follow_symlinks=False):
                    if entry.name in SKIP_DIRS or entry.name.startswith("."):
                        skipped += 1
                        continue
                    if depth < self.max_depth:
                        rel = Path(entry.path).relative_to(root).as_posix()
                        directories.append(rel)
                        stack.append((Path(entry.path), depth + 1))
                    else:
                        skipped += 1
                    continue
                if not entry.is_file(follow_symlinks=False):
                    skipped += 1
                    continue
                rel_path = PurePosixPath(Path(entry.path).relative_to(root).as_posix())
                if self._is_sensitive(rel_path):
                    skipped += 1
                    continue
                files.append(rel_path.as_posix())

        files.sort()
        directories.sort()
        output = {
            "project_id": args["project_id"],
            "file_count": len(files),
            "directory_count": len(directories),
            "files": files[:200],
            "directories": directories[:100],
            "truncated": bool(stack) or len(files) > 200 or len(directories) > 100,
            "skipped_entries": skipped,
        }
        return ToolResult(True, output, True, ("authorized_root_scanned",))

    def read_file(self, args: Mapping[str, object]) -> ToolResult:
        _, path = self._file(args.get("project_id"), args.get("path"))
        try:
            size = path.stat().st_size
            if size > MAX_FILE_BYTES:
                return ToolResult(False, error_code="file_too_large")
            raw = path.read_bytes()
        except OSError:
            return ToolResult(False, error_code="file_read_failed")
        if b"\x00" in raw:
            return ToolResult(False, error_code="binary_file_not_supported")
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError:
            return ToolResult(False, error_code="file_not_utf8")
        digest = hashlib.sha256(raw).hexdigest()
        return ToolResult(
            True,
            {"path": args["path"], "content": content, "sha256": digest, "bytes": len(raw)},
            True,
            ("file_read_within_authorized_root", f"sha256:{digest}"),
        )

    def git_status(self, args: Mapping[str, object]) -> ToolResult:
        root = self._root(args.get("project_id"))
        if not (root / ".git").exists():
            return ToolResult(False, error_code="not_a_git_repository")
        env = os.environ.copy()
        env.update({
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_PAGER": "cat",
            "GIT_CONFIG_COUNT": "0",
        })
        try:
            completed = subprocess.run(
                ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null",
                 "status", "--porcelain=v1", "--branch", "--untracked-files=no"],
                cwd=str(root),
                env=env,
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return ToolResult(False, error_code="git_status_unavailable")
        if completed.returncode != 0:
            return ToolResult(False, error_code="git_status_failed")
        output = completed.stdout[:16000]
        return ToolResult(
            True,
            {"status": output, "truncated": len(completed.stdout) > 16000},
            True,
            ("fixed_read_only_git_status_completed",),
        )

    def propose_patch(self, args: Mapping[str, object]) -> ToolResult:
        if not isinstance(args.get("new_content"), str):
            raise ProjectAccessError("new_content debe ser texto.")
        new_content = args["new_content"]
        if len(new_content.encode("utf-8")) > MAX_PATCH_BYTES:
            raise ProjectAccessError("El contenido propuesto supera 128 KiB.")
        _, path = self._file(args.get("project_id"), args.get("path"))
        try:
            old_bytes = path.read_bytes()
        except OSError:
            return ToolResult(False, error_code="file_read_failed")
        if len(old_bytes) > MAX_FILE_BYTES:
            return ToolResult(False, error_code="file_too_large")
        if b"\x00" in old_bytes:
            return ToolResult(False, error_code="binary_file_not_supported")
        try:
            old_content = old_bytes.decode("utf-8")
        except UnicodeDecodeError:
            return ToolResult(False, error_code="file_not_utf8")

        actual_hash = hashlib.sha256(old_bytes).hexdigest()
        expected_hash = args.get("expected_sha256")
        if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
            raise ProjectAccessError("Se requiere expected_sha256 válido.")
        if actual_hash != expected_hash:
            return ToolResult(False, error_code="source_hash_mismatch")

        diff = "".join(difflib.unified_diff(
            old_content.splitlines(keepends=True),
            new_content.splitlines(keepends=True),
            fromfile=f"a/{args['path']}",
            tofile=f"b/{args['path']}",
        ))
        if len(diff.encode("utf-8")) > MAX_DIFF_BYTES:
            return ToolResult(False, error_code="diff_too_large")
        new_hash = hashlib.sha256(new_content.encode("utf-8")).hexdigest()
        return ToolResult(
            True,
            {
                "path": args["path"],
                "diff": diff,
                "old_sha256": actual_hash,
                "proposed_sha256": new_hash,
                "applied": False,
            },
            True,
            ("source_hash_matched", "patch_is_preview_only"),
        )


def register_project_tools(registry: ToolRegistry, adapter: ProjectAdapter) -> None:
    """Registra las cuatro herramientas de solo lectura/propuesta en J1."""
    registry.register(ToolSpec(
        name="inspect_project",
        description="Lista estructura limitada de un proyecto autorizado.",
        risk=ToolRisk.QUERY,
        required_args=("project_id",),
        allowed_args=("project_id",),
        handler=adapter.inspect_project,
    ))
    registry.register(ToolSpec(
        name="read_file",
        description="Lee un archivo de texto dentro de una raíz autorizada.",
        risk=ToolRisk.QUERY,
        required_args=("project_id", "path"),
        allowed_args=("project_id", "path"),
        handler=adapter.read_file,
    ))
    registry.register(ToolSpec(
        name="git_status",
        description="Consulta el estado Git sin modificar el repositorio.",
        risk=ToolRisk.QUERY,
        required_args=("project_id",),
        allowed_args=("project_id",),
        handler=adapter.git_status,
    ))
    registry.register(ToolSpec(
        name="propose_patch",
        description="Prepara un diff revisable sin escribir el archivo.",
        risk=ToolRisk.QUERY,
        required_args=("project_id", "path", "expected_sha256", "new_content"),
        allowed_args=("project_id", "path", "expected_sha256", "new_content"),
        handler=adapter.propose_patch,
    ))

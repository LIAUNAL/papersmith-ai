"""Safe subprocess helpers for Python skill entrypoints."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Sequence

from ..core import fs
from ..core.exit_codes import map_child_rc
from ..errors import ExecutionError, SourceError


def micromamba_env_dir(workspace: Path) -> Path:
    """Return the workspace's local ``papersmith`` micromamba environment path."""
    return workspace / ".micromamba" / "envs" / "papersmith"


def local_micromamba(workspace: Path) -> Path | None:
    """Return the workspace-local micromamba binary path if present."""
    candidates = ("micromamba.exe", "micromamba") if os.name == "nt" else ("micromamba",)
    bin_dir = workspace / ".micromamba" / "bin"
    for name in candidates:
        candidate = bin_dir / name
        if fs.is_regular_file(candidate):
            return candidate
    return None


def has_micromamba(workspace: Path, *, allow_global: bool = False) -> bool:
    """True when a workspace-local (or optionally PATH) micromamba binary exists."""
    return local_micromamba(workspace) is not None or (
        allow_global and shutil.which("micromamba") is not None
    )


def micromamba_env_ready(workspace: Path, *, allow_global: bool = False) -> bool:
    """True when the workspace micromamba environment and binary are available."""
    return fs.is_dir(micromamba_env_dir(workspace)) and has_micromamba(
        workspace, allow_global=allow_global
    )


def interpreter_for(workspace: Path, *, prefer_micromamba: bool = False) -> list[str]:
    """Return an argv prefix for the skill's Python runtime.

    Marker and the Kaggle adapter need the project-local ``papersmith``
    environment when it exists. Pure-stdlib skill commands can use the host
    interpreter, which keeps status/audit usable before environment setup.
    """
    mamba = local_micromamba(workspace)
    if prefer_micromamba and mamba is not None and fs.is_dir(micromamba_env_dir(workspace)):
        return [str(mamba), "run", "-n", "papersmith", "python"]
    return [sys.executable]


def script_environment(extra: dict[str, str] | None = None) -> dict[str, str]:
    """The environment of a Python child the CLI launches for a workspace.

    Carries ``PYTHONDONTWRITEBYTECODE=1``: a script in the workspace's kit copy
    (``skills/``) that imports a sibling module would otherwise leave
    ``__pycache__`` inside files ``upgrade`` synchronizes and ``status`` hashes.
    The MCP bridge and the dashboard child already follow the same rule.
    ``extra`` is applied last, so an explicit caller value still wins.
    """
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    if extra:
        environment.update(extra)
    return environment


def run_script(workspace: Path, script: str | Path, args: Sequence[str] = (), *,
               prefer_micromamba: bool = False, timeout: float | None = None,
               env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """Run a workspace-relative Python script with list-based argv."""
    root = workspace.expanduser().resolve()
    script_path = Path(script)
    if not script_path.is_absolute():
        script_path = root / script_path
    if not fs.is_regular_file(script_path):
        raise SourceError(f"missing skill script: {script_path}")
    command = interpreter_for(root, prefer_micromamba=prefer_micromamba)
    command.extend([str(script_path), *(str(item) for item in args)])
    child_env = script_environment(env)
    try:
        return subprocess.run(
            command,
            cwd=root,
            env=child_env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ExecutionError(f"skill command timed out: {' '.join(command)}") from exc
    except OSError as exc:
        raise ExecutionError(f"could not execute skill command {command[0]}: {exc}") from exc


def mapped_returncode(result: subprocess.CompletedProcess[Any]) -> int:
    """Map a child result to the public papersmith exit-code contract."""
    return map_child_rc(result.returncode)


def emit_result(result: subprocess.CompletedProcess[Any]) -> int:
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    return mapped_returncode(result)

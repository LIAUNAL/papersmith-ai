"""Safe subprocess helpers for Python skill entrypoints."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Sequence

from ..core.exit_codes import map_child_rc
from ..core import fs
from ..errors import ExecutionError, SourceError, UserError


def interpreter_for(workspace: Path, *, prefer_micromamba: bool = False) -> list[str]:
    """Return an argv prefix for the skill's Python runtime.

    Marker and the Kaggle adapter need the project-local ``papersmith``
    environment when it exists. Pure-stdlib skill commands can use the host
    interpreter, which keeps status/audit usable before environment setup.
    """
    mamba_name = "micromamba.exe" if os.name == "nt" else "micromamba"
    mamba = workspace / ".micromamba" / "bin" / mamba_name
    if not fs.is_regular_file(mamba) and os.name == "nt":
        mamba = workspace / ".micromamba" / "bin" / "micromamba"
    env_dir = workspace / ".micromamba" / "envs" / "papersmith"
    if prefer_micromamba and fs.is_regular_file(mamba) and fs.is_dir(env_dir):
        return [str(mamba), "run", "-n", "papersmith", "python"]
    return [sys.executable]


#: Base environment variable names safe to forward from parent process to child scripts.
ENV_ALLOWLIST: frozenset[str] = frozenset({
    "PATH", "HOME", "USER", "LOGNAME", "SHELL", "TERM", "COLORTERM",
    "LANG", "LC_ALL", "LC_CTYPE", "TZ", "PWD",
    "TMPDIR", "TEMP", "TMP",
    "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT",
    "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA",
    "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "ALL_PROXY",
    "http_proxy", "https_proxy", "no_proxy", "all_proxy",
    "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE", "NODE_EXTRA_CA_CERTS",
    "PYTHONPATH", "PYTHONHOME", "PYTHONUTF8", "PYTHONIOENCODING", "PYTHONUNBUFFERED",
    "VIRTUAL_ENV", "NODE_PATH", "NODE_OPTIONS", "CI",
    "DELIBERATION_DOMAIN_PROFILE", "PROPOSAL_DELIBERATION_SESSION_ID",
    "PROPOSAL_DELIBERATION_PROJECT_ROOT", "IMPLEMENTATION_DOMAIN_PROFILE",
})
ENV_ALLOWLIST_PREFIXES: tuple[str, ...] = (
    "LC_",
    "XDG_",
    "VIRTUAL_ENV_",
    "CONDA_",
    "MAMBA_",
    "PYTEST_",
    "PAPERSMITH_",
)
ENV_DENY_PREFIXES: tuple[str, ...] = ("AWS_", "KAGGLE_")
ENV_DENY_SUFFIXES: tuple[str, ...] = (
    "_TOKEN",
    "_KEY",
    "_SECRET",
    "_PASSWORD",
    "_CREDENTIAL",
    "_CREDENTIALS",
)


def _env_var_allowed(name: str) -> bool:
    upper = name.upper()
    if upper.startswith(ENV_DENY_PREFIXES) or upper.endswith(ENV_DENY_SUFFIXES):
        return False
    return name in ENV_ALLOWLIST or upper in ENV_ALLOWLIST or upper.startswith(ENV_ALLOWLIST_PREFIXES)


def filtered_environment(source: dict[str, str] | None = None) -> dict[str, str]:
    """Build a minimal child environment using the explicit bridge allowlist."""
    parent = os.environ if source is None else source
    return {key: value for key, value in parent.items() if _env_var_allowed(key)}


def script_environment(extra: dict[str, str] | None = None) -> dict[str, str]:
    """The environment of a Python child the CLI launches for a workspace.

    Carries ``PYTHONDONTWRITEBYTECODE=1``: a script in the workspace's kit copy
    (``skills/``) that imports a sibling module would otherwise leave
    ``__pycache__`` inside files ``upgrade`` synchronizes and ``status`` hashes.
    The MCP bridge and the dashboard child already follow the same rule.
    Only explicitly allowlisted parent variables are inherited; ``extra`` is
    applied last, so an explicit caller value still wins.
    """
    environment = filtered_environment()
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

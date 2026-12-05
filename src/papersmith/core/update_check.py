"""Tell the operator when a newer papersmith-ai release is on PyPI.

``smith status``, ``smith doctor`` and ``smith ui`` call :func:`check`. It
reads the latest release from PyPI's JSON API (``info.version``) at most once
a day, keeps the answer in ``$XDG_CACHE_HOME/papersmith/latest.json``
(default ``~/.cache/papersmith/latest.json``) and compares it with the
installed ``papersmith.__version__``. Only a final release that is newer than
the installed one produces a notice; it names both versions, the command
that upgrades the CLI for the way it was installed (:func:`detect_channel`)
and ``smith upgrade``, which then moves each workspace.

The check is best effort and never the reason a command fails: no network, a
timeout (``TIMEOUT_SECONDS``), an HTTP error, a malformed answer or an
unreadable cache all mean "no notice", never an exception. A failed attempt
is cached like a successful one, so an offline machine pays the timeout at
most once a day. ``PAPERSMITH_NO_UPDATE_CHECK=1``, or any ``CI`` value,
turns it off completely: no network call, no cache read, no notice.

Every input (environment, clock, fetcher, cache path, installed version,
channel) can be injected, so the tests never reach the network.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import shlex
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

from .. import __version__

PYPI_URL = "https://pypi.org/pypi/papersmith-ai/json"
DISTRIBUTION = "papersmith-ai"
#: Seconds the PyPI request may take before it counts as unavailable.
TIMEOUT_SECONDS = 2.0
#: Seconds a cached answer (or failed attempt) is reused before asking again.
CACHE_TTL_SECONDS = 24 * 3600
OPT_OUT_ENV = "PAPERSMITH_NO_UPDATE_CHECK"
#: The command that brings each existing workspace to the new release.
WORKSPACE_COMMAND = "smith upgrade"

#: The release segment of a version; a final release is this alone (no
#: pre-release, dev, post or local part).
_RELEASE = re.compile(r"v?(\d+(?:\.\d+)*)")
_FALSE = ("", "0", "false", "no", "off")


@dataclass(frozen=True)
class Channel:
    """How the CLI was installed, and the command that upgrades it."""

    name: str  # checkout | pipx | uv | pip
    command: str


@dataclass(frozen=True)
class UpdateCheck:
    """The outcome of one check.

    ``state`` is ``newer`` (a notice is due), ``current`` (installed is the
    latest release or ahead of it), ``disabled`` (opted out) or
    ``unavailable`` (PyPI could not be read, or its answer was not a final
    release); ``reason`` says why for the last two.
    """

    state: str
    installed: str
    latest: str | None = None
    command: str | None = None
    channel: str | None = None
    reason: str | None = None

    def notice(self) -> dict[str, str] | None:
        """The ``update`` field of ``smith status --json``, or None."""
        if self.state != "newer":
            return None
        return {"installed": self.installed, "latest": self.latest or "",
                "command": self.command or "", "channel": self.channel or "",
                "workspace_command": WORKSPACE_COMMAND, "message": self.message() or ""}

    def message(self) -> str | None:
        if self.state != "newer":
            return None
        return (f"papersmith-ai {self.latest} is out (installed {self.installed}): upgrade the CLI "
                f"with `{self.command}`, then run `{WORKSPACE_COMMAND} <dir>` in each workspace")


# --------------------------------------------------------------------------
# versions
# --------------------------------------------------------------------------
def final_release(version: Any) -> tuple[int, ...] | None:
    """``version`` as a tuple of ints when it is a final release, else None."""
    if not isinstance(version, str):
        return None
    match = _RELEASE.fullmatch(version.strip())
    return tuple(int(part) for part in match.group(1).split(".")) if match else None


def _installed_release(version: str) -> tuple[int, ...] | None:
    """The release part of the installed version (``0.88.0.dev1`` -> 0.88.0)."""
    match = _RELEASE.match(version.strip())
    return tuple(int(part) for part in match.group(1).split(".")) if match else None


def _padded(a: tuple[int, ...], b: tuple[int, ...]) -> tuple[tuple[int, ...], tuple[int, ...]]:
    width = max(len(a), len(b))
    return a + (0,) * (width - len(a)), b + (0,) * (width - len(b))


# --------------------------------------------------------------------------
# environment, cache and network
# --------------------------------------------------------------------------
def disabled_reason(env: Mapping[str, str]) -> str | None:
    """Why the check is off, or None when it runs."""
    if env.get(OPT_OUT_ENV, "").strip().lower() not in _FALSE:
        return f"{OPT_OUT_ENV} is set"
    if env.get("CI", "").strip():
        return "CI is set"
    return None


def cache_path(env: Mapping[str, str] | None = None) -> Path:
    env = os.environ if env is None else env
    base = env.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "papersmith" / "latest.json"


def _read_cache(path: Path) -> dict[str, Any] | None:
    """``{version, checked_at}``, or None for a missing, unreadable or corrupt file."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(value, dict):
        return None
    version, checked_at = value.get("version"), value.get("checked_at")
    if version is not None and not isinstance(version, str):
        return None
    if isinstance(checked_at, bool) or not isinstance(checked_at, (int, float)):
        return None
    return {"version": version, "checked_at": float(checked_at)}


def _write_cache(path: Path, version: str | None, checked_at: float) -> None:
    """Replace the cache atomically; a cache that cannot be written is skipped."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(prefix=".latest-", suffix=".json", dir=str(path.parent))
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump({"version": version, "checked_at": checked_at}, stream)
            os.replace(temporary, path)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temporary)
            raise
    except OSError:
        return


def fetch_latest(timeout: float = TIMEOUT_SECONDS) -> str | None:
    """PyPI's ``info.version`` for papersmith-ai, or None on any failure."""
    if not PYPI_URL.startswith("https://"):
        return None
    request = urllib.request.Request(PYPI_URL, headers={"Accept": "application/json",  # noqa: S310 - HTTPS URL validated above
                                                        "User-Agent": f"papersmith/{__version__}"})
    try:
        with urllib.request.urlopen(request, timeout=min(timeout, TIMEOUT_SECONDS)) as answer:  # noqa: S310 - HTTPS URL validated above
            payload = json.loads(answer.read(1 << 20).decode("utf-8"))
    except Exception:  # noqa: BLE001 - network, HTTP, decoding: all mean "no answer"
        return None
    info = payload.get("info") if isinstance(payload, dict) else None
    version = info.get("version") if isinstance(info, dict) else None
    return version if isinstance(version, str) and version else None


# --------------------------------------------------------------------------
# install channel
# --------------------------------------------------------------------------
def _read_direct_url() -> dict[str, Any] | None:
    try:
        from importlib import metadata
        text = metadata.distribution(DISTRIBUTION).read_text("direct_url.json")
        value = json.loads(text) if text else None
    except Exception:  # noqa: BLE001 - no metadata means a plain install
        return None
    return value if isinstance(value, dict) else None


def _installer(prefix: Path, env: Mapping[str, str]) -> str:
    """``pipx``, ``uv`` or ``pip``, from the environment the CLI runs in."""
    parent = prefix.parent
    parts = [part.lower() for part in parent.parts]
    pipx_home = env.get("PIPX_HOME")
    if (pipx_home and parent == Path(pipx_home) / "venvs") or (
            parent.name == "venvs" and any("pipx" in part for part in parts)):
        return "pipx"
    uv_tools = env.get("UV_TOOL_DIR")
    if (uv_tools and parent == Path(uv_tools)) or (parent.name == "tools" and "uv" in parts):
        return "uv"
    return "pip"


def _checkout_root(package_dir: Path) -> Path | None:
    """The git checkout the package runs from (not an installed copy), or None."""
    if any(part in ("site-packages", "dist-packages") for part in package_dir.parts):
        return None
    for candidate in list(package_dir.parents)[:3]:
        if (candidate / ".git").exists():
            return candidate
    return None


def _local_path(url: str) -> Path | None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "file":
        return None
    return Path(urllib.request.url2pathname(parsed.path))


def _reinstall(installer: str, root: Path, *, editable: bool) -> str:
    target = shlex.quote(str(root))
    flag = "-e " if editable else ""
    if installer == "pipx":
        return f"pipx install --force {flag}{target}"
    if installer == "uv":
        return f"uv tool install --force {flag}{target}"
    return f"python -m pip install {flag}{target}"


def detect_channel(*, prefix: str | Path | None = None,
                   direct_url: dict[str, Any] | None = None,
                   package_dir: str | Path | None = None,
                   env: Mapping[str, str] | None = None) -> Channel:
    """How this CLI was installed, best effort and never raising.

    A git checkout the package runs from, or an install from a local folder
    (``pip install -e .``, ``pipx install .``), upgrades with ``git pull`` and a
    reinstall; a ``git+`` URL install reinstalls from the URL; otherwise
    pipx (a ``pipx/venvs`` prefix), uv tool (a ``uv/tools`` prefix) or pip.
    """
    with contextlib.suppress(Exception):
        env = os.environ if env is None else env
        installer = _installer(Path(prefix if prefix is not None else sys.prefix), env)
        if package_dir is None:
            package_dir = Path(__file__).resolve().parent.parent
            if direct_url is None:
                direct_url = _read_direct_url()
        root = _checkout_root(Path(package_dir))
        if root is not None:
            return Channel("checkout", f"git -C {shlex.quote(str(root))} pull && "
                                       + _reinstall(installer, root, editable=True))
        url = (direct_url or {}).get("url")
        if isinstance(url, str) and isinstance((direct_url or {}).get("vcs_info"), dict):
            source = url if url.startswith("git+") else f"git+{url}"
            if installer == "pipx":
                return Channel("pipx", f"pipx install --force {source}")
            if installer == "uv":
                return Channel("uv", f"uv tool install --force {source}")
            return Channel("pip", "python -m pip install --upgrade --force-reinstall "
                                  f'"{DISTRIBUTION} @ {source}"')
        local = _local_path(url) if isinstance(url, str) else None
        if local is not None:
            dir_info = (direct_url or {}).get("dir_info")
            editable = isinstance(dir_info, dict) and dir_info.get("editable") is True
            return Channel("checkout", f"git -C {shlex.quote(str(local))} pull && "
                                       + _reinstall(installer, local, editable=editable))
        if installer == "pipx":
            return Channel("pipx", f"pipx upgrade {DISTRIBUTION}")
        if installer == "uv":
            return Channel("uv", f"uv tool upgrade {DISTRIBUTION}")
    return Channel("pip", f"python -m pip install -U {DISTRIBUTION}")


# --------------------------------------------------------------------------
# the check
# --------------------------------------------------------------------------
def _latest(path: Path, now: float, fetch: Callable[[], Any]) -> str | None:
    """The cached latest version while fresh, else one fetch (cached either way)."""
    cached = _read_cache(path)
    if cached is not None and 0 <= now - cached["checked_at"] < CACHE_TTL_SECONDS:
        return cached["version"]
    try:
        version = fetch()
    except Exception:  # noqa: BLE001 - an injected or default fetcher failing is "no answer"
        version = None
    if not isinstance(version, str) or not version.strip():
        version = None
    _write_cache(path, version, now)
    return version


def check(*, env: Mapping[str, str] | None = None, now: float | None = None,
          fetch: Callable[[], Any] | None = None, path: Path | None = None,
          installed: str | None = None, channel: Channel | None = None) -> UpdateCheck:
    """Compare the latest PyPI release with the installed CLI. Never raises."""
    installed = __version__ if installed is None else installed
    try:
        env = os.environ if env is None else env
        reason = disabled_reason(env)
        if reason is not None:
            return UpdateCheck("disabled", installed, reason=reason)
        latest = _latest(path or cache_path(env), time.time() if now is None else now,
                         fetch or fetch_latest)
        if latest is None:
            return UpdateCheck("unavailable", installed, reason="PyPI could not be reached")
        latest_release, current = final_release(latest), _installed_release(installed)
        if latest_release is None or current is None:
            return UpdateCheck("unavailable", installed, latest=latest,
                               reason=f"PyPI's latest version {latest} is not a final release")
        newer, ours = _padded(latest_release, current)
        if newer <= ours:
            return UpdateCheck("current", installed, latest=latest)
        channel = channel or detect_channel(env=env)
        return UpdateCheck("newer", installed, latest=latest, command=channel.command,
                           channel=channel.name)
    except Exception as exc:  # noqa: BLE001 - the notice is never why a command fails
        return UpdateCheck("unavailable", installed, reason=f"{type(exc).__name__}: {exc}")

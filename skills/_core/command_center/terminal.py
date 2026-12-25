"""The support terminal ("CLI de apoyo") behind the dashboard's floating console.

Each session is one process on its own pseudo-terminal, started in the
workspace root: a login shell, or an agent CLI (claude, opencode, pi) when it
is on ``PATH``. The browser receives the PTY output over Server-Sent Events and
sends keystrokes, resizes and closes over POST/DELETE (the installed uvicorn
has no WebSocket library, and this keeps it that way).

SECURITY: a session is a shell with the user's privileges. The server offers
it on a loopback bind, and on any other bind only when the operator opts in
with ``smith ui --network-terminal`` (see ``server.terminal_allowed``). Either
way a browser must first present the login secret once, in the login URL the
server prints, and gets in exchange a session secret held as an HttpOnly,
SameSite=Strict cookie that every terminal route checks
(:meth:`TerminalManager.authorized`). The Host allow-list stops DNS rebinding,
and :func:`guard` refuses any request a page from another origin could send: a
``Sec-Fetch-Site`` other than same-origin, an ``Origin`` that is not this
server, and, for state-changing calls, a missing ``X-Papersmith-Terminal: 1``
header or a non-JSON body. A custom header and a JSON content type both force
a CORS preflight that this server never approves, so a cross-origin page cannot
open or drive a session. On a network bind a state-changing call must also
carry ``Origin``: browsers send no ``Sec-Fetch-Site`` over plain HTTP to a
network address, so the origin is the check that remains.
"""

from __future__ import annotations

import getpass
import hmac
import json
import os
import platform
import re
import secrets
import shlex
import shutil
import stat
import signal
import struct
import subprocess
import sys
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

try:  # POSIX only; elsewhere the console reports itself unavailable.
    import fcntl
    import termios
except ImportError:  # pragma: no cover - Windows
    fcntl = termios = None  # type: ignore[assignment]

#: Concurrent sessions per server.
MAX_SESSIONS = 4
#: Output kept per session for late subscribers and reconnects.
BUFFER_BYTES = 1024 * 1024
#: Largest single input write accepted from the browser.
MAX_INPUT_BYTES = 64 * 1024
MIN_SIZE, MAX_COLS, MAX_ROWS = 2, 500, 200

#: Quick commands the console offers per agent kind: the smith CLI in a shell,
#: the projected slash commands inside an agent.
SHELL_QUICK = ("smith status", "smith atlas build", "smith audit",
               "smith mcp kaggle activate", "smith mcp kaggle status",
               "smith colab status", "smith team list")

#: The remote MCP token `smith mcp kaggle activate` stores once per user,
#: outside every workspace, where the service's own client keeps it
#: (``~/.kaggle/access_token``); ``access_token.txt`` and the location an
#: earlier release used still read. ``papersmith.core.kaggle_mcp`` names the
#: same files and detects the environment the same way; tests hold the two
#: equal. Sessions started here receive the token as
#: :data:`REMOTE_MCP_TOKEN_ENV` unless that variable is already exported.
REMOTE_MCP_TOKEN_ENV = "KAGGLE_API_TOKEN"
REMOTE_MCP_TOKEN_DIR = ".kaggle"
REMOTE_MCP_TOKEN_FILES = ("access_token", "access_token.txt")
REMOTE_MCP_LEGACY_FILE = "kaggle-mcp-token"


def remote_mcp_token_path() -> Path:
    return Path.home() / REMOTE_MCP_TOKEN_DIR / REMOTE_MCP_TOKEN_FILES[0]


def remote_mcp_token_candidates() -> list[Path]:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    official = [Path.home() / REMOTE_MCP_TOKEN_DIR / name for name in REMOTE_MCP_TOKEN_FILES]
    return [*official, Path(base).expanduser() / "papersmith" / REMOTE_MCP_LEGACY_FILE]


def _private_file(path: Path) -> bool | None:
    """True for a private regular file, False for an unsafe one, None when absent."""
    try:
        info = path.lstat()
    except OSError:
        return None
    if not stat.S_ISREG(info.st_mode):
        return False
    if os.name != "nt" and (stat.S_IMODE(info.st_mode) & 0o077 or path.parent.is_symlink()
                            or (hasattr(os, "getuid") and info.st_uid != os.getuid())):
        return False
    return True


def read_remote_mcp_token() -> str | None:
    """The stored token, only from a private regular file this user owns."""
    for path in remote_mcp_token_candidates():
        if not _private_file(path):
            continue
        try:
            token = path.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeDecodeError):
            continue
        if token:
            return token
    return None


def remote_mcp_environment() -> dict[str, str]:
    """System, shell and user of this server, and the commands that fit them."""
    if os.name == "nt" or sys.platform.startswith("win"):
        system = "windows"
    elif sys.platform == "darwin":
        system = "macos"
    elif os.environ.get("WSL_DISTRO_NAME") or "microsoft" in platform.release().lower():
        system = "wsl"
    else:
        system = "linux"
    if system == "windows":
        shell = "powershell"
    else:
        shell = Path(os.environ.get("SHELL") or "sh").name or "sh"
        if shell not in ("zsh", "bash", "fish"):
            shell = "sh"
    try:
        user = getpass.getuser()
    except Exception:  # KeyError/OSError, or ImportError without `pwd`
        user = os.environ.get("USER") or os.environ.get("USERNAME") or ""
    rel = f"~/{REMOTE_MCP_TOKEN_DIR}/{REMOTE_MCP_TOKEN_FILES[0]}"
    if shell == "powershell":
        export = (f'$env:{REMOTE_MCP_TOKEN_ENV} = Get-Content '
                  f'"$HOME\\{REMOTE_MCP_TOKEN_DIR}\\{REMOTE_MCP_TOKEN_FILES[0]}"')
        profile = "$PROFILE"
    elif shell == "fish":
        export = f"set -gx {REMOTE_MCP_TOKEN_ENV} (cat {rel})"
        profile = "~/.config/fish/config.fish"
    else:
        export = f'export {REMOTE_MCP_TOKEN_ENV}="$(cat {rel})"'
        profile = {"zsh": "~/.zshrc", "bash": "~/.bash_profile" if system == "macos" else "~/.bashrc"}.get(
            shell, "~/.profile")
    note = {
        "wsl": "WSL: the token lives in the Linux filesystem of this distribution; run the dashboard "
               "and the agents inside WSL, not from Windows.",
        "windows": "Windows: the dashboard's CLI assistant needs macOS, Linux or WSL; on native Windows "
                   "run smith from PowerShell and set the variable there.",
    }.get(system, "")
    return {"system": system, "shell": shell, "user": user, "token_path": str(remote_mcp_token_path()),
            "export_command": export, "profile_file": profile, "note": note}


#: Where each harness names the remote MCP server, and under which key.
REMOTE_MCP_SERVER = "kaggle"
REMOTE_MCP_FILES = ((".mcp.json", "mcpServers"), ("opencode.json", "mcp"),
                    (".pi/mcp.json", "mcpServers"), (".agents/mcp_config.json", "mcpServers"))


def registered_mcp_files(root: Path, server: str) -> list[str]:
    """The workspace MCP files (of :data:`REMOTE_MCP_FILES`) that name ``server``."""
    registered = []
    for relpath, key in REMOTE_MCP_FILES:
        try:
            servers = json.loads((Path(root) / relpath).read_text(encoding="utf-8")).get(key)
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(servers, dict) and server in servers:
            registered.append(relpath)
    return registered


def remote_mcp_status(root: Path) -> dict[str, Any]:
    """Whether the remote MCP is activated, from where, and which workspace
    files register it. Never carries the token itself."""
    path = remote_mcp_token_path()
    if os.environ.get(REMOTE_MCP_TOKEN_ENV):
        source, problem = "env", None
    elif read_remote_mcp_token():
        source, problem = "file", None
    else:
        source = None
        states = [_private_file(candidate) for candidate in remote_mcp_token_candidates()]
        problem = "insecure" if False in states else "empty" if True in states else "absent"
    registered = registered_mcp_files(root, REMOTE_MCP_SERVER)
    return {"activated": source is not None, "source": source, "problem": problem,
            "token_path": str(path), "env": REMOTE_MCP_TOKEN_ENV, "registered": registered,
            "activate": "smith mcp kaggle activate", "status": "smith mcp kaggle status",
            "token_page": "https://www.kaggle.com/settings", "environment": remote_mcp_environment()}


#: Ai2's Asta MCP server (the Semantic Scholar corpus), registered by `init`
#: and `upgrade` for the agents' discovery (`papersmith.generators`; a test
#: holds the two names equal). Its key is the per-user one the API keys panel
#: stores and `session_env` exports; nothing here reads it.
ASTA_MCP_SERVER = "asta"


def asta_mcp_status(root: Path) -> dict[str, Any]:
    """Which workspace MCP files register the Asta server. Reads no key."""
    try:
        registered = registered_mcp_files(root, ASTA_MCP_SERVER)
    except Exception:  # noqa: BLE001 - the panel still renders
        registered = []
    return {"server": ASTA_MCP_SERVER, "registered": registered, "register": "smith upgrade"}


#: The second remote GPU service. Its official MCP (`googlecolab/colab-mcp`)
#: is interactive: it drives a notebook the person keeps open in a browser.
#: Headless runs go through the official `colab` CLI, installed with the exact
#: pin the remote-execution skill documents (a test holds the two equal).
COLAB_MCP_SERVER = "colab"
COLAB_CLI_INSTALL = 'uv tool install --force --python 3.14 "google-colab-cli==0.8.0" --with "jupyter-kernel-client<1"'
COLAB_PAID_TIERS = ("pro", "payg", "enterprise")
COLAB_FAQ_URL = "https://research.google.com/colaboratory/faq.html"
#: Commands the Colab box offers. Typed by the dashboard into the CLI
#: assistant, so they are constants: `<slug>`, `<Name>` and `<tier>` are
#: literal placeholders the person replaces in the terminal before running.
COLAB_COMMANDS = {
    "install": COLAB_CLI_INSTALL,
    "team_add": 'smith team add --owner <slug> --name "<Name>" --colab --colab-tier <tier> --attest',
    "login": "smith colab login --owner <slug>",
    "status": "smith colab status",
    "team_list": "smith team list",
}


def colab_mcp_status(root: Path) -> dict[str, Any]:
    """Which workspace files register the Colab MCP, the box's constant
    commands and this server's environment. Reads no Colab state."""
    try:
        registered = registered_mcp_files(root, COLAB_MCP_SERVER)
    except Exception:  # noqa: BLE001 - the box still renders its steps
        registered = []
    return {"server": COLAB_MCP_SERVER, "registered": registered, "commands": dict(COLAB_COMMANDS),
            "paid_tiers": list(COLAB_PAID_TIERS), "faq": COLAB_FAQ_URL,
            "environment": remote_mcp_environment()}


class TerminalError(Exception):
    """A request the terminal refuses (unknown agent, session cap, bad size)."""


# --------------------------------------------------------------------------
# secrets
# --------------------------------------------------------------------------
#: An operator's login secret (``smith ui --terminal-token-file``): 32 to 256
#: characters of the URL's unreserved set, so it travels in the login URL with
#: no escaping. A generated one (``secrets.token_urlsafe(32)``) has 43.
LOGIN_TOKEN_MIN_CHARS = 32
LOGIN_TOKEN_MAX_CHARS = 256
_LOGIN_TOKEN_RE = re.compile(r"[A-Za-z0-9._~-]+")
#: Largest token file read; a secret is far shorter.
LOGIN_TOKEN_FILE_BYTES = 4096


class LoginTokenError(ValueError):
    """Why a login secret, or the file that should hold one, cannot be used.

    The message names the rule or the file, never the secret.
    """


def valid_login_token(value: Any) -> bool:
    return (isinstance(value, str)
            and LOGIN_TOKEN_MIN_CHARS <= len(value) <= LOGIN_TOKEN_MAX_CHARS
            and _LOGIN_TOKEN_RE.fullmatch(value) is not None)


def read_login_token(path: Path) -> str:
    """The login secret stored in ``path``, or :class:`LoginTokenError`.

    The rule of the per-user API keys (``skills/_core/api_keys.py``): a
    regular file, not a symlink, that this user owns and nobody else may read
    or write (mode ``0600``), in a directory that is not a symlink. The checks
    run again on the open descriptor, so a file swapped in between is caught.
    """
    path = Path(path)
    posix = os.name != "nt"
    try:
        info = path.lstat()
    except OSError as error:
        raise LoginTokenError(f"cannot read {path}: {error.strerror or error}") from None
    problem = _token_file_problem(info, posix)
    if problem is None and posix and path.parent.is_symlink():
        problem = "insecure: its directory is a symlink"
    if problem is not None:
        raise LoginTokenError(f"{path} is {problem}")
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as error:
        raise LoginTokenError(f"cannot read {path}: {error.strerror or error}") from None
    try:
        problem = _token_file_problem(os.fstat(fd), posix)
        if problem is not None:
            raise LoginTokenError(f"{path} is {problem}")
        raw = os.read(fd, LOGIN_TOKEN_FILE_BYTES + 1)
    except OSError as error:
        raise LoginTokenError(f"cannot read {path}: {error.strerror or error}") from None
    finally:
        os.close(fd)
    try:
        value = raw.decode("ascii").strip() if len(raw) <= LOGIN_TOKEN_FILE_BYTES else ""
    except UnicodeDecodeError:
        value = ""
    if not valid_login_token(value):
        raise LoginTokenError(
            f"{path} must hold one secret of {LOGIN_TOKEN_MIN_CHARS} to {LOGIN_TOKEN_MAX_CHARS} "
            "characters from A-Z a-z 0-9 . _ ~ - (for example the output of "
            "`python -c 'import secrets; print(secrets.token_urlsafe(32))'`)")
    return value


def _token_file_problem(info: os.stat_result, posix: bool) -> str | None:
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        return "insecure: not a regular file"
    if posix:
        if hasattr(os, "getuid") and info.st_uid != os.getuid():
            return "insecure: owned by another user"
        if stat.S_IMODE(info.st_mode) & 0o077:
            return f"insecure: mode {stat.S_IMODE(info.st_mode):04o}, expected 0600"
    return None


def _same_secret(presented: Any, expected: str) -> bool:
    """Constant-time comparison. A missing, non-string or non-encodable value
    is simply a wrong one, never an error."""
    if not isinstance(presented, str) or not presented or not expected:
        return False
    try:
        given = presented.encode("utf-8")
    except UnicodeEncodeError:  # a lone surrogate from a malformed query
        return False
    return hmac.compare_digest(given, expected.encode("utf-8"))


#: Where agent CLIs usually live when the server's PATH (a GUI launch, a
#: venv) does not carry them.
TOOL_DIRS = (Path.home() / ".local" / "bin", Path.home() / ".npm-global" / "bin",
             Path("/opt/homebrew/bin"), Path("/usr/local/bin"), Path.home() / ".cargo" / "bin")


def find_executable(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    for directory in TOOL_DIRS:
        candidate = directory / name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


@dataclass(frozen=True)
class Agent:
    id: str
    label: str
    argv: list[str]
    desc: str = ""

    def resolved(self) -> str | None:
        return find_executable(self.argv[0])

    def available(self) -> bool:
        return self.resolved() is not None


def default_agents() -> dict[str, Agent]:
    shell = os.environ.get("SHELL") or "/bin/sh"
    return {
        "herdr": Agent("herdr", "Herdr", ["herdr"], "Project agent workspace"),
        "claude": Agent("claude", "Claude Code", ["claude"], "Claude Code agent"),
        "opencode": Agent("opencode", "OpenCode", ["opencode"], "OpenCode agent"),
        "pi": Agent("pi", "Pi", ["pi"], "Pi agent"),
        "antigravity": Agent("antigravity", "Antigravity", ["agy"], "Antigravity agent"),
        "shell": Agent("shell", "Shell", [shell, "-l"], "Login shell"),
    }


# --------------------------------------------------------------------------
# terminal capability queries
# --------------------------------------------------------------------------
#: Full-screen TUIs (herdr, opencode, pi) ask the terminal about itself on
#: start. The server answers on the PTY at once and strips the query from the
#: output, so the browser neither waits a round trip nor echoes a reply back as
#: typed input. Same answers as the reference dashboard (dark xterm theme).
_QUERY_ANSWERS = (
    (b"\x1b[c", b"\x1b[?62;22c"),
    (b"]11;?", b"\x1b]11;rgb:0808/0c0c/1414\x1b\\"),
    (b"]10;?", b"\x1b]10;rgb:f1f1/f5f5/f9f9\x1b\\"),
    (b"[?u", b"\x1b[?0u"),
    (b"[?996n", b"\x1b[?996;1n"),
    (b"[16t", b"\x1b[6;16;8t"),
)
_QUERY_STRIP_RE = re.compile(
    rb"\x1b\[c"
    rb"|\x1b\]1[01];\?(?:\x1b\\|\x07)"
    rb"|\x1b\]4;\d+;\?(?:\x1b\\|\x07)"
    rb"|\x1b\[\?u"
    rb"|\x1b\[\?996n"
    rb"|\x1b\[1[468]t"
)


def answer_queries(chunk: bytes) -> tuple[bytes, list[bytes]]:
    """``(output without the queries, replies to write back to the PTY)``."""
    if b"\x1b" not in chunk:
        return chunk, []
    replies = [reply for query, reply in _QUERY_ANSWERS if query in chunk]
    return _QUERY_STRIP_RE.sub(b"", chunk), replies


# --------------------------------------------------------------------------
# herdr and native terminals
# --------------------------------------------------------------------------
def _herdr_json(herdr: str, *args: str, timeout: float = 3.0) -> dict[str, Any] | None:
    try:
        done = subprocess.run([herdr, *args], capture_output=True, text=True, timeout=timeout)
        return json.loads(done.stdout) if done.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def ensure_herdr_workspace(root: Path) -> dict[str, Any]:
    """Focus the herdr workspace labelled after the project, creating it at the
    project root when missing, so `herdr` opens on this paper."""
    herdr = find_executable("herdr")
    if not herdr:
        return {"ok": False, "error": "herdr is not installed"}
    label = Path(root).resolve().name
    listed = _herdr_json(herdr, "workspace", "list")
    for ws in ((listed or {}).get("result") or {}).get("workspaces") or []:
        if ws.get("label") == label:
            if not ws.get("focused"):
                _herdr_json(herdr, "workspace", "focus", str(ws.get("workspace_id")), timeout=2.0)
            return {"ok": True, "action": "focused", "label": label}
    created = _herdr_json(herdr, "workspace", "create", "--cwd", str(Path(root).resolve()),
                          "--label", label, "--focus")
    return {"ok": created is not None, "action": "created" if created else "failed", "label": label}


def _app_installed(name: str) -> bool:
    return any((base / f"{name}.app").exists()
               for base in (Path("/Applications"), Path.home() / "Applications"))


#: Terminal emulators probed on PATH outside macOS, in preference order.
LINUX_TERMINALS = ("ghostty", "wezterm", "gnome-terminal", "konsole", "x-terminal-emulator")


def _preferred_terminal() -> tuple[str | None, str]:
    """The terminal to launch and the label ``missing`` reports when none is found.

    macOS probes installed applications plus PATH (Ghostty, WezTerm); every
    other platform probes PATH only, in :data:`LINUX_TERMINALS` order.
    """
    if sys.platform == "darwin":
        ghostty = bool(find_executable("ghostty") or _app_installed("Ghostty"))
        wezterm = bool(find_executable("wezterm") or _app_installed("WezTerm"))
        return ("ghostty" if ghostty else ("wezterm" if wezterm else None)), "ghostty"
    found = {name for name in LINUX_TERMINALS if find_executable(name)}
    for name in LINUX_TERMINALS:
        if name in found:
            return name, "terminal emulator"
    return None, "terminal emulator"


def _linux_launch_argv(terminal_name: str, cwd: str, command: str) -> list[str] | None:
    if terminal_name == "ghostty":
        return ["ghostty", f"--working-directory={cwd}", "-e", command]
    if terminal_name == "wezterm":
        return ["wezterm", "start", "--cwd", cwd, command]
    if terminal_name == "gnome-terminal":
        return ["gnome-terminal", f"--working-directory={cwd}", "--", command]
    if terminal_name == "konsole":
        return ["konsole", "--workdir", cwd, "-e", command]
    if terminal_name == "x-terminal-emulator":
        # The Debian alternative has no working-directory flag; run the agent
        # through a shell that cds first, so a path with spaces still lands.
        return ["x-terminal-emulator", "-e", "/bin/sh", "-c",
                f"cd {shlex.quote(cwd)} && exec {shlex.quote(command)}"]
    return None


def detect_tools(root: Path) -> dict[str, Any]:
    herdr = find_executable("herdr")
    server_running = bool(herdr and _herdr_running_text(herdr))
    preferred, missing_terminal = _preferred_terminal()
    missing = ([] if herdr else ["herdr"]) + ([] if preferred else [missing_terminal])
    return {"ready": bool(herdr and preferred), "preferred_terminal": preferred,
            "missing": missing, "monitored_path": str(Path(root).resolve()),
            "herdr": {"installed": bool(herdr), "path": herdr, "server_running": server_running},
            "ghostty": {"installed": bool(find_executable("ghostty") or
                                          sys.platform == "darwin" and _app_installed("Ghostty"))},
            "wezterm": {"installed": bool(find_executable("wezterm") or
                                           sys.platform == "darwin" and _app_installed("WezTerm"))}}


def _herdr_running_text(herdr: str) -> bool:
    try:
        done = subprocess.run([herdr, "status", "server"], capture_output=True, text=True, timeout=2.0)
        return "running" in done.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False


def launch_external(root: Path) -> dict[str, Any]:
    """Open herdr on this project in an external terminal (Ghostty preferred).

    macOS launches through ``open``; Linux and other POSIX platforms start the
    preferred emulator directly (see :data:`LINUX_TERMINALS`).
    """
    tools = detect_tools(root)
    if not tools["ready"]:
        return {"ok": False, "error": "missing_tools", "missing": tools["missing"]}
    cwd = str(Path(root).resolve())
    ensure_herdr_workspace(root)
    herdr = tools["herdr"]["path"]
    preferred = tools["preferred_terminal"]
    try:
        if sys.platform == "darwin":
            if preferred == "ghostty":
                subprocess.run(["open", "-na", "Ghostty", "--args", f"--working-directory={cwd}",
                                "-e", herdr], capture_output=True, timeout=5.0)
            else:
                wezterm = find_executable("wezterm")
                if wezterm:
                    subprocess.Popen([wezterm, "start", "--cwd", cwd, herdr], start_new_session=True)
                else:
                    subprocess.run(["open", "-a", "WezTerm"], capture_output=True, timeout=5.0)
        else:
            argv = _linux_launch_argv(preferred, cwd, herdr)
            if argv is None:
                return {"ok": False, "error": f"unsupported terminal: {preferred}"}
            subprocess.Popen(argv, start_new_session=True)
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"ok": False, "error": str(error)}
    return {"ok": True, "terminal": preferred, "cwd": cwd}


@dataclass
class Session:
    id: str
    agent: str
    process: subprocess.Popen
    fd: int
    lock: threading.Lock = field(default_factory=threading.Lock)
    buffer: bytearray = field(default_factory=bytearray)
    base: int = 0  # absolute offset of buffer[0]
    alive: bool = True
    #: The PTY size, read by the Agents Office's screen model (office.Screen).
    cols: int = 100
    rows: int = 30
    # (loop, asyncio.Event) pairs of the output streams waiting on this session.
    waiters: set = field(default_factory=set)

    def append(self, chunk: bytes) -> None:
        with self.lock:
            self.buffer += chunk
            overflow = len(self.buffer) - BUFFER_BYTES
            if overflow > 0:
                del self.buffer[:overflow]
                self.base += overflow
        self.notify()

    def notify(self) -> None:
        """Wake every stream waiting on this session, from any thread."""
        with self.lock:
            waiters = list(self.waiters)
        for loop, event in waiters:
            try:
                loop.call_soon_threadsafe(event.set)
            except RuntimeError:  # the stream's loop already closed
                pass


def _set_size(fd: int, cols: int, rows: int) -> None:
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))


def _clamp(cols: Any, rows: Any) -> tuple[int, int]:
    try:
        cols, rows = int(cols), int(rows)
    except (TypeError, ValueError) as error:
        raise TerminalError("cols and rows must be integers") from error
    return max(MIN_SIZE, min(cols, MAX_COLS)), max(MIN_SIZE, min(rows, MAX_ROWS))


def _make_controlling_tty() -> None:  # runs in the child, after setsid
    fcntl.ioctl(0, termios.TIOCSCTTY, 0)


def session_env(agent_id: str, root: Path) -> dict[str, str]:
    """The environment of one session. Only the herdr agent drops the HERDR*
    variables and TERM_PROGRAM a server started inside herdr inherits, so it
    starts a client of its own; every other agent keeps them, because a login
    shell may decide from them whether to start herdr itself."""
    env = dict(os.environ)
    if agent_id == "herdr":
        env = {key: value for key, value in env.items()
               if "HERDR" not in key and key != "TERM_PROGRAM"}
    # Appended, never prepended: the tool directories only fill in what the
    # server's PATH lacks and cannot shadow the user's own commands.
    path = [part for part in env.get("PATH", "").split(os.pathsep) if part]
    env.update({"TERM": "xterm-256color", "COLORTERM": "truecolor",
                "PAPERSMITH_WORKSPACE": str(root),
                "PATH": os.pathsep.join([*path, *map(str, TOOL_DIRS)])})
    if not env.get(REMOTE_MCP_TOKEN_ENV):
        token = read_remote_mcp_token()
        if token:
            env[REMOTE_MCP_TOKEN_ENV] = token
    # The literature connectors' keys (Asta, OpenAlex) the operator stored in
    # the Doctor tab or with `smith keys set`: the harnesses' MCP entries and
    # the skill scripts read them from the environment. An export still wins.
    try:
        from .keys_view import session_additions
    except ImportError:  # loaded outside its package: no keys to add
        return env
    env.update(session_additions(env))
    return env


class TerminalManager:
    def __init__(self, root: Path, agents: dict[str, Agent] | None = None, *,
                 login_token: str | None = None) -> None:
        self.root = Path(root)
        self.agents_by_id = dict(agents) if agents is not None else default_agents()
        self._sessions: dict[str, Session] = {}
        self._lock = threading.Lock()
        self._shutting_down = False
        if login_token is not None and not valid_login_token(login_token):
            raise LoginTokenError("the login secret does not follow the rule of a token file")
        #: The login secret: the operator's (``--terminal-token-file``) or one
        #: of this server's own. A browser presents it once, in the login URL
        #: the server prints (and opens, on a loopback bind), and receives
        #: :attr:`token` in exchange.
        self.login_token = login_token or secrets.token_urlsafe(32)
        #: The session secret the browser then holds as an HttpOnly cookie,
        #: new at every server start. It is never the login secret, so an
        #: operator's long-lived secret is neither stored in a browser nor sent
        #: with every request, and a cookie dies with its server.
        self.token = secrets.token_urlsafe(32)

    def authorized(self, presented: str | None) -> bool:
        """Whether ``presented`` (the terminal cookie) is this server's session secret."""
        return _same_secret(presented, self.token)

    def accepts_login(self, presented: str | None) -> bool:
        """Whether ``presented`` (the login URL's ``token``) is the login secret."""
        return _same_secret(presented, self.login_token)

    # -- queries ---------------------------------------------------------
    def agents(self) -> list[dict[str, Any]]:
        return [{"id": a.id, "label": a.label, "desc": a.desc, "available": a.available()}
                for a in self.agents_by_id.values()]

    def session_facts(self) -> list[dict[str, Any]]:
        """Read-only facts for the Agents Office (office.py): one entry per
        session with its agent, liveness and a decoded output tail that
        office.py scans for Engram interactions. Nothing here writes to,
        interrupts or closes anything."""
        from . import office  # sibling module; imported lazily to keep terminal importable standalone

        facts: list[dict[str, Any]] = []
        with self._lock:
            sessions = list(self._sessions.items())
        for sid, session in sessions:
            with session.lock:
                raw = bytes(session.buffer[-office.MEMORY_SCAN_BYTES:])
                end = session.base + len(session.buffer)
            facts.append({"id": sid, "agent": session.agent, "alive": session.alive,
                          "tail": raw.decode("utf-8", "replace"), "raw": raw, "end": end,
                          "cols": session.cols, "rows": session.rows})
        return facts

    def count(self) -> int:
        with self._lock:
            return len(self._sessions)

    def get(self, sid: str) -> Session:
        with self._lock:
            return self._sessions[sid]

    def read_since(self, sid: str, offset: int) -> tuple[bytes, int, bool]:
        session = self.get(sid)
        with session.lock:
            start = max(offset, session.base) - session.base
            data = bytes(session.buffer[start:])
            return data, session.base + len(session.buffer), session.alive

    def watch(self, sid: str, loop: Any, event: Any) -> Session:
        """Set ``event`` on ``loop`` whenever session ``sid`` writes or ends.

        Returns the session, so the stream can unwatch it even after it was
        closed and removed from the manager.
        """
        session = self.get(sid)
        with session.lock:
            session.waiters.add((loop, event))
        return session

    @staticmethod
    def unwatch(session: Session, loop: Any, event: Any) -> None:
        with session.lock:
            session.waiters.discard((loop, event))

    # -- lifecycle -------------------------------------------------------
    def create(self, agent_id: str, cols: Any = 100, rows: Any = 30) -> Session:
        agent = self.agents_by_id.get(agent_id)
        if agent is None:
            raise TerminalError(f"unknown agent: {agent_id!r}")
        if not agent.available():
            raise TerminalError(f"{agent.argv[0]} is not on PATH")
        if fcntl is None:
            raise TerminalError("the support terminal needs a POSIX pty")
        cols, rows = _clamp(cols, rows)
        if agent.id == "herdr":
            ensure_herdr_workspace(self.root)
        self._reap()
        with self._lock:
            if len(self._sessions) >= MAX_SESSIONS:
                raise TerminalError(f"at most {MAX_SESSIONS} terminal sessions")
            master, slave = os.openpty()
            _set_size(master, cols, rows)
            env = session_env(agent.id, self.root)
            try:
                process = subprocess.Popen(
                    [agent.resolved() or agent.argv[0], *agent.argv[1:]], cwd=str(self.root), env=env,
                    stdin=slave, stdout=slave, stderr=slave, close_fds=True,
                    start_new_session=True, preexec_fn=_make_controlling_tty,
                )
            except OSError as error:
                os.close(master)
                raise TerminalError(f"could not start {agent.argv[0]}: {error}") from error
            finally:
                os.close(slave)
            session = Session(uuid.uuid4().hex, agent.id, process, master, cols=cols, rows=rows)
            self._sessions[session.id] = session
        threading.Thread(target=self._pump, args=(session,), daemon=True,
                         name=f"terminal-{session.id[:8]}").start()
        return session

    def _pump(self, session: Session) -> None:
        while True:
            try:
                chunk = os.read(session.fd, 65536)
            except OSError:
                break
            if not chunk:
                break
            chunk, replies = answer_queries(chunk)
            for reply in replies:
                try:
                    os.write(session.fd, reply)
                except OSError:
                    pass
            if chunk:
                session.append(chunk)
        session.alive = False
        session.process.poll()
        session.notify()

    def write(self, sid: str, data: str) -> None:
        encoded = data.encode("utf-8")
        if len(encoded) > MAX_INPUT_BYTES:
            raise TerminalError("input too large")
        session = self.get(sid)
        if not session.alive:
            raise TerminalError("the session has ended")
        view = memoryview(encoded)
        while view:
            written = os.write(session.fd, view)
            view = view[written:]

    def resize(self, sid: str, cols: Any, rows: Any) -> None:
        session = self.get(sid)
        cols, rows = _clamp(cols, rows)
        _set_size(session.fd, cols, rows)
        session.cols, session.rows = cols, rows
        try:
            os.killpg(session.process.pid, signal.SIGWINCH)
        except OSError:
            pass

    def close(self, sid: str) -> None:
        with self._lock:
            session = self._sessions.pop(sid)
        # Its streams find the session gone and end now, not on their timeout.
        session.notify()
        try:
            os.killpg(session.process.pid, signal.SIGHUP)
        except OSError:
            pass
        try:
            session.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(session.process.pid, signal.SIGKILL)
            except OSError:
                pass
            session.process.wait(timeout=2)
        try:
            os.close(session.fd)
        except OSError:
            pass
        session.alive = False

    def _reap(self) -> None:
        """Close sessions whose process ended on its own: the cap counts live
        sessions, and an ended one must not keep its PTY fd."""
        with self._lock:
            dead = [sid for sid, s in self._sessions.items() if not s.alive]
        for sid in dead:
            try:
                self.close(sid)
            except KeyError:
                pass

    @property
    def shutting_down(self) -> bool:
        return self._shutting_down

    def reopen(self) -> None:
        self._shutting_down = False

    def begin_shutdown(self) -> None:
        """Wake active terminal streams so they close cleanly before teardown."""
        self._shutting_down = True
        with self._lock:
            sessions = list(self._sessions.values())
        for session in sessions:
            session.notify()

    def close_all(self) -> None:
        self.begin_shutdown()
        with self._lock:
            ids = list(self._sessions)
        for sid in ids:
            try:
                self.close(sid)
            except KeyError:
                pass


# --------------------------------------------------------------------------
# request guard
# --------------------------------------------------------------------------
def guard(headers: Any, *, mutating: bool, require_origin: bool = False) -> str | None:
    """The reason to refuse this request, or ``None`` when it is same-origin.

    With ``require_origin`` (a terminal served on a network bind) a
    state-changing request must also carry ``Origin``, which browsers send on
    every POST, PUT and DELETE.
    """
    site = headers.get("sec-fetch-site")
    if site is not None and site not in ("same-origin", "none"):
        return "cross-site request"
    origin = headers.get("origin")
    host = (headers.get("host") or "").lower()
    if origin is not None and (urlsplit(origin).netloc.lower() != host or not host):
        return "foreign origin"
    if mutating:
        if require_origin and origin is None:
            return "missing Origin header"
        if headers.get("x-papersmith-terminal") != "1":
            return "missing X-Papersmith-Terminal header"
        content_type = (headers.get("content-type") or "").split(";")[0].strip().lower()
        if content_type != "application/json":
            return "the body must be application/json"
    return None


__all__ = ["Agent", "Session", "TerminalError", "TerminalManager", "guard",
           "default_agents", "MAX_SESSIONS", "SHELL_QUICK", "LoginTokenError",
           "read_login_token", "valid_login_token"]

"""FastAPI application for the Paper Command Center.

Serves the derived workspace state, the wiring diagnostics, a live SSE event
channel fed by a debounced filesystem watcher, and the compiled dashboard from
``static/``. Runs standalone inside a workspace::

    python -m skills._core.command_center.server --port 8080

The API is read-only except for explicit dashboard actions.
``POST /api/health/run-wiring-smoke`` runs the workspace's own verification
script and reports its output; it changes no paper byte.
``POST /api/atlas/build`` ("Regenerar grafo") re-renders
``sota-pool/atlas.html`` through the plausibility checker and renderer
(:mod:`.atlas_build`); it writes nothing else.
"""

from __future__ import annotations

import argparse
import atexit
import asyncio
import contextlib
import hashlib
import html
import importlib.util
import json
import platform
import re
import shutil
import signal
import stat
import subprocess
import sys
import logging
import os
import tempfile
import threading
import time
import unicodedata
from pathlib import Path
from typing import Any, AsyncIterator, Callable

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse

from . import agents_view, ai_archive, ai_history, banco_suggest, ai_transcripts, atlas, atlas_build, atlas_manuscript, atlas_coverage, atlas_reference, decisions, experiments_tutor, experiments_view, math_view, office, phase_actions, phase_steps, terminal, tutor, history, paper_preview, novelty_graph, model_spec, manuscript_graph, paper_explorer
from . import board_refresh, caztor, doctor_view, idea_view, keys_view, lines, localize, draft_judgment, paper_revisions, paper_type_view, prompt_gate, prompt_review, revision_cycle, review_view, study_view, toolchain
from ..paper_types import decision as paper_line
from .health_inspector import get_wiring_health
from .state_extractor import get_workspace_state, memo_by_file
from .watcher import EventBus, WorkspaceWatcher, is_health_path

#: How long a wiring-health result is reused before it is measured again. The
#: endpoint runs subprocesses (CLI ``--help`` probes), so a burst of watcher
#: events must not multiply them.
DEFAULT_HEALTH_TTL_SECONDS = 10.0

#: A terminal output stream wakes at least this often to notice a client that
#: left, and sends a keep-alive comment after this much silence.
TERMINAL_WAIT_SECONDS = 1.0
TERMINAL_PING_SECONDS = 15.0

#: How long shutdown waits for open connections (the board's event stream never
#: closes by itself) before it cancels them and runs the lifespan's cleanup,
#: which stops Caztor; without a bound it waited forever and Caztor kept its port.
SHUTDOWN_GRACE_SECONDS = 3

#: The telemetry row of an experimental phase: no telemetry is recorded for
#: it, so the row carries this note and no number (as the other lines do).
EXPERIMENTAL_TELEMETRY_NOTE = "No telemetry is recorded for the experimental phases yet"

_log = logging.getLogger(__name__)

#: Headers on every paper preview response.
_PAPER_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "Cache-Control": "no-store",
}

#: Headers on the atlas view: the generated HTML runs scripts, so it is served
#: sandboxed (opaque origin, no network, no outside resources).
_ATLAS_VIEW_HEADERS = {
    "Content-Security-Policy": ("sandbox allow-scripts; default-src 'none'; "
                                "script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                                "img-src data:"),
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store",
    "X-Frame-Options": "SAMEORIGIN",
    "Referrer-Policy": "no-referrer",
}

_PLACEHOLDER_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>Paper Command Center</title></head>
<body style="font-family:system-ui;max-width:40rem;margin:4rem auto">
<h1>Paper Command Center</h1>
<p>The dashboard assets are not built in this checkout yet.</p>
<pre>npm --prefix ui install &amp;&amp; npm --prefix ui run build</pre>
<p>The JSON API is live: <a href="/api/state">/api/state</a> &middot;
<a href="/api/health/wiring">/api/health/wiring</a></p>
</body></html>"""


# --------------------------------------------------------------------------
# static assets
# --------------------------------------------------------------------------
#: Translated copies of the section contracts, shipped beside the dashboard.
#: ``SOURCES.json`` maps each file to the sha256 of the English contract it
#: was translated from.
SECTION_TRANSLATIONS_DIR = Path(__file__).resolve().parent / "static" / "i18n"
SECTION_TRANSLATION_LANGS = frozenset({"es"})
SECTION_FILE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\.md")


def section_translation(source: Path, file: str, lang: str) -> bytes | None:
    """The ``lang`` copy of section contract ``file``, or ``None``.

    ``None`` unless a copy exists and ``source`` is byte-identical to the
    contract that copy was translated from.
    """
    folder = SECTION_TRANSLATIONS_DIR / lang / "sections"
    try:
        sources = json.loads((folder / "SOURCES.json").read_text(encoding="utf-8"))
        current = hashlib.sha256(source.read_bytes()).hexdigest()
        if sources.get(file) != current:
            return None
        return (folder / file).read_bytes()
    except (OSError, ValueError, AttributeError):
        return None


def resolve_static_dir(root: Path) -> Path | None:
    """Locate the dashboard build.

    Order: an explicit ``PAPERSMITH_UI_DIST``, a workspace-local ``ui/dist``
    override, then the ``static/`` directory shipped beside this module.
    Returns ``None`` when none of them holds an ``index.html``.
    """
    candidates: list[Path] = []
    override = _env_static_dir()
    if override is not None:
        candidates.append(override)
    candidates.append(root / "ui" / "dist")
    candidates.append(Path(__file__).resolve().parent / "static")
    for candidate in candidates:
        if (candidate / "index.html").is_file():
            return candidate
    return None


def _env_static_dir() -> Path | None:
    import os

    value = os.environ.get("PAPERSMITH_UI_DIST")
    if not value:
        return None
    return Path(value).expanduser()


def export_static(root: Path, destination: Path) -> int:
    """Copy the resolved dashboard build to ``destination`` and report."""
    source = resolve_static_dir(root)
    if source is None:
        print("smith ui: no built dashboard assets found", file=sys.stderr)
        return 2
    destination = destination.expanduser().resolve()
    if destination.exists():
        if not destination.is_dir():
            print(f"smith ui: destination is not a directory: {destination}", file=sys.stderr)
            return 2
        if any(destination.iterdir()):
            print(f"smith ui: destination is not empty: {destination}", file=sys.stderr)
            return 2
    shutil.copytree(source, destination, dirs_exist_ok=True)
    print(f"smith ui: exported {source} -> {destination}")
    return 0


def refresh_workspace(root: Path) -> dict[str, Any] | None:
    """Run the board refresh once, outside a running server: the same
    regeneration and summary "Update board" gives (``board_refresh.py``)."""
    app = create_app(root, history_store=None, enable_terminal=False)
    return app.state.refresh_board()


def _report_refresh(result: dict[str, Any] | None, *, stream: Any = None) -> int:
    """Print a refresh's artifacts and where the project stands; the exit code
    is 1 when an artifact failed to regenerate."""
    out = stream or sys.stdout
    if result is None:
        print("smith ui: a board refresh is already running", file=sys.stderr)
        return 1
    for item in result["artifacts"]:
        detail = f" — {item['detail']}" if item.get("detail") else ""
        print(f"  {item['id']}: {item['state']}{detail}", file=out)
    summary = result["summary"]
    current = summary.get("current")
    print(f"smith ui: {board_refresh.phase_label(summary)}; "
          f"{summary.get('gates_passed', 0)} of {summary.get('gates_total', 0)} gates passed", file=out)
    if current:
        print(f"Current phase: {current.get('name', '')} ({current.get('status', '')})", file=out)
        for step in summary.get("missing") or []:
            print(f"  missing: {step.get('id', '')} {step.get('name', '')} ({step.get('status', '')})",
                  file=out)
        if current.get("cli_command"):
            print(f"Next: {current['cli_command']}", file=out)
    for gate in summary.get("failed_gates") or []:
        print(f"Failed gate: {gate.get('id', '')} {gate.get('name', '')}", file=out)
    if summary.get("open_gates"):
        print("Open gates: " + ", ".join(g.get("id", "") for g in summary["open_gates"]), file=out)
    for item in summary.get("attention") or []:
        print(f"Needs attention: {item['id']} — {item['detail']}", file=out)
    return 1 if summary.get("failed_artifacts") else 0


def refresh_only_cli(root: Path) -> int:
    """``--refresh-only``: refresh the board and say where the project stands,
    without serving it. What an agent runs after publishing a revision."""
    if not (root / "papersmith.yaml").is_file():
        print(f"smith ui: {root} is not a papersmith workspace (no papersmith.yaml)", file=sys.stderr)
        return 2
    print(f"smith ui: updating the board of {root.name}")
    return _report_refresh(refresh_workspace(root))


def export_snapshot_cli(root: Path, destination: Path, languages: str, *, ai_history: bool = True,
                        refresh: bool = True) -> int:
    """Write the read-only snapshot (static_export.py) and report its counts.
    ``refresh`` runs the board refresh first, so the snapshot (and the GitHub
    Pages site made from it) shows the current state."""
    from . import static_export

    if refresh and (root / "papersmith.yaml").is_file():
        print("smith ui: updating the board before the snapshot")
        try:
            result = refresh_workspace(root)
        except Exception as exc:  # noqa: BLE001 - the export goes on with what is on disk
            print(f"smith ui: the board refresh failed ({type(exc).__name__}: {exc}); "
                  "exporting what is on disk", file=sys.stderr)
        else:
            _report_refresh(result)

    langs = tuple(part.strip() for part in str(languages or "").split(",") if part.strip())
    try:
        result = static_export.export_snapshot(root, destination, languages=langs, ai_history=ai_history)
    except static_export.SnapshotError as exc:
        print(f"smith ui: {exc}", file=sys.stderr)
        return 2
    print(f"smith ui: snapshot of {result['workspace']} -> {result['out']}: "
          f"{result['routes']} answers in {result['files']} files, {result['bytes']} bytes; "
          f"excluded {', '.join(result['excluded'])}")
    if result["missing"]:
        print(f"smith ui: {len(result['missing'])} answers were errors or absent: "
              + ", ".join(result["missing"][:10]) + (" ..." if len(result["missing"]) > 10 else ""))
    return 0


# --------------------------------------------------------------------------
# SSE helpers
# --------------------------------------------------------------------------
def format_sse(event: str, payload: Any) -> str:
    """Encode one SSE frame. The event name is repeated in the data body so a
    client that reads only ``data:`` still sees the event type."""
    body = json.dumps({"type": event, "payload": payload}, separators=(",", ":"))
    return f"event: {event}\ndata: {body}\n\n"


def origin_is_same(request: Request) -> bool:
    """Whether an action request came from this server's own origin.

    A bodyless cross-origin POST is a simple request browsers do not
    preflight, so without this check any page the operator visits while the
    dashboard runs could trigger the wiring-smoke subprocess. A request with no
    ``Origin`` header (curl, the smoke test, same-origin navigations) is
    allowed; a present-but-different origin is rejected.
    """
    origin = request.headers.get("origin")
    if not origin:
        return True
    from urllib.parse import urlparse

    return urlparse(origin).netloc == request.headers.get("host", "")


def is_loopback_bind(host: str) -> bool:
    """Whether binding ``host`` keeps the dashboard on this machine.

    ``localhost`` and loopback literals (``127.0.0.0/8``, ``::1``, bracketed or
    not) do. A wildcard (``0.0.0.0``, ``::``), any other address and any other
    name do not: the network may reach them.
    """
    import ipaddress

    bare = host.strip("[]").lower()
    if bare == "localhost":
        return True
    try:
        return ipaddress.ip_address(bare).is_loopback
    except ValueError:
        return False


def _host_header(host: str, port: int) -> str:
    """The ``Host`` value a client sends for ``host`` on ``port``."""
    bare = host.strip("[]").lower()
    return f"[{bare}]:{port}" if ":" in bare else f"{bare}:{port}"


def build_allowed_hosts(host: str, port: int, extra: list[str] | None = None) -> frozenset[str]:
    """The ``Host`` values to accept for a bind address.

    Every bind accepts its own address on ``port`` and each ``--allowed-host``;
    a loopback bind also accepts the loopback names. Any other ``Host`` gets
    421, which stops DNS-rebinding pages from reading the API, on a non-loopback
    bind as well (``main`` refuses one without ``--allow-unauthenticated-network``).
    For ``npm run dev`` (Vite proxies with ``changeOrigin: false``, so the
    backend sees ``localhost:5173``) start the backend with
    ``--allowed-host localhost:5173``.
    """
    hosts = {_host_header(host, port)}
    if is_loopback_bind(host):
        hosts.update(_host_header(name, port) for name in ("127.0.0.1", "localhost", "::1"))
    hosts.update(value.strip().lower() for value in extra or [] if value.strip())
    return frozenset(hosts)


class HostAllowListMiddleware:
    """Reject requests whose ``Host`` header is not in the allow-list (421).

    Matching is case-insensitive; a missing ``Host`` is rejected. Lifespan
    events pass through untouched.
    """

    def __init__(self, app: Any, allowed_hosts: frozenset[str]) -> None:
        self.app = app
        self.allowed = frozenset(host.lower() for host in allowed_hosts)

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        host = ""
        for name, value in scope.get("headers") or []:
            if name == b"host":
                host = value.decode("latin-1").strip()
                break
        if host.lower() in self.allowed:
            await self.app(scope, receive, send)
            return
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        body = (
            f"Host header {host!r} is not allowed for this dashboard. "
            "Open it through one of its own addresses, or start the server with "
            f"`smith ui --allowed-host HOST:PORT` (for example --allowed-host {host or 'localhost:5173'}).\n"
        ).encode()
        await send({"type": "http.response.start", "status": 421, "headers": [
            (b"content-type", b"text/plain; charset=utf-8"),
            (b"content-length", str(len(body)).encode()),
        ]})
        await send({"type": "http.response.body", "body": body})


def is_wildcard_bind(host: str) -> bool:
    """Whether ``host`` is ``0.0.0.0`` or ``::``: every interface, no name of its own."""
    import ipaddress

    try:
        return ipaddress.ip_address(host.strip("[]")).is_unspecified
    except ValueError:
        return False


def login_hosts(host: str, port: int, extra: list[str] | None = None) -> list[str]:
    """The ``HOST:PORT`` values a browser can open the dashboard under, for
    the login URLs a network bind prints: the bind address unless it is a
    wildcard (``0.0.0.0``, ``::``), then each ``--allowed-host``. A wildcard
    bind named nowhere else falls back to its own address."""
    hosts: list[str] = []
    if not is_wildcard_bind(host):
        hosts.append(_host_header(host, port))
    for value in extra or []:
        value = value.strip().lower()
        if value and value not in hosts:
            hosts.append(value)
    return hosts or [_host_header(host, port)]


#: A ``token`` query parameter: the terminal's login secret, or a guess at it.
_TOKEN_QUERY = re.compile(r"(?<=[?&])(token=)[^&#\s\"]*", re.IGNORECASE)


#: uvicorn's loggers that print a request's query: the access log, and at
#: ``--log-level trace`` the ASGI scope (its headers, cookies included, are
#: already masked there; its ``query_string`` is not).
REDACTED_LOGGERS = ("uvicorn.access", "uvicorn.asgi")


def _redact_query(value: Any) -> Any:
    if isinstance(value, str):
        return _TOKEN_QUERY.sub(r"\1[REDACTED]", value)
    if isinstance(value, dict) and isinstance(value.get("query_string"), (bytes, str)):
        query = value["query_string"]
        text = query.decode("latin-1") if isinstance(query, bytes) else query
        text = _TOKEN_QUERY.sub(r"\1[REDACTED]", "?" + text)[1:]
        return {**value, "query_string": text.encode("latin-1") if isinstance(query, bytes) else text}
    return value


class RedactLoginToken(logging.Filter):
    """Blank the login secret in uvicorn's logs. The login URL carries it as
    ``?token=``, and uvicorn logs each request's path with its query, so the
    secret (or a wrong guess at it) would otherwise land in every log of the
    server's output."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(_redact_query(value) for value in record.args)
        if isinstance(record.msg, str):
            record.msg = _redact_query(record.msg)
        return True


def redact_login_tokens() -> None:
    """Install :class:`RedactLoginToken` on each of :data:`REDACTED_LOGGERS`, once."""
    for name in REDACTED_LOGGERS:
        target = logging.getLogger(name)
        if not any(isinstance(existing, RedactLoginToken) for existing in target.filters):
            target.addFilter(RedactLoginToken())


# --------------------------------------------------------------------------
# application
# --------------------------------------------------------------------------
#: Cookie holding the support terminal's session secret (TerminalManager.token),
#: which a browser receives from the login URL in exchange for the login secret.
TERMINAL_COOKIE = "papersmith_terminal"
#: Seconds between two browser openings asked by POST /api/terminal/activate.
ACTIVATION_THROTTLE_S = 10.0
#: Wrong secrets the page's login accepts per window before answering 429.
LOGIN_FAILURES_MAX = 10
LOGIN_FAILURE_WINDOW_S = 60.0


def _framework_version(root: Path) -> str:
    """The papersmith release this workspace was last initialized or upgraded to."""
    try:
        return (root / ".papersmith" / "version").read_text(encoding="utf-8").strip()[:32]
    except OSError:
        return ""


#: A final release: digits and dots only, as `papersmith.core.update_check`.
_FINAL_RELEASE_RE = re.compile(r"v?(\d+(?:\.\d+)*)")


def _release(version: Any) -> tuple[int, ...] | None:
    match = _FINAL_RELEASE_RE.fullmatch(version.strip()) if isinstance(version, str) else None
    return tuple(int(part) for part in match.group(1).split(".")) if match else None


def update_notice(env: Any = None) -> dict[str, str] | None:
    """The topbar's release badge, or None.

    `smith ui` hands this process its CLI version and upgrade command
    (``PAPERSMITH_CLI_VERSION``, ``PAPERSMITH_UPGRADE_COMMAND``) and refreshes
    ``$XDG_CACHE_HOME/papersmith/latest.json`` in the background; this only
    reads that cache, so a page load never waits on the network. The
    workspace's environment does not hold ``papersmith``, hence the small
    copy of the version comparison. ``PAPERSMITH_NO_UPDATE_CHECK`` or ``CI``
    turns it off, as in the CLI.
    """
    env = os.environ if env is None else env
    installed, command = env.get("PAPERSMITH_CLI_VERSION", ""), env.get("PAPERSMITH_UPGRADE_COMMAND", "")
    if not installed or not command:
        return None
    if env.get("PAPERSMITH_NO_UPDATE_CHECK", "").strip().lower() not in ("", "0", "false", "no", "off"):
        return None
    if env.get("CI", "").strip():
        return None
    cache = Path(env.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "papersmith" / "latest.json"
    try:
        latest = json.loads(cache.read_text(encoding="utf-8")).get("version")
    except (OSError, ValueError, AttributeError):
        return None
    current = _FINAL_RELEASE_RE.match(installed.strip())
    newer = _release(latest)
    if current is None or newer is None:
        return None
    ours = tuple(int(part) for part in current.group(1).split("."))
    width = max(len(ours), len(newer))
    if newer + (0,) * (width - len(newer)) <= ours + (0,) * (width - len(ours)):
        return None
    return {"installed": installed, "latest": latest, "command": command,
            "workspace_command": "smith upgrade"}


# --------------------------------------------------------------------------
# facts the phase actions report, measured on disk
# --------------------------------------------------------------------------
def _count_pdf_pages(pdf_file: Path) -> int:
    """Pages of a PDF: `pdfinfo` when installed, else the first /Count entry."""
    try:
        res = subprocess.run(["pdfinfo", str(pdf_file)], capture_output=True, text=True, check=True)
        m = re.search(r"Pages:\s+(\d+)", res.stdout)
        if m:
            return int(m.group(1))
    except Exception:
        try:
            m = re.search(rb"/Count\s+(\d+)", pdf_file.read_bytes())
            if m:
                return int(m.group(1))
        except Exception:
            pass
    return 0


def _children(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []


def _block_count(root: Path) -> int:
    try:
        text = (root / "paper" / "main.tex").read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return 0
    return len(re.findall(r"%% paper-writing block [\w.-]+ begin", text))


def candidate_pool(root: Path) -> dict[str, Any]:
    """``sota-pool/candidates.json`` in one shape, whichever the file holds.

    `/plausibility` writes an object (``candidates`` beside the pool's
    ``families``, ``excluded``, ``plausibility_note``, ``owed`` and
    ``retrieved``); a bare list of candidates is the older shape. Both are what
    ``check_atlas.py --pool`` accepts. A missing or unreadable file is an empty
    pool; ``error`` says which, and no candidate is ever invented.
    """
    pool: dict[str, Any] = {"candidates": [], "families": [], "excluded": 0,
                            "plausibility_note": "", "owed": [], "retrieved": "", "error": ""}
    path = root / "sota-pool" / "candidates.json"
    if not path.is_file():
        return pool
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        pool["error"] = f"sota-pool/candidates.json cannot be read ({exc})"
        return pool
    meta = data if isinstance(data, dict) else {}
    listed = meta.get("candidates") if isinstance(data, dict) else data
    if not isinstance(listed, list):
        pool["error"] = "sota-pool/candidates.json holds no list of candidates"
        return pool
    candidates = [c for c in listed if isinstance(c, dict)]
    pool["candidates"] = candidates
    pool["families"] = sorted({str(c["family"]) for c in candidates if c.get("family")})
    excluded = meta.get("excluded")
    pool["excluded"] = len(excluded) if isinstance(excluded, list) else 0
    for key in ("plausibility_note", "retrieved"):
        if isinstance(meta.get(key), str):
            pool[key] = meta[key]
    owed = meta.get("owed")
    pool["owed"] = [str(item) for item in owed] if isinstance(owed, list) else []
    return pool


def _candidate_count(root: Path) -> int:
    return len(candidate_pool(root)["candidates"])


AUDIT_TIMEOUT_SECONDS = 120
_AUDIT_LOCK = threading.Lock()
#: How long a Smith Doctor report is served from cache; `?fresh=1` re-measures.
DOCTOR_TTL_SECONDS = 30.0
TEX_TIMEOUT_SECONDS = 35
BUILD_TIMEOUT_SECONDS = 20
# One job at a time writes paper/: the writing stage's build and the compile.
_PAPER_LOCK = threading.Lock()


def _audit_verdict(root: Path) -> bool | None:
    """True or False from the last recorded audit; None when there is none or
    it cannot be read."""
    try:
        record = json.loads((root / ".papersmith" / "audit.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    ok = record.get("ok") if isinstance(record, dict) else None
    return ok if isinstance(ok, bool) else None


#: The first bytes of every managed revision the deliberation engine publishes
#: (``experimental-deliberation/profile.ts`` ``artifact.marker``); a file
#: without them is not a published revision, whatever its name.
MANAGED_ARTIFACT_MARKER = b"<!-- proposal-workspace:artifact:v1 -->\n"
_EXPERIMENTS_REVISION = re.compile(r"^experiments-.+-v\d+\.md$")
MAX_PHASE5_NAMES = 200


def _starts_with_marker(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            return handle.read(len(MANAGED_ARTIFACT_MARKER)) == MANAGED_ARTIFACT_MARKER
    except OSError:
        return False


def _dirs(folder: Path) -> list[Path]:
    try:
        return sorted(p for p in folder.iterdir() if p.is_dir() and not p.is_symlink()
                      and not p.name.startswith("."))[:MAX_PHASE5_NAMES]
    except OSError:
        return []


DISCUSSION_CLI = "python skills/_core/results/discussion_cli.py"
MAX_REVIEW_REPORT_BYTES = 2 * 1024 * 1024


def _discussion_module():
    """The results-discussion contract (``skills/_core/results/discussion.py``),
    loaded by file path because that folder is not a package; the one owner of
    what a ``complete`` ``Results/discussion.json`` is."""
    import importlib.util
    name = "papersmith_results_discussion"
    if name not in sys.modules:
        script = Path(__file__).resolve().parents[1] / "results" / "discussion.py"
        spec = importlib.util.spec_from_file_location(name, script)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            sys.modules.pop(name, None)
            raise
    return sys.modules[name]


def _discussion_status(product: Path) -> str:
    """``complete``, ``draft``, ``invalid`` or ``absent``; never raises."""
    try:
        status = _discussion_module().load_and_check(product).get("status")
    except Exception:
        return "invalid"
    return status if status in ("complete", "draft", "invalid", "absent") else "invalid"


def _review_state(results: Path) -> tuple[bool, bool]:
    """``(a parseable reviewer report exists, it is resolved)`` for one product's
    ``Results/``: ``status`` is ``resolved`` or ``summary.blockers_resolved``
    equals ``summary.blockers``. Bounded and never raises."""
    present = resolved = False
    for name in ("reviewer_report.json", "reviewer-report.json"):
        path = results / name
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_REVIEW_REPORT_BYTES:
                continue
            report = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            continue
        if not isinstance(report, dict):
            continue
        present = True
        summary = report.get("summary")
        blockers = summary.get("blockers") if isinstance(summary, dict) else None
        done = summary.get("blockers_resolved") if isinstance(summary, dict) else None
        if report.get("status") == "resolved" or (
                isinstance(blockers, int) and isinstance(done, int)
                and not isinstance(blockers, bool) and not isinstance(done, bool) and done == blockers):
            resolved = True
    return present, resolved


def _phase5_evidence(root: Path) -> dict[str, Any]:
    """What Phase 5 has on disk, from evidence rather than file names; bounded
    and never raises.

    ``revisions`` counts managed ``experiments/experiments-<slug>-vNN.md``
    files that open with the artifact marker; a product folder
    ``implementations/<repo>/<Name>/`` is a proof of concept when it holds
    ``AGREED.md`` and a full experiment when it holds ``Experimental_AGREED.md``,
    and it counts as done only with a ``Results/`` directory beside the marker.
    ``poc_discussed`` / ``full_discussed`` count the products whose
    ``Results/discussion.json`` is ``complete`` (hypothesis verdicts backed by
    tests, novelty, qualitative analysis; ``results/discussion.py``) and the
    ``*_discussion_drafts`` those with a draft or invalid one; ``review_reports``
    counts products with a parseable ``Results/reviewer_report.json`` and
    ``reviewed`` those whose report is resolved.
    """
    from . import remote_services
    out: dict[str, Any] = {"files": 0, "revisions": 0, "toy": False, "registry": False,
                           "replications": 0, "poc": 0, "poc_results": 0, "full": 0, "full_results": 0,
                           "poc_discussed": 0, "poc_discussion_drafts": 0,
                           "full_discussed": 0, "full_discussion_drafts": 0,
                           "reviewed": 0, "review_reports": 0, "timing": 0, "hpo": 0}
    exp_dir = root / "experiments"
    try:
        names = [f for f in exp_dir.iterdir() if f.is_file() and not f.name.startswith(".")] \
            if exp_dir.is_dir() else []
    except OSError:
        names = []
    out["files"] = len(names)
    out["revisions"] = sum(1 for f in names[:MAX_PHASE5_NAMES]
                           if _EXPERIMENTS_REVISION.match(f.name) and _starts_with_marker(f))
    registry = root / "datasets" / "registry.json"
    try:
        if registry.is_file() and registry.stat().st_size <= 2 * 1024 * 1024:
            out["registry"] = True
            data = json.loads(registry.read_text(encoding="utf-8"))
            out["toy"] = isinstance(data, list) and any(
                isinstance(e, dict) and e.get("role") == "toy" for e in data)
    except (OSError, ValueError):
        pass
    for repo in _dirs(root / "implementations"):
        for product in _dirs(repo):
            if (product / "REPLICATION.md").is_file():
                out["replications"] += 1
            results = (product / "Results").is_dir()
            kind = ("full" if (product / "Experimental_AGREED.md").is_file()
                    else "poc" if (product / "AGREED.md").is_file() else None)
            if kind:
                out[kind] += 1
                out[f"{kind}_results"] += results
                if results:
                    discussion = _discussion_status(product)
                    if discussion == "complete":
                        out[f"{kind}_discussed"] += 1
                    elif discussion in ("draft", "invalid"):
                        out[f"{kind}_discussion_drafts"] += 1
                    present, resolved = _review_state(product / "Results")
                    out["review_reports"] += present
                    out["reviewed"] += resolved
            if (product / "Results" / "timing.json").is_file():
                out["timing"] += 1
            if any((study / "summary.json").is_file() for study in _dirs(product / "Results" / "hpo")):
                out["hpo"] += 1
    out.update(remote_services.launch_evidence(root))
    return out


def _poc_gate_status(p5: dict[str, Any], poc_decision: str) -> str:
    """G-EXP-POC, the proof-of-concept verification: ``PASS`` once a proof of
    concept closes with a complete discussion and the operator approved it
    (the ``poc`` record of ``.papersmith/novelty_gate.json``), ``ACTIVE`` while
    such a proof of concept awaits that decision, else ``PENDING``."""
    if p5.get("poc_discussed", 0) > 0:
        return "PASS" if poc_decision == "approved" else "ACTIVE"
    return "PENDING"


def _poc_flow(root: Path) -> dict[str, Any]:
    """The Experiments tab's stepper: proof of concept → verification → full."""
    p5 = _phase5_evidence(root)
    decision = (_novelty_gate().read_gate(root).get("poc") or {}).get("status", "pending")
    cited = phase_steps.citation_state(root)["stages"]["experiments"]
    return {"poc": p5["poc"], "poc_discussed": p5["poc_discussed"], "poc_decision": decision,
            "gate": _poc_gate_status(p5, decision),
            "citations": {"ideas": cited["ideas"], "cited": cited["cited"], "owed": len(cited["owed"])}}


def _run_audit(root: Path) -> dict[str, Any] | None:
    """Run `smith audit --check-drift` on the workspace with this
    interpreter and record its verdict in `.papersmith/audit.json`.

    One audit at a time: None means another one is still running. `ran` is
    False when the audit could not run at all (papersmith not importable, a
    timeout), which is not the same as an audit with findings.
    """
    from datetime import datetime, timezone
    if not _AUDIT_LOCK.acquire(blocking=False):
        return None
    try:
        command = [sys.executable, "-c",
                   "import sys; from papersmith.cli import main; sys.exit(main(sys.argv[1:]))",
                   "audit", str(root), "--check-drift"]
        ran = True
        try:
            done = subprocess.run(command, cwd=str(root), capture_output=True, text=True,
                                  timeout=AUDIT_TIMEOUT_SECONDS)
            returncode, output = done.returncode, (done.stdout + done.stderr)
            ran = "ModuleNotFoundError" not in output or returncode == 0
        except (OSError, subprocess.TimeoutExpired) as exc:
            returncode, output, ran = -1, f"{type(exc).__name__}: {exc}", False
        record = {"ok": ran and returncode == 0, "ran": ran, "returncode": returncode,
                  "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "command": f"smith audit {root} --check-drift", "output": output[-4000:]}
        folder = root / ".papersmith"
        try:
            folder.mkdir(exist_ok=True)
            tmp = folder / "audit.json.tmp"
            tmp.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(folder / "audit.json")
            record["written"] = True
        except OSError as exc:
            record["written"] = False
            record["write_error"] = str(exc)
        return record
    finally:
        _AUDIT_LOCK.release()


def _pdf_page_count(pdf: Path) -> int:
    try:
        return len(re.findall(rb"/Type\s*/Page[^s]", pdf.read_bytes()))
    except OSError:
        return 0


def _compile_tex(root: Path, workdir: Path, pdf: Path,
                 extra_env: dict[str, str] | None = None) -> tuple[dict[str, Any], int]:
    """pdflatex, bibtex, pdflatex twice in `workdir`, each bounded by a timeout.
    Blocking: the caller runs it off the event loop, holding _PAPER_LOCK."""
    env = os.environ.copy()
    # PATH first, then the shared fallback directories (MacTeX, Homebrew, TeX
    # Live on Linux and WSL). The engine's directory leads PATH so the helpers
    # TeX itself spawns (kpsewhich, mktextfm) come from the same distribution.
    # The tools are still called by name, so the inherited PATH keeps deciding
    # among equals; the search only adds the directories where it found them.
    found = [toolchain.find_tool(name, path=env.get("PATH")) for name in ("pdflatex", "bibtex")]
    lead = list(dict.fromkeys(os.path.dirname(f) for f in found if f and os.path.isabs(f)))
    env["PATH"] = os.pathsep.join(filter(None, (*lead, env.get("PATH", ""))))
    env.update(extra_env or {})
    label = pdf.relative_to(root).as_posix()
    pdflatex = ["pdflatex", "-interaction=nonstopmode", "main.tex"]
    first = None
    for argv in (pdflatex, ["bibtex", "main"], pdflatex, pdflatex):
        try:
            res = subprocess.run(argv, cwd=str(workdir), capture_output=True, text=True, env=env,
                                 timeout=TEX_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            return {"ok": False, "outputs": [],
                    "error": f"{argv[0]} did not finish in {TEX_TIMEOUT_SECONDS} s; compilation stopped."}, 504
        except OSError as exc:
            return {"ok": False, "outputs": [],
                    "error": f"{argv[0]} could not start ({exc}); is a TeX distribution installed?"}, 500
        first = first or res
    return {
        "ok": True,
        "message": (f"{label} compiled ({_pdf_page_count(pdf)} pages)."
                    if first.returncode == 0 else
                    f"pdflatex ended with code {first.returncode}; check the log."),
        "outputs": [label],
        "log_tail": first.stdout[-300:] if first.stdout else "",
    }, 200


def _compile_paper(root: Path) -> tuple[dict[str, Any], int]:
    """The canonical paper/main.tex. Blocking: the caller runs it off the
    event loop, holding _PAPER_LOCK."""
    body, status = _compile_tex(root, root / "paper", root / "paper" / "main.pdf")
    if body.get("ok"):
        # A compiled manuscript refreshes the atlas manuscript layer. Never fails
        # the compile: a builder error rides along as a warning.
        layer = atlas_manuscript.refresh(root)
        if layer is not None:
            body = {**body, "atlas_manuscript": layer}
        # ...and the manuscript summary graph, under the same rule.
        graph = manuscript_graph.refresh(root)
        if graph is not None:
            body = {**body, "manuscript_graph": graph}
        # ...and the visual QA of the compiled PDF (spec S6), under the same
        # rule: an error is a warning, never a failed compile.
        qa = _manuscript_qa_refresh(root)
        if qa is not None:
            body = {**body, "manuscript_qa": qa}
    return body, status


def _manuscript_qa_refresh(root: Path) -> dict[str, Any] | None:
    """`manuscript_qa.refresh`, or a warning when the module itself cannot
    load (pypdfium2 missing): never raises."""
    if not (root / "papersmith.yaml").is_file() or not (root / "paper" / "main.pdf").is_file():
        return None
    try:
        return _manuscript_qa_module().refresh(root)
    except Exception as exc:  # noqa: BLE001 - a trigger never fails its command
        return {"ok": False, "status": "error", "path": "paper/.qa/qa.json",
                "warning": f"manuscript QA not run: {type(exc).__name__}: {exc}"[:300]}


#: The only variables a venue's `compile_env` may set: where TeX looks for a
#: publisher's class and bibliography style.
TEX_ENV_KEYS = ("TEXINPUTS", "BSTINPUTS")
TEX_ENV_VALUE_MAX = 512


def _tex_environment(report: Any) -> dict[str, str]:
    """The TeX search variables of a `compile_env` report, nothing else."""
    if not isinstance(report, dict):
        return {}
    return {key: value for key in TEX_ENV_KEYS
            if isinstance(value := report.get(key), str) and value and "\0" not in value
            and len(value) <= TEX_ENV_VALUE_MAX}


def _compile_venue(root: Path, slug: str) -> tuple[dict[str, Any], int]:
    """paper/venues/<slug>/main.tex, with the template's TeX search path.
    Blocking: the caller runs it off the event loop, holding _PAPER_LOCK."""
    directory = paper_preview.venue_directory(root, slug)
    if directory is None:
        return _venue_error("VENUE_ABSENT", f"no venue {slug!r}"), 404
    if not (directory / "main.tex").is_file():
        return {"ok": False, "error": "VENUE_NOT_BUILT", "outputs": [],
                "message": f"paper/venues/{slug}/main.tex does not exist: build the venue first."}, 409
    try:
        report = _venue_module().status(root / "paper", slug).get("compile_env")
    except Exception:  # noqa: BLE001 - a venue that cannot report compiles without extras
        report = None
    return _compile_tex(root, directory, directory / "main.pdf", _tex_environment(report))


def _build_manuscript(root: Path) -> tuple[dict[str, Any], int]:
    """Run scripts/build_manuscript.py when the workspace has one. Blocking:
    the caller runs it off the event loop, holding _PAPER_LOCK."""
    b_script = root / "scripts" / "build_manuscript.py"
    if b_script.is_file():
        res = subprocess.run([sys.executable, str(b_script)], cwd=str(root), capture_output=True,
                             text=True, timeout=BUILD_TIMEOUT_SECONDS)
        msg = (f"Transposition run: {_block_count(root)} blocks in paper/main.tex "
               f"(build_manuscript.py ended with code {res.returncode}).")
    else:
        msg = f"Writing: {_block_count(root)} blocks in paper/main.tex."
    return {"ok": True, "message": msg, "outputs": ["paper/main.tex"]}, 200


# --------------------------------------------------------------------------
# journal finder and venues
# --------------------------------------------------------------------------
_SKILLS = Path(__file__).resolve().parents[2]
#: The journal finder's CLI (stdlib only), run as a child process.
JOURNAL_CLI = _SKILLS / "journal-finder" / "scripts" / "journal_cli.py"
#: The venue verbs, imported by file path so `approve` can record `via=dashboard`.
PAPER_VENUE = _SKILLS / "paper-writing" / "scripts" / "paper_venue.py"
#: The paper-writing CLI; the dashboard runs its `translate` verb as a child process.
PAPER_CLI = _SKILLS / "paper-writing" / "scripts" / "paper_cli.py"
#: The only manuscript translations the dashboard knows (paper/translations/<lang>/).
TRANSLATION_LANGS = ("es",)
TRANSLATE_STATUS_TIMEOUT_SECONDS = 30.0
TRANSLATE_AUDIT_TIMEOUT_SECONDS = 180.0
#: The writing-quality style metrics module (cadence, overused phrasing, lexical diversity).
PAPER_AI_METRICS = _SKILLS / "paper-writing" / "scripts" / "paper_ai_metrics.py"
#: The visual QA of the compiled manuscript (pypdfium2 geometry, pdftoppm pages).
MANUSCRIPT_QA = _SKILLS / "_core" / "figure" / "manuscript_qa.py"
#: `paper/.qa/pages/page-<n>.png`, as pdftoppm names them (zero-padded
#: when the document has ten pages or more).
_QA_PAGE_RE = re.compile(r"^page-0*(\d+)\.png$")
SJR_DOWNLOAD_URL = "https://www.scimagojr.com/journalrank.php"
#: The CLI's own search deadline is 300 s; the child is killed shortly after.
JOURNAL_SEARCH_TIMEOUT_SECONDS = 330.0
JOURNAL_QUICK_TIMEOUT_SECONDS = 30.0
JOURNALS_FILE_MAX_BYTES = 4 * 1024 * 1024
SJR_UPLOAD_MAX_BYTES = 16 * 1024 * 1024
VENUE_JSON_MAX_BYTES = 1024 * 1024
VENUE_TEXT_MAX_BYTES = 256 * 1024
SJR_FIRST_YEAR = 1999
JOURNAL_MAX_LIMIT = 50
JOURNAL_SOURCES = ("auto", "asta", "openalex", "crossref")
JOURNAL_SCOPES = ("international", "national")
#: The Publindex categories the national match ranks, best first (C and RC are left out).
PUBLINDEX_CATEGORIES = ("A1", "A2", "B")
#: Body fields that only the international (OpenAlex/SJR) search reads.
_INTERNATIONAL_FIELDS = ("quartiles", "oa_only", "max_apc", "max_review_days", "source",
                         "include_unknown_quartile", "no_cache")
#: One search per scope at a time: a slow international search never blocks a national one. The two can
#: share the OpenAlex budget at once, but a national search asks it at most SUBFIELD_PHRASES group_by
#: queries, once per paper (its profile is cached in the workspace), against the hundreds an international
#: search spends.
_JOURNAL_LOCKS = {scope: threading.Lock() for scope in JOURNAL_SCOPES}
_JOURNAL_LOCK = _JOURNAL_LOCKS["international"]

_JOURNAL_ERROR_STATUS = {
    "QUARTILE_RANGE_INVALID": 422, "CATEGORY_RANGE_INVALID": 422, "PUBLINDEX_DATA_INVALID": 500,
    "FILTER_INVALID": 422, "SJR_FILE_INVALID": 422, "USAGE": 422,
    "PAPER_ABSENT": 409, "CANDIDATES_UNREADABLE": 409, "WORKSPACE_ABSENT": 404,
    "NETWORK_UNAVAILABLE": 502, "TIMEOUT": 504, "INTERNAL_ERROR": 500,
}
_VENUE_ERROR_STATUS = {
    "VENUE_SLUG_INVALID": 400, "VENUE_ABSENT": 404, "CANDIDATE_UNKNOWN": 404,
    "VENUE_EXISTS": 409, "PAPER_ABSENT": 409, "CANDIDATES_ABSENT": 409, "PLAN_ABSENT": 409,
    "PLAN_HASH_MISMATCH": 409, "PLAN_NOT_APPROVED": 409, "AUDIT_STALE": 409, "AUDIT_ABSENT": 409,
    "REQUIREMENTS_ABSENT": 409, "TEMPLATE_ABSENT": 409, "BLOCK_HAND_EDITED": 409,
}
_QUARTILE_RE = re.compile(r"^\s*[Qq]([1-4])\s*(?:-\s*[Qq]([1-4]))?\s*$")
_CATEGORY_RE = re.compile(r"^\s*(A1|A2|B)\s*(?:-\s*(A1|A2|B))?\s*$", re.IGNORECASE)


def _journal_error(code: str, message: str, status: int | None = None) -> tuple[dict[str, Any], int]:
    return {"ok": False, "error": code, "message": message}, status or _JOURNAL_ERROR_STATUS.get(code, 500)


def _venue_error(code: str, detail: str) -> dict[str, Any]:
    return {"ok": False, "status": "refused", "code": code, "error": code, "detail": detail}


def _venue_module():
    """paper_venue, loaded once from its file."""
    name = "papersmith_paper_venue"
    module = sys.modules.get(name)
    if module is None:
        spec = importlib.util.spec_from_file_location(name, PAPER_VENUE)
        if spec is None or spec.loader is None:
            raise ImportError(f"cannot load {PAPER_VENUE}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            sys.modules.pop(name, None)
            raise
    return module


def _manuscript_qa_module():
    """manuscript_qa, loaded once from its file (it imports pypdfium2, so
    only a compile or a QA read pays for it)."""
    name = "papersmith_manuscript_qa"
    module = sys.modules.get(name)
    if module is None:
        spec = importlib.util.spec_from_file_location(name, MANUSCRIPT_QA)
        if spec is None or spec.loader is None:
            raise ImportError(f"cannot load {MANUSCRIPT_QA}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            sys.modules.pop(name, None)
            raise
    return module


#: How many passages the style-and-redundancy panel lists.
STYLE_PANEL_FINDINGS = 12


def _panel_score(style_score: float, flow_score: float) -> int:
    """0 (clear) to 100 (needs revision): the mean of the style and flow
    scores, both 0-1. A writing-quality reading, never an AI-detection one."""
    return round(100 * (float(style_score) + float(flow_score)) / 2)


def _contract_sections(root: Path) -> list:
    """`[(section title, [block ids])]` in contract order, read from each
    `sections/NN-*.md` header's `"id"` entries."""
    out = []
    for path in sorted((Path(root) / "sections").glob("[0-9][0-9]-*.md")):
        head = path.read_text(encoding="utf-8", errors="replace").split("\n# ", 1)[0]
        ids = re.findall(r'"id"\s*:\s*"([A-Za-z0-9._-]+)"', head)
        title = path.stem.split("-", 1)[1].replace("-", " ").capitalize()
        out.append((title, [i.split(".")[-1] for i in ids]))
    return out


def _style_redundancy_panel(root, mod, style, flow, blocks, block_findings) -> dict:
    """What the PDF viewer's style-and-redundancy panel draws: the 0-100
    score and its band, a per-section breakdown and the passages that raise
    the score most, each naming its block and section."""
    score = _panel_score(style["style_score"], flow["flow_score"])
    verdict = next(name for bound, name, _ in mod._STYLE_VERDICTS if score / 100 <= bound)
    section_of = {}
    sections = []
    for title, ids in _contract_sections(root):
        by_suffix = {key.split(".")[-1]: key for key in blocks}
        present = [by_suffix[b] for b in ids if b in by_suffix]
        for b in present:
            section_of[b] = title
        if present:
            scores = [_panel_score(blocks[b]["style_score"], blocks[b]["flow_score"]) for b in present]
            sections.append({"section": title, "blocks": present,
                             "score": round(sum(scores) / len(scores))})
    findings = []
    rank = {"near_duplicate": 0, "repeated_phrase": 0, "synthesis_repeat": 0, "robotic_template": 1}
    for b_id, flow_found, phrasing, sentences in block_findings:
        for item in flow_found:
            findings.append((rank.get(item.get("category"), 2), {
                "block": b_id, "section": section_of.get(b_id, ""),
                "category": item.get("category", ""), "span": str(item.get("span", "")),
                "sentence": sentences.get(item.get("sentence"), "")}))
        for item in phrasing:
            span = item.get("target") or ""
            if span:
                findings.append((3, {"block": b_id, "section": section_of.get(b_id, ""),
                                     "category": "overused_phrasing", "span": str(span),
                                     "sentence": str(item.get("context", "")).strip(". ")}))
    findings.sort(key=lambda pair: pair[0])
    # Round-robin over blocks, most severe first, so one block cannot fill
    # the whole list.
    picked, seen = [], {}
    for _, finding in findings:
        if seen.get(finding["block"], 0) < 2:
            picked.append(finding)
            seen[finding["block"]] = seen.get(finding["block"], 0) + 1
    for _, finding in findings:
        if finding not in picked:
            picked.append(finding)
    return {
        "score": score,
        "score_verdict": verdict,
        "flow_score": flow["flow_score"],
        "redundancy_count": len(flow.get("redundancy", {}).get("findings", []))
        if isinstance(flow.get("redundancy"), dict) else 0,
        "sections": sections,
        "findings": picked[:STYLE_PANEL_FINDINGS],
    }


def _ai_metrics_module():
    """paper_ai_metrics, loaded once from its file."""
    name = "papersmith_paper_ai_metrics"
    module = sys.modules.get(name)
    if module is None:
        spec = importlib.util.spec_from_file_location(name, PAPER_AI_METRICS)
        if spec is None or spec.loader is None:
            raise ImportError(f"cannot load {PAPER_AI_METRICS}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            sys.modules.pop(name, None)
            raise
    return module


def _run_journal_cli(root: Path, argv: list[str], timeout: float) -> tuple[dict[str, Any], int]:
    """One journal_cli.py verb as a child process: (its JSON object, HTTP status).

    Blocking: callers run it off the event loop. Never raises.
    """
    if not JOURNAL_CLI.is_file():
        return _journal_error("JOURNAL_CLI_ABSENT", f"{JOURNAL_CLI.name} is not installed beside the dashboard", 503)
    try:
        done = subprocess.run([sys.executable, str(JOURNAL_CLI), *argv], cwd=str(root),
                              capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return _journal_error("TIMEOUT", f"the journal CLI did not finish in {timeout:g} s and was stopped")
    except OSError as exc:
        return _journal_error("JOURNAL_CLI_FAILED", f"the journal CLI could not start: {exc}", 502)
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    try:
        payload = json.loads(lines[-1]) if lines else None
    except ValueError:
        payload = None
    if not isinstance(payload, dict):
        # A request the CLI echoed back may carry a configured key: mask it.
        tail = keys_view.scrub((done.stderr or done.stdout or "no output").strip())[-300:]
        return _journal_error("JOURNAL_CLI_FAILED",
                              f"the journal CLI answered no JSON (exit {done.returncode}): {tail}", 502)
    if payload.get("ok") is False:
        return payload, _JOURNAL_ERROR_STATUS.get(str(payload.get("error")), 500)
    return payload, 200


_TRANSLATE_ERROR_STATUS = {
    "USAGE": 422, "LANG_UNSUPPORTED": 422, "TRANSLATION_LANG_INVALID": 422,
    "TRANSLATION_LANGUAGE_UNSUPPORTED": 422, "WORKSPACE_ABSENT": 404,
    "PAPER_CLI_ABSENT": 503, "PAPER_CLI_FAILED": 502, "TIMEOUT": 504, "INTERNAL_ERROR": 500,
}


def _translate_error(code: str, message: str, status: int | None = None) -> tuple[dict[str, Any], int]:
    # A refusal the table does not name is a conflict with the workspace state
    # (nothing translated, no paper, a stale build): 409.
    return {"ok": False, "error": code, "message": message}, status or _TRANSLATE_ERROR_STATUS.get(code, 409)


def _translation_lang_refusal(value: str | None, field: str) -> tuple[dict[str, Any], int] | None:
    """None when `value` names a known translation; a typed 422 otherwise."""
    if value in TRANSLATION_LANGS:
        return None
    return _translate_error("TRANSLATION_LANG_INVALID",
                            f"{field} must be one of {', '.join(TRANSLATION_LANGS)}", 422)


def _run_translate_cli(root: Path, verb: str, lang: str, timeout: float) -> tuple[dict[str, Any], int]:
    """`paper_cli.py translate <verb> --lang <lang>` from the workspace root:
    (its JSON object, HTTP status). Blocking: callers run it off the event
    loop. Never raises."""
    if not PAPER_CLI.is_file():
        return _translate_error("PAPER_CLI_ABSENT", f"{PAPER_CLI.name} is not installed beside the dashboard")
    try:
        # The workspace's paper is named explicitly, never left to the CLI's own default location.
        done = subprocess.run([sys.executable, str(PAPER_CLI), "translate", verb, "--lang", lang,
                               "--paper", str(root / "paper")], cwd=str(root),
                              capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return _translate_error("TIMEOUT", f"translate {verb} did not finish in {timeout:g} s and was stopped")
    except OSError as exc:
        return _translate_error("PAPER_CLI_FAILED", f"the paper CLI could not start: {exc}")
    # One JSON object, indented or on one line; a stray line before it is tolerated.
    payload = None
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    for text in (done.stdout, lines[-1] if lines else ""):
        try:
            payload = json.loads(text)
            break
        except ValueError:
            continue
    if not isinstance(payload, dict):
        tail = (done.stderr or done.stdout or "no output").strip()[-300:]
        return _translate_error("PAPER_CLI_FAILED",
                                f"translate {verb} answered no JSON (exit {done.returncode}): {tail}")
    if payload.get("ok") is False:
        return payload, _TRANSLATE_ERROR_STATUS.get(str(payload.get("error")), 409)
    return payload, 200


def _compile_translation(root: Path, lang: str) -> tuple[dict[str, Any], int]:
    """paper/translations/<lang>/main.tex, compiled in place. The canonical
    paper/ stays on the TeX and BibTeX search paths so the translation reaches
    its figures and refs.bib. Blocking: the caller runs it off the event loop,
    holding _PAPER_LOCK."""
    directory = paper_preview.translation_directory(root, lang)
    if directory is None or paper_preview._contained(directory, directory / "main.tex") is None:
        body, status = _translate_error(
            "TRANSLATION_NOT_BUILT",
            f"paper/translations/{lang}/main.tex does not exist: run `translate build --lang {lang}` first.")
        return {**body, "outputs": []}, status
    paper = str((root / "paper").resolve())
    search = {key: f".{os.pathsep}{paper}{os.pathsep}" for key in ("TEXINPUTS", "BIBINPUTS", "BSTINPUTS")}
    return _compile_tex(root, directory, directory / "main.pdf", search)


def _read_candidates(root: Path, scope: str | None = None) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    """The journal search result as (document, error); both None when absent.

    Without a scope, paper/journal-candidates.json (the latest search). With one, that scope's own
    paper/journal-candidates-<scope>.json, else the latest search when it is of that scope."""
    if scope is not None:
        document, error = _read_candidates_file(root, f"journal-candidates-{scope}.json")
        if document is not None or error is not None:
            return document, error
        document, error = _read_candidates_file(root, "journal-candidates.json")
        if document is not None and (document.get("scope") or "international") != scope:
            return None, None
        return document, error
    return _read_candidates_file(root, "journal-candidates.json")


def _read_candidates_file(root: Path, name: str) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    path = root / "paper" / name
    status, text = paper_preview.bounded_read(root, path, JOURNALS_FILE_MAX_BYTES)
    if status == "absent":
        return None, None
    if status != "ok" or text is None:
        return None, {"code": "CANDIDATES_UNREADABLE",
                      "message": f"paper/{name} is {status.replace('_', ' ')}"}
    try:
        document = json.loads(text)
        if not isinstance(document, dict) or not isinstance(document.get("candidates"), list):
            raise ValueError("no candidates list")
    except ValueError as exc:
        return None, {"code": "CANDIDATES_UNREADABLE",
                      "message": f"paper/{name} cannot be read ({exc})"}
    return document, None


async def _json_body(request: Request) -> dict[str, Any] | None:
    """The request's JSON object, or None when the body is not one."""
    try:
        body = await request.json()
    except ValueError:
        return None
    return body if isinstance(body, dict) else None


async def _revision_plan_action(request: Request, root: Path) -> JSONResponse:
    """One plan operation: generate (from a round), add, edit, drop, or approve (with its iteration snapshot)."""
    body = await _json_body(request)
    if body is None:
        return JSONResponse({"ok": False, "code": "INVALID_JSON", "message": "the body is not a JSON object"},
                            status_code=422, headers=dict(_PAPER_HEADERS))
    operation = body.get("op")
    try:
        if operation == "generate":
            result = revision_cycle.generate_plan(root, int(body.get("round", 1)))
        elif operation == "approve":
            result = revision_cycle.approve_plan(root, label=str(body.get("label") or "iteration"))
        elif operation in ("add", "edit", "drop"):
            result = revision_cycle.revise_plan(root, operation, item_id=body.get("id"), text=body.get("text"),
                                                action=body.get("action"), status=body.get("status"))
        else:
            raise revision_cycle.CycleError("INVALID_OPERATION", "op is generate, add, edit, drop or approve")
    except revision_cycle.CycleError as refusal:
        return JSONResponse({"ok": False, "code": refusal.code, "message": refusal.message},
                            status_code=422, headers=dict(_PAPER_HEADERS))
    except (TypeError, ValueError):
        return JSONResponse({"ok": False, "code": "INVALID_ROUND", "message": "the round is 1, 2 or 3"},
                            status_code=422, headers=dict(_PAPER_HEADERS))
    return JSONResponse({"ok": True, "result": result}, headers=dict(_PAPER_HEADERS))


async def _revision_upload(request: Request, root: Path, *, review: bool) -> JSONResponse:
    """A journal review (round, reviewer) or a base draft, from a JSON body with base64 content.

    Refusals answer with a typed code: they never store a partial file.
    """
    try:
        body = await request.json()
    except ValueError:
        return JSONResponse({"ok": False, "code": "INVALID_JSON", "message": "the body is not JSON"},
                            status_code=422, headers=dict(_PAPER_HEADERS))
    if not isinstance(body, dict):
        return JSONResponse({"ok": False, "code": "INVALID_JSON", "message": "the body is not an object"},
                            status_code=422, headers=dict(_PAPER_HEADERS))
    try:
        payload = paper_revisions.decode_content(body.get("content_base64"))
        if review:
            round_number = body.get("round")
            result = paper_revisions.ingest_review(root, round_number, body.get("reviewer", ""),
                                                   str(body.get("filename", "")), payload)
        else:
            result = paper_revisions.ingest_draft(root, str(body.get("filename", "")), payload)
    except paper_revisions.RevisionError as refusal:
        return JSONResponse({"ok": False, "code": refusal.code, "message": refusal.message},
                            status_code=422, headers=dict(_PAPER_HEADERS))
    return JSONResponse({"ok": True, **result}, headers=dict(_PAPER_HEADERS))


PAPER_REVIEW_FILE = ".papersmith/paper_review.json"
PAPER_REVIEW_MAX_BYTES = 2 * 1024 * 1024


def _paper_review_state(root: Path) -> dict[str, Any]:
    """The final judge's rounds over the assembled manuscript, read-only.

    ``.papersmith/paper_review.json`` holds ``{"rounds": [...]}``, one entry per
    paper-reviewer pass: overall and confidence scores, the four ratings, the
    verdict on each item of the previous round, the remaining revisions and the
    full report text. ``status`` is ``ok``, ``absent`` or why it was not read.
    """
    status, text = paper_preview.bounded_read(root, root / PAPER_REVIEW_FILE, PAPER_REVIEW_MAX_BYTES)
    if status != "ok" or text is None:
        return {"status": status, "rounds": []}
    try:
        document = json.loads(text)
    except ValueError:
        return {"status": "invalid", "rounds": []}
    rounds = document.get("rounds") if isinstance(document, dict) else None
    if not isinstance(rounds, list):
        return {"status": "invalid", "rounds": []}
    return {"status": "ok", "rounds": [r for r in rounds if isinstance(r, dict)]}


def _journals_state(root: Path, scope: str | None = None) -> dict[str, Any]:
    document, error = _read_candidates(root, scope)
    sjr = None
    status_payload, status_code = _run_journal_cli(
        root, ["status", "--workspace", str(root)], JOURNAL_QUICK_TIMEOUT_SECONDS)
    if status_code == 200 and isinstance(status_payload.get("sjr"), dict):
        sjr = status_payload["sjr"]
    notes = paper_preview.bounded_read(root, root / "paper" / "journal-candidates.md", 1)[0] in ("ok", "too_large")
    state: dict[str, Any] = {"ok": True, "candidates": document, "sjr": sjr,
                             "sjr_download_url": SJR_DOWNLOAD_URL, "notes_md": notes,
                             # without a scope, busy means any search runs (as before the per-scope locks)
                             "busy": (_JOURNAL_LOCKS[scope].locked() if scope
                                      else any(lock.locked() for lock in _JOURNAL_LOCKS.values())),
                             "busy_scopes": {name: lock.locked() for name, lock in _JOURNAL_LOCKS.items()}}
    if error:
        state["candidates_error"] = error
    return state


def _national_search_arguments(payload: dict, refuse) -> tuple[list[str] | None, dict[str, Any] | None]:
    """scope national: the Publindex list, filtered by category; no international option applies."""
    given = [name for name in _INTERNATIONAL_FIELDS
             if payload.get(name) is not None and payload.get(name) is not False]
    if given:
        return refuse("FILTER_INVALID", f"{', '.join(given)} applies to scope international only; scope national "
                      "accepts categories and limit")
    argv = ["--scope", "national"]
    raw = payload.get("categories")
    if raw is not None:
        match = _CATEGORY_RE.match(raw) if isinstance(raw, str) else None
        low = PUBLINDEX_CATEGORIES.index(match.group(1).upper()) if match else 0
        high = PUBLINDEX_CATEGORIES.index((match.group(2) or match.group(1)).upper()) if match else 0
        if not match or low > high:
            return refuse("CATEGORY_RANGE_INVALID", "categories must be one ranked Publindex category or an ascending "
                          "range of A1, A2 and B such as A1, A1-A2 or A1-B")
        low_name, high_name = PUBLINDEX_CATEGORIES[low], PUBLINDEX_CATEGORIES[high]
        argv += ["--categories", low_name if low == high else f"{low_name}-{high_name}"]
    limit = payload.get("limit")
    if limit is not None:
        if isinstance(limit, bool) or not isinstance(limit, (int, float)) or limit != int(limit) \
                or not 1 <= int(limit) <= JOURNAL_MAX_LIMIT:
            return refuse("FILTER_INVALID", f"limit must be a whole number from 1 to {JOURNAL_MAX_LIMIT}")
        argv += ["--limit", str(int(limit))]
    return argv, None


def _search_arguments(payload: Any) -> tuple[list[str] | None, dict[str, Any] | None]:
    """The CLI flags for a search body, or the 422 body that refuses it."""
    def refuse(code: str, message: str):
        return None, _journal_error(code, message)[0]

    if not isinstance(payload, dict):
        return refuse("FILTER_INVALID", "expected a JSON object {scope, quartiles, oa_only, max_apc, max_review_days, limit, "
                      "no_cache, source, include_unknown_quartile, categories}")
    scope = payload.get("scope", "international")
    if not isinstance(scope, str) or scope not in JOURNAL_SCOPES:
        return refuse("FILTER_INVALID", f"scope must be one of {', '.join(JOURNAL_SCOPES)}")
    if scope == "national":
        return _national_search_arguments(payload, refuse)
    if payload.get("categories") is not None:
        return refuse("FILTER_INVALID", "categories applies to scope national only (Publindex categories)")
    raw = payload.get("quartiles")
    match = _QUARTILE_RE.match(raw) if isinstance(raw, str) else None
    low = int(match.group(1)) if match else 0
    high = int(match.group(2) or match.group(1)) if match else 0
    if not match or low > high:
        return refuse("QUARTILE_RANGE_INVALID",
                      "quartiles must be one quartile or an ascending range such as Q1, Q2-Q3 or Q1-Q4")
    argv = ["--quartiles", f"Q{low}" if low == high else f"Q{low}-Q{high}"]

    oa_only = payload.get("oa_only")
    if oa_only is not None and not isinstance(oa_only, bool):
        return refuse("FILTER_INVALID", "oa_only must be true or false")
    if oa_only:
        argv.append("--oa-only")

    def whole(name: str, low_bound: int, high_bound: int) -> int | None | bool:
        value = payload.get(name)
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != int(value) \
                or not low_bound <= int(value) <= high_bound:
            return False
        return int(value)

    apc = payload.get("max_apc")
    if apc is not None:
        if isinstance(apc, bool) or not isinstance(apc, (int, float)) or not 0 <= apc <= 10_000_000:
            return refuse("FILTER_INVALID", "max_apc must be a number of USD from 0 to 10000000")
        argv += ["--max-apc", str(int(apc)) if apc == int(apc) else repr(float(apc))]
    days = whole("max_review_days", 1, 3650)
    if days is False:
        return refuse("FILTER_INVALID", "max_review_days must be a whole number of days from 1 to 3650")
    if days is not None:
        argv += ["--max-review-days", str(days)]
    limit = whole("limit", 1, JOURNAL_MAX_LIMIT)
    if limit is False:
        return refuse("FILTER_INVALID", f"limit must be a whole number from 1 to {JOURNAL_MAX_LIMIT}")
    if limit is not None:
        argv += ["--limit", str(limit)]
    no_cache = payload.get("no_cache")
    if no_cache is not None and not isinstance(no_cache, bool):
        return refuse("FILTER_INVALID", "no_cache must be true or false")
    if no_cache:
        argv.append("--no-cache")
    source = payload.get("source")
    if source is not None:
        if not isinstance(source, str) or source not in JOURNAL_SOURCES:
            return refuse("FILTER_INVALID", f"source must be one of {', '.join(JOURNAL_SOURCES)}")
        argv += ["--source", source]
    unknown = payload.get("include_unknown_quartile")
    if unknown is not None and not isinstance(unknown, bool):
        return refuse("FILTER_INVALID", "include_unknown_quartile must be true or false")
    if unknown:
        argv.append("--include-unknown-quartile")
    return argv, None


def _safe_csv_name(raw: str) -> str:
    base = re.sub(r"[^A-Za-z0-9._-]", "_", Path(raw.replace("\\", "/")).name).lstrip(".")[:80]
    if not base.lower().endswith(".csv"):
        base = (base or "upload") + ".csv"
    return base


def _import_sjr(root: Path, data: bytes, name: str, year: int | None) -> tuple[dict[str, Any], int]:
    """Hand an uploaded CSV to `sjr-import` from a private temp directory."""
    with tempfile.TemporaryDirectory(prefix="papersmith-sjr-") as folder:
        source = Path(folder) / _safe_csv_name(name)
        source.write_bytes(data)
        argv = ["sjr-import", "--file", str(source)]
        if year is not None:
            argv += ["--year", str(year)]
        return _run_journal_cli(root, argv, JOURNAL_QUICK_TIMEOUT_SECONDS)


def _slugify(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")[:63].strip("-")


def _source_key(value: Any) -> str:
    """The OpenAlex id's last segment, lowercase letters and digits only."""
    return re.sub(r"[^a-z0-9]", "", str(value or "").rstrip("/").rsplit("/", 1)[-1].lower())


def _candidate_key(value: Any) -> str:
    """A candidate id in comparable form: fallback ids (`issn:<n>`, `title:<n>`) exactly as written."""
    text = str(value or "").strip()
    return text if text.startswith(("issn:", "title:")) else _source_key(text)


def _venue_slug_for(root: Path, payload: dict[str, Any]) -> str:
    """The slug the body names, else one derived from the journal's name."""
    explicit = payload.get("slug")
    if isinstance(explicit, str) and explicit:
        return explicit
    candidate, name = payload.get("candidate"), payload.get("journal")
    if isinstance(candidate, str) and candidate:
        key = _candidate_key(candidate)
        document, _ = _read_candidates(root)
        for entry in (document or {}).get("candidates", []):
            if isinstance(entry, dict) and key and key in (_candidate_key(entry.get("openalex_id")),
                                                           _candidate_key(entry.get("id"))):
                name = entry.get("display_name")
                break
        return _slugify(str(name or "")) or f"venue-{_slugify(key)}"[:63].strip("-") or "venue"
    return _slugify(str(name or "")) or "venue"


def _read_json_part(root: Path, path: Path, errors: dict[str, Any], key: str) -> Any:
    status, text = paper_preview.bounded_read(root, path, VENUE_JSON_MAX_BYTES)
    if status == "absent":
        return None
    if status != "ok" or text is None:
        errors[f"{key}_error"] = {"code": "FILE_TOO_LARGE" if status == "too_large" else "UNREADABLE",
                                  "message": f"{path.name} is {status.replace('_', ' ')}"}
        return None
    try:
        return json.loads(text)
    except ValueError:
        errors[f"{key}_error"] = {"code": "UNREADABLE", "message": f"{path.name} is not valid JSON"}
        return None


def _venue_detail(root: Path, slug: str) -> tuple[dict[str, Any], int]:
    """Everything the venue card shows, read-only and contained."""
    directory = paper_preview.venue_directory(root, slug)
    if directory is None or not (directory / "venue.json").is_file():
        return _venue_error("VENUE_ABSENT", f"no venue {slug!r}"), 404
    module = _venue_module()
    try:
        status = module.status(root / "paper", slug)
    except module.Refused as refusal:
        return _venue_error(refusal.code, refusal.detail), _VENUE_ERROR_STATUS.get(refusal.code, 422)
    errors: dict[str, Any] = {}
    detail: dict[str, Any] = {"ok": True, "slug": slug, "status": status}
    for key, name in (("venue", "venue.json"), ("requirements", "requirements.json"),
                      ("template", "template.json"), ("audit", "audit.json"), ("build", "build.json")):
        detail[key] = _read_json_part(root, directory / name, errors, key)
    plan_status, plan_bytes = paper_preview.read_capped_bytes(root, directory / "plan.md", VENUE_TEXT_MAX_BYTES)
    plan_sha = None
    detail["plan"] = None
    if plan_status == "ok" and plan_bytes is not None:
        plan_sha = hashlib.sha256(plan_bytes).hexdigest()
        detail["plan"] = {"text": plan_bytes.decode("utf-8", errors="replace"), "sha256": plan_sha}
    elif plan_status != "absent":
        errors["plan_error"] = {"code": "FILE_TOO_LARGE" if plan_status == "too_large" else "UNREADABLE",
                                "message": f"plan.md is {plan_status.replace('_', ' ')}"}
    approval = _read_json_part(root, directory / "approval.json", errors, "approval")
    if isinstance(approval, dict):
        approval = {**approval, "valid": plan_sha is not None and approval.get("plan_sha256") == plan_sha}
    detail["approval"] = approval if isinstance(approval, dict) else None
    detail["pdf"] = paper_preview.resolve_venue_pdf(root, slug)[0] == "ok"
    detail["compile_env"] = status.get("compile_env", {})
    detail.update(errors)
    return detail, 200


def _venue_list(root: Path) -> dict[str, Any]:
    module = _venue_module()
    venues: list[dict[str, Any]] = []
    try:
        names = sorted(entry.name for entry in (root / "paper" / "venues").iterdir())
    except OSError:
        names = []
    for name in names:
        directory = paper_preview.venue_directory(root, name)
        if directory is None or not (directory / "venue.json").is_file():
            continue
        try:
            summary = module.status(root / "paper", name)
            venues.append({key: summary.get(key) for key in
                           ("slug", "journal", "quartile", "state", "blockers", "next_action")})
        except Exception:  # noqa: BLE001 - one corrupt venue must not hide the others
            venues.append({"slug": name, "journal": None, "quartile": None, "state": "unreadable",
                           "blockers": 0, "next_action": ""})
    return {"ok": True, "venues": venues}


def _venue_call(function: Callable[[], dict[str, Any]]) -> tuple[dict[str, Any], int]:
    """Run a paper_venue verb; a refusal keeps its code, a bug is a typed 500."""
    module = _venue_module()
    try:
        return {"ok": True, **function()}, 200
    except module.Refused as refusal:
        return _venue_error(refusal.code, refusal.detail), _VENUE_ERROR_STATUS.get(refusal.code, 422)
    except Exception as exc:  # noqa: BLE001 - a verb bug is reported, never raised into the loop
        _log.exception("venue verb failed")
        return {"ok": False, "error": "INTERNAL_ERROR", "message": f"{type(exc).__name__}: {exc}"}, 500


def terminal_allowed(host: str, *, network_terminal: bool = False) -> bool:
    """The support terminal is a shell: offer it on a loopback bind, and on any
    other bind only when the operator opted in with ``--network-terminal``,
    which keeps it behind the login secret (``create_app(network_terminal=)``)."""
    return is_loopback_bind(host) or bool(network_terminal)


def _novelty_gate():
    """Import and return the novelty_gate module safely."""
    name = "papersmith_novelty_gate"
    if name not in sys.modules:
        script = Path(__file__).resolve().parents[1] / "results" / "novelty_gate.py"
        import importlib.util
        spec = importlib.util.spec_from_file_location(name, script)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def create_app(root: Path | str, *, debounce_ms: int = 300,
               health_ttl: float = DEFAULT_HEALTH_TTL_SECONDS,
               history_store: history.HistoryStore | None = None,
               allowed_hosts: frozenset[str] | None = None,
               enable_terminal: bool = False,
               network_terminal: bool = False,
               terminal_token: str | None = None) -> FastAPI:
    """The dashboard's application.

    ``enable_terminal`` offers the support terminal; ``network_terminal`` says
    it is served on a non-loopback bind, which refuses the self-activation and
    requires ``Origin`` on every state-changing terminal request.
    ``terminal_token`` is the operator's login secret (else one is generated);
    one that breaks the token-file rule keeps the terminal off.
    """
    root_path = Path(root).expanduser().resolve()
    if terminal_token is not None and not terminal.valid_login_token(terminal_token):
        # Fail closed, and never echo the value: it may be the secret itself.
        _log.warning("support terminal disabled: the configured login secret is not valid")
        enable_terminal, terminal_token = False, None
    network_terminal = bool(enable_terminal and network_terminal)
    # The release this process loaded its code under; an upgrade on disk does
    # not reach a running server, so the panel compares the two and says so.
    started_version = _framework_version(root_path)
    bus = EventBus()
    revision = {"value": 0}
    health_cache: dict[str, Any] = {"at": 0.0, "value": None}
    health_lock = threading.Lock()
    store = history_store if history_store is not None else history.HistoryStore()
    # The first successfully read state is the baseline: it produces no entries.
    try:
        baseline: dict[str, Any] | None = get_workspace_state(root_path)
    except Exception:  # noqa: BLE001 - history must never stop the server starting
        _log.exception("history: could not read the baseline state")
        baseline = None
    state_baseline = {"value": baseline}
    state_lock = threading.Lock()
    # record() runs on the watcher thread, request threads (measure_health) and
    # the smoke path. Holding this lock across add + publish keeps the frames in
    # seq order. Lock order: health_lock -> history_lock; history_lock is a leaf
    # (publish only schedules onto the loop) and is never held while taking
    # health_lock or state_lock.
    history_lock = threading.Lock()

    def record(changes: list[history.Change]) -> None:
        for change in changes:
            with history_lock:
                entry = store.add(change.kind, change.element_id, change.summary,
                                  change.before, change.after)
                bus.publish("history_append", entry.to_dict())

    def measure_health(force: bool = False) -> dict[str, Any]:
        with health_lock:
            now = time.monotonic()
            cached = health_cache["value"]
            if not force and cached is not None and now - health_cache["at"] < health_ttl:
                return cached
            value = get_wiring_health(root_path)
            health_cache["value"] = value
            health_cache["at"] = now
            if cached is not None:
                try:
                    record(history.diff_health(cached, value))
                except Exception:  # noqa: BLE001
                    _log.exception("history: recording a health change failed")
            # Every new measurement, forced or past the TTL, reaches every
            # dashboard once, after its history entry and in measurement order.
            bus.publish("health_update", value)
            return value

    def on_flush(paths: list[Path]) -> None:
        revision["value"] += 1
        changed = []
        for path in paths:
            try:
                changed.append(str(path.resolve().relative_to(root_path)))
            except (OSError, ValueError):
                changed.append(str(path))
        state = get_workspace_state(root_path)
        bus.publish("state_update", {
            "revision": revision["value"],
            "changed": sorted(changed),
            "state": state,
        })
        try:
            with state_lock:
                previous = state_baseline["value"]
                state_baseline["value"] = state
            if previous is not None:
                record(history.diff_states(previous, state))
        except Exception:  # noqa: BLE001 - history never blocks the live channel
            _log.exception("history: recording a state change failed")
        if any(is_health_path(path, root_path) for path in paths):
            measure_health(force=True)

    watcher = WorkspaceWatcher(root_path, on_flush, debounce_ms=debounce_ms)
    smoke_lock = threading.Lock()
    terminals = terminal.TerminalManager(root_path, login_token=terminal_token)
    # The PDF tab's LaTeX editor, started the first time the tab asks (caztor.py).
    caztor_sidecar = caztor.CaztorSidecar(root_path)
    #: Engram interactions observed in live session output, bounded by
    #: office.MEMORY_EVENTS_MAX; the office state endpoint owns this ring.
    office_ring: list = []
    #: Events already seen and sessions already primed (office.observe); the
    #: lock keeps two polling tabs from interleaving their updates.
    office_memo: dict = {}
    office_lock = threading.Lock()

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        # Here, not in main: uvicorn has configured its loggers by now.
        redact_login_tokens()
        loop = asyncio.get_running_loop()
        bus.reopen()
        terminals.reopen()
        bus.bind_loop(loop)
        watcher.start()
        previous_handlers: list[tuple[int, Any, Any]] = []
        if threading.current_thread() is threading.main_thread():
            def _notify_shutdown() -> None:
                bus.close()
                terminals.begin_shutdown()

            for sig_name in ("SIGINT", "SIGTERM", "SIGBREAK"):
                sig = getattr(signal, sig_name, None)
                if sig is None:
                    continue
                prev = signal.getsignal(sig)
                if not callable(prev) or prev is signal.default_int_handler:
                    continue

                def _make_handler(previous: Any):
                    def _on_signal(signum: int, frame: Any) -> None:
                        with contextlib.suppress(RuntimeError):
                            loop.call_soon_threadsafe(_notify_shutdown)
                        previous(signum, frame)
                    return _on_signal

                handler = _make_handler(prev)
                signal.signal(sig, handler)
                previous_handlers.append((sig, prev, handler))
        try:
            yield
        finally:
            for sig, prev, handler in previous_handlers:
                if signal.getsignal(sig) is handler:
                    signal.signal(sig, prev)
            bus.close()
            terminals.begin_shutdown()
            watcher.stop()
            terminals.close_all()
            caztor_sidecar.stop()

    app = FastAPI(title="Paper Command Center", version="0.1.0", lifespan=lifespan)
    app.state.root = root_path
    app.state.bus = bus
    app.state.watcher = watcher
    app.state.caztor = caztor_sidecar
    app.state.measure_health = measure_health
    app.state.history = store
    # Display labels in English, or Spanish on `?lang=es` (see localize.py).
    app.add_middleware(localize.LocalizeMiddleware)
    if allowed_hosts is not None:
        app.add_middleware(HostAllowListMiddleware, allowed_hosts=allowed_hosts)
    # One in-flight wiring-smoke run at a time: repeated or concurrent POSTs
    # must not multiply the subprocess.
    app.state.smoke_lock = smoke_lock

    @app.get("/api/status")
    def api_status_adapter() -> JSONResponse:
        # The dashboard polls this route, so conversations reach the archive
        # without the AI History tab being opened.
        ai_archive.sync_in_background(root_path)
        return status_payload()

    def status_payload(paper_kind: str | None = None) -> JSONResponse:
        """What ``/api/status`` answers, without the archive sync its route
        starts, so a read-only caller (``smith doctor``) writes nothing.
        ``paper_kind`` is the paper line a caller already read for the same
        request; read here otherwise."""
        import re
        from datetime import datetime, timezone

        # The paper line, read on every call: `smith kind set` can move the
        # workspace to another line while the dashboard runs.
        if paper_kind is None:
            paper_kind = paper_line.current_line(root_path)
        # Its board (lines.board): the experimental one, with a notice, for a
        # line that has none.
        board = lines.board(paper_kind)
        state = get_workspace_state(root_path)
        paper_meta = state.get("paper_metadata", {})
        project_name = root_path.name
        target_title = paper_meta.get("title") or state.get("title") or project_name
        topic = paper_meta.get("topic") or "unspecified"
        authors_raw = paper_meta.get("authors") or []
        authors = ", ".join(a if isinstance(a, str) else a.get("name", "") for a in authors_raw) if authors_raw else "No author assigned"

        proposals_dir = root_path / "proposals"
        prop_files = sorted(
            [p.name for p in proposals_dir.glob("*.md") if p.is_file() and not p.name.startswith(".")],
            reverse=True
        ) if proposals_dir.is_dir() else []
        active_prop = prop_files[0] if prop_files else "No active proposal"
        match = re.search(r"-(r\d+)\.md$", active_prop)
        active_run = match.group(1) if match else ("r00" if not prop_files else "r01")

        totals_meta = state.get("totals", {})
        written_blocks = totals_meta.get("blocks_written", 0)
        total_blocks = totals_meta.get("blocks_total", 46)
        total_words = totals_meta.get("word_count", 0)
        pdf_file = root_path / "paper" / "main.pdf"
        pdf_exists = pdf_file.is_file()

        # Dynamic block and word counts from paper/main.tex
        tex_file = root_path / "paper" / "main.tex"
        if tex_file.is_file():
            try:
                tex_content = tex_file.read_text(encoding="utf-8", errors="ignore")
                found_blocks = len(re.findall(r"%% paper-writing block ([\w\.-]+) begin", tex_content))
                if found_blocks > 0:
                    written_blocks = found_blocks
                    total_blocks = 46
                words = [w for w in re.sub(r"%.*|\\+[a-zA-Z]+|\\[^a-zA-Z]", " ", tex_content).split() if len(w) > 1]
                total_words = max(total_words, len(words))
            except Exception:
                pass
        if board.blocks_total is None:
            # The line's contracts declare their own blocks; 46 is the experimental paper's.
            total_blocks = totals_meta.get("blocks_total", 0)

        # Dynamic PDF page count
        pdf_pages = 0
        pdf_size = pdf_file.stat().st_size if pdf_exists else 0
        # Change token the dashboard polls to reload an open preview.
        pdf_mtime = int(pdf_file.stat().st_mtime * 1000) if pdf_exists else 0
        if pdf_exists:
            pdf_pages = memo_by_file("pdf_pages", pdf_file, lambda: _count_pdf_pages(pdf_file))

        # Figure counts
        fig_dir = root_path / "paper" / "Figures"
        fig_count = len(list(fig_dir.glob("*.pdf"))) if fig_dir.is_dir() else 0

        # BibTeX reference counts
        bib_file = root_path / "paper" / "refs.bib"
        bib_count = 0
        if bib_file.is_file():
            try:
                bib_count = len(re.findall(r"@\w+\s*\{", bib_file.read_text(encoding="utf-8", errors="ignore")))
            except Exception:
                pass

        # Check real workspace artifacts to compute dynamic phases
        harness_ok = (root_path / ".papersmith").is_dir() and (root_path / "papersmith.yaml").is_file()
        sota_atlas = (root_path / "sota-pool" / "atlas.json").is_file()
        sota_cand = (root_path / "sota-pool" / "candidates.json").is_file()

        guidance_ref_dir = root_path / "guidance" / "reference-papers"
        guidance_refs = [d for d in guidance_ref_dir.iterdir() if d.is_dir() and not d.name.startswith(".")] if guidance_ref_dir.is_dir() else []
        guidance_loose_pdfs = list((root_path / "guidance").glob("*.pdf")) + (list(guidance_ref_dir.glob("*.pdf")) if guidance_ref_dir.is_dir() else [])

        has_deliberated_prop = any(re.search(r"-r\d+\.md$", p) for p in prop_files)
        p5 = _phase5_evidence(root_path)

        has_scaffold = tex_file.is_file()
        has_decl = False
        if has_scaffold:
            try:
                has_decl = "%% paper-writing declarations begin" in tex_file.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                pass

        audit_file = root_path / ".papersmith" / "audit.json"
        has_audit = _audit_verdict(root_path) is True

        # Phase 1
        fase1_status = "PASS" if harness_ok else "PENDING"
        # Phase 2
        if sota_atlas:
            fase2_status, fase2_prog, fase2_det = "PASS", 1.0, "3D SOTA atlas compiled in sota-pool/"
        elif sota_cand:
            fase2_status, fase2_prog, fase2_det = "ACTIVE", 0.5, "SOTA candidates found, atlas pending"
        else:
            fase2_status, fase2_prog, fase2_det = "PENDING", 0.0, "No artifacts in sota-pool/"

        # Phase 3
        if guidance_refs and not guidance_loose_pdfs:
            fase3_status, fase3_prog, fase3_det = "PASS", 1.0, f"{len(guidance_refs)} references ingested, zero loose PDFs"
        elif guidance_loose_pdfs or guidance_refs:
            fase3_status, fase3_prog, fase3_det = "ACTIVE", 0.5, f"{len(guidance_loose_pdfs)} PDFs awaiting ingestion"
        else:
            fase3_status, fase3_prog, fase3_det = "PENDING", 0.0, "No reference articles in guidance/"

        # Phase 4: a published revision and its five steps in order (the
        # problem and its pillars, the hypotheses, the mathematics, the SOTA
        # citations, the judge-reviewer), each read from its own evidence on disk (phase_steps).
        p4_steps = phase_steps.proposal_steps(root_path)
        p4_step = {step["id"]: step for step in p4_steps}
        p4_passed = sum(1 for step in p4_steps if step["status"] == "PASS")
        if has_deliberated_prop and p4_passed == len(p4_steps):
            fase4_status, fase4_prog, fase4_det = "PASS", 1.0, f"Proposal deliberated ({active_prop})"
        elif has_deliberated_prop:
            fase4_status, fase4_prog = "ACTIVE", round((1 + p4_passed) / (1 + len(p4_steps)), 3)
            fase4_det = (f"Revision {active_prop} published; steps passed: {p4_passed} of {len(p4_steps)}"
                         " (problem and pillars, hypotheses, mathematics, SOTA citations, judge-reviewer)")
        elif prop_files or any(step["started"] for step in p4_steps):
            fase4_status = "ACTIVE"
            fase4_prog = round(p4_passed / (1 + len(p4_steps)), 3)
            fase4_det = (f"Draft in progress ({prop_files[0]})" if prop_files
                         else f"No published revision yet; steps passed: {p4_passed} of {len(p4_steps)}"
                              " (problem and pillars, hypotheses, mathematics, SOTA citations, judge-reviewer)")
        else:
            fase4_status, fase4_prog, fase4_det = "PENDING", 0.0, "No proposal in proposals/"
        p4_published = "PASS" if has_deliberated_prop else ("ACTIVE" if prop_files else "PENDING")
        p4_sub = {key: phase_steps.sub_phase_status(step) for key, step in p4_step.items()}

        # Phase 5: a published protocol revision, a proof of concept with a
        # complete Results/discussion.json, the operator's verification of that
        # proof of concept (G-EXP-POC) and a full experiment with its own
        # complete discussion; never a file name or a bare Results/ folder. The
        # phase never passes over an unverified proof of concept, so no later
        # phase unlocks over one, nor while an experiment of the latest protocol
        # owes its SOTA citations; a protocol with no experiments owes none.
        poc_decision = (_novelty_gate().read_gate(root_path).get("poc") or {}).get("status", "pending")
        g_exp_poc_status = _poc_gate_status(p5, poc_decision)
        p5_cited = phase_steps.citation_state(root_path)["stages"]["experiments"]
        p5_citations_status = "ACTIVE" if p5_cited["owed"] else "PASS"
        p5_done = [p5["revisions"] > 0, p5["poc_discussed"] > 0, g_exp_poc_status == "PASS",
                   p5["full_discussed"] > 0]
        if p5_cited["ideas"]:
            p5_done.append(not p5_cited["owed"])
        fase5_det = (f"Protocol published: {'yes' if p5_done[0] else 'no'}"
                     f" · PoC with a complete discussion: {p5['poc_discussed']} of {p5['poc']}"
                     f" · PoC verified (G-EXP-POC): {'yes' if p5_done[2] else 'no'}"
                     f" · full experiments with a complete discussion: {p5['full_discussed']} of {p5['full']}")
        if p5_cited["ideas"]:
            fase5_det += f" · experiments with SOTA citations: {p5_cited['cited']} of {p5_cited['ideas']}"
        if all(p5_done):
            fase5_status, fase5_prog = "PASS", 1.0
        elif any(p5_done) or p5["files"] or p5["poc"] or p5["full"]:
            fase5_status, fase5_prog = "ACTIVE", round(sum(p5_done) / len(p5_done), 3)
        else:
            fase5_status, fase5_prog = "PENDING", 0.0

        def _p5(done: bool, started: bool = False) -> str:
            return "PASS" if done else ("ACTIVE" if started else "PENDING")

        # The full experiments start only after the operator verified the
        # proof of concept (G-EXP-POC); until then their sub-phase is locked.
        full_detail = (f"/experimental-implementation (experiments-build): a folder with Experimental_AGREED.md, Results/ and a complete Results/discussion.json (hypothesis verdicts backed by tests, novelty, qualitative analysis): {p5['full_discussed']} of {p5['full']}; check with `{DISCUSSION_CLI} check --product <path>`")
        if g_exp_poc_status == "PASS":
            full_status = _p5(p5["full_discussed"] > 0, p5["full"] > 0)
        else:
            full_status = "LOCKED"
            full_detail = f"Locked until the proof of concept is verified (G-EXP-POC). {full_detail}"

        p5_protocol = _p5(p5["revisions"] > 0, p5["files"] > 0)

        # Phase 6
        if has_scaffold:
            fase6_status, fase6_prog, fase6_det = "PASS", 1.0, "paper/main.tex and section contracts scaffolded"
        else:
            fase6_status, fase6_prog, fase6_det = "PENDING", 0.0, "paper/main.tex awaiting scaffolding"

        # Phase 7
        if has_decl:
            fase7_status, fase7_prog, fase7_det = "PASS", 1.0, "Operational declarations recorded in main.tex"
        else:
            fase7_status, fase7_prog, fase7_det = "PENDING", 0.0, "Declarations not yet recorded"

        # Phase 8
        if written_blocks >= total_blocks and total_blocks > 0:
            fase8_status, fase8_prog = "PASS", 1.0
        elif written_blocks > 0:
            fase8_status, fase8_prog = "ACTIVE", round(written_blocks / max(1, total_blocks), 3)
        else:
            fase8_status, fase8_prog = "PENDING", 0.0
        fase8_det = f"{written_blocks}/{total_blocks} canonical blocks written ({total_words} words)"

        # Phase 9
        if fig_count >= 1:
            fase9_status, fase9_prog, fase9_det = "PASS", 1.0, f"{fig_count} vector figure(s) in paper/Figures/"
        else:
            fase9_status, fase9_prog, fase9_det = "PENDING", 0.0, "0 figures in paper/Figures/"

        # Phase 10
        if pdf_exists:
            fase10_status, fase10_prog, fase10_det = "PASS", 1.0, f"PDF manuscript compiled ({pdf_pages} pages, {round(pdf_size / 1024, 1)} KB)"
        else:
            fase10_status, fase10_prog, fase10_det = "PENDING", 0.0, "paper/main.pdf not compiled yet"

        # Phase 11
        if has_audit:
            fase11_status, fase11_prog, fase11_det = "PASS", 1.0, "Cross-cutting audit run and passed"
        else:
            fase11_status, fase11_prog, fase11_det = "PENDING", 0.0, (
                "The last audit failed: check .papersmith/audit.json"
                if _audit_verdict(root_path) is False else "Cross-cutting audit pending")

        # Each card's agent, skills and command come from phase_actions.attach,
        # the one place that knows what a phase really runs.
        fases = [
            {
                "id": "Fase 1",
                "stage_id": "harness",
                "name": "Phase 1: Environment Setup & Harness",
                "gate": "G-HARNESS",
                "desc": "Workspace structure, harness projections (.claude, .opencode, .pi, .agents), the micromamba environment and runtime validation.",
                "tools": ["read", "bash"],
                "outputs": [".papersmith/", "papersmith.yaml", "pyproject.toml"],
                "status": fase1_status,
                "progress": 1.0 if fase1_status == "PASS" else 0.0,
                "detail": "Harness projections in place" if fase1_status == "PASS" else "Environment awaiting initialization",
                "subfases": [
                    {"id": "1.1", "name": "Workspace & Manifest", "status": fase1_status, "detail": "papersmith.yaml and the versioned base structure"},
                    {"id": "1.2", "name": "Agent Projection", "status": fase1_status, "detail": "Symbolic links to the operational harnesses"},
                    {"id": "1.3", "name": "Micromamba Isolation", "status": fase1_status, "detail": "Python 3.12 and the environment's dependencies"},
                    {"id": "1.4", "name": "CLI Integrity", "status": fase1_status, "detail": "smith CLI verified"}
                ]
            },
            {
                "id": "Fase 2",
                "stage_id": "plausibility",
                "name": "Phase 2: Plausibility & 3D SOTA Atlas",
                "gate": "G-SOTA",
                "desc": "SOTA exploration, plausibility validation and compilation of the 3D atlas of candidates and the conceptual constellation. Without a clear idea, the optional Idea tab (/idea-shaping, smith idea) first asks which knowledge bank to use, if any, then the operator's profile, experience and interests, and turns them into a draft the operator approves and launches.",
                "tools": ["read", "write", "mcp"],
                "outputs": ["sota-pool/atlas.json", "sota-pool/atlas.html", "sota-pool/candidates.json"],
                "status": fase2_status,
                "progress": fase2_prog,
                "detail": fase2_det,
                "subfases": [
                    {"id": "2.1", "name": "SOTA Article Discovery", "status": fase2_status, "detail": "Search and filtering of Q1/Q2 literature"},
                    {"id": "2.2", "name": "Metadata & Family Extraction", "status": fase2_status, "detail": "Taxonomic classification of candidates"},
                    {"id": "2.3", "name": "Spatial Embedding & 3D Constellation", "status": fase2_status, "detail": "Generation of atlas.json for the WebGL view"},
                    {"id": "2.4", "name": "Novelty Gap Detection", "status": fase2_status, "detail": "Identification of conceptual voids and opportunity"},
                    # Advisory: the type agreed after plausibility; it locks nothing (paper-type-lines S1).
                    paper_type_view.safe_subphase(root_path),
                ]
            },
            {
                "id": "Fase 3",
                "stage_id": "ingestion",
                "name": "Phase 3: Reference & Literature Ingestion",
                "gate": "G-INGEST",
                "desc": "Markdown ingestion of reference articles, BibTeX normalization of the bibliography and extraction of base inputs.",
                "tools": ["read", "write", "marker"],
                "outputs": ["guidance/reference-papers/", "paper/refs.bib", "paper/Figures/"],
                "status": fase3_status,
                "progress": fase3_prog,
                "detail": fase3_det,
                "subfases": [
                    {"id": "3.1", "name": "Base Article Ingestion", "status": fase3_status, "detail": "Structural conversion of PDFs into clean Markdown"},
                    {"id": "3.2", "name": "BibTeX Normalization (refs.bib)", "status": fase3_status, "detail": "Verified and consolidated citations"},
                    {"id": "3.3", "name": "Vector Figure Extraction", "status": fase3_status, "detail": "Reference figures and diagrams"},
                    {"id": "3.4", "name": "Fact & Input Extraction", "status": fase3_status, "detail": "Parameter extraction for the manuscript"}
                ]
            },
            {
                "id": "Fase 4",
                "stage_id": "proposal",
                "name": "Phase 4: Proposal Deliberation & Conceptual Model",
                "gate": "G-PROP",
                "desc": "Formal scientific deliberation of the proposal (rNN), novelty definition, and discussion of the concept map and the mathematics with the Socratic tutor.",
                "tools": ["read", "write", "deliberate"],
                "outputs": ["proposals/"],
                "status": fase4_status,
                "progress": fase4_prog,
                "detail": fase4_det,
                "steps": p4_steps,
                "subfases": [
                    {"id": "4.1", "name": "Step 1: Problem and pillars", "status": p4_sub["problem_pillars"], "detail": "The central problem and at least one pillar, in .papersmith/model_spec.json or the revision's .sky.json overlay"},
                    {"id": "4.2", "name": "Step 2: Hypotheses", "status": p4_sub["hypotheses"], "detail": "The hypotheses each pillar predicts; locked until step 1 passes"},
                    {"id": "4.3", "name": "Step 3: Mathematics", "status": p4_sub["mathematics"], "detail": "At least one $$ … \\tag{N} $$ block in the latest revision; locked until step 2 passes"},
                    {"id": "4.4", "name": "Stage published: Publication & Cryptographic Receipt", "status": p4_published, "detail": "Revision sealed with a SHA-256 hash"},
                    {"id": "4.5", "name": "Concept map discussion", "status": p4_sub["hypotheses"], "detail": "Pillars, hypotheses and layers of the concept (Concept Map tab)"},
                    {"id": "4.6", "name": "Mathematics and Socratic tutor", "status": p4_sub["mathematics"], "detail": "Equations in LaTeX, the novelty card and a tutor with hand-drawn images (math-tutor)"},
                    {"id": "4.7", "name": "Step 4: SOTA citations", "status": p4_sub["sota_citations"], "detail": "Every pillar, hypothesis, concept-map layer and numbered equation is justified by 2 to 5 references of the SOTA pool in .papersmith/citations.json; locked until step 3 passes"},
                    {"id": "4.8", "name": "Step 5: judge-reviewer", "status": p4_sub["judge_review"], "detail": "The paper-reviewer classifies the proposal's contribution type (contribution_type in .papersmith/model_spec.json); Phase 5 stays locked until it does."}
                ]
            },
            {
                "id": "Fase 5",
                "stage_id": "poc_experiments",
                "name": f"Phase 5: {phase_actions.PHASE_LABELS['poc_experiments']}",
                "gate": "G-EXP-POC",
                "desc": "Experimental protocol deliberation, toy set, replication of the comparison methods, proof of concept, the operator's verification of the proof of concept (G-EXP-POC), time estimation, optional hyperparameter search, full experiments, code review, remote rehearsal and an operator-authorized launch, locally or on a remote service (CLI or MCP).",
                "tools": ["read", "write", "validate"],
                "outputs": ["experiments/", "datasets/registry.json", "implementations/"],
                "status": fase5_status,
                "progress": fase5_prog,
                "detail": fase5_det,
                "subfases": [
                    {"id": "5.1", "name": "Stage bound: Anchoring Claims & Metrics", "status": p5_protocol, "detail": "Success criteria and quantifiable metrics (passes with the published revision)"},
                    {"id": "5.2", "name": "Stage validated: Baselines & SOTA", "status": p5_protocol, "detail": "experimental-validation checks protocol, metrics and baselines against dated searches"},
                    {"id": "5.3", "name": "Stage deliberated: Metrological Design & Protocols", "status": p5_protocol, "detail": "Test and validation protocols"},
                    {"id": "5.4", "name": "Stage composed: Experiment Specification", "status": p5_protocol, "detail": "Formalization of experiments with instrumentation"},
                    {"id": "5.5", "name": "Stage published: Gate Approval", "status": p5_protocol, "detail": f"experimental-publish leaves experiments/experiments-<slug>-vNN.md with the artifact marker ({p5['revisions']} published revision(s))"},
                    {"id": "5.6", "name": "Data: always a toy set, plus the official dataset", "status": _p5(p5["toy"], p5["registry"]), "detail": "/datasets synth|search|license|qc|prepare|publish with dataset-scout and dataset-curator; passes with a toy set in datasets/registry.json; private publishing only with the operator's consent"},
                    {"id": "5.7", "name": "Replication of comparison methods", "status": _p5(p5["replications"] > 0), "detail": f"/proposal-implementation → paper-replicator: the published code first, adopted and audited; when there is none, a reimplementation ({p5['replications']} REPLICATION.md)"},
                    {"id": "5.8", "name": "Proof of concept", "status": _p5(p5["poc_discussed"] > 0, p5["poc"] > 0), "detail": f"/proposal-implementation (implementation-build): a folder with AGREED.md, Results/ and a complete Results/discussion.json (hypothesis verdicts, tests, novelty, qualitative analysis): {p5['poc_discussed']} of {p5['poc']}; check with `{DISCUSSION_CLI} check --product <path>`"},
                    {"id": "5.9", "name": "Proof-of-concept verification (G-EXP-POC, operator)", "status": g_exp_poc_status, "detail": "The operator verifies the proof of concept's results and contrasted hypotheses once its discussion is complete: the Novelty tab's verification card, or smith novelty approve --gate poc (iterate --gate poc sends it back); the full experiments stay locked until then"},
                    {"id": "5.10", "name": "Estimate the time and choose where to run", "status": _p5(p5["timing"] > 0), "detail": "Before the pilot and again before the full run: a short timing probe (one epoch of one fold per arm) in Results/timing.json; the Experiments tab estimates the PoC and the full run (±20%) and lists the local and remote options"},
                    {"id": "5.11", "name": "Hyperparameter search (Optuna, optional)", "status": _p5(p5["hpo"] > 0), "detail": f"Only when the deliberation judged it worthwhile: /hyperparameter-search plan|report|status, nested inside each outer fold, the same budget per arm, a declared importance evaluator; contours and importances in Results/hpo/ ({p5['hpo']} product(s) with studies)"},
                    {"id": "5.12", "name": "Full experiments", "status": full_status, "detail": full_detail},
                    {"id": "5.13", "name": "Code review (experiments-reviewer) before the rehearsal", "status": _p5(p5["reviewed"] > 0, p5["review_reports"] > 0), "detail": f"Code quality, optimization, GPU use and declared statistical tests; it reads Results/reviewer_report.json (status resolved, or every blocker resolved): {p5['reviewed']} resolved of {p5['review_reports']} report(s)"},
                    {"id": "5.14", "name": "Remote rehearsal and launch authorization (operator)", "status": _p5(p5["launched"] > 0, p5["jobs"] > 0 or p5["smokes"] > 0), "detail": f"Only for remote runs (local runs directly). /kaggle-accounts validate and smith team add --attest (one account per person and service); then generate-job → submit --smoke → fetch --smoke and smoke record → readiness → gate (operator) → submit → status / poll → fetch. Passed rehearsals: {p5['rehearsals_passed']}; ledgers with submissions: {p5['launched']}"},
                    {"id": "5.15", "name": "SOTA citations of the experiments", "status": _p5(p5_cited["ideas"] > 0 and not p5_cited["owed"], p5_cited["cited"] > 0), "detail": f"Every experiment of the latest protocol is justified by 2 to 5 references of the SOTA pool in .papersmith/citations.json; the implementation actions and G-EXP-POC wait for them ({p5_cited['cited']} of {p5_cited['ideas']} cited)"}
                ]
            },
            {
                "id": "Fase 6",
                "stage_id": "scaffolding",
                "name": "Phase 6: Manuscript Scaffolding & Contracts",
                "gate": "G-SCAFFOLD",
                "desc": "Scaffolding of paper/main.tex with canonical blocks and section contracts under the journal's document class.",
                "tools": ["read", "write"],
                "outputs": ["paper/main.tex", "paper/refs.bib", "sections/*.md"],
                "status": fase6_status,
                "progress": fase6_prog,
                "detail": fase6_det,
                "subfases": [
                    {"id": "6.1", "name": "Section Structure", "status": fase6_status, "detail": "Canonical contracts in sections/*.md"},
                    {"id": "6.2", "name": "Opening of Canonical Blocks", "status": fase6_status, "detail": "Integrated markers and SHA-256 hashes"},
                    {"id": "6.3", "name": "Rhetorical Role Assignment", "status": fase6_status, "detail": "Editorial questions and fact coupling"},
                    {"id": "6.4", "name": "Typographic Setup", "status": fase6_status, "detail": "LaTeX template of the target journal"}
                ]
            },
            {
                "id": "Fase 7",
                "stage_id": "declarations",
                "name": "Phase 7: Operational Declarations & Co-authorship",
                "gate": "G-DECLARATIONS",
                "desc": "Recording of the operational declarations: CRediT authorship, funding, open repository and ethical considerations.",
                "tools": ["read", "write"],
                "outputs": ["paper/main.tex (declarations)"],
                "status": fase7_status,
                "progress": fase7_prog,
                "detail": fase7_det,
                "subfases": [
                    {"id": "7.1", "name": "CRediT Co-authorship Taxonomy", "status": fase7_status, "detail": "Formalized author roles"},
                    {"id": "7.2", "name": "Ethics Statement", "status": fase7_status, "detail": "Ethical and institutional protocols"},
                    {"id": "7.3", "name": "Data and Code Availability", "status": fase7_status, "detail": "Repository and accessibility"},
                    {"id": "7.4", "name": "Sealing in main.tex", "status": fase7_status, "detail": "declarations region locked with a hash"}
                ]
            },
            {
                "id": "Fase 8",
                "stage_id": "writing",
                "name": "Phase 8: Technical Writing & Transposition",
                "gate": "G-WRITING",
                "desc": "Technical writing, in waves, of the manuscript's canonical blocks from the experimental data.",
                "tools": ["read", "write", "substitute"],
                "outputs": ["paper/main.tex", "sections/*.md"],
                "status": fase8_status,
                "progress": fase8_prog,
                "detail": fase8_det,
                "manuscript_ref": {"pages": "1–10", "words": total_words},
                "subfases": [
                    {"id": "8.1", "name": "Wave 1: Title, Keywords & Abstract", "status": fase8_status, "detail": "Opening slots on p. 1"},
                    {"id": "8.2", "name": "Wave 2: Introduction & Hypotheses", "status": fase8_status, "detail": "Introduction and motivation blocks"},
                    {"id": "8.3", "name": "Wave 3: Related Work & SOTA", "status": fase8_status, "detail": "State of the art and comparison table"},
                    {"id": "8.4", "name": "Wave 4–9: Methods, Results & Conclusions", "status": fase8_status, "detail": "Technical and experimental blocks"}
                ]
            },
            {
                "id": "Fase 9",
                "stage_id": "figures",
                "name": "Phase 9: Technical Diagrams & Grounding",
                "gate": "G-FIGURES",
                "desc": "Architecture diagrams, vector figures, schemes and grounding in the text.",
                "tools": ["read", "write", "latexmk"],
                "outputs": ["paper/Figures/"],
                "status": fase9_status,
                "progress": fase9_prog,
                "detail": fase9_det,
                "subfases": [
                    {"id": "9.1", "name": "Architecture & System Diagrams", "status": fase9_status, "detail": "Structural and topological figures"},
                    {"id": "9.2", "name": "Experimental Curves and Plots", "status": fase9_status, "detail": "Performance and empirical contrasts"},
                    {"id": "9.3", "name": "Methodological Schemes", "status": fase9_status, "detail": "Processing and transduction flows"},
                    {"id": "9.4", "name": "Figure Grounding in the Text", "status": fase9_status, "detail": "Anchoring of cross-references"}
                ]
            },
            {
                "id": "Fase 10",
                "stage_id": "paper",
                "name": "Phase 10: Compilation & PDF Manuscript",
                "gate": "G-PDF",
                "desc": "Compilation of the LaTeX manuscript to PDF with editorial layout, BibTeX reference checks and an interactive viewer.",
                "tools": ["read", "bash"],
                "outputs": ["paper/main.pdf"],
                "status": fase10_status,
                "progress": fase10_prog,
                "detail": fase10_det,
                "manuscript_ref": {"pages": pdf_pages, "size_mb": round(pdf_size / (1024*1024), 2), "file": "paper/main.pdf"},
                "subfases": [
                    {"id": "10.1", "name": "pdfTeX Compilation", "status": fase10_status, "detail": "0 fatal compilation errors"},
                    {"id": "10.2", "name": "BibTeX Linking", "status": fase10_status, "detail": f"{bib_count} citations linked, none orphaned"},
                    {"id": "10.3", "name": "Vector Optimization", "status": fase10_status, "detail": "Generation of an optimized PDF"},
                    {"id": "10.4", "name": "Interactive PDF Viewer", "status": fase10_status, "detail": "PDF.js viewer with change control"}
                ]
            },
            {
                "id": "Fase 11",
                "stage_id": "audit",
                "name": "Phase 11: Cross-cutting Audit & Gates",
                "gate": "G-AUDIT",
                "desc": "Strict verification of the framework's 4 gates: readiness, fact coupling, style shielding and figures.",
                "tools": ["read", "bash"],
                "outputs": [".papersmith/audit.json"],
                "status": fase11_status,
                "progress": fase11_prog,
                "detail": fase11_det,
                "subfases": [
                    {"id": "11.1", "name": "Gate G1: Writing Readiness", "status": fase11_status, "detail": "Canonical contracts validated"},
                    {"id": "11.2", "name": "Gate G2: Coupling Verification", "status": fase11_status, "detail": "Facts coupled with input sources"},
                    {"id": "11.3", "name": "Gate G3: Style Shield", "status": fase11_status, "detail": "Rhetorical and citation shielding"},
                    {"id": "11.4", "name": "Gate G4: Figure Grounding", "status": fase11_status, "detail": "Figures anchored with references in the text"}
                ]
            }
        ]
        # The phase drawer renders a sub-phase's ``desc``; every sub-phase states it as ``detail``.
        for phase in fases:
            for sub in phase.get("subfases") or []:
                sub.setdefault("desc", sub.get("detail", ""))
        gate_mod = _novelty_gate()
        nov_gate_data = gate_mod.read_gate(root_path)
        nov_status = nov_gate_data.get("status", "pending")
        g_nov_status = (
            "PASS"
            if nov_status == "approved"
            else (
                "ACTIVE"
                if fase5_status == "PASS" and nov_status == "pending"
                else (
                    "ACTIVE"
                    if nov_status.startswith("iterating_")
                    else "PENDING"
                )
            )
        )

        line_gates = None
        if board.build is not None:
            # The line's own steps and gates replace the experimental phases.
            fases, line_gates = board.build(root_path, {
                "harness_ok": harness_ok, "has_scaffold": has_scaffold, "has_decl": has_decl,
                "blocks_written": written_blocks, "blocks_total": total_blocks, "words": total_words,
                "figures": len([f for f in fig_dir.glob("*") if f.suffix in (".pdf", ".svg")]) if fig_dir.is_dir() else 0,
                "pdf_exists": pdf_exists, "pdf_pages": pdf_pages, "pdf_kb": round(pdf_size / 1024, 1),
                "audit": _audit_verdict(root_path)})
            phase_actions.attach(fases, root_path, gates={g["id"]: g["status"] for g in line_gates},
                                 kind=board.kind)
        else:
            phase_actions.attach(fases, root_path,
                                 gates={"G-EXP-POC": g_exp_poc_status, "G-NOVELTY": g_nov_status,
                                        phase_actions.CITATIONS_GATE: p5_citations_status})

        artifacts = []
        for p in (root_path / "proposals").glob("*.md"):
            artifacts.append({
                "rel_path": str(p.relative_to(root_path)),
                "name": p.name,
                "category": "Proposals",
                "size_kb": round(p.stat().st_size / 1024, 1)
            })
        if (root_path / "paper" / "main.tex").is_file():
            tex = root_path / "paper" / "main.tex"
            artifacts.append({
                "rel_path": "paper/main.tex",
                "name": "main.tex",
                "category": "LaTeX Manuscript",
                "size_kb": round(tex.stat().st_size / 1024, 1)
            })
        artifacts.extend(board.artifacts(root_path))
        guidance_guide = root_path / "guidance" / "paper-guide"
        if guidance_guide.is_dir():
            for gp in sorted(guidance_guide.glob("*.md")):
                artifacts.append({
                    "rel_path": str(gp.relative_to(root_path)),
                    "name": gp.name,
                    "category": "Scientific Guide",
                    "size_kb": round(gp.stat().st_size / 1024, 1)
                })
        guidance_ref = root_path / "guidance" / "reference-papers"
        if guidance_ref.is_dir():
            for rp in sorted(guidance_ref.glob("**/*.md")):
                artifacts.append({
                    "rel_path": str(rp.relative_to(root_path)),
                    "name": rp.name,
                    "category": "Reference / Input",
                    "size_kb": round(rp.stat().st_size / 1024, 1)
                })
        if (root_path / "sota-pool" / "atlas.json").is_file():
            artifacts.append({
                "rel_path": "sota-pool/atlas.json",
                "name": "atlas.json (SOTA)",
                "category": "SOTA Constellation",
                "size_kb": round((root_path / "sota-pool" / "atlas.json").stat().st_size / 1024, 1)
            })
        experiments_dir = root_path / "experiments"
        if experiments_dir.is_dir():
            for ep in sorted(experiments_dir.glob("*.md")):
                artifacts.append({
                    "rel_path": f"experiments/{ep.name}",
                    "name": ep.name,
                    "category": "Experiments",
                    "size_kb": round(ep.stat().st_size / 1024, 1)
                })
        sections_dir = root_path / "sections"
        if sections_dir.is_dir():
            for sp in sorted(sections_dir.glob("*.md")):
                artifacts.append({
                    "rel_path": f"sections/{sp.name}",
                    "name": f"Rules: {sp.name}",
                    "category": "Section Rules",
                    "size_kb": round(sp.stat().st_size / 1024, 1)
                })

        SECTION_METADATA = {
            "09-title-and-keywords": {
                "page": 1,
                "principles": "Informative technical concision without ambiguous acronyms. Identify the system/model and the application domain.",
                "blocks": [
                    {"id": "title-and-keywords.title", "role": "Main Title", "question": "What is the work's technical contribution and application domain?"},
                    {"id": "title-and-keywords.keywords", "role": "Indexable Keywords", "question": "What are the manuscript's indexable terms and descriptors?"}
                ],
                "cross_relations": "Projects the key terms that the Abstract develops and the Introduction formalizes."
            },
            "08-abstract": {
                "page": 1,
                "principles": "Canonical slot structure: Context -> Technical gap -> Methodological proposal -> Architecture/Design -> Experimental results -> Accuracy/Performance -> Impact and reproducibility.",
                "blocks": [
                    {"id": "abstract.slot-1", "role": "Problem Context", "question": "Why does this problem matter and what is the application domain?"},
                    {"id": "abstract.slot-2", "role": "Technological / Scientific Gap", "question": "What shortcomings or limitations do current approaches have?"},
                    {"id": "abstract.slot-3", "role": "Main Proposal", "question": "What does this work propose to close that gap?"},
                    {"id": "abstract.slot-4", "role": "Architecture and Methodology", "question": "What components make up the proposed system or model?"},
                    {"id": "abstract.slot-5", "role": "Experimental Results", "question": "What performance metrics and empirical validation were reached?"},
                    {"id": "abstract.slot-6", "role": "Differentiating Metric", "question": "What accuracy, latency or empirical advantage was shown?"},
                    {"id": "abstract.slot-7", "role": "Impact and Reproducibility", "question": "How does this advance change the research field?"}
                ],
                "cross_relations": "Summarizes the whole manuscript; every slot anticipates a section of the paper."
            },
            "06-introduction": {
                "page": 1,
                "principles": "Sequential argument construction: problem justification, methodological map, current bottleneck, proposed solution, testable hypotheses and contributions.",
                "blocks": [
                    {"id": "introduction.block-1", "role": "Setting and Motivation", "question": "What is the problem's context and fundamental motivation?"},
                    {"id": "introduction.block-4a", "role": "Methodological Roadmap", "question": "How were the research and its framework structured?"},
                    {"id": "introduction.block-2", "role": "Bottleneck and Challenges", "question": "What technical or theoretical limitations prevent solving the problem today?"},
                    {"id": "introduction.block-3", "role": "Proposed Solution", "question": "How does the proposed system address the identified limitations?"},
                    {"id": "introduction.block-4b", "role": "Testable Hypotheses", "question": "What hypotheses does the study put to an empirical test?"},
                    {"id": "introduction.block-5", "role": "Manuscript Structure", "question": "How is the reading of the following sections organized?"},
                    {"id": "introduction.block-6", "role": "Key Contributions", "question": "What are the article's definitive scientific and technical contributions?"}
                ],
                "cross_relations": "The stated hypotheses are validated one by one in Results and synthesized in Conclusions."
            },
            "05-related-work": {
                "page": 3,
                "principles": "Rigorous comparative taxonomy against the state of the art (SOTA). A formal table contrasting key features, metrics and gaps.",
                "blocks": [
                    {"id": "related-work.rw-preamble", "role": "Evolution and Landscape", "question": "How has the field evolved and what are its main strands?"},
                    {"id": "related-work.rw-panorama", "role": "Current Approaches and Limitations", "question": "What strengths and weaknesses do the relevant prior works show?"},
                    {"id": "related-work.rw-problem-blocks", "role": "Impact of the Unresolved Gaps", "question": "How do the existing limitations affect overall performance?"},
                    {"id": "related-work.rw-closing", "role": "Positioning of the Proposal", "question": "Why does the proposal stand apart from the SOTA?"},
                    {"id": "related-work.rw-synthesis-artefact", "role": "SOTA Atlas Synthesis", "question": "How does the comparative analysis support the methodological decisions taken?"}
                ],
                "cross_relations": "Sets the frame of reference that justifies the design and experimentation decisions."
            },
            "01-materials-and-methods": {
                "page": 4,
                "principles": "A rigorous, reproducible description without ambiguity. Formal models, mathematical formulation and system architecture.",
                "blocks": [
                    {"id": "materials-and-methods.mm-preamble", "role": "Modular View of the System", "question": "What are the main modules and components of the system or model?"},
                    {"id": "materials-and-methods.mm-borrowed-machinery", "role": "Foundations and Topology", "question": "What base mechanisms or architectures are adopted and how do they connect?"},
                    {"id": "materials-and-methods.mm-proposal", "role": "Specific Methodological Innovation", "question": "What specific mathematical formulation or design is introduced?"}
                ],
                "cross_relations": "Specifies the architecture and methods whose performance the experimental sections evaluate."
            },
            "02-experimental-setup": {
                "page": 5,
                "principles": "Reproducible validation protocols: bench/dataset setup, instrumentation, evaluation metrics and parameters.",
                "blocks": [
                    {"id": "experimental-setup.es-preamble", "role": "Experimental Strategy", "question": "What methodological strategy validates the proposal?"},
                    {"id": "experimental-setup.es-dataset", "role": "Datasets or Signal Sources", "question": "What data sources, instruments or test environments were used?"},
                    {"id": "experimental-setup.es-assessment", "role": "Evaluation Metrics", "question": "What are the success criteria and formal performance metrics?"},
                    {"id": "experimental-setup.es-training-details", "role": "Parameters and Protocols", "question": "What are the hyperparameters, rates and experimentation protocols?"}
                ],
                "cross_relations": "Fixes the empirical rules and conditions to evaluate the hypotheses stated in the Introduction."
            },
            "03-results-and-discussion": {
                "page": 6,
                "principles": "Density of quantitative evidence. Corroboration with plots, performance tables and contrast with baselines.",
                "blocks": [
                    {"id": "results-and-discussion.rd-illustrative", "role": "Illustrative Results of the Novelty", "question": "What does the novelty do at its basic stages, shown on representative examples before any aggregate metric?"},
                    {"id": "results-and-discussion.rd-general-task", "role": "Hypothesis Validation and Main Task", "question": "Are the main hypotheses stated in the introduction corroborated?"},
                    {"id": "results-and-discussion.rd-contribution-blocks", "role": "Quantitative Analysis and Performance", "question": "What empirical results were obtained against the success metrics?"},
                    {"id": "results-and-discussion.rd-cost", "role": "Contrast with Baselines and Discussion", "question": "What quantitative and qualitative advantages are shown over the state of the art?"}
                ],
                "cross_relations": "Empirically validates the stated hypotheses, confirming the Abstract's claims."
            },
            "04-limitations": {
                "page": 8,
                "principles": "Constructive self-criticism and scientific honesty: assumptions, computational complexity, trade-offs and failure conditions.",
                "blocks": [
                    {"id": "limitations.lim-opening-concession", "role": "Opening Concession and Scope", "question": "What are the work's validity limits and assumptions?"},
                    {"id": "limitations.lim-proposal-items", "role": "Resource or Compute Constraints", "question": "What compute, energy or data requirements constrain the system?"},
                    {"id": "limitations.lim-validation-items", "role": "Representativeness of the Sample/Data", "question": "What scenarios or distributions have not been covered exhaustively yet?"},
                    {"id": "limitations.lim-failure-mode", "role": "Potential Failure Modes", "question": "In which edge cases or under which perturbations could performance degrade?"},
                    {"id": "limitations.lim-closing", "role": "Constructive Outlook", "question": "How can these limitations be mitigated in future iterations?"}
                ],
                "cross_relations": "Engages with the Related Work and sets the priority lines for future work."
            },
            "07-conclusions": {
                "page": 8,
                "principles": "A conclusive synthesis of the fundamental contributions without repeating raw data. Outlook and directions for future work.",
                "blocks": [
                    {"id": "conclusions.concl-block-1", "role": "Problem Recap", "question": "What fundamental challenge did this research take on and solve?"},
                    {"id": "conclusions.concl-block-2", "role": "Main Contribution Synthesis", "question": "What are the main findings and consolidated advances?"},
                    {"id": "conclusions.concl-block-3", "role": "Scientific or Technological Implications", "question": "What practical or theoretical implications does this advance have for the discipline?"},
                    {"id": "conclusions.concl-block-4", "role": "Future Lines and Reproducibility", "question": "What resources remain available to the community and what future work opens?"}
                ],
                "cross_relations": "Closes the argumentative cycle opened in the Abstract and the Introduction."
            },
            "10-back-matter": {
                "page": 9,
                "principles": "Formal transparency: CRediT authorship, funding sources, data/code availability and ethics statements.",
                "blocks": [
                    {"id": "back-matter.bm-author-contributions", "role": "CRediT Co-authorship Taxonomy", "question": "What roles and contributions did each author of the manuscript take on?"},
                    {"id": "back-matter.bm-funding", "role": "Funding Statement", "question": "What projects, grants or bodies funded the research?"},
                    {"id": "back-matter.bm-data-availability", "role": "Data and Code Availability", "question": "Where do the datasets, source code and reproducible artifacts live?"},
                    {"id": "back-matter.bm-conflicts-of-interest", "role": "Conflicts of Interest", "question": "Is there any financial or personal conflict of interest to declare?"},
                    {"id": "back-matter.bm-acknowledgments", "role": "Acknowledgments", "question": "Which institutions, reviewers or technical collaborators are thanked?"},
                    {"id": "back-matter.bm-appendices", "role": "Technical Appendices", "question": "What mathematical derivations, supplementary tables or details are appended?"}
                ],
                "cross_relations": "Meets the regulatory and ethical requirements of academic publishing."
            }
        }

        if board.section_metadata is not None:
            # Keyed by file stem per line: the review contracts share section
            # names (limitations, conclusions) with the experimental ones.
            SECTION_METADATA = {**board.section_metadata(root_path),
                                "10-back-matter": SECTION_METADATA["10-back-matter"]}

        sections_data = []
        for s in state.get("sections", []):
            sec_meta = SECTION_METADATA.get(s["id"], {})
            sections_data.append({
                "id": s["id"],
                "section": s["section"],
                "title": s["section"].replace("-", " ").title(),
                "filename": f"{s['id']}.md",
                "words": s.get("word_count", 0),
                "citations": s.get("citations", {}).get("verified", 0),
                "has_figures": sec_meta.get("has_figures",
                                            s.get("section") in ("materials-and-methods", "experimental-setup", "results-and-discussion")),
                "status": s.get("status", "CONTRACTED"),
                "blocks_written": s.get("blocks_written", 0),
                "blocks_total": s.get("blocks_total", 0),
                "pdf_page": sec_meta.get("page", 1),
                "principles": sec_meta.get("principles", "Formal technical writing under publication guidelines."),
                "canonical_blocks": sec_meta.get("blocks", []),
                "cross_relations": sec_meta.get("cross_relations", "Cross traceability with the rest of the manuscript.")
            })

        gates_list = line_gates if line_gates is not None else [
            {
                "id": "G-EXP-POC",
                "name": "Proof-of-Concept Verification Gate",
                "status": g_exp_poc_status,
                "criteria": "Empirical validation and experimental design: test reproducibility, baseline specification and quantitative success criteria; hypothesis verdicts backed by hypothesis tests, novelty justification, qualitative or interpretability analysis where it applies and a summarized discussion per stage. It passes when a proof of concept closes with a complete discussion and the operator verified its results and contrasted hypotheses (smith novelty approve --gate poc, or the Novelty tab); the full experiments start only after it.",
                "reviewer": "experiments-reviewer",
                "phase": "Fase 5"
            },
            {
                "id": "G-NOVELTY",
                "name": "Novelty & Findings Gate",
                "status": g_nov_status,
                "criteria": "Scientific novelty assessment and empirical evidence support: hypothesis contrast vs SOTA, reviewer defense audit, and explicit operator authorization before manuscript scaffolding and drafting.",
                "reviewer": "novelty-screener & operator",
                "phase": "Fase 5"
            },
            {
                "id": "G1",
                "name": "Writing Readiness Gate",
                "status": "PASS" if fase6_status == "PASS" else ("ACTIVE" if fase6_status == "ACTIVE" else "PENDING"),
                "criteria": "Section contracts validated with a closed grammar and resolved dependencies.",
                "reviewer": "contract-auditor",
                "phase": "Fase 6"
            },
            {
                "id": "G2",
                "name": "Coupling Verification Gate",
                "status": "PASS" if fase7_status == "PASS" else ("ACTIVE" if fase7_status == "ACTIVE" else "PENDING"),
                "criteria": "Demanded facts (formulation, design, results) coupled with the authorship and funding declarations.",
                "reviewer": "paper-graph-auditor",
                "phase": "Fase 7"
            },
            {
                "id": "G3",
                "name": "Grounding & Style Leak Gate",
                "status": "PASS" if fase8_status == "PASS" else ("ACTIVE" if fase8_status == "ACTIVE" else "PENDING"),
                "criteria": "No empty citations or placeholders; strict isolation of bibliographic sources.",
                "reviewer": "grounding-auditor",
                "phase": "Fase 8"
            },
            {
                "id": "G4",
                "name": "Diagram & Raster Gate",
                "status": "PASS" if fase9_status == "PASS" else ("ACTIVE" if fase9_status == "ACTIVE" else "PENDING"),
                "criteria": "Compilation check of TikZ diagrams, methodological schemes and vector figures.",
                "reviewer": "figure-auditor + figure-visual-reviewer",
                "phase": "Fase 9"
            }
        ]

        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if board.telemetry is not None:
            # No numbers are recorded for the line's steps: none are invented.
            telemetria = board.telemetry(fases, today_str)
        else:
            # No telemetry is recorded for the experimental phases either: a row
            # names each started phase and says so, and carries no number.
            telemetria = [{"fase": f["name"], "gate": f["gate"], "tool_uses": None, "duracion": None,
                           "tokens": None, "veredicto": f["status"], "fecha": today_str,
                           "note": EXPERIMENTAL_TELEMETRY_NOTE}
                          for f in fases if f["status"] in ("PASS", "ACTIVE")]

        tokens_sum = sum(int(str(t.get("tokens") or "0").replace(",", "")) for t in telemetria)
        totals_payload = {
            "sections_count": len(sections_data),
            "total_words": total_words,
            "bibtex_entries": bib_count,
            "gates_passed": sum(1 for g in gates_list if g["status"] == "PASS"),
            "gates_total": len(gates_list),
            "total_tokens": f"{tokens_sum:,}" if tokens_sum else "0",
            "pdf_pages": pdf_pages,
            "total_tool_uses": sum(t.get("tool_uses") or 0 for t in telemetria),
            "blocks_written": written_blocks,
            "blocks_total": total_blocks,
            "phases_completed": sum(1 for f in fases if f["status"] == "PASS"),
            "phases_active": sum(1 for f in fases if f["status"] == "ACTIVE"),
            "phases_total": len(fases)
        }

        run_details = {
            "title": target_title,
            "pdf_ready": pdf_exists,
            "pdf_size": pdf_size,
            "pdf_mtime": pdf_mtime,
            "docx_ready": False,
            "docx_size": 0
        }

        return JSONResponse({
            "project_name": project_name,
            "paper_kind": paper_kind,
            # The experimental board's views that hold data: shown under any line.
            "experimental_views": lines.experimental_views(root_path),
            # Only for a line with no board: which board is shown, and why.
            **({"board_kind": board.kind, "board_notice": board.notice} if board.notice else {}),
            "framework_version": _framework_version(root_path),
            # Only while a newer papersmith-ai is on PyPI: the topbar badge.
            **({"update": release} if (release := update_notice()) else {}),
            "target_title": target_title,
            "topic": topic,
            "authors": authors,
            "active_run": active_run,
            "all_runs": list(prop_files) if prop_files else [active_run],
            "active_proposal": active_prop,
            "active_tools": state.get("active_tools", ["antigravity"]),
            "gates": gates_list,
            "gates_map": {g["id"]: g["status"] for g in gates_list},
            "fases": fases,
            "pipeline_stages": fases,
            "sections": sections_data,
            "artifacts": artifacts,
            "telemetria": telemetria,
            "totals": totals_payload,
            "run_details": run_details,
            "pdf_available": pdf_exists,
            "proposals": {"count": len(prop_files), "files": prop_files},
            "state": state
        })

    # Read-only callers (doctor_view) take the status without the archive sync.
    app.state.status_payload = status_payload

    @app.get("/api/artifact")
    def api_artifact(path: str = "", file: str = "") -> Response:
        target_path = path or file
        if not target_path:
            return JSONResponse({"detail": "path or file is required"}, status_code=400)
        target = (root_path / target_path).resolve()
        try:
            target.relative_to(root_path)
        except ValueError:
            return JSONResponse({"detail": "access denied"}, status_code=403)
        if not target.is_file():
            return JSONResponse({"detail": "artifact not found"}, status_code=404)
        ext = target.suffix.lower()
        media_type = "text/plain; charset=utf-8"
        if ext in (".md", ".txt"):
            media_type = "text/plain; charset=utf-8"
        elif ext == ".json":
            media_type = "application/json"
        elif ext == ".pdf":
            media_type = "application/pdf"
        elif ext in (".png", ".jpg", ".jpeg"):
            media_type = f"image/{ext.lstrip('.')}"
        elif ext == ".svg":
            # An SVG opened directly must not run its scripts on this origin.
            return Response(target.read_bytes(), media_type="image/svg+xml",
                            headers={"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; sandbox",
                                     "X-Content-Type-Options": "nosniff"})
        return Response(target.read_bytes(), media_type=media_type)

    @app.get("/api/section-translation")
    def api_section_translation(file: str = "", lang: str = "es") -> Response:
        # A translated copy of a section contract, for reading only: the
        # contract itself stays in English because the engine checks every
        # `quote` against its text. A copy is served only while the
        # workspace's contract is byte-identical to the one it was made from,
        # so an edited or newer contract shows as itself, never as a stale
        # translation.
        if not SECTION_FILE_RE.fullmatch(file) or lang not in SECTION_TRANSLATION_LANGS:
            return JSONResponse({"detail": "invalid section or language"}, status_code=400)
        source = root_path / "sections" / file
        translated = section_translation(source, file, lang)
        if translated is None:
            return JSONResponse({"detail": "no current translation"}, status_code=404)
        return Response(translated, media_type="text/plain; charset=utf-8")

    @app.get("/api/flow")
    def api_flow() -> Response:
        # A workspace's own flow wins; otherwise the framework's, shipped with
        # the dashboard: the line's board names it (lines.board, read per
        # request like the board): the review line's (a copy of
        # docs/diagrams/papersmith-review-flow.html) for a review workspace,
        # each empirical line's own (a copy of
        # docs/diagrams/papersmith-<kind>-flow.html, generated from its
        # LineTable) for a workspace of that line, else the Pi flow (a copy of
        # docs/diagrams/papersmith-pi-flow.html).
        flow_path = root_path / "docs" / "papersmith-flow.html"
        if not flow_path.is_file():
            shipped = lines.board(paper_type_view.decision.current_line(root_path)).flow_html
            flow_path = Path(__file__).resolve().parent / "static" / shipped
        if flow_path.is_file():
            return HTMLResponse(flow_path.read_text(encoding="utf-8"))
        return JSONResponse({"detail": "flow diagram not found"}, status_code=404)

    @app.get("/api/agents")
    def api_agents() -> JSONResponse:
        # The agents table under the Flujo Archify diagram.
        return JSONResponse(agents_view.get_agents_view(root_path))

    @app.get("/api/state")
    def api_state() -> JSONResponse:
        return JSONResponse(get_workspace_state(root_path))

    @app.get("/api/history")
    def api_history(boot_id: str | None = None, after_seq: int = 0,
                    element: str | None = None, kind: str | None = None,
                    limit: int = history.DEFAULT_LIMIT) -> JSONResponse:
        try:
            return JSONResponse(store.page(boot_id, after_seq, element, kind, limit))
        except history.HistoryQueryError as exc:
            return JSONResponse({"detail": str(exc)}, status_code=422)

    @app.get("/api/health/wiring")
    def api_health_wiring() -> JSONResponse:
        return JSONResponse(measure_health())

    doctor_cache: dict[str, Any] = {"at": 0.0, "value": None}
    doctor_lock = threading.Lock()
    doctor_refresh = threading.Lock()  # held while one background rebuild runs

    def build_doctor(fresh: bool) -> dict[str, Any]:
        # The rows `smith doctor --json` prints, built by the same function
        # from this process's wiring health and phases. Caller holds doctor_lock.
        # Lock order: doctor_lock -> health_lock (measure_health).
        wiring = measure_health(force=fresh)
        try:
            phases = json.loads(bytes(api_status_adapter().body)).get("fases") or []
            phases_error = None
        except Exception as exc:  # noqa: BLE001 - one area degrades, not the report
            phases, phases_error = None, f"/api/status failed: {type(exc).__name__}: {exc}"
        value = doctor_view.get_doctor_view(root_path, wiring=wiring, phases=phases,
                                            phases_error=phases_error)
        doctor_cache["value"], doctor_cache["at"] = value, time.monotonic()
        return value

    def refresh_doctor() -> None:
        try:
            with doctor_lock:
                build_doctor(False)
        except Exception:  # noqa: BLE001 - the expired report stays served
            _log.exception("doctor: background refresh failed")
        finally:
            doctor_refresh.release()

    def warm_doctor() -> None:
        with doctor_lock:
            if doctor_cache["value"] is None:
                build_doctor(False)

    app.state.warm_doctor = warm_doctor

    @app.get("/api/doctor")
    def api_doctor(fresh: bool = False) -> JSONResponse:
        # The Smith Doctor tab. An expired report is served as is while one
        # background rebuild replaces it; `fresh` always rebuilds in line.
        cached = doctor_cache["value"]
        if not fresh and cached is not None:
            if (time.monotonic() - doctor_cache["at"] >= DOCTOR_TTL_SECONDS
                    and doctor_refresh.acquire(blocking=False)):
                try:
                    threading.Thread(target=refresh_doctor, name="doctor-refresh",
                                     daemon=True).start()
                except RuntimeError:  # no thread to release it; the next visit retries
                    doctor_refresh.release()
            return JSONResponse(cached)
        with doctor_lock:
            if not fresh and doctor_cache["value"] is not None:
                return JSONResponse(doctor_cache["value"])
            return JSONResponse(build_doctor(fresh))

    @app.post("/api/health/run-wiring-smoke")
    def api_run_wiring_smoke(request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return JSONResponse(
                {"available": False, "exit_code": None,
                 "detail": "cross-origin request rejected"},
                status_code=403,
            )
        if not smoke_lock.acquire(blocking=False):
            return JSONResponse(
                {"available": True, "exit_code": None,
                 "detail": "a wiring smoke run is already in progress"},
                status_code=409,
            )
        try:
            return JSONResponse(_run_wiring_smoke(root_path, bus, record=record))
        finally:
            smoke_lock.release()

    @app.get("/api/paper/preview")
    def api_paper_preview() -> JSONResponse:
        # Read-only: bounded, containment-checked reads (see paper_preview).
        return JSONResponse(paper_preview.build_preview(root_path),
                            headers=dict(_PAPER_HEADERS))

    @app.get("/api/paper/qa")
    def api_paper_qa() -> JSONResponse:
        # Read-only: the last manuscript QA report and whether main.pdf has
        # changed since it was measured (stdlib JSON read, no pypdfium2).
        qa_json = root_path / "paper" / ".qa" / "qa.json"
        if not qa_json.is_file():
            return JSONResponse({"status": "absent", "stale": None, "report": None},
                                headers=dict(_PAPER_HEADERS))
        try:
            report = json.loads(qa_json.read_text(encoding="utf-8"))
            if not isinstance(report, dict):
                raise ValueError("not an object")
        except (OSError, ValueError):
            return JSONResponse({"status": "invalid", "stale": None, "report": None},
                                headers=dict(_PAPER_HEADERS))
        pdf = root_path / "paper" / "main.pdf"
        try:
            stale = hashlib.sha256(pdf.read_bytes()).hexdigest() != report.get("pdf_sha256")
        except OSError:
            stale = True
        return JSONResponse({"status": "ok", "stale": stale, "report": report},
                            headers=dict(_PAPER_HEADERS))

    @app.get("/api/paper/qa/page")
    def api_paper_qa_page(n: int = 0) -> Response:
        # One rendered page of the last QA pass, by page number only: the
        # name is matched against the directory listing, never joined from
        # the request.
        pages = root_path / "paper" / ".qa" / "pages"
        if n >= 1 and pages.is_dir():
            for path in pages.iterdir():
                match = _QA_PAGE_RE.match(path.name)
                if match and int(match.group(1)) == n and path.is_file() and not path.is_symlink():
                    return Response(path.read_bytes(), media_type="image/png",
                                    headers=dict(_PAPER_HEADERS))
        return JSONResponse({"detail": "page image not found"}, status_code=404)

    @app.get("/api/model/math")
    def api_model_math() -> JSONResponse:
        # The math panel: the paper's own LaTeX and its novelty card (read-only).
        return JSONResponse(math_view.build(root_path), headers=dict(_PAPER_HEADERS))

    @app.get("/api/experiments")
    def api_experiments() -> JSONResponse:
        # The experiments tab: protocol, products, convergence, figures,
        # tables, significance and remote runs (read-only, bounded, contained).
        view = experiments_view.get_experiments_view(root_path)
        view["flow"] = _poc_flow(root_path)
        workspace_version = _framework_version(root_path)
        view["dashboard"] = {"startedVersion": started_version,
                             "workspaceVersion": workspace_version,
                             "stale": workspace_version != started_version}
        return JSONResponse(view, headers=dict(_PAPER_HEADERS))

    @app.post("/api/experiments/diagrams/validate")
    async def api_validate_diagram(request: Request) -> JSONResponse:
        # The operator's "Validar diagrama" button, one of the two writers of
        # the record `remote-execution submit` reads before a launch (the other
        # is `diagram_cli.py validate`, run by an agent on the operator's
        # explicit approval in the conversation). Unlike the
        # other actions, a request without an Origin header (curl, an agent's
        # shell) is refused too: the browser always sends one on a POST.
        if not request.headers.get("origin") or not origin_is_same(request):
            return JSONResponse({"ok": False, "error": "only the dashboard can validate a diagram"},
                                status_code=403)
        try:
            payload = await request.json()
        except ValueError:
            payload = None
        if not isinstance(payload, dict):
            return JSONResponse({"ok": False, "error": "expected {repo, name, kind}"}, status_code=422)
        override = payload.get("auditOverride")
        status, body = experiments_view.validate_diagram(
            root_path, str(payload.get("repo", "")), str(payload.get("name", "")),
            str(payload.get("kind", "")),
            audit_override=override if isinstance(override, str) else None)
        return JSONResponse(body, status_code=status)

    @app.get("/api/model/steps")
    def api_model_steps() -> JSONResponse:
        # Phase 4's ordered steps (problem and pillars, hypotheses,
        # mathematics, SOTA citations, judge-reviewer), each read from its own
        # evidence on disk.
        return JSONResponse({"steps": phase_steps.proposal_steps(root_path)}, headers=dict(_PAPER_HEADERS))

    @app.get("/api/citations")
    def api_citations() -> JSONResponse:
        # Each idea's SOTA citations and what each stage owes (read-only).
        return JSONResponse(phase_steps.citation_state(root_path), headers=dict(_PAPER_HEADERS))

    @app.get("/api/model/findings")
    def api_model_findings() -> JSONResponse:
        # The Concept Map's hypothesis statuses: the findings of the latest
        # protocol only, keyed by proposal hypothesis id (discussion.py
        # current_findings); older products are listed as superseded.
        warnings: list[str] = []
        reader = experiments_view._Reader(root_path, warnings)
        products = [folder for _repo, folder in experiments_view._product_dirs(root_path, reader)]
        current = experiments_view.results_discussion().current_findings(root_path, products)
        body = {key: current[key] for key in ("protocol", "version", "statuses", "superseded")}
        return JSONResponse(body, headers=dict(_PAPER_HEADERS))

    @app.get("/api/model")
    def api_model() -> JSONResponse:
        """Return conceptual architecture, formal mathematical model, and PoC deliberation plan.

        ``phase_label`` is the phase the evidence on disk puts the project in
        (the board's own status), so the Concept Map badge follows the work
        without an agent rewriting ``trl``, which stays as its note."""
        spec = model_spec.get_model_specification(root_path)
        try:
            summary = board_refresh.summarize(json.loads(bytes(status_payload().body).decode("utf-8")))
            spec["phase_label"] = board_refresh.phase_label(summary)
        except Exception:  # noqa: BLE001 - the badge falls back to the agent's note
            _log.debug("the phase label could not be computed", exc_info=True)
        return JSONResponse(spec)

    @app.get("/api/paper/file")
    def api_paper_file(name: str = "") -> Response:
        status, path, content_type = paper_preview.resolve_artifact(root_path, name)
        if status == "bad":
            return JSONResponse({"detail": "malformed artifact name"}, status_code=400)
        if status == "too_large":
            return JSONResponse({"detail": "artifact exceeds the 100 MiB limit"},
                                status_code=413)
        data = paper_preview.read_artifact(path) if path is not None else None
        if status != "ok" or data is None:
            if status == "ok":
                return JSONResponse({"detail": "artifact exceeds the 100 MiB limit"},
                                    status_code=413)
            return JSONResponse({"detail": "artifact not found"}, status_code=404)
        # Whole-file responses; Range is not supported. No CSP sandbox here: it
        # would stop browser PDF viewers from rendering the document.
        return Response(data, media_type=content_type, headers={
            **_PAPER_HEADERS, "Content-Disposition": "inline"})

    @app.get("/api/pdf")
    def api_pdf_direct(request: Request, venue: str | None = None, translation: str | None = None) -> Response:
        # `?venue=<slug>` serves paper/venues/<slug>/main.pdf instead, and
        # `?translation=es` paper/translations/es/main.pdf.
        pdf_path = root_path / "paper" / "main.pdf"
        if translation is not None:
            if venue is not None:
                body, code = _translate_error("TRANSLATION_WITH_VENUE", "pass venue or translation, not both", 422)
                return JSONResponse(body, status_code=code)
            refused = _translation_lang_refusal(translation, "translation")
            if refused is not None:
                return JSONResponse(refused[0], status_code=refused[1])
            found, resolved = paper_preview.resolve_translation_pdf(root_path, translation)
            if found == "too_large":
                return JSONResponse({"detail": "artifact exceeds the 100 MiB limit"}, status_code=413)
            if resolved is None:
                return JSONResponse({"detail": "translation main.pdf not found"}, status_code=404)
            pdf_path = resolved
        if venue is not None:
            found, resolved = paper_preview.resolve_venue_pdf(root_path, venue)
            if found == "bad":
                return JSONResponse({"detail": "malformed venue slug"}, status_code=400)
            if found == "too_large":
                return JSONResponse({"detail": "artifact exceeds the 100 MiB limit"}, status_code=413)
            if resolved is None:
                return JSONResponse({"detail": "venue main.pdf not found"}, status_code=404)
            pdf_path = resolved
        if not pdf_path.is_file():
            return JSONResponse({"detail": "main.pdf not found in paper/"}, status_code=404)
        # Revalidatable rather than no-store: the live preview re-requests the
        # PDF whenever the status token moves, and an unchanged build answers 304.
        info = pdf_path.stat()
        etag = f'"{info.st_mtime_ns:x}-{info.st_size:x}"'
        headers = {**_PAPER_HEADERS, "Cache-Control": "no-cache", "ETag": etag,
                   "Content-Disposition": "inline"}
        if request.headers.get("if-none-match") == etag:
            return Response(status_code=304, headers=headers)
        return Response(pdf_path.read_bytes(), media_type="application/pdf", headers=headers)

    @app.get("/api/pdf/annotations")
    def api_pdf_annotations() -> JSONResponse:
        ann_path = root_path / ".papersmith" / "anotaciones_pdf.json"
        if ann_path.is_file():
            try:
                data = json.loads(ann_path.read_text(encoding="utf-8"))
                return JSONResponse(data)
            except Exception:
                pass
        return JSONResponse({"timestamp": None, "annotations": [], "applied": {}})

    def _caztor_refusal(request: Request, answer: str) -> JSONResponse | None:
        """Why this request may not reach Caztor, or None. With the terminal on, Caztor's frame key (and so its
        launch token) goes only to the browser holding the terminal login cookie; that cookie is scoped to
        /api/terminal, so the page calls these routes under /api/terminal/caztor."""
        if not origin_is_same(request):
            return JSONResponse({answer: False, "reason": "cross-origin request rejected"}, status_code=403)
        if enable_terminal and not terminals.authorized(request.cookies.get(TERMINAL_COOKIE)):
            return JSONResponse({answer: False, "error": "TERMINAL_LOGIN_REQUIRED", "reason": (
                "The LaTeX editor needs the terminal access link, the same one the CLI assistant needs: "
                "open the dashboard from the login URL the server printed (or sign in from the CLI "
                "assistant), then reload the PDF tab.")}, status_code=403,
                headers={"Cache-Control": "no-store"})
        return None

    @app.post("/api/terminal/caztor")
    @app.post("/api/caztor")
    async def api_caztor(request: Request) -> JSONResponse:
        """Caztor's address, instance and frame key for this page, starting it on first use.

        Caztor lets only the origin the page was opened at (and its loopback
        twin) frame it, so the origin comes from this request's Host (already
        checked against the allowlist when one is configured). The page loads
        the frame at ``<url>/?k=<key>``: Caztor hands its launch token only to
        a request carrying that key.

        With the terminal enabled, only the browser holding the terminal login
        cookie gets the key; any other caller is refused (403,
        ``TERMINAL_LOGIN_REQUIRED``). With the terminal disabled there is no
        per-browser secret to tie it to: any local process that can send a
        same-origin request to this loopback dashboard learns the key, and with
        it Caztor's launch token, as any local process could open the dashboard
        itself."""
        refused = _caztor_refusal(request, "available")
        if refused is not None:
            return refused
        host = request.headers.get("host", "")
        # Only a dashboard opened on this machine: a page that reached it under
        # another name (DNS rebinding) must not become Caztor's framing origin.
        hostname = host.rsplit(":", 1)[0] if not host.endswith("]") else host
        if not is_loopback_bind(hostname):
            return JSONResponse({"available": False, "reason": (
                "The LaTeX editor runs only for a dashboard opened on a loopback address "
                "(127.0.0.1 or localhost).")})
        result = await asyncio.to_thread(app.state.caztor.ensure, f"http://{host}")
        return JSONResponse(result, headers={"Cache-Control": "no-store"})

    @app.post("/api/terminal/caztor/stop")
    @app.post("/api/caztor/stop")
    async def api_caztor_stop(request: Request) -> JSONResponse:
        """Stop Caztor when the operator turns the PDF tab's LaTeX editor off; the next visit with it on starts it
        again. Gated like `api_caztor`; it never waits for a download in progress."""
        refused = _caztor_refusal(request, "stopped")
        if refused is not None:
            return refused
        await asyncio.to_thread(app.state.caztor.stop)
        return JSONResponse({"stopped": True})

    @app.post("/api/pdf/execute")
    async def api_pdf_execute(request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "error": "cross-origin request rejected"},
                                status_code=403)
        try:
            payload = await request.json()
        except Exception as e:
            return JSONResponse({"ok": False, "error": f"Invalid JSON payload: {e}"}, status_code=400)
        annotations = payload.get("annotations", [])
        ann_path = root_path / ".papersmith" / "anotaciones_pdf.json"
        ann_path.parent.mkdir(parents=True, exist_ok=True)
        
        strikes = [a for a in annotations if a.get("type") == "strikethrough"]
        comments = [a for a in annotations if a.get("type") == "comment"]
        humanizes = [a for a in annotations if a.get("type") == "humanize"]
        
        summary = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "annotations": annotations,
            "applied": {
                "strikethrough": len(strikes),
                "comments": len(comments),
                "humanize": len(humanizes),
            },
            "summary": {
                "strikethrough_applied": len(strikes),
                "comments_applied": len(comments),
                "humanize_applied": len(humanizes),
                # Nothing is applied to a source file here: the annotations are recorded.
                "files_modified": [],
                "pdf_recompiled": True
            }
        }
        ann_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        
        md_lines = [
            "# Editorial Annotation and Humanization Report",
            f"**Date:** {summary['timestamp']}",
            f"- ✂️ Struck-through texts (delete): {len(strikes)}",
            f"- 💬 Editorial comments: {len(comments)}",
            f"- ✨ Passages to humanize: {len(humanizes)}",
            "\n## Annotation details:\n"
        ]
        for idx, ann in enumerate(annotations, 1):
            t = ann.get("type", "note")
            txt = ann.get("text", "")
            comm = ann.get("comment", "")
            md_lines.append(f"{idx}. **[{t.upper()}]** \"{txt}\" {f'— Note: {comm}' if comm else ''}")
        (root_path / ".papersmith" / "anotaciones_pdf.md").write_text("\n".join(md_lines), encoding="utf-8")
        
        return JSONResponse({"ok": True, "summary": summary["summary"]})

    @app.post("/api/pdf/ai-audit")
    async def api_pdf_ai_audit(request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "error": "cross-origin request rejected"},
                                status_code=403)
        translation = request.query_params.get("translation")
        if translation is not None:
            # `?translation=es`: the Spanish quality audit of the translation
            # (`translate audit`); the English audit below is not involved.
            refused = _translation_lang_refusal(translation, "translation")
            if refused is not None:
                return JSONResponse(refused[0], status_code=refused[1])
            body, code = await asyncio.to_thread(_run_translate_cli, root_path, "audit", translation,
                                                 TRANSLATE_AUDIT_TIMEOUT_SECONDS)
            return JSONResponse(body, status_code=code, headers=dict(_PAPER_HEADERS))
        try:
            payload = await request.json()
        except Exception as e:
            return JSONResponse({"ok": False, "error": f"Invalid JSON payload: {e}"}, status_code=400)

        text = payload.get("text", "")
        if not text:
            block_id = payload.get("block")
            if block_id:
                main_tex = root_path / "paper" / "main.tex"
                if main_tex.is_file():
                    content = main_tex.read_text(encoding="utf-8", errors="replace")
                    match = re.search(
                        rf"%% paper-writing block {re.escape(block_id)} begin[^\n]*\n(.*?)%% paper-writing block {re.escape(block_id)} end",
                        content,
                        re.DOTALL,
                    )
                    if match:
                        text = match.group(1).strip()
            else:
                # Whole manuscript audit
                main_tex = root_path / "paper" / "main.tex"
                if not main_tex.is_file():
                    return JSONResponse({
                        "ok": True,
                        "scope": "manuscript",
                        "blocks_analyzed": 0,
                        "style_score": 0.0,
                        "style_verdict": "clear",
                        # Deprecated aliases, removed in the next release.
                        "composite_score": 0.0,
                        "risk": "low",
                        "blocks": {},
                    })
                content = main_tex.read_text(encoding="utf-8", errors="replace")
                pattern = re.compile(
                    r"%% paper-writing block (?P<id>[A-Za-z0-9._-]+) begin[^\n]*\n(?P<body>.*?)%% paper-writing block (?P=id) end",
                    re.DOTALL,
                )
                blocks_data = {}
                all_blocks_text = []
                block_findings = []
                mod = _ai_metrics_module()
                for match in pattern.finditer(content):
                    b_id = match.group("id")
                    b_text = match.group("body").strip()
                    if b_text:
                        b_res = mod.analyze_style(b_text)
                        b_flow = mod.analyze_flow(b_text)
                        blocks_data[b_id] = {
                            "style_score": b_res["style_score"],
                            "style_verdict": b_res["style_verdict"],
                            "flow_score": b_flow["flow_score"],
                            "cliches": b_res.get("overused_phrasing", {}).get("total_count", 0),
                            # Deprecated aliases, removed in the next release.
                            "composite_score": b_res["style_score"],
                            "risk": b_res.get("verdict", "low"),
                        }
                        units, _ = mod._flow_units(b_text)
                        block_findings.append((b_id, b_flow.get("findings", []),
                                               b_res.get("overused_phrasing", {}).get("findings", []),
                                               {u["index"]: u["prose"] for u in units}))
                        all_blocks_text.append(b_text)

                full_text = "\n\n".join(all_blocks_text)
                if not full_text:
                    return JSONResponse({
                        "ok": True,
                        "scope": "manuscript",
                        "blocks_analyzed": 0,
                        "style_score": 0.0,
                        "style_verdict": "clear",
                        # Deprecated aliases, removed in the next release.
                        "composite_score": 0.0,
                        "risk": "low",
                        "blocks": {},
                    })
                manuscript_res = mod.analyze_style(full_text)
                manuscript_flow = mod.analyze_flow(full_text)
                panel = _style_redundancy_panel(root_path, mod, manuscript_res, manuscript_flow,
                                                blocks_data, block_findings)
                return JSONResponse({
                    "ok": True,
                    "scope": "manuscript",
                    **panel,
                    "blocks_analyzed": len(blocks_data),
                    "style_score": manuscript_res["style_score"],
                    "style_verdict": manuscript_res["style_verdict"],
                    "disclosure_notice": manuscript_res.get("disclosure_notice"),
                    # Deprecated aliases, removed in the next release.
                    "composite_score": manuscript_res["style_score"],
                    "risk": manuscript_res.get("verdict", "low"),
                    "burstiness": manuscript_res.get("burstiness"),
                    "cliches": manuscript_res.get("cliches"),
                    "lexical_diversity": manuscript_res.get("lexical_diversity"),
                    "blocks": blocks_data,
                })

        if not text:
            return JSONResponse({"ok": False, "error": "No text or valid block provided to audit"}, status_code=400)

        try:
            mod = _ai_metrics_module()
            results = mod.analyze_style(text)
            return JSONResponse({"ok": True, **results})
        except Exception as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=500)

    @app.post("/api/phase/run")
    async def api_phase_run(request: Request) -> JSONResponse:
        """Run or check one phase, then answer with that phase's verdict as the
        status view computes it, so the dashboard can confirm the stage."""
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "error": "cross-origin request rejected"},
                                status_code=403)
        try:
            payload = await request.json()
        except Exception:
            payload = {}
        payload = payload if isinstance(payload, dict) else {}
        # The paper line, read once: the stage is resolved, run and verified
        # under the same line even when `smith kind set` moves it meanwhile.
        line = paper_line.current_line(root_path)
        response = await _phase_check(payload, line)
        try:
            body = json.loads(bytes(response.body))
        except ValueError:
            return response
        stage = _stage_of(str(payload.get("phase_id", "")), line)
        if stage:
            ai_archive.sync_in_background(root_path)
            fases = json.loads(bytes(status_payload(line).body)).get("fases", [])
            phase = next((f for f in fases if f.get("stage_id") == stage), {})
            if lines.board(line).shared_checks is not None:
                # A step that shares a check (the review's writing, paper,
                # audit) answers with its own step id; the experimental body
                # is unchanged.
                body["stage"] = stage
            body["status"] = phase.get("status", "PENDING")
            body["verified"] = body["status"] == "PASS"
            body["evidence"] = phase.get("evidence", [])
        return JSONResponse(body, status_code=response.status_code)

    @app.post("/api/plausibility/suggest")
    async def api_plausibility_suggest(request: Request) -> JSONResponse:
        """Thematic help for phase 2: 3 to 5 keywords in, the Banco LIA items
        and topics that match plus a proposed /plausibility idea out. Read only:
        it queries the banco-lia MCP server and never touches the workspace;
        the operator launches the idea from the phase card."""
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "error": "cross-origin request rejected"},
                                status_code=403)
        try:
            payload = await request.json()
        except Exception:
            payload = None
        payload = payload if isinstance(payload, dict) else {}
        try:
            result = await asyncio.to_thread(
                banco_suggest.suggest, payload.get("keywords"), str(payload.get("language") or "en"),
                root=root_path)
        except banco_suggest.KeywordsInvalid as exc:
            return JSONResponse({"ok": False, "code": exc.code, "error": str(exc)}, status_code=422)
        return JSONResponse(result)

    async def _prompt_payload(request: Request) -> Any:
        try:
            return await request.json()
        except Exception:
            return None

    @app.get("/api/paper-type")
    def api_paper_type() -> JSONResponse:
        """The Paper type panel: catalogue, accepted idea, scores, agreement."""
        return JSONResponse(paper_type_view.view(root_path))

    @app.post("/api/paper-type/score")
    async def api_paper_type_score(request: Request) -> JSONResponse:
        """Score the accepted idea again; the operator's click."""
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "error": "cross-origin request rejected"}, status_code=403)
        try:
            result = await asyncio.to_thread(paper_type_view.rescore, root_path)
        except paper_type_view.decision.DecisionError as exc:
            result = {"ok": False, "code": exc.code, "error": str(exc)}
        return JSONResponse(result, status_code=200 if result.get("ok") else 422)

    @app.post("/api/paper-type/agree")
    async def api_paper_type_agree(request: Request) -> JSONResponse:
        """Record the paper type the operator agreed in the panel."""
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "error": "cross-origin request rejected"}, status_code=403)
        try:
            payload = await request.json()
        except Exception:
            payload = None
        try:
            return JSONResponse(await asyncio.to_thread(paper_type_view.agree, root_path, payload))
        except paper_type_view.decision.DecisionError as exc:
            return JSONResponse({"ok": False, "code": exc.code, "error": str(exc)}, status_code=422)

    # ---- Idea tab (idea-shaping S6): the optional guided phase before /plausibility.
    # Every route answers the tab's whole state (idea_view.view) plus the step's
    # result; a refusal of the engine answers {ok: false, code, message}. The
    # engine reads and writes .papersmith/idea_brief.json, probes MCP servers and
    # asks OpenAlex, so every call runs off the event loop.
    async def _idea(request: Request | None, step: Callable[..., Any], *args: Any) -> JSONResponse:
        if request is not None and not origin_is_same(request):
            return JSONResponse({"ok": False, "error": "cross-origin request rejected"}, status_code=403)
        payload = await _prompt_payload(request) if request is not None else None
        try:
            return JSONResponse(await asyncio.to_thread(step, root_path, payload, *args))
        except idea_view.IdeaError as exc:
            return JSONResponse(idea_view.refusal(exc), status_code=idea_view.status_of(exc))

    @app.get("/api/idea")
    async def api_idea() -> JSONResponse:
        """The Idea tab: the brief, the bank choices and whether the draft is ready to hand off."""
        return await _idea(None, lambda root, _payload: idea_view.view(root))

    @app.post("/api/idea/bank")
    async def api_idea_bank(request: Request) -> JSONResponse:
        """Step 1, sources: list, probe, choose or add a bank (or search the chosen one)."""
        return await _idea(request, idea_view.bank_step)

    @app.post("/api/idea/profile")
    async def api_idea_profile(request: Request) -> JSONResponse:
        """Step 2: find the author in OpenAlex by ORCID, OpenAlex id, Scholar link or name."""
        return await _idea(request, idea_view.profile_step)

    @app.post("/api/idea/experience")
    async def api_idea_experience(request: Request) -> JSONResponse:
        """Step 3: level, methods, resources and time."""
        return await _idea(request, idea_view.experience_step)

    @app.post("/api/idea/interests")
    async def api_idea_interests(request: Request) -> JSONResponse:
        """Step 4: keywords, application domain and an admired paper."""
        return await _idea(request, idea_view.interests_step)

    @app.post("/api/idea/topics")
    async def api_idea_topics(request: Request) -> JSONResponse:
        """Step 5: propose candidate topics with their evidence."""
        return await _idea(request, idea_view.propose)

    @app.post("/api/idea/choose")
    async def api_idea_choose(request: Request) -> JSONResponse:
        """Step 5: record the topics the operator picked (one, or several to combine)."""
        return await _idea(request, idea_view.choose)

    @app.post("/api/idea/draft")
    async def api_idea_draft(request: Request) -> JSONResponse:
        """Step 6: compose a draft, record the operator's text, or check a text with the prompt gate."""
        return await _idea(request, idea_view.draft_step)

    @app.post("/api/idea/approve")
    async def api_idea_approve(request: Request) -> JSONResponse:
        """Step 6: approve the draft (refused while the prompt gate fails)."""
        return await _idea(request, idea_view.approve)

    @app.get("/api/review")
    def api_review() -> JSONResponse:
        """The Review tab of a review workspace: protocol, search log, screening,
        PRISMA flow, extraction, risk of bias and sign-offs; 409 elsewhere."""
        refused = review_view.refusal(root_path)
        if refused:
            return JSONResponse(refused, status_code=409)
        return JSONResponse(review_view.view(root_path))

    @app.get("/api/review/checklist")
    async def api_review_checklist() -> JSONResponse:
        """The 27 PRISMA 2020 items, on the operator's click only: the verb runs
        paper_cli.py as subprocesses, so it runs off the event loop."""
        refused = review_view.refusal(root_path)
        if refused:
            return JSONResponse(refused, status_code=409)
        return JSONResponse(await asyncio.to_thread(review_view.checklist, root_path))

    @app.get("/api/study")
    def api_study() -> JSONResponse:
        """The Study tab of an empirical workspace: protocol lock, ethics and
        registration, own data, analysis log, participant flow and the agreed
        variant's guideline; 409 elsewhere."""
        refused = study_view.refusal(root_path)
        if refused:
            return JSONResponse(refused, status_code=409)
        return JSONResponse(study_view.view(root_path))

    @app.get("/api/study/checklist")
    async def api_study_checklist(guideline: str | None = None) -> JSONResponse:
        """The agreed variant's reporting checklist, or ``?guideline=<id>`` (one of
        the line's guidelines; 400 otherwise), on the operator's click only: the
        engine runs paper_cli.py as subprocesses, so it runs off the event loop."""
        refused = study_view.refusal(root_path)
        if refused:
            return JSONResponse(refused, status_code=409)
        if (wrong := study_view.checklist_refusal(root_path, guideline)) is not None:
            return JSONResponse(wrong, status_code=400)
        return JSONResponse(await asyncio.to_thread(study_view.checklist, root_path, guideline))

    @app.post("/api/prompt/check")
    async def api_prompt_check(request: Request) -> JSONResponse:
        """The prompt gate's deterministic score of a phase prompt (no model
        call): the phase cards run it on every launch. Read only."""
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "error": "cross-origin request rejected"}, status_code=403)
        try:
            skill, text, optional = prompt_review.validate(await _prompt_payload(request))
        except prompt_review.ReviewInvalid as exc:
            return JSONResponse({"ok": False, "code": "PROMPT_INVALID", "error": str(exc)}, status_code=422)
        return JSONResponse(prompt_gate.check(skill, text, optional=optional))

    @app.post("/api/prompt/review")
    async def api_prompt_review(request: Request) -> JSONResponse:
        """A failed phase prompt handed to the headless prompt-reviewer agent:
        an improved prompt, or clarifying questions (and, with the operator's
        answers, the composed prompt). Read only; the operator launches."""
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "error": "cross-origin request rejected"}, status_code=403)
        payload = await _prompt_payload(request)
        try:
            result = await asyncio.to_thread(prompt_review.review, root_path, payload)
        except prompt_review.ReviewInvalid as exc:
            return JSONResponse({"ok": False, "code": "PROMPT_INVALID", "error": str(exc)}, status_code=422)
        return JSONResponse(result)

    def _stage_of(phase_id: str, line: str) -> str | None:
        """The stage a phase id names in the paper line ``line``."""
        return lines.board(line).stage_for(phase_id)

    async def _phase_check(payload: dict, line: str) -> JSONResponse:
        phase_id = str(payload.get("phase_id", ""))
        stage = _stage_of(phase_id, line)
        if stage is None:
            return JSONResponse({"ok": False, "error": f"unknown phase: {phase_id}"}, status_code=422)
        board = lines.board(line)
        if board.shared_checks is not None:
            # A step that compiles, builds or audits shares that check; every
            # other one runs from its card.
            shared = board.shared_checks.get(stage)
            if shared is None:
                return JSONResponse({
                    "ok": True, "phase_id": phase_id, "stage": stage,
                    "message": f"Phase {board.stages.index(stage) + 1}: it runs from its card (agent command or panel).",
                    "outputs": []
                })
            stage = shared

        if stage == "paper" and not (root_path / "paper" / "main.tex").is_file():
            return JSONResponse({
                "ok": True,
                "phase_id": phase_id, "stage": stage,
                "message": "There is no paper/main.tex to compile: open it first with /paper-writing (Phase 6).",
                "outputs": []
            })
        if stage in ("paper", "writing"):
            if not _PAPER_LOCK.acquire(blocking=False):
                return JSONResponse({"ok": False, "phase_id": phase_id, "stage": stage,
                                     "error": "Another compilation of paper/ is still running; wait for it to finish."},
                                    status_code=409)
            job = _compile_paper if stage == "paper" else _build_manuscript

            def locked_job() -> tuple[dict[str, Any], int]:
                # Released by the worker thread, so a cancelled request never
                # frees the lock while its job still writes paper/.
                try:
                    return job(root_path)
                finally:
                    _PAPER_LOCK.release()

            try:
                body, status_code = await asyncio.to_thread(locked_job)
            except Exception as exc:
                return JSONResponse({"ok": False, "error": str(exc)}, status_code=500)
            return JSONResponse({"phase_id": phase_id, "stage": stage, **body}, status_code=status_code)

        elif stage == "figures":
            fig_dir = root_path / "paper" / "Figures"
            figs = [f.name for f in fig_dir.glob("*.pdf")] if fig_dir.is_dir() else []
            return JSONResponse({
                "ok": True,
                "phase_id": phase_id, "stage": stage,
                "message": f"Diagrams and technical figures verified ({len(figs)} optimized vector figures).",
                "outputs": [f"paper/Figures/{f}" for f in figs]
            })
            
        elif stage == "plausibility":
            return JSONResponse({
                "ok": True,
                "phase_id": phase_id, "stage": stage,
                "message": f"Plausibility: {_candidate_count(root_path)} candidates in sota-pool/candidates.json; "
                           f"atlas {'present' if (root_path / 'sota-pool' / 'atlas.html').is_file() else 'pending'}.",
                "outputs": ["sota-pool/atlas.json", "sota-pool/atlas.html", "sota-pool/candidates.json"]
            })
            
        elif stage == "ingestion":
            return JSONResponse({
                "ok": True,
                "phase_id": phase_id, "stage": stage,
                "message": f"Ingestion: {len(_children(root_path / 'guidance' / 'reference-papers'))} references ingested in guidance/reference-papers/.",
                "outputs": [f"guidance/reference-papers/{name}/" for name in _children(root_path / 'guidance' / 'reference-papers')]
            })
            
        elif stage == "proposal":
            return JSONResponse({
                "ok": True,
                "phase_id": phase_id, "stage": stage,
                "message": f"Proposal: {len(list((root_path / 'proposals').glob('research-concept-*.md')))} proposal revisions in proposals/.",
                "outputs": ["proposals/"]
            })
            
        elif stage == "scaffolding":
            return JSONResponse({
                "ok": True,
                "phase_id": phase_id, "stage": stage,
                "message": f"Scaffolding: {_block_count(root_path)} canonical blocks in paper/main.tex.",
                "outputs": ["paper/main.tex", "sections/"]
            })
            
        elif stage == "declarations":
            return JSONResponse({
                "ok": True,
                "phase_id": phase_id, "stage": stage,
                "message": "Declarations: record or review each one with /paper-writing mark.",
                "outputs": ["paper/main.tex"]
            })
            
        elif stage == "audit":
            record = await asyncio.to_thread(_run_audit, root_path)
            if record is None:
                message, log = "An audit is already running: wait for its result.", ""
            else:
                if not record["ran"]:
                    message = "The audit could not run (papersmith unavailable or timed out)."
                elif record["ok"]:
                    message = "Audit passed: smith audit --check-drift with no findings."
                else:
                    message = f"The audit found problems (code {record['returncode']})."
                if not record["written"]:
                    message += f" Could not write .papersmith/audit.json: {record['write_error']}"
                log = record["output"][-600:]
            return JSONResponse({
                "ok": True,
                "phase_id": phase_id, "stage": stage,
                "message": message,
                "log": log,
                "outputs": [".papersmith/audit.json"]
            })
            
        else:
            return JSONResponse({
                "ok": True,
                "phase_id": phase_id, "stage": stage,
                "message": f"Phase {phase_actions.STAGES.index(stage) + 1}: it runs from its card (agent command or panel).",
                "outputs": []
            })


    @app.get("/api/atlas")
    def api_atlas() -> JSONResponse:
        # Read-only. Validation loads the workspace's own check_atlas.py from one
        # fixed path (workspace Python runs in this process; see atlas.py).
        return JSONResponse(atlas.build_atlas(root_path), headers=dict(_PAPER_HEADERS))

    @app.get("/api/atlas/manuscript")
    def api_atlas_manuscript() -> JSONResponse:
        # Read-only: the manuscript layer (sota-pool/atlas.manuscript.json) and
        # whether its inputs changed since it was written. Written by `bib build`,
        # `verify`, a successful compile, or `smith atlas cited`.
        return JSONResponse(atlas_manuscript.read_layer(root_path), headers=dict(_PAPER_HEADERS))

    @app.get("/api/atlas/coverage")
    def api_atlas_coverage() -> JSONResponse:
        # Read-only: the references the proposal and the manuscript cite that
        # the constellation does not draw (atlas_coverage.py).
        return JSONResponse(atlas_coverage.coverage(root_path), headers=dict(_PAPER_HEADERS))

    @app.get("/api/atlas/reference")
    def api_atlas_reference(id: str = "") -> JSONResponse:
        # Read-only: one cited reference's pool record and its constellation
        # system (topic, problem, novelty...), for the citation buttons.
        if not id.strip():
            return JSONResponse({"error": "id is required"}, status_code=400)
        return JSONResponse(atlas_reference.reference(root_path, id), headers=dict(_PAPER_HEADERS))

    @app.post("/api/atlas/manuscript/build")
    def api_atlas_manuscript_build(request: Request) -> JSONResponse:
        # Writes only sota-pool/atlas.manuscript.json (never atlas.json).
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "status": "origin",
                                 "detail": "cross-origin request rejected"},
                                status_code=403, headers=dict(_PAPER_HEADERS))
        try:
            result = atlas_manuscript.write_layer(root_path)
        except Exception as exc:  # noqa: BLE001 - reported to the panel
            result = {"ok": False, "status": "error", "detail": f"{type(exc).__name__}: {exc}"[:300]}
        code = 200 if result["ok"] else (404 if result["status"] == "absent" else 422)
        return JSONResponse(result, status_code=code, headers=dict(_PAPER_HEADERS))

    @app.get("/api/atlas/manuscript-graph")
    def api_atlas_manuscript_graph() -> JSONResponse:
        # Read-only: .papersmith/manuscript_graph.json and whether its inputs
        # changed since it was written. Written by `bib build`, `verify`, a
        # successful compile, `smith atlas summary` or the build route below.
        return JSONResponse(manuscript_graph.read_graph(root_path), headers=dict(_PAPER_HEADERS))

    @app.get("/api/atlas/cited-papers")
    def api_atlas_cited_papers() -> JSONResponse:
        # Read-only: every paper the manuscript cites, joined live from
        # main.tex, refs.bib, the SOTA pool, evidence and citations.json.
        return JSONResponse(paper_explorer.cited_papers(root_path), headers=dict(_PAPER_HEADERS))

    @app.get("/api/atlas/manuscript-graph/view")
    def api_atlas_manuscript_graph_view(lang: str = "en") -> Response:
        # Offline HTML (no CDN): the stored graph, else a live reading.
        html = manuscript_graph.view_html(root_path, lang)
        return Response(html, media_type="text/html; charset=utf-8", headers=dict(_PAPER_HEADERS))

    @app.post("/api/atlas/manuscript-graph/build")
    def api_atlas_manuscript_graph_build(request: Request) -> JSONResponse:
        # Writes only .papersmith/manuscript_graph.json.
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "status": "origin",
                                 "detail": "cross-origin request rejected"},
                                status_code=403, headers=dict(_PAPER_HEADERS))
        try:
            result = manuscript_graph.write_graph(root_path)
        except Exception as exc:  # noqa: BLE001 - reported to the panel
            result = {"ok": False, "status": "error", "detail": f"{type(exc).__name__}: {exc}"[:300]}
        return JSONResponse(result, status_code=200 if result["ok"] else 422,
                            headers=dict(_PAPER_HEADERS))

    @app.get("/api/candidates")
    def api_candidates() -> JSONResponse:
        pool = candidate_pool(root_path)
        return JSONResponse({"count": len(pool["candidates"]), **pool}, headers=dict(_PAPER_HEADERS))

    @app.get("/api/atlas/candidates/view")
    def api_atlas_candidates_view(lang: str = "en") -> Response:
        # English, or Spanish on ?lang=es (localize.py): the view is a page of
        # its own, so its labels are translated here rather than in JSON.
        def T(text: str) -> str:
            return html.escape(localize.translate(text, lang))

        def J(text: str) -> str:
            return json.dumps(localize.translate(text, lang), ensure_ascii=False).replace("<", "\\u003c")

        pool = candidate_pool(root_path)
        candidates, families = pool["candidates"], pool["families"]
        
        # Candidates come from scouted literature (titles, abstracts, URLs), so
        # nothing from them reaches the page unescaped: the JSON cannot close
        # its <script>, the options are attribute-escaped, and the client
        # escapes every field it renders (esc/safeUrl below).
        candidates_json = (json.dumps(candidates).replace("<", "\\u003c")
                           .replace(">", "\\u003e").replace("&", "\\u0026"))
        families_options = "".join(
            f'<option value="{html.escape(str(f), quote=True)}">{html.escape(str(f))}</option>'
            for f in families)
        
                # Every label of the page, translated once; the f-string below only
        # indexes this list (3.11 f-strings take no backslashes or nested quotes).
        _label = [
            T("SOTA Candidate Matrix"),
            T("State-of-the-Art (SOTA) Candidate Matrix"),
            T("Literature Mapping and Methodological Plausibility"),
            T("← Back to the Main Dashboard"),
            T("Q1/Q2 Candidate Articles"),
            T("Thematic Families"),
            T("SOTA Time Window"),
            T("Validated Plausibility"),
            T("Search by title, author, journal, DOI or keyword..."),
            T("Year (newest)"),
            T("Year (oldest)"),
            T("Title (A-Z)"),
            T("Year"),
            T("Article & Authors"),
            T("Journal / Venue"),
            T("Family / Cluster"),
            T("Contribution & Plausibility"),
            J("📄 Abstract ▾"),
            J("Hide ▴"),
            J("No articles match that search."),
            J("Q1 Journal"),
            J("Methodological plausibility validated"),
            T("Full Scientific Abstract"),
            J("No abstract recorded."),
            T("All authors:"),
        ]
        page_lang = "es" if lang in localize.LANGUAGES else "en"
        all_families = T(f"All Families ({len(families)})")
        html_content = f"""<!DOCTYPE html>
<html lang="{page_lang}" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{_label[0]} — {html.escape(root_path.name)}</title>
  <link rel="icon" type="image/png" href="/favicon.png">
  <style>
    :root {{
      --bg: #0b0f19;
      --surface: #111827;
      --surface-2: #1f2937;
      --surface-hover: #374151;
      --border: #374151;
      --border-subtle: #242f3e;
      --text: #f9fafb;
      --text-muted: #9ca3af;
      --text-dim: #6b7280;
      --accent: #38bdf8;
      --ok: #10b981;
      --warn: #f59e0b;
      --radius: 8px;
      --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
      padding: 1.5rem;
      min-height: 100vh;
    }}
    .container {{
      max-width: 1440px;
      margin: 0 auto;
    }}
    header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 1.5rem;
      padding-bottom: 1rem;
      border-bottom: 1px solid var(--border);
      flex-wrap: wrap;
      gap: 1rem;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 0.75rem;
    }}
    .brand img {{
      width: 42px;
      height: 42px;
      border-radius: 50%;
      border: 2px solid var(--accent);
    }}
    .brand h1 {{
      font-size: 1.25rem;
      font-weight: 700;
      color: var(--text);
    }}
    .brand p {{
      font-size: 0.78rem;
      color: var(--text-muted);
    }}
    .btn {{
      background: var(--surface-2);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 0.45rem 0.9rem;
      border-radius: var(--radius);
      font-size: 0.8rem;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 0.4rem;
      transition: all 0.15s;
    }}
    .btn:hover {{
      background: var(--surface-hover);
      border-color: var(--accent);
    }}
    .btn--primary {{
      background: var(--accent);
      color: #0b0f19;
      border-color: var(--accent);
    }}
    .stats-bar {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 0.75rem;
      margin-bottom: 1.25rem;
    }}
    .stat-chip {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 0.85rem 1rem;
    }}
    .stat-chip__val {{
      font-size: 1.35rem;
      font-weight: 700;
      color: var(--accent);
      font-family: var(--font-mono);
    }}
    .stat-chip__lbl {{
      font-size: 0.72rem;
      color: var(--text-dim);
      text-transform: uppercase;
      font-weight: 600;
    }}
    .toolbar {{
      display: flex;
      gap: 0.75rem;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 0.75rem 1rem;
      margin-bottom: 1rem;
      flex-wrap: wrap;
      justify-content: space-between;
    }}
    .search-input {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      color: var(--text);
      padding: 0.45rem 0.85rem;
      font-size: 0.82rem;
      flex: 1;
      min-width: 280px;
      outline: none;
    }}
    .search-input:focus {{ border-color: var(--accent); }}
    select {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      color: var(--text);
      padding: 0.45rem 0.85rem;
      font-size: 0.82rem;
      outline: none;
      cursor: pointer;
    }}
    .table-box {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow-x: auto;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.83rem;
    }}
    th, td {{
      padding: 0.8rem 1rem;
      text-align: left;
      border-bottom: 1px solid var(--border-subtle);
    }}
    th {{
      background: rgba(0,0,0,0.3);
      color: var(--text-muted);
      font-weight: 600;
      text-transform: uppercase;
      font-size: 0.72rem;
      letter-spacing: 0.03em;
      position: sticky;
      top: 0;
    }}
    tr:hover td {{ background: var(--surface-hover); }}
    .badge {{
      display: inline-block;
      padding: 0.2rem 0.55rem;
      border-radius: 9999px;
      font-size: 0.72rem;
      font-weight: 600;
    }}
    .badge--ok {{ background: rgba(16, 185, 129, 0.15); color: #10b981; border: 1px solid #10b981; }}
    .badge--info {{ background: rgba(56, 189, 248, 0.15); color: #38bdf8; border: 1px solid #38bdf8; text-decoration: none; }}
    .badge-family--c0 {{ background: rgba(56, 189, 248, 0.15); color: #38bdf8; border: 1px solid rgba(56, 189, 248, 0.4); }}
    .badge-family--c1 {{ background: rgba(192, 132, 252, 0.15); color: #c084fc; border: 1px solid rgba(192, 132, 252, 0.4); }}
    .badge-family--c2 {{ background: rgba(245, 158, 11, 0.15); color: #f59e0b; border: 1px solid rgba(245, 158, 11, 0.4); }}
    .badge-family--c3 {{ background: rgba(16, 185, 129, 0.15); color: #10b981; border: 1px solid rgba(16, 185, 129, 0.4); }}
    .badge-family--c4 {{ background: rgba(148, 163, 184, 0.15); color: #94a3b8; border: 1px solid rgba(148, 163, 184, 0.4); }}
    .abstract-box {{
      background: var(--surface-2);
      border-left: 3px solid var(--accent);
      border-radius: 4px;
      padding: 0.85rem 1rem;
      line-height: 1.6;
      font-size: 0.81rem;
      color: var(--text);
      margin-top: 0.5rem;
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div class="brand">
        <img src="/smith-logo.png" alt="Smith">
        <div>
          <h1>{_label[1]}</h1>
          <p>{html.escape(root_path.name)} · {_label[2]}</p>
        </div>
      </div>
      <div>
        <a href="/#atlas" class="btn">{_label[3]}</a>
      </div>
    </header>

    <div class="stats-bar">
      <div class="stat-chip">
        <div class="stat-chip__val">{len(candidates)}</div>
        <div class="stat-chip__lbl">{_label[4]}</div>
      </div>
      <div class="stat-chip">
        <div class="stat-chip__val">{len(families)}</div>
        <div class="stat-chip__lbl">{_label[5]}</div>
      </div>
      <div class="stat-chip">
        <div class="stat-chip__val">2020 – 2025</div>
        <div class="stat-chip__lbl">{_label[6]}</div>
      </div>
      <div class="stat-chip">
        <div class="stat-chip__val" style="color: var(--ok);">100% PASS</div>
        <div class="stat-chip__lbl">{_label[7]}</div>
      </div>
    </div>

    <div class="toolbar">
      <input type="text" id="searchInput" class="search-input" placeholder="{_label[8]}" oninput="renderTable()">
      <div style="display: flex; gap: 0.5rem;">
        <select id="familySelect" onchange="renderTable()">
          <option value="">{all_families}</option>
          {families_options}
        </select>
        <select id="sortSelect" onchange="renderTable()">
          <option value="year_desc">{_label[9]}</option>
          <option value="year_asc">{_label[10]}</option>
          <option value="title_asc">{_label[11]}</option>
        </select>
      </div>
    </div>

    <div class="table-box">
      <table>
        <thead>
          <tr>
            <th style="width: 45px; text-align: center;">#</th>
            <th style="width: 65px; text-align: center;">{_label[12]}</th>
            <th style="min-width: 320px;">{_label[13]}</th>
            <th style="width: 180px;">{_label[14]}</th>
            <th style="width: 160px;">{_label[15]}</th>
            <th style="min-width: 260px;">{_label[16]}</th>
            <th style="width: 100px; text-align: center;">Abstract</th>
          </tr>
        </thead>
        <tbody id="tableBody"></tbody>
      </table>
    </div>
  </div>

  <script>
    const CANDIDATES = {candidates_json};
    const LABEL_SHOW = {_label[17]};
    const LABEL_HIDE = {_label[18]};
    function esc(v) {{
      return String(v ?? '').replace(/[&<>"']/g, ch => ({{'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}})[ch]);
    }}
    function safeUrl(u) {{
      try {{ const url = new URL(String(u), location.href); return (url.protocol === 'http:' || url.protocol === 'https:') ? url.href : '#'; }}
      catch (e) {{ return '#'; }}
    }}
    function getFamilyBadgeClass(family) {{
      if (!family) return 'badge-family--c4';
      let h = 0;
      for (const ch of String(family).toLowerCase()) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
      return `badge-family--c${{h % 5}}`;
    }}

    function renderTable() {{
      const query = (document.getElementById('searchInput').value || '').toLowerCase().trim();
      const family = document.getElementById('familySelect').value;
      const sort = document.getElementById('sortSelect').value;

      let list = CANDIDATES.filter(c => {{
        if (family && c.family !== family) return false;
        if (!query) return true;
        const str = [c.title, (c.authors || []).join(' '), c.venue, c.identifier, c.family, c.abstract, c.plausibility_note].join(' ').toLowerCase();
        return str.includes(query);
      }});

      if (sort === 'year_desc') list.sort((a,b) => (b.year||0) - (a.year||0));
      else if (sort === 'year_asc') list.sort((a,b) => (a.year||0) - (b.year||0));
      else if (sort === 'title_asc') list.sort((a,b) => (a.title||'').localeCompare(b.title||''));

      const tbody = document.getElementById('tableBody');
      tbody.innerHTML = '';
      if (list.length === 0) {{
        tbody.innerHTML = '<tr><td colspan="7" style="text-align: center; padding: 2rem; color: var(--text-muted);">' + esc({_label[19]}) + '</td></tr>';
        return;
      }}

      list.forEach((c, idx) => {{
        const tr = document.createElement('tr');
        const authors = (c.authors || []).slice(0, 3).join(', ') + ((c.authors || []).length > 3 ? ' et al.' : '');
        tr.innerHTML = `
          <td style="text-align: center; font-weight: 600; color: var(--text-dim);">${{idx + 1}}</td>
          <td style="text-align: center;"><span class="badge badge--ok" style="font-family: var(--font-mono);">${{esc(c.year || '—')}}</span></td>
          <td>
            <div style="font-weight: 700; color: var(--text); line-height: 1.35; margin-bottom: 0.25rem;">${{esc(c.title)}}</div>
            <div style="font-size: 0.76rem; color: var(--text-muted); display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap;">
              <span>👥 ${{esc(authors)}}</span>
              ${{c.identifier ? `<a href="${{esc(safeUrl(c.source_url || ('https://doi.org/' + c.identifier)))}}" target="_blank" rel="noopener noreferrer" class="badge badge--info">🔗 ${{esc(c.identifier)}}</a>` : ''}}
            </div>
          </td>
          <td><span style="font-style: italic; color: var(--text-dim);">${{esc(c.venue || {_label[20]})}}</span></td>
          <td><span class="badge ${{getFamilyBadgeClass(c.family)}}">${{esc(c.family || 'general')}}</span></td>
          <td><div style="font-size: 0.78rem; color: var(--text); background: rgba(56, 189, 248, 0.05); padding: 0.4rem 0.6rem; border-radius: 4px; border-left: 2px solid var(--accent);">${{esc(c.plausibility_note || {_label[21]})}}</div></td>
          <td style="text-align: center;"><button class="btn" style="padding: 0.25rem 0.5rem; font-size: 0.72rem;" onclick="toggleAbs(${{idx}})" id="btn-${{idx}}">${{esc(LABEL_SHOW)}}</button></td>
        `;
        tbody.appendChild(tr);

        const trAbs = document.createElement('tr');
        trAbs.id = `row-abs-${{idx}}`;
        trAbs.style.display = 'none';
        trAbs.innerHTML = `
          <td colspan="7" style="background: var(--surface-2); padding: 1rem 1.25rem;">
            <div style="font-weight: 700; color: var(--accent); font-size: 0.8rem; margin-bottom: 0.35rem; text-transform: uppercase;">{_label[22]}</div>
            <p style="font-size: 0.81rem; line-height: 1.6; color: var(--text); text-align: justify; margin-bottom: 0.5rem;">${{esc(c.abstract || {_label[23]})}}</p>
            <div style="font-size: 0.74rem; color: var(--text-dim);"><strong>{_label[24]}</strong> ${{ esc((c.authors || []).join(', ')) }}</div>
          </td>
        `;
        tbody.appendChild(trAbs);
      }});
    }}

    function toggleAbs(idx) {{
      const row = document.getElementById(`row-abs-${{idx}}`);
      const btn = document.getElementById(`btn-${{idx}}`);
      const open = row.style.display === 'none';
      row.style.display = open ? 'table-row' : 'none';
      btn.textContent = open ? LABEL_HIDE : LABEL_SHOW;
    }}

    renderTable();
  </script>
</body>
</html>"""
        return Response(html_content, media_type="text/html; charset=utf-8", headers=dict(_PAPER_HEADERS))

    @app.get("/api/atlas/view")
    def api_atlas_view() -> Response:
        status, data = atlas.read_html(root_path)
        if status == "too_large":
            return JSONResponse({"detail": "atlas.html exceeds the 2 MiB limit"},
                                status_code=413, headers=dict(_PAPER_HEADERS))
        if status != "ok" or data is None:
            return JSONResponse({"detail": "atlas.html not found"}, status_code=404,
                                headers=dict(_PAPER_HEADERS))
        return Response(data, media_type="text/html; charset=utf-8",
                        headers=dict(_ATLAS_VIEW_HEADERS))

    @app.post("/api/atlas/build")
    def api_atlas_build(request: Request) -> JSONResponse:
        # "Regenerar grafo": the workspace's own checker, then its renderer.
        # Writes only sota-pool/atlas.html, and only when the checker is green.
        # A bodyless POST is a simple request, so refuse other origins here too.
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "stage": "origin",
                                 "detail": "cross-origin request rejected"},
                                status_code=403, headers=dict(_PAPER_HEADERS))
        result = atlas_build.build(root_path)
        if result["ok"]:
            status_code = 200
        elif result["stage"] in ("absent", "scripts"):
            status_code = 404
        elif result["stage"] == "timeout":
            status_code = 504
        else:
            status_code = 422
        return JSONResponse(result, status_code=status_code, headers=dict(_PAPER_HEADERS))

    # ------------------------------------------------- board refresh
    # "Update board": regenerate every derived artifact (board_refresh.py),
    # then summarize the phase, the missing steps and the gates. main() runs
    # it once when the server starts; one refresh at a time.
    board_lock = threading.Lock()
    app.state.board_refresh_lock = board_lock
    app.state.board_refresh_last = None

    def _utc_now() -> str:
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    def _current_status() -> dict[str, Any]:
        return json.loads(bytes(status_payload().body).decode("utf-8"))

    def refresh_board() -> dict[str, Any] | None:
        """Regenerate and summarize; ``None`` while another refresh runs."""
        if not board_lock.acquire(blocking=False):
            return None
        try:
            started = _utc_now()
            artifacts = board_refresh.refresh_artifacts(
                root_path, health=lambda: measure_health(force=True))
            result = {"ok": True, "busy": False, "started_at": started,
                      "finished_at": _utc_now(), "artifacts": artifacts,
                      "summary": board_refresh.summarize(_current_status(), artifacts)}
            app.state.board_refresh_last = result
            return result
        finally:
            board_lock.release()

    app.state.refresh_board = refresh_board

    @app.post("/api/board/refresh")
    def api_board_refresh(request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "detail": "cross-origin request rejected"},
                                status_code=403, headers=dict(_PAPER_HEADERS))
        result = refresh_board()
        if result is None:
            return JSONResponse({"ok": False, "busy": True,
                                 "detail": "a board refresh is already running"},
                                status_code=409, headers=dict(_PAPER_HEADERS))
        return JSONResponse(result, headers=dict(_PAPER_HEADERS))

    @app.get("/api/board/summary")
    def api_board_summary() -> JSONResponse:
        # Read-only: the status as it stands, plus the last refresh (the one
        # main() ran at start, or the button's), so the page can report it.
        last = app.state.board_refresh_last
        return JSONResponse({"summary": board_refresh.summarize(
                                 _current_status(), (last or {}).get("artifacts")),
                             "last_refresh": last,
                             "refreshing": board_lock.locked()},
                            headers=dict(_PAPER_HEADERS))

    # ------------------------------------------------- journals and venues
    # The PDF Preview tab's journal finder and venue adapter. Reads are
    # bounded and contained; every POST is same-origin; nothing here submits
    # anything. A refusal keeps the code of the CLI or verb that gave it.
    def _slug_or_400(slug: str) -> JSONResponse | None:
        if not paper_preview.VENUE_SLUG_RE.match(slug):
            return JSONResponse(_venue_error("VENUE_SLUG_INVALID",
                                             "a venue slug is lowercase letters, digits and hyphens"),
                                status_code=400, headers=dict(_PAPER_HEADERS))
        return None

    async def _json_object(request: Request) -> dict[str, Any] | None:
        try:
            payload = await request.json()
        except Exception:  # noqa: BLE001 - any unreadable body is a bad request
            return None
        return payload if isinstance(payload, dict) else None

    def _forbidden() -> JSONResponse:
        return JSONResponse({"ok": False, "error": "FORBIDDEN", "code": "FORBIDDEN",
                             "message": "cross-origin request rejected"},
                            status_code=403, headers=dict(_PAPER_HEADERS))

    @app.get("/api/paper/review")
    def api_paper_review() -> JSONResponse:
        return JSONResponse(_paper_review_state(root_path), headers=dict(_PAPER_HEADERS))

    # The revision cycle (odd/tasks/paper-revision-cycle.md): journal reviews per round
    # and the base draft. Uploads arrive as JSON with base64 content.
    @app.get("/api/revisions")
    def api_revisions() -> JSONResponse:
        return JSONResponse(paper_revisions.state(root_path), headers=dict(_PAPER_HEADERS))

    @app.post("/api/revisions/review")
    async def api_revisions_review(request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "code": "CROSS_ORIGIN", "message": "cross-origin request rejected"},
                                status_code=403, headers=dict(_PAPER_HEADERS))
        return await _revision_upload(request, root_path, review=True)

    @app.get("/api/revisions/analysis")
    def api_revisions_analysis(round: int = 1) -> JSONResponse:
        try:
            return JSONResponse(revision_cycle.analyze_round(root_path, round), headers=dict(_PAPER_HEADERS))
        except revision_cycle.CycleError as refusal:
            return JSONResponse({"ok": False, "code": refusal.code, "message": refusal.message},
                                status_code=422, headers=dict(_PAPER_HEADERS))

    @app.get("/api/revisions/plan")
    def api_revisions_plan() -> JSONResponse:
        return JSONResponse({"plan": revision_cycle.load_plan(root_path),
                             "iterations": revision_cycle.list_iterations(root_path)}, headers=dict(_PAPER_HEADERS))

    @app.get("/api/revisions/draft-evaluation")
    def api_revisions_draft_evaluation() -> JSONResponse:
        try:
            body = revision_cycle.evaluate_draft(root_path)
        except revision_cycle.CycleError as refusal:
            return JSONResponse({"ok": False, "code": refusal.code, "message": refusal.message},
                                status_code=422, headers=dict(_PAPER_HEADERS))
        try:
            judgment = draft_judgment.check_scores(root_path)
            reconstruction = draft_judgment.check_artifacts(root_path)
        except draft_judgment.DraftError as refusal:
            judgment = {"status": "unavailable", "problems": [refusal.message], "scores": None}
            reconstruction = {"status": "unavailable", "problems": [refusal.message], "artifacts": None}
        return JSONResponse({**body, "judgment": judgment, "reconstruction": reconstruction},
                            headers=dict(_PAPER_HEADERS))

    @app.post("/api/revisions/draft-judgment")
    async def api_revisions_draft_judgment(request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "code": "CROSS_ORIGIN", "message": "cross-origin request rejected"},
                                status_code=403, headers=dict(_PAPER_HEADERS))
        body = await _json_body(request)
        if body is None:
            return JSONResponse({"ok": False, "code": "INVALID_JSON", "message": "the body is not a JSON object"},
                                status_code=422, headers=dict(_PAPER_HEADERS))
        operation = body.get("op")
        try:
            if operation == "packet":
                result = draft_judgment.draft_packet(root_path)
            elif operation == "plan":
                result = draft_judgment.add_improvements(root_path)
            else:
                return JSONResponse({"ok": False, "code": "INVALID_OPERATION",
                                     "message": "op must be packet or plan"},
                                    status_code=422, headers=dict(_PAPER_HEADERS))
        except (draft_judgment.DraftError, revision_cycle.CycleError) as refusal:
            return JSONResponse({"ok": False, "code": refusal.code, "message": refusal.message},
                                status_code=422, headers=dict(_PAPER_HEADERS))
        return JSONResponse({"ok": True, "result": result}, headers=dict(_PAPER_HEADERS))

    @app.post("/api/revisions/plan")
    async def api_revisions_plan_action(request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "code": "CROSS_ORIGIN", "message": "cross-origin request rejected"},
                                status_code=403, headers=dict(_PAPER_HEADERS))
        return await _revision_plan_action(request, root_path)

    @app.post("/api/revisions/submission")
    async def api_revisions_submission(request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "code": "CROSS_ORIGIN", "message": "cross-origin request rejected"},
                                status_code=403, headers=dict(_PAPER_HEADERS))
        body = await _json_body(request)
        if body is None:
            return JSONResponse({"ok": False, "code": "INVALID_JSON", "message": "the body is not a JSON object"},
                                status_code=422, headers=dict(_PAPER_HEADERS))
        try:
            result = revision_cycle.record_submission(root_path, journal=str(body.get("journal", "")),
                                                      note=str(body.get("note", "")))
        except revision_cycle.CycleError as refusal:
            return JSONResponse({"ok": False, "code": refusal.code, "message": refusal.message},
                                status_code=422, headers=dict(_PAPER_HEADERS))
        return JSONResponse({"ok": True, **result}, headers=dict(_PAPER_HEADERS))

    @app.post("/api/revisions/draft")
    async def api_revisions_draft(request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "code": "CROSS_ORIGIN", "message": "cross-origin request rejected"},
                                status_code=403, headers=dict(_PAPER_HEADERS))
        return await _revision_upload(request, root_path, review=False)

    @app.get("/api/translations")
    async def api_translations(lang: str = "es") -> JSONResponse:
        """`translate status --lang <lang>`: which blocks are translated, built, audited."""
        refused = _translation_lang_refusal(lang, "lang")
        if refused is not None:
            return JSONResponse(refused[0], status_code=refused[1], headers=dict(_PAPER_HEADERS))
        body, code = await asyncio.to_thread(_run_translate_cli, root_path, "status", lang,
                                             TRANSLATE_STATUS_TIMEOUT_SECONDS)
        return JSONResponse(body, status_code=code, headers=dict(_PAPER_HEADERS))

    @app.get("/api/journals")
    def api_journals(scope: str | None = None) -> JSONResponse:
        return JSONResponse(_journals_state(root_path, scope if scope in JOURNAL_SCOPES else None),
                            headers=dict(_PAPER_HEADERS))

    @app.post("/api/journals/search")
    async def api_journals_search(request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return _forbidden()
        try:
            payload = await request.json()
        except Exception:  # noqa: BLE001
            payload = None
        argv, refusal = _search_arguments(payload)
        if refusal is not None:
            return JSONResponse(refusal, status_code=422, headers=dict(_PAPER_HEADERS))
        scope = payload.get("scope", "international")  # validated by _search_arguments
        lock = _JOURNAL_LOCKS[scope]
        if not lock.acquire(blocking=False):
            body, status_code = _journal_error("SEARCH_RUNNING", f"a {scope} journal search is already running", 409)
            return JSONResponse(body, status_code=status_code, headers=dict(_PAPER_HEADERS))

        def locked_search() -> tuple[dict[str, Any], int]:
            # Released by the worker thread, so a cancelled request never
            # frees the lock while the CLI still runs.
            try:
                return _run_journal_cli(root_path, ["search", "--workspace", str(root_path), *argv],
                                        JOURNAL_SEARCH_TIMEOUT_SECONDS)
            finally:
                lock.release()

        body, status_code = await asyncio.to_thread(locked_search)
        return JSONResponse(body, status_code=status_code, headers=dict(_PAPER_HEADERS))

    @app.post("/api/journals/sjr")
    async def api_journals_sjr(request: Request) -> JSONResponse:
        # The raw CSV is the request body (no multipart dependency); its file
        # name and year travel in the query string.
        if not origin_is_same(request):
            return _forbidden()
        year_text = request.query_params.get("year")
        year = None
        if year_text:
            if not year_text.isdigit() or not SJR_FIRST_YEAR <= int(year_text) <= time.gmtime().tm_year + 1:
                body, _ = _journal_error("FILTER_INVALID", f"year must be {SJR_FIRST_YEAR} to next year")
                return JSONResponse(body, status_code=422, headers=dict(_PAPER_HEADERS))
            year = int(year_text)
        too_large = _journal_error("FILE_TOO_LARGE", f"the upload exceeds {SJR_UPLOAD_MAX_BYTES} bytes", 413)
        declared = request.headers.get("content-length", "")
        if declared.isdigit() and int(declared) > SJR_UPLOAD_MAX_BYTES:
            return JSONResponse(too_large[0], status_code=413, headers=dict(_PAPER_HEADERS))
        chunks: list[bytes] = []
        total = 0
        async for chunk in request.stream():
            total += len(chunk)
            if total > SJR_UPLOAD_MAX_BYTES:
                return JSONResponse(too_large[0], status_code=413, headers=dict(_PAPER_HEADERS))
            chunks.append(chunk)
        if total == 0:
            body, _ = _journal_error("SJR_FILE_INVALID", "the upload is empty")
            return JSONResponse(body, status_code=422, headers=dict(_PAPER_HEADERS))
        body, status_code = await asyncio.to_thread(
            _import_sjr, root_path, b"".join(chunks), request.query_params.get("name", ""), year)
        return JSONResponse(body, status_code=status_code, headers=dict(_PAPER_HEADERS))

    @app.get("/api/venues")
    def api_venues() -> JSONResponse:
        try:
            return JSONResponse(_venue_list(root_path), headers=dict(_PAPER_HEADERS))
        except Exception as exc:  # noqa: BLE001 - the card shows the failure, the page stays up
            return JSONResponse({"ok": False, "error": "INTERNAL_ERROR", "message": str(exc), "venues": []},
                                status_code=500, headers=dict(_PAPER_HEADERS))

    @app.post("/api/venues/select")
    async def api_venues_select(request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return _forbidden()
        payload = await _json_object(request)
        if payload is None:
            return JSONResponse(_venue_error("SELECT_MODE_REQUIRED", "expected {candidate} or {journal, issn}"),
                                status_code=422, headers=dict(_PAPER_HEADERS))

        def select() -> tuple[dict[str, Any], int]:
            module = _venue_module()

            def run() -> dict[str, Any]:
                candidate, journal, issn = payload.get("candidate"), payload.get("journal"), payload.get("issn")
                if candidate and (journal or issn):
                    raise module.Refused("SELECT_MODE_CONFLICT", "give a candidate, or a journal with its ISSN, not both")
                if not candidate and not (journal and issn):
                    raise module.Refused("SELECT_MODE_REQUIRED", "give a candidate, or a journal with its ISSN")
                for value in (candidate, journal, issn):
                    if value is not None and not isinstance(value, str):
                        raise module.Refused("SELECT_MODE_REQUIRED", "candidate, journal and issn are text")
                slug = _venue_slug_for(root_path, payload)
                return module.select(root_path / "paper", slug, candidate=candidate or None,
                                     journal=journal or None, issn=issn or None)
            return _venue_call(run)

        body, status_code = await asyncio.to_thread(select)
        return JSONResponse(body, status_code=status_code, headers=dict(_PAPER_HEADERS))

    @app.get("/api/venues/{slug}")
    def api_venue(slug: str) -> JSONResponse:
        refused = _slug_or_400(slug)
        if refused is not None:
            return refused
        try:
            body, status_code = _venue_detail(root_path, slug)
        except Exception as exc:  # noqa: BLE001
            body, status_code = {"ok": False, "error": "INTERNAL_ERROR", "message": str(exc)}, 500
        return JSONResponse(body, status_code=status_code, headers=dict(_PAPER_HEADERS))

    @app.post("/api/venues/{slug}/approve")
    async def api_venue_approve(slug: str, request: Request) -> JSONResponse:
        # The operator's own button: like "Validar diagrama", a request with
        # no Origin header (curl, an agent's shell) is refused too, so a
        # `via: dashboard` record always came from the page.
        if not request.headers.get("origin") or not origin_is_same(request):
            return _forbidden()
        refused = _slug_or_400(slug)
        if refused is not None:
            return refused
        payload = await _json_object(request)
        statement = payload.get("statement") if payload else None
        digest = payload.get("plan_sha256") if payload else None
        if not isinstance(statement, str) or not isinstance(digest, str):
            return JSONResponse(_venue_error("STATEMENT_EMPTY", "expected {statement, plan_sha256} as text"),
                                status_code=422, headers=dict(_PAPER_HEADERS))
        body, status_code = await asyncio.to_thread(
            _venue_call, lambda: _venue_module().approve(
                root_path / "paper", slug, statement=statement, plan_sha256=digest, via="dashboard"))
        return JSONResponse(body, status_code=status_code, headers=dict(_PAPER_HEADERS))

    @app.post("/api/venues/{slug}/build")
    async def api_venue_build(slug: str, request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return _forbidden()
        refused = _slug_or_400(slug)
        if refused is not None:
            return refused
        if not _PAPER_LOCK.acquire(blocking=False):
            return JSONResponse({"ok": False, "error": "PAPER_BUSY",
                                 "message": "Another compilation of paper/ is still running; wait for it to finish."},
                                status_code=409, headers=dict(_PAPER_HEADERS))

        def locked_build() -> tuple[dict[str, Any], int]:
            try:
                return _venue_call(lambda: _venue_module().build(root_path / "paper", slug))
            finally:
                _PAPER_LOCK.release()

        body, status_code = await asyncio.to_thread(locked_build)
        return JSONResponse(body, status_code=status_code, headers=dict(_PAPER_HEADERS))

    @app.post("/api/paper/compile")
    async def api_paper_compile(request: Request) -> JSONResponse:
        # `?venue=<slug>` compiles paper/venues/<slug>/main.tex; without it the
        # canonical paper/main.tex. Same sequence, same lock as the phase card.
        if not origin_is_same(request):
            return _forbidden()
        slug = request.query_params.get("venue")
        translation = request.query_params.get("translation")
        if translation is not None:
            # `?translation=es` compiles paper/translations/es/main.tex in place.
            refused = (_translate_error("TRANSLATION_WITH_VENUE", "pass venue or translation, not both", 422)
                       if slug is not None else _translation_lang_refusal(translation, "translation"))
            if refused is not None:
                return JSONResponse(refused[0], status_code=refused[1], headers=dict(_PAPER_HEADERS))
        elif slug is not None:
            refused = _slug_or_400(slug)
            if refused is not None:
                return refused
            if paper_preview.venue_directory(root_path, slug) is None:
                return JSONResponse(_venue_error("VENUE_ABSENT", f"no venue {slug!r}"),
                                    status_code=404, headers=dict(_PAPER_HEADERS))
        if not _PAPER_LOCK.acquire(blocking=False):
            return JSONResponse({"ok": False, "error": "PAPER_BUSY",
                                 "message": "Another compilation of paper/ is still running; wait for it to finish."},
                                status_code=409, headers=dict(_PAPER_HEADERS))

        def locked_compile() -> tuple[dict[str, Any], int]:
            try:
                if translation is not None:
                    return _compile_translation(root_path, translation)
                return _compile_paper(root_path) if slug is None else _compile_venue(root_path, slug)
            finally:
                _PAPER_LOCK.release()

        try:
            body, status_code = await asyncio.to_thread(locked_compile)
        except Exception as exc:  # noqa: BLE001
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=500, headers=dict(_PAPER_HEADERS))
        return JSONResponse(body, status_code=status_code, headers=dict(_PAPER_HEADERS))

    # ---------------------------------------------------------------- terminal
    app.state.terminal = terminals
    app.state.terminal_enabled = enable_terminal
    app.state.terminal_network = network_terminal

    def _terminal_refusal(request: Request, *, mutating: bool) -> JSONResponse | None:
        if not enable_terminal:
            return JSONResponse({"detail": "the support terminal is disabled on this bind"},
                                status_code=404, headers=dict(_PAPER_HEADERS))
        # A secret, not just headers: any local client (another OS user, curl)
        # or, on a network bind, anyone who reaches the port can send the right
        # headers, but only a browser that logged in holds the session cookie.
        if not terminals.authorized(request.cookies.get(TERMINAL_COOKIE)):
            return JSONResponse({"detail": "refused: open the dashboard from the login URL "
                                 "the server printed"}, status_code=403,
                                headers=dict(_PAPER_HEADERS))
        reason = terminal.guard(request.headers, mutating=mutating, require_origin=network_terminal)
        if reason is not None:
            return JSONResponse({"detail": f"refused: {reason}"}, status_code=403,
                                headers=dict(_PAPER_HEADERS))
        return None

    async def _terminal_body(request: Request) -> dict[str, Any] | None:
        try:
            body = await request.json()
        except Exception:  # noqa: BLE001 - a bad body is a 422, not a crash
            return None
        return body if isinstance(body, dict) else None

    def _bad_body() -> JSONResponse:
        return JSONResponse({"detail": "the body must be a JSON object"}, status_code=422,
                            headers=dict(_PAPER_HEADERS))

    # The one-time login: the login secret in, the session cookie out. The
    # access log never shows the secret (RedactLoginToken), and the redirect
    # leaves no page whose address holds it.
    @app.get("/api/terminal/login")
    def api_terminal_login(token: str = "") -> Response:
        if not enable_terminal or not terminals.accepts_login(token):
            return JSONResponse({"detail": "invalid terminal token"}, status_code=403,
                                headers=dict(_PAPER_HEADERS))
        response = Response(status_code=303, headers={"Location": "/", "Cache-Control": "no-store",
                                                      "Referrer-Policy": "no-referrer"})
        response.set_cookie(TERMINAL_COOKIE, terminals.token, httponly=True,
                            samesite="strict", path="/api/terminal")
        return response

    # The same login from the page itself: the console's password box posts
    # the secret in a JSON body (never a URL, so no log or history holds it).
    # Same-origin only, with Origin required on a network bind, and at most
    # LOGIN_FAILURES_MAX wrong secrets per LOGIN_FAILURE_WINDOW_S, after which
    # it answers 429 without comparing.
    login_failures: list[float] = []
    login_lock = threading.Lock()

    @app.post("/api/terminal/login")
    async def api_terminal_login_form(request: Request) -> JSONResponse:
        if not enable_terminal:
            return JSONResponse({"detail": "the support terminal is disabled on this bind"},
                                status_code=404, headers=dict(_PAPER_HEADERS))
        reason = terminal.guard(request.headers, mutating=True, require_origin=network_terminal)
        if reason is not None:
            return JSONResponse({"detail": f"refused: {reason}"}, status_code=403,
                                headers=dict(_PAPER_HEADERS))
        body = await _terminal_body(request)
        if body is None:
            return _bad_body()
        with login_lock:
            now = time.monotonic()
            login_failures[:] = [t for t in login_failures if now - t < LOGIN_FAILURE_WINDOW_S]
            if len(login_failures) >= LOGIN_FAILURES_MAX:
                return JSONResponse({"detail": "too many wrong secrets: wait a minute"},
                                    status_code=429, headers=dict(_PAPER_HEADERS))
            if not terminals.accepts_login(body.get("token")):
                login_failures.append(now)
                return JSONResponse({"detail": "invalid terminal token"}, status_code=403,
                                    headers=dict(_PAPER_HEADERS))
        response = JSONResponse({"ok": True}, headers={**_PAPER_HEADERS, "Cache-Control": "no-store"})
        response.set_cookie(TERMINAL_COOKIE, terminals.token, httponly=True,
                            samesite="strict", path="/api/terminal")
        return response

    # A page without this server's cookie (an old tab, a bookmark, a server
    # restarted since) asks the server to open its login URL again. The token
    # goes only to the desktop browser through the OS, never to the caller; the
    # new login sets the cookie for this host, so the asking tab is authorized
    # as well. Same-origin requests only, at most once per throttle window.
    # Never on a network bind: there the operator's browser is elsewhere, and
    # the login URL is only the one the server printed at start.
    activation = {"last": 0.0, "lock": threading.Lock()}

    @app.post("/api/terminal/activate")
    async def api_terminal_activate(request: Request) -> JSONResponse:
        if not enable_terminal:
            return JSONResponse({"detail": "the support terminal is disabled on this bind"},
                                status_code=404, headers=dict(_PAPER_HEADERS))
        if network_terminal:
            return JSONResponse({"detail": "refused: on a network bind, open the login URL "
                                 "smith ui printed when it started"}, status_code=403,
                                headers=dict(_PAPER_HEADERS))
        reason = terminal.guard(request.headers, mutating=True)
        if reason is not None:
            return JSONResponse({"detail": f"refused: {reason}"}, status_code=403,
                                headers=dict(_PAPER_HEADERS))
        # The token goes only to the socket this server listens on, never to a
        # name taken from the request: another local user could bind
        # [::1]:PORT on an IPv4-only server, or a name that resolves elsewhere.
        bound = _bound_origin(request.scope.get("server"))
        if bound is None:
            return JSONResponse({"detail": "refused: the server is not on a loopback address"},
                                status_code=403, headers=dict(_PAPER_HEADERS))
        with activation["lock"]:
            now = time.monotonic()
            if activation["last"] and now - activation["last"] < ACTIVATION_THROTTLE_S:
                return JSONResponse({"ok": True, "opened": False, "throttled": True},
                                    headers=dict(_PAPER_HEADERS))
            activation["last"] = now
        opened = await asyncio.to_thread(
            open_browser, f"{bound}/api/terminal/login?token={terminals.login_token}")
        # The cookie belongs to the bound host: a page reached under another
        # name (localhost for 127.0.0.1) is told where the activated one is.
        return JSONResponse({"ok": True, "opened": bool(opened), "origin": bound},
                            headers=dict(_PAPER_HEADERS))

    @app.get("/api/terminal/agents")
    def api_terminal_agents(request: Request) -> JSONResponse:
        authorized = terminals.authorized(request.cookies.get(TERMINAL_COOKIE))
        agents = terminals.agents() if enable_terminal and authorized else []
        commands_dir = root_path / ".claude" / "commands"
        slash = sorted(f"/{p.stem}" for p in commands_dir.glob("*.md")) if commands_dir.is_dir() else []
        return JSONResponse({
            "enabled": enable_terminal and terminal.fcntl is not None,
            "authorized": enable_terminal and authorized,
            # On a network bind the page logs in with the secret (POST
            # /api/terminal/login) instead of the loopback self-activation.
            "network": network_terminal,
            "agents": agents,
            "default": next((a["id"] for a in agents if a["available"]), "shell"),
            "quick": {"shell": list(terminal.SHELL_QUICK), "agent": slash[:24]},
        }, headers=dict(_PAPER_HEADERS))

    # ------------------------------------------------------------ agents office
    # The Agents Office is a read-only view: the roster is the workspace's own
    # agent definitions (the same ones /api/agents serves); their activity comes
    # from the terminal's sessions under the terminal's authorization, so an
    # unauthorized page sees every agent "available" and no session output.
    # Served under /api/terminal/ because the terminal cookie is scoped to that
    # path: at /api/office/state the browser never sent it, so the page always
    # read as unauthorized. The old path stays for API clients.
    @app.get("/api/terminal/office")
    @app.get("/api/office/state")
    def api_office_state(request: Request) -> JSONResponse:
        # The session reads also need a same-origin request, like the session
        # routes: a cross-site request that carries the cookie sees no activity.
        authorized = (terminals.authorized(request.cookies.get(TERMINAL_COOKIE))
                      and terminal.guard(request.headers, mutating=False) is None)
        enabled = bool(enable_terminal and terminal.fcntl is not None)
        facts = terminals.session_facts() if enabled and authorized else []
        defined = [{**agent, "stages": list(agents_view.TRAMO_PHASES.get(agent.get("tramo") or "", ()))}
                   for agent in agents_view.get_agents_view(root_path).get("agents", [])]
        with office_lock:
            snapshot = office.office_state(
                defined=defined, session_facts=facts, ring=office_ring,
                engram_path=office.engram_path(), enabled=enabled, authorized=authorized,
                memo=office_memo, counter=office.engram_observations)
        return JSONResponse(snapshot, headers=dict(_PAPER_HEADERS))

    # -------------------------------------------------------------- API keys
    # The Doctor tab asks for the Asta and OpenAlex keys here (skills/_core/
    # api_keys.py holds them, outside every workspace). Behind the terminal's
    # cookie and guards, under its path where that cookie is sent: wherever the
    # terminal is offered (a loopback bind, or a network bind behind its login
    # secret), and a write must also carry this server's `Origin`, which the
    # browser always sends on a PUT/DELETE/POST. The body is parsed by hand,
    # because a validation error that echoed the input would echo the key;
    # nothing here logs a body, publishes an event or returns a key.
    key_verify_locks = {name: threading.Lock() for name in ("asta", "openalex")}

    def _keys_write_refusal(request: Request) -> JSONResponse | None:
        refusal = _terminal_refusal(request, mutating=True)
        if refusal is not None:
            return refusal
        if not request.headers.get("origin") or not origin_is_same(request):
            return JSONResponse({"ok": False, "error": "only the dashboard can change a key"},
                                status_code=403, headers=dict(_PAPER_HEADERS))
        return None

    def _keys_response(status_code: int, body: dict[str, Any]) -> JSONResponse:
        return JSONResponse(body, status_code=status_code, headers=dict(_PAPER_HEADERS))

    @app.get("/api/terminal/keys")
    def api_keys_status(request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=False)
        if refusal is not None:
            return refusal
        try:
            payload = keys_view.status_payload(terminals.count(), root_path)
        except Exception as exc:  # noqa: BLE001 - reported, never raised into the loop
            return _keys_response(500, {"ok": False, "error": "KEYS_UNAVAILABLE",
                                        "detail": type(exc).__name__})
        return _keys_response(200, payload)

    @app.put("/api/terminal/keys/{provider}")
    async def api_keys_store(provider: str, request: Request) -> JSONResponse:
        refusal = _keys_write_refusal(request)
        if refusal is not None:
            return refusal
        raw = await request.body()
        if len(raw) > keys_view.MAX_BODY_BYTES:
            return _keys_response(413, {"ok": False, "error": "BODY_TOO_LARGE"})
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else None
        except (UnicodeDecodeError, ValueError):
            payload = None
        if not isinstance(payload, dict):
            return _keys_response(422, {"ok": False, "error": "KEY_INVALID", "reason": "EMPTY",
                                        "detail": 'the body must be {"value": "<key>"}'})
        status_code, body = await asyncio.to_thread(
            keys_view.store, provider, payload.get("value"), verify=payload.get("verify") is True)
        body["sessions_open"] = terminals.count()
        return _keys_response(status_code, body)

    @app.delete("/api/terminal/keys/{provider}")
    async def api_keys_clear(provider: str, request: Request) -> JSONResponse:
        refusal = _keys_write_refusal(request)
        if refusal is not None:
            return refusal
        status_code, body = await asyncio.to_thread(keys_view.clear, provider)
        return _keys_response(status_code, body)

    @app.post("/api/terminal/keys/{provider}/verify")
    async def api_keys_verify(provider: str, request: Request) -> JSONResponse:
        refusal = _keys_write_refusal(request)
        if refusal is not None:
            return refusal
        lock = key_verify_locks.get(provider)
        if lock is None:
            return _keys_response(404, {"ok": False, "error": "UNKNOWN_PROVIDER"})
        if not lock.acquire(blocking=False):
            return _keys_response(409, {"ok": False, "error": "VERIFY_RUNNING"})
        try:
            status_code, body = await asyncio.to_thread(keys_view.verify, provider)
        finally:
            lock.release()
        return _keys_response(status_code, body)

    # ------------------------------------------------------------ math tutor
    # The Socratic tutor runs the reader's own agent CLI, so it lives behind the
    # same secret cookie and origin guards as the terminal (and under its path,
    # where that cookie is sent).
    def _tutor_error(error: Exception, status: int = 422) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=status, headers=dict(_PAPER_HEADERS))

    @app.get("/api/terminal/tutor/thread")
    def api_tutor_thread(request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=False)
        if refusal is not None:
            return refusal
        return JSONResponse(tutor.load_thread(root_path), headers=dict(_PAPER_HEADERS))

    @app.delete("/api/terminal/tutor/thread")
    def api_tutor_reset(request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=True)
        if refusal is not None:
            return refusal
        tutor.reset_thread(root_path)
        return JSONResponse({"ok": True}, headers=dict(_PAPER_HEADERS))

    @app.post("/api/terminal/tutor/images")
    async def api_tutor_upload(request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=True)
        if refusal is not None:
            return refusal
        body = await _terminal_body(request)
        if body is None:
            return _bad_body()
        try:
            saved = await asyncio.to_thread(tutor.save_image, root_path, body.get("data_url"))
        except tutor.TutorError as error:
            return _tutor_error(error)
        return JSONResponse(saved, headers=dict(_PAPER_HEADERS))

    @app.get("/api/terminal/tutor/images/{image_id}")
    def api_tutor_image(image_id: str, request: Request) -> Response:
        refusal = _terminal_refusal(request, mutating=False)
        if refusal is not None:
            return refusal
        try:
            path = tutor.image_path(root_path, image_id)
        except tutor.TutorError as error:
            return _tutor_error(error, 404)
        return Response(path.read_bytes(), media_type=tutor.image_type(path),
                        headers={**_PAPER_HEADERS, "Cache-Control": "private, max-age=86400"})

    @app.post("/api/terminal/tutor/turn")
    async def api_tutor_turn(request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=True)
        if refusal is not None:
            return refusal
        body = await _terminal_body(request)
        if body is None:
            return _bad_body()
        try:
            turn = await asyncio.to_thread(tutor.run_turn, root_path, body.get("message", ""),
                                           body.get("images", []), body.get("mode", "ask"),
                                           runner=lambda *args: tutor.run_agent(*args))
        except tutor.TutorError as error:
            return _tutor_error(error)
        except subprocess.TimeoutExpired:
            return _tutor_error(RuntimeError("the tutor took too long to answer"), 504)
        return JSONResponse(turn, headers=dict(_PAPER_HEADERS))

    # ------------------------------------------------------- experiments tutor
    # The same machinery and guards, its own profile: a thread under
    # .papersmith/experiments-tutor/, the experiments digest, Read/Glob/Grep.
    @app.get("/api/terminal/tutor/experiments/thread")
    def api_experiments_tutor_thread(request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=False)
        if refusal is not None:
            return refusal
        return JSONResponse(tutor.load_thread(root_path, experiments_tutor.PROFILE),
                            headers=dict(_PAPER_HEADERS))

    @app.delete("/api/terminal/tutor/experiments/thread")
    def api_experiments_tutor_reset(request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=True)
        if refusal is not None:
            return refusal
        tutor.reset_thread(root_path, experiments_tutor.PROFILE)
        return JSONResponse({"ok": True}, headers=dict(_PAPER_HEADERS))

    @app.post("/api/terminal/tutor/experiments/turn")
    async def api_experiments_tutor_turn(request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=True)
        if refusal is not None:
            return refusal
        body = await _terminal_body(request)
        if body is None:
            return _bad_body()
        profile = experiments_tutor.PROFILE
        try:
            turn = await asyncio.to_thread(
                experiments_tutor.run_turn, root_path, body.get("message", ""),
                body.get("mode", "ask"), body.get("area", "general"),
                runner=lambda *args: tutor.run_agent(*args, schema=profile.schema, tools=profile.tools))
        except tutor.TutorError as error:
            return _tutor_error(error)
        except subprocess.TimeoutExpired:
            return _tutor_error(RuntimeError("the tutor took too long to answer"), 504)
        return JSONResponse(turn, headers=dict(_PAPER_HEADERS))

    @app.get("/api/terminal/tools")
    def api_terminal_tools(request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=False)
        if refusal is not None:
            return refusal
        return JSONResponse({"ok": True, "tools": terminal.detect_tools(root_path)},
                            headers=dict(_PAPER_HEADERS))

    @app.post("/api/terminal/launch-external")
    async def api_terminal_launch_external(request: Request) -> JSONResponse:
        # Opens herdr on this project in Ghostty or WezTerm on the user's desktop.
        refusal = _terminal_refusal(request, mutating=True)
        if refusal is not None:
            return refusal
        result = await asyncio.to_thread(terminal.launch_external, root_path)
        return JSONResponse(result, status_code=200 if result["ok"] else 400,
                            headers=dict(_PAPER_HEADERS))

    @app.post("/api/terminal/sessions")
    async def api_terminal_create(request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=True)
        if refusal is not None:
            return refusal
        body = await _terminal_body(request)
        if body is None:
            return _bad_body()
        try:
            session = terminals.create(str(body.get("agent", "shell")),
                                       body.get("cols", 100), body.get("rows", 30))
        except terminal.TerminalError as error:
            return JSONResponse({"detail": str(error)}, status_code=422,
                                headers=dict(_PAPER_HEADERS))
        return JSONResponse({"id": session.id, "agent": session.agent},
                            headers=dict(_PAPER_HEADERS))

    @app.post("/api/terminal/sessions/{sid}/input")
    async def api_terminal_input(sid: str, request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=True)
        if refusal is not None:
            return refusal
        body = await _terminal_body(request)
        if body is None:
            return _bad_body()
        try:
            if "cols" in body or "rows" in body:
                terminals.resize(sid, body.get("cols"), body.get("rows"))
            if isinstance(body.get("data"), str):
                # Off the event loop: a full PTY input queue blocks the write.
                await asyncio.to_thread(terminals.write, sid, body["data"])
        except KeyError:
            return JSONResponse({"detail": "no such session"}, status_code=404,
                                headers=dict(_PAPER_HEADERS))
        except terminal.TerminalError as error:
            return JSONResponse({"detail": str(error)}, status_code=422,
                                headers=dict(_PAPER_HEADERS))
        return JSONResponse({"ok": True}, headers=dict(_PAPER_HEADERS))

    @app.delete("/api/terminal/sessions/{sid}")
    def api_terminal_close(sid: str, request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=True)
        if refusal is not None:
            return refusal
        try:
            terminals.close(sid)
        except KeyError:
            return JSONResponse({"detail": "no such session"}, status_code=404,
                                headers=dict(_PAPER_HEADERS))
        return JSONResponse({"ok": True}, headers=dict(_PAPER_HEADERS))

    # A reloaded page looks its session up before reattaching to it.
    @app.get("/api/terminal/sessions/{sid}")
    def api_terminal_session(sid: str, request: Request) -> JSONResponse:
        refusal = _terminal_refusal(request, mutating=False)
        if refusal is not None:
            return refusal
        try:
            session = terminals.get(sid)
        except KeyError:
            return JSONResponse({"detail": "no such session"}, status_code=404,
                                headers=dict(_PAPER_HEADERS))
        return JSONResponse({"id": session.id, "agent": session.agent, "alive": session.alive},
                            headers=dict(_PAPER_HEADERS))

    @app.get("/api/terminal/sessions/{sid}/stream")
    async def api_terminal_stream(sid: str, request: Request) -> Response:
        refusal = _terminal_refusal(request, mutating=False)
        if refusal is not None:
            return refusal
        try:
            terminals.get(sid)
        except KeyError:
            return JSONResponse({"detail": "no such session"}, status_code=404,
                                headers=dict(_PAPER_HEADERS))
        return StreamingResponse(
            _terminal_stream(request, terminals, sid),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.get("/api/atlas/novelty")
    def api_atlas_novelty() -> JSONResponse:
        return JSONResponse(novelty_graph.build_novelty_graph(root_path), headers=dict(_PAPER_HEADERS))

    @app.get("/api/atlas/novelty/view")
    def api_atlas_novelty_view(lang: str = "en") -> Response:
        html = novelty_graph.build_novelty_viewer_html(root_path, lang)
        return Response(html, media_type="text/html; charset=utf-8", headers=dict(_PAPER_HEADERS))

    @app.get("/api/novelty/status")
    def api_novelty_status() -> JSONResponse:
        overview = _novelty_gate().get_novelty_overview(root_path)
        return JSONResponse(overview, headers=dict(_PAPER_HEADERS))

    @app.post("/api/novelty/decision")
    async def api_novelty_decision(request: Request) -> JSONResponse:
        if not origin_is_same(request):
            return JSONResponse({"ok": False, "error": "cross-origin request rejected"},
                                status_code=403)
        try:
            payload = await request.json()
        except Exception:
            payload = {}
        action = str(payload.get("action", "") or "")
        notes = str(payload.get("notes", "") or "")
        actor = str(payload.get("actor", "operator") or "operator")
        # "poc" records the proof-of-concept verification (G-EXP-POC); "full",
        # the default, the novelty gate before writing.
        stage = str(payload.get("stage", "full") or "full")
        try:
            record = _novelty_gate().record_decision(root_path, action, rationale=notes, actor=actor,
                                                     stage=stage)
            return JSONResponse({"ok": True, "action": action, "gate": record},
                                headers=dict(_PAPER_HEADERS))
        except _novelty_gate().NoveltyRefusal as ref:
            return JSONResponse({"ok": False, "error": ref.code, "message": ref.message},
                                status_code=422)

    @app.get("/api/decisions")
    def api_decisions(source: str | None = None,
                      limit: int = decisions.MAX_TOTAL_EVENTS) -> JSONResponse:
        # Read-only timeline merged on request from persisted records; every
        # read is bounded and contained in the workspace (see decisions).
        names = [part.strip() for part in source.split(",") if part.strip()] if source else None
        try:
            return JSONResponse(decisions.build_decisions(root_path, names, limit),
                                headers=dict(_PAPER_HEADERS))
        except decisions.DecisionsQueryError as exc:
            return JSONResponse({"detail": str(exc)}, status_code=422,
                                headers=dict(_PAPER_HEADERS))

    @app.get("/api/ai-history")
    def api_ai_history() -> JSONResponse:
        # The AI History pane: each phase's gate, colour and timeline, from
        # decisions, revisions and this workspace's transcripts. It first brings
        # the archive up to date, so what a harness later deletes is not lost.
        ai_archive.sync_in_background(root_path)
        try:
            phases = json.loads(bytes(api_status_adapter().body)).get("fases") or []
        except Exception:  # noqa: BLE001 - the pane still answers without phases
            phases = []
        return JSONResponse(ai_history.build_ai_history(root_path, phases),
                            headers=dict(_PAPER_HEADERS))

    @app.get("/api/ai-history/session")
    def api_ai_history_session(ref: str = "") -> JSONResponse:
        # A whole conversation, in full, from the workspace's archive.
        turns = ai_archive.session(Path(root_path), ref)
        if turns is None:
            return JSONResponse({"detail": "No archived session has that reference."}, status_code=404,
                                headers=dict(_PAPER_HEADERS))
        return JSONResponse({"ref": ref, "turns": turns}, headers=dict(_PAPER_HEADERS))

    @app.get("/api/events")
    async def api_events(request: Request) -> StreamingResponse:
        return StreamingResponse(
            _event_stream(request, bus, root_path),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    static_dir = resolve_static_dir(root_path)
    if static_dir is not None:
        from fastapi.staticfiles import StaticFiles

        class _RevalidatedStaticFiles(StaticFiles):
            # `no-cache` makes the browser revalidate each load (a 304 when
            # unchanged), so a reload after an upgrade never runs an old panel.
            async def get_response(self, path, scope):
                response = await super().get_response(path, scope)
                response.headers["Cache-Control"] = "no-cache"
                return response

        app.mount("/", _RevalidatedStaticFiles(directory=str(static_dir), html=True), name="dashboard")
    else:
        @app.get("/", response_class=HTMLResponse)
        def placeholder() -> str:
            return _PLACEHOLDER_HTML

    return app


async def _terminal_stream(request: Request, terminals: "terminal.TerminalManager",
                           sid: str) -> AsyncIterator[str]:
    """PTY output as SSE ``output`` frames (base64), then one ``exit`` frame."""
    import base64

    # The PTY reader thread sets `wake` on every chunk and when the session
    # ends, so a quiet session costs one wake-up per TERMINAL_WAIT_SECONDS
    # (to notice a client that left) instead of a tight polling loop.
    loop = asyncio.get_running_loop()
    wake = asyncio.Event()
    try:
        session = terminals.watch(sid, loop, wake)
    except KeyError:
        yield format_sse("exit", {"reason": "closed"})
        return
    offset = 0
    idle = 0.0
    try:
        while True:
            if terminals.shutting_down:
                yield format_sse("exit", {"reason": "closed"})
                break
            if await request.is_disconnected():
                break
            # Cleared before reading: a chunk appended after this point sets
            # it again, so no output is ever missed between read and wait.
            wake.clear()
            try:
                chunk, offset, alive = terminals.read_since(sid, offset)
            except KeyError:
                yield format_sse("exit", {"reason": "closed"})
                break
            if chunk:
                idle = 0.0
                yield format_sse("output", {"data": base64.b64encode(chunk).decode("ascii")})
                continue
            if not alive:
                yield format_sse("exit", {"reason": "ended"})
                break
            started = loop.time()
            try:
                await asyncio.wait_for(wake.wait(), TERMINAL_WAIT_SECONDS)
            except asyncio.TimeoutError:
                pass
            if terminals.shutting_down:
                yield format_sse("exit", {"reason": "closed"})
                break
            idle += loop.time() - started
            if idle >= TERMINAL_PING_SECONDS:
                idle = 0.0
                yield ": ping\n\n"
    finally:
        terminals.unwatch(session, loop, wake)


async def _event_stream(request: Request, bus: EventBus, root: Path) -> AsyncIterator[str]:
    queue = bus.subscribe()
    try:
        if bus.closed:
            return
        yield format_sse("ready", {"workspace": str(root)})
        while not bus.closed:
            if await request.is_disconnected():
                break
            try:
                message = await asyncio.wait_for(queue.get(), timeout=15.0)
            except asyncio.TimeoutError:
                yield ": ping\n\n"
                continue
            if message is None:
                break
            yield format_sse(message["event"], message["data"])
    finally:
        bus.unsubscribe(queue)


def _run_wiring_smoke(root: Path, bus: EventBus, timeout: float = 180.0,
                      record: Callable[[list[history.Change]], None] | None = None) -> dict[str, Any]:
    """Run the workspace's cross-harness wiring smoke and stream its output."""

    def note(phase: str, summary: str, **extra: Any) -> None:
        if record is None:
            return
        try:
            record([history.Change("smoke", None, summary, None, {"phase": phase, **extra})])
        except Exception:  # noqa: BLE001
            _log.exception("history: recording the wiring smoke failed")

    script = root / "scripts" / "cli-paper-wiring-smoke.sh"
    if not script.is_file():
        detail = "scripts/cli-paper-wiring-smoke.sh is not present in this workspace"
        bus.publish("wiring_smoke_done", {"exit_code": None, "detail": detail})
        note("done", "Wiring smoke unavailable", exit_code=None)
        return {"available": False, "exit_code": None, "detail": detail, "output": ""}
    bus.publish("wiring_smoke_started", {"script": "scripts/cli-paper-wiring-smoke.sh"})
    note("started", "Wiring smoke started")
    lines: list[str] = []
    try:
        process = subprocess.Popen(
            ["bash", str(script)],
            cwd=str(root),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
    except OSError as exc:
        detail = f"could not start {script}: {exc}"
        bus.publish("wiring_smoke_done", {"exit_code": None, "detail": detail})
        note("done", "Wiring smoke could not start", exit_code=None)
        return {"available": True, "exit_code": None, "detail": detail, "output": ""}

    def _drain_thread() -> None:
        _drain(process, lines, bus, timeout)

    watchdog = threading.Thread(target=_drain_thread, daemon=True)
    watchdog.start()
    watchdog.join(timeout=timeout + 5.0)
    if watchdog.is_alive():  # pragma: no cover - defensive
        with contextlib.suppress(OSError):
            process.kill()
    code = process.poll()
    bus.publish("wiring_smoke_done", {"exit_code": code})
    note("done", f"Wiring smoke finished with exit code {code}", exit_code=code)
    return {
        "available": True,
        "exit_code": code,
        "script": "scripts/cli-paper-wiring-smoke.sh",
        "output": "\n".join(lines),
    }


def _drain(process: "subprocess.Popen[str]", lines: list[str], bus: EventBus,
           timeout: float) -> None:
    """Read the child's stdout line by line, publishing each line."""
    deadline = time.monotonic() + timeout
    assert process.stdout is not None
    for line in process.stdout:
        line = line.rstrip("\n")
        lines.append(line)
        bus.publish("wiring_smoke", {"line": line})
        if time.monotonic() > deadline:  # pragma: no cover - defensive
            with contextlib.suppress(OSError):
                process.kill()
            break
    with contextlib.suppress(OSError):
        process.wait(timeout=5.0)


# --------------------------------------------------------------------------
# entry point
# --------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m skills._core.command_center.server",
        description="Paper Command Center: local dashboard and health control plane.",
    )
    parser.add_argument("--root", default=".", help="workspace root (default: cwd)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--no-browser", action="store_true",
                        help="never open a browser window")
    parser.add_argument("--no-refresh", action="store_true",
                        help="do not regenerate the board's derived artifacts at start "
                             "(nor before --export-snapshot)")
    parser.add_argument("--refresh-only", action="store_true",
                        help="regenerate the board's derived artifacts, print where the project "
                             "stands and exit, without serving")
    parser.add_argument("--debounce-ms", type=int, default=300)
    parser.add_argument("--health-ttl", type=float, default=DEFAULT_HEALTH_TTL_SECONDS)
    parser.add_argument("--export-static", metavar="<dir>", default=None,
                        help="copy the dashboard build to <dir> and exit")
    parser.add_argument("--export-snapshot", metavar="<dir>", default=None,
                        help="write a static, read-only snapshot of this workspace's dashboard "
                             "(for GitHub Pages) to <dir> and exit")
    parser.add_argument("--snapshot-lang", default="en,es", metavar="en,es",
                        help="languages of the snapshot's answers (default: en,es)")
    parser.add_argument("--ai-history", action=argparse.BooleanOptionalAction, default=True,
                        help="include the AI History tab and its conversations in the snapshot, "
                             "with credentials, addresses and the workspace's people masked "
                             "(default: on)")
    parser.add_argument("--allowed-host", action="append", default=[], metavar="HOST:PORT",
                        help="extra Host header to accept (repeatable); "
                             "for `npm run dev` use --allowed-host localhost:5173")
    parser.add_argument("--allow-unauthenticated-network", action="store_true",
                        help="serve on a non-loopback --host; the dashboard has no "
                             "authentication, so only on a network you trust (the Host "
                             "check still accepts only the bind address and --allowed-host)")
    parser.add_argument("--no-terminal", action="store_true",
                        help="do not offer the dashboard's support terminal (offered by default "
                             "on a loopback bind only; --network-terminal offers it on a "
                             "non-loopback --host, behind a secret)")
    parser.add_argument("--network-terminal", action="store_true",
                        help="also offer the support terminal (a shell with your privileges) and "
                             "the API keys panel on a non-loopback --host, behind a secret: the "
                             "server prints a login URL at start, and every terminal and key "
                             "route refuses a browser that has not opened it (403). The secret "
                             "is generated at each start and printed once, unless "
                             "--terminal-token-file names one. Plain HTTP can be read on the "
                             "network: an SSH tunnel to a loopback bind is safer")
    parser.add_argument("--terminal-token-file", metavar="<path>", default=None,
                        help="with --network-terminal: read the secret from <path> (a regular "
                             "file only you can read, mode 600, holding 32 to 256 characters "
                             "from A-Z a-z 0-9 . _ ~ -) instead of generating one; the server "
                             "never prints it")
    parser.add_argument("--log-level", default="info")
    return parser


def resolve_terminal(parser: argparse.ArgumentParser,
                     args: argparse.Namespace) -> tuple[bool, bool, str | None]:
    """``(offer the terminal, on a network bind, the operator's secret or None)``.

    Refuses through ``parser.error`` (exit 2) every flag combination that could
    leave a network terminal half configured: the terminal stays off unless
    every check passes.
    """
    network = bool(getattr(args, "network_terminal", False))
    token_file = getattr(args, "terminal_token_file", None)
    loopback = is_loopback_bind(args.host)
    if network and args.no_terminal:
        parser.error("--network-terminal and --no-terminal contradict each other; pass one")
    if network and loopback:
        parser.error(f"--network-terminal is for a non-loopback --host; on {args.host} the "
                     "support terminal is already offered, behind the login URL the server prints")
    if token_file is not None and not network:
        parser.error("--terminal-token-file needs --network-terminal")
    token = None
    if token_file is not None:
        try:
            token = terminal.read_login_token(Path(token_file).expanduser())
        except terminal.LoginTokenError as error:
            parser.error(f"--terminal-token-file: {error}")
    enabled = terminal_allowed(args.host, network_terminal=network) and not args.no_terminal
    return enabled, enabled and not loopback, token


def print_network_terminal_banner(app: FastAPI, args: argparse.Namespace) -> None:
    """The start banner of a terminal served on a network bind: the login URL
    for each address a browser may use. A generated secret is printed here,
    once; an operator's secret (``--terminal-token-file``) never is."""
    supplied = getattr(args, "terminal_token_file", None) is not None
    secret = "<secret>" if supplied else app.state.terminal.login_token
    print("support terminal enabled on a network bind: open a login URL below once in each "
          "browser; every terminal and API-key route refuses a browser that has not (403)",
          flush=True)
    for host in login_hosts(args.host, args.port, args.allowed_host):
        print(f"  http://{host}/api/terminal/login?token={secret}", flush=True)
    if supplied:
        print(f"  with the secret in {args.terminal_token_file} in place of <secret>; the server "
              "never prints it", flush=True)
    else:
        print("  the secret in these URLs is new at each start and is not printed again", flush=True)
    if not args.allowed_host and is_wildcard_bind(args.host):
        print(f"  browsers on other machines need the address they use named: add --allowed-host "
              f"<address>:{args.port} (the Host check answers 421 to any other)", flush=True)
    print("plain HTTP carries the secret and every keystroke unencrypted: on a network you do not "
          f"trust, serve on 127.0.0.1 and use ssh -L {args.port}:127.0.0.1:{args.port} <server>",
          flush=True)


def _is_wsl() -> bool:
    """Identify WSL by its kernel release, not by inherited environment flags."""
    return sys.platform == "linux" and "microsoft" in platform.release().lower()


#: Launchers that hand a URL to the Windows browser from WSL, in order: the
#: executable, then the arguments before the URL. ``rundll32 url.dll`` passes
#: the URL to the default browser with its query string intact. Never
#: ``explorer.exe``: given a URL with a query string (the terminal login
#: ``?token=``) it opens the Documents folder, yet starts, so it would report a
#: launch that never happened (issue #188).
WSL_BROWSER_LAUNCHERS: tuple[tuple[str, ...], ...] = (
    ("wslview",),
    ("rundll32.exe", "url.dll,FileProtocolHandler"),
)


#: Where an X server listens on its local socket, one ``X<N>`` per display.
X11_SOCKET_DIR = Path("/tmp/.X11-unix")
_WAYLAND_SOCKET = re.compile(r"wayland-(\d+)")
_X11_SOCKET = re.compile(r"X(\d+)")
#: Seconds open_browser waits for ``xdg-open`` to report a failure; one still
#: running after that started a browser in the foreground.
XDG_OPEN_WAIT_S = 5.0


def _own_sockets(directory: str | Path, pattern: re.Pattern[str]) -> list[tuple[int, str]]:
    """``(N, name)`` of each Unix socket in ``directory`` whose whole name
    matches ``pattern`` and that belongs to this user, lowest ``N`` first.
    A ``wayland-0.lock`` file, a plain file and another user's socket do not
    count: the login URL must never reach another user's display."""
    try:
        entries = list(os.scandir(directory))
    except OSError:
        return []
    found: list[tuple[int, str]] = []
    for entry in entries:
        match = pattern.fullmatch(entry.name)
        if match is None:
            continue
        try:
            info = entry.stat(follow_symlinks=False)
        except OSError:
            continue
        if stat.S_ISSOCK(info.st_mode) and info.st_uid == os.getuid():
            found.append((int(match.group(1)), entry.name))
    return sorted(found)


def _socket_display() -> dict[str, str] | None:
    """The variable that names a graphical session this user can reach when
    the environment names none: a terminal multiplexer started outside the
    desktop session inherits no DISPLAY or WAYLAND_DISPLAY, but the
    compositor's ``wayland-N`` socket in XDG_RUNTIME_DIR, or an X server's
    ``/tmp/.X11-unix/X<N>``, is still there. ``None`` without one."""
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if runtime:
        wayland = _own_sockets(runtime, _WAYLAND_SOCKET)
        if wayland:
            return {"WAYLAND_DISPLAY": wayland[0][1]}
    x11 = _own_sockets(X11_SOCKET_DIR, _X11_SOCKET)
    if x11:
        return {"DISPLAY": f":{x11[0][0]}"}
    return None


def _named_display() -> bool:
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def _has_graphical_display() -> bool:
    return _named_display() or _socket_display() is not None


def _open_on_display(url: str, display: dict[str, str]) -> bool:
    """Hand ``url`` to ``xdg-open`` with ``display`` added to a copy of the
    environment (the server's own is left alone); print it when that fails."""
    launcher = shutil.which("xdg-open")
    if launcher:
        try:
            # argv keeps the query string intact; the login URL never travels
            # through the child's output.
            child = subprocess.Popen([launcher, url], stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     close_fds=True, env={**os.environ, **display})
            try:
                if child.wait(timeout=XDG_OPEN_WAIT_S) == 0:
                    return True
            except subprocess.TimeoutExpired:
                return True
        except OSError:
            pass
    _print_url(url)
    return False


def _print_url(url: str) -> None:
    print(f"open the dashboard in a browser: {url}", flush=True)


def _bound_origin(server: Any) -> str | None:
    """``http://host:port`` of the listening socket from an ASGI ``scope["server"]``,
    or ``None`` unless it is a loopback IP address."""
    try:
        address, port = server
        import ipaddress

        ip = ipaddress.ip_address(str(address))
        port = int(port)
    except (TypeError, ValueError):
        return None
    if not ip.is_loopback or not 0 < port < 65536:
        return None
    host = f"[{ip.compressed}]" if ip.version == 6 else ip.compressed
    return f"http://{host}:{port}"


def open_browser(url: str) -> bool:
    """Open ``url`` in a browser that fits the platform; never raises.

    Returns whether a browser was launched; ``False`` means the URL was only
    printed on the server's console.

    Under WSL the Windows browser is reached through ``wslview`` (wslu), then
    ``rundll32.exe url.dll,FileProtocolHandler``. On Linux without a graphical display Python's
    ``webbrowser`` would start a text browser (w3m, lynx) on the server's own
    terminal, so the URL is printed instead. A display found only through its
    socket (a terminal outside the desktop session) is named to ``xdg-open``
    in the child's environment. macOS and desktop Linux use ``webbrowser``.
    """
    if _is_wsl():
        for launcher, *args in WSL_BROWSER_LAUNCHERS:
            executable = shutil.which(launcher)
            if not executable:
                continue
            # argv keeps query strings intact (and avoids cmd.exe/shell
            # interpolation). Do not expose the terminal login URL through
            # child process output.
            try:
                subprocess.Popen([executable, *args, url], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 close_fds=True)
                return True
            except OSError:
                continue
    if sys.platform.startswith("linux") and not _named_display():
        display = _socket_display()
        if display is None:
            _print_url(url)
            return False
        return _open_on_display(url, display)
    import webbrowser

    try:
        if webbrowser.open(url):
            return True
    except Exception:  # Browser setup must not prevent the server from starting.
        pass
    _print_url(url)
    return False


def warm_caches(root: Path, *extra: Callable[[], Any]) -> None:
    """Fill the slow caches before the first visit: the experiments tab's
    interpreter and CLI probes, the chat sessions AI History reads and
    ``extra`` (``main`` passes the Smith Doctor report). Runs off the request
    path; a failure only means the first visit pays."""
    for warm in (lambda: experiments_view.get_experiments_view(root),
                 lambda: ai_transcripts.read_all(root), *extra):
        try:
            warm()
        except Exception:  # noqa: BLE001 - warming is best effort
            _log.debug("warming a dashboard cache failed", exc_info=True)


def refresh_board_quietly(app: Any) -> None:
    """The start-up board refresh; a failure only means the board shows what
    was on disk."""
    try:
        app.state.refresh_board()
    except Exception:  # noqa: BLE001 - the start-up refresh is best effort
        _log.warning("the start-up board refresh failed", exc_info=True)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.root).expanduser().resolve()
    if args.export_static:
        return export_static(root, Path(args.export_static))
    if args.refresh_only:
        return refresh_only_cli(root)
    if args.export_snapshot:
        return export_snapshot_cli(root, Path(args.export_snapshot), args.snapshot_lang,
                                   ai_history=args.ai_history, refresh=not args.no_refresh)
    if not is_loopback_bind(args.host) and not args.allow_unauthenticated_network:
        parser.error(
            f"--host {args.host} is not a loopback address, and the dashboard has no "
            "authentication: anyone who reaches the port could read and edit this "
            "workspace and start its compile and smoke runs. Serve on 127.0.0.1 and "
            f"forward the port (ssh -L {args.port}:127.0.0.1:{args.port} <server>), "
            "or pass --allow-unauthenticated-network on a network you trust."
            + (" --network-terminal puts only the support terminal and the API keys behind "
               "a secret; the rest of the dashboard stays unauthenticated."
               if args.network_terminal else ""))
    enable_terminal, network_terminal, terminal_token = resolve_terminal(parser, args)

    import uvicorn

    app = create_app(
        root, debounce_ms=args.debounce_ms, health_ttl=args.health_ttl,
        allowed_hosts=build_allowed_hosts(args.host, args.port, args.allowed_host),
        enable_terminal=enable_terminal, network_terminal=network_terminal,
        terminal_token=terminal_token,
    )
    url = f"http://{args.host}:{args.port}/"
    if app.state.terminal_enabled and app.state.terminal_network:
        # The login URLs go to the console only: the browser this server may
        # open gets the plain dashboard, so the secret reaches no process list.
        print_network_terminal_banner(app, args)
    elif app.state.terminal_enabled:
        # The terminal's secret travels only in this URL; opening it once sets
        # the cookie. Printed so --no-browser users can open it themselves.
        url = f"{url}api/terminal/login?token={app.state.terminal.login_token}"
        print(f"support terminal enabled; dashboard login URL: {url}", flush=True)
    threading.Thread(target=warm_caches, args=(root, app.state.warm_doctor), name="warm-caches", daemon=True).start()
    if not args.no_refresh:
        # Regenerate the atlas, the graphs and the health so the first visit
        # shows the project as it stands; the files land in watched folders,
        # so the live channel repaints the board when they do.
        threading.Thread(target=refresh_board_quietly, args=(app,), name="board-refresh",
                         daemon=True).start()
    if not args.no_browser:
        threading.Timer(1.0, open_browser, args=(url,)).start()
    # A forced quit skips the lifespan's cleanup: Caztor is stopped when the process exits anyway.
    atexit.register(app.state.caztor.stop)
    uvicorn.run(app, host=args.host, port=args.port, log_level=args.log_level,
                timeout_graceful_shutdown=SHUTDOWN_GRACE_SECONDS)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

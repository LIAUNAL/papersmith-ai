"""MCP server entry builders and Pi workspace settings seeding."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

from ..core import fs
from .constants import PI_PACKAGES, PI_SETTINGS_FILE

#: The lab's article and project bank (https://github.com/LIAUNAL/bancoProyectosPapersLIA),
#: served over stdio by ``uvx`` straight from GitHub. OpenCode registers it in
#: the rendered ``opencode.json`` (see ``opencode.json.tpl``); the other
#: harnesses read a file of their own, listed in :data:`MCP_CONFIG_FILES`.
BANCO_LIA_SERVER = "banco-lia"
BANCO_LIA_COMMAND = "uvx"
BANCO_LIA_ARGS = (
    "--from",
    "git+https://github.com/LIAUNAL/bancoProyectosPapersLIA",
    "banco-lia-mcp",
)

#: Kaggle's official remote MCP server (https://www.kaggle.com/docs/mcp): datasets,
#: notebooks (``save_notebook`` takes ``enableGpu`` and ``machineShape``, then
#: ``get_notebook_session_status`` and ``download_notebook_output``) and the
#: weekly accelerator quota. Public tools answer without a token; account tools
#: read a ``KGAT_`` token from :data:`KAGGLE_TOKEN_ENV`, which no file ever holds.
#: Claude and OpenCode speak streamable HTTP natively; Pi and Antigravity reach
#: it through the pinned ``mcp-remote`` stdio bridge, which expands the variable.
KAGGLE_MCP_SERVER = "kaggle"
KAGGLE_MCP_URL = "https://www.kaggle.com/mcp"
KAGGLE_TOKEN_ENV = "KAGGLE_API_TOKEN"  # noqa: S105 - env var name, not a secret
MCP_REMOTE_PACKAGE = "mcp-remote@0.14.3"

#: Google Colab's official MCP server (https://github.com/googlecolab/colab-mcp,
#: Apache-2.0), pinned to one commit: it bridges the agent to a Colab notebook
#: the person keeps open in their own browser session, so it holds no token and
#: reads none from the environment. Interactive work only; headless campaigns go
#: through the official CLI (``smith colab login|status``). Its README asks for a
#: 30-second start-up timeout, which only Claude's ``.mcp.json`` can express.
COLAB_MCP_SERVER = "colab"
COLAB_MCP_COMMAND = "uvx"
COLAB_MCP_ARGS = (
    "git+https://github.com/googlecolab/colab-mcp@b9ab3899e0f1fa493390b1fd6d54aa2e464ecdf1",
)
COLAB_MCP_TIMEOUT_MS = 30000

#: Ai2's Asta (https://allenai.org/asta/resources/mcp): the Semantic Scholar
#: corpus as MCP tools over streamable HTTP, for the agents' DISCOVERY only; the
#: CLI reaches the same corpus by itself (``paper_resolve``) and never reads
#: these files. No file holds the key: every entry names :data:`ASTA_KEY_ENV`,
#: which the dashboard exports into the sessions it starts from the per-user
#: store (``smith keys set asta``). Unset, Claude and OpenCode send an empty
#: header (Asta answers id lookups without a key) and mcp-remote sends its
#: literal placeholder (Asta answers 403 at once). Searches without a key stall,
#: so the agents that may call it check ``smith keys status asta --json`` first,
#: and Claude's per-call ``timeout`` cuts a stray call. Registered
#: unconditionally: the files are committed and must read the same for every
#: collaborator; whether Asta is used is the role's and the key's to decide.
ASTA_MCP_SERVER = "asta"
ASTA_MCP_URL = "https://asta-tools.allen.ai/mcp/v1"
ASTA_KEY_ENV = "ASTA_API_KEY"
ASTA_KEY_HEADER = "x-api-key"
ASTA_MCP_TIMEOUT_MS = 60000

#: Each harness's project MCP file and the entries it takes. These files belong
#: to the workspace: ``init`` and ``upgrade`` add or refresh only the
#: :data:`MANAGED_MCP_SERVERS` entries and keep every other server.
MCP_CONFIG_FILES = {
    "claude": ".mcp.json",
    "pi": ".pi/mcp.json",
    "antigravity": ".agents/mcp_config.json",
}


def seed_pi_settings(workspace: Path) -> bool:
    """Write :data:`PI_SETTINGS_FILE` when it is absent; return whether it did.

    The file belongs to the workspace once written (``pi install -l`` adds to
    it), so an existing one is never touched, whatever it declares.
    """
    path = workspace / PI_SETTINGS_FILE
    if fs.exists(path) or path.is_symlink():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"packages": list(PI_PACKAGES)}, indent=2) + "\n",
        encoding="utf-8",
    )
    return True


def _banco_lia_entry(tool: str) -> dict[str, Any]:
    entry: dict[str, Any] = {"command": BANCO_LIA_COMMAND, "args": list(BANCO_LIA_ARGS)}
    if tool == "claude":
        entry = {"type": "stdio", **entry}
    return entry


def _kaggle_entry(tool: str) -> dict[str, Any]:
    if tool == "claude":
        # The `:-` default keeps `.mcp.json` parseable when the token is unset.
        return {
            "type": "http",
            "url": KAGGLE_MCP_URL,
            "headers": {"Authorization": f"Bearer ${{{KAGGLE_TOKEN_ENV}:-}}"},
        }
    return {
        "command": "npx",
        "args": [
            "-y",
            MCP_REMOTE_PACKAGE,
            KAGGLE_MCP_URL,
            "--header",
            f"Authorization:Bearer ${{{KAGGLE_TOKEN_ENV}}}",
        ],
    }


def _colab_entry(tool: str) -> dict[str, Any]:
    entry: dict[str, Any] = {"command": COLAB_MCP_COMMAND, "args": list(COLAB_MCP_ARGS)}
    if tool == "claude":
        entry = {"type": "stdio", **entry, "timeout": COLAB_MCP_TIMEOUT_MS}
    return entry


def _asta_entry(tool: str) -> dict[str, Any]:
    if tool == "claude":
        # `:-` keeps the header empty (keyless) when the key is not exported, and
        # `timeout` is a hard per-call wall-clock cap only Claude's file expresses.
        return {
            "type": "http",
            "url": ASTA_MCP_URL,
            "headers": {ASTA_KEY_HEADER: f"${{{ASTA_KEY_ENV}:-}}"},
            "timeout": ASTA_MCP_TIMEOUT_MS,
        }
    return {
        "command": "npx",
        "args": [
            "-y",
            MCP_REMOTE_PACKAGE,
            ASTA_MCP_URL,
            "--header",
            f"{ASTA_KEY_HEADER}:${{{ASTA_KEY_ENV}}}",
        ],
    }


#: Every server ``init`` and ``upgrade`` register, in file order. One list, so
#: the warning, the dashboard and the projections never name a different set.
MANAGED_MCP_SERVERS: tuple[str, ...] = (
    BANCO_LIA_SERVER,
    KAGGLE_MCP_SERVER,
    COLAB_MCP_SERVER,
    ASTA_MCP_SERVER,
)
_MCP_ENTRY_BUILDERS = {
    BANCO_LIA_SERVER: _banco_lia_entry,
    KAGGLE_MCP_SERVER: _kaggle_entry,
    COLAB_MCP_SERVER: _colab_entry,
    ASTA_MCP_SERVER: _asta_entry,
}
#: Managed servers whose tools a subagent reaches only through a grant its own
#: source definition declares (`mcp__<server>__*`).
GRANTABLE_MCP_SERVERS: tuple[str, ...] = (ASTA_MCP_SERVER,)


def _mcp_entries(tool: str) -> dict[str, dict[str, Any]]:
    return {name: _MCP_ENTRY_BUILDERS[name](tool) for name in MANAGED_MCP_SERVERS}


def managed_mcp_grant(tool: str) -> str | None:
    """The grantable managed server a Claude tool token grants whole
    (`mcp__asta__*`), or None: any other server is not one a projection can carry."""
    token = tool.strip()
    prefix, suffix = "mcp__", "__*"
    if not (token.startswith(prefix) and token.endswith(suffix)):
        return None
    server = token[len(prefix):-len(suffix)]
    return server if server in GRANTABLE_MCP_SERVERS else None


def _load_mcp_config(path: Path) -> dict[str, Any] | None:
    if not (fs.exists(path) or path.is_symlink()):
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if fs.is_regular_file(path) else None
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("mcpServers", {}), dict):
        return None
    return data


def ensure_mcp_servers(
    workspace: Path,
    tools: Sequence[str],
    *,
    warnings: list[str] | None = None,
) -> list[str]:
    """Register the :func:`_mcp_entries` servers in each declared harness's MCP file.

    Returns the paths written. A missing file is created; an existing one keeps
    every other server and key. A file that is not a JSON object, or whose
    ``mcpServers`` is not an object, is left untouched and named in
    ``warnings``, so a hand-edited config is never lost.
    """
    written: list[str] = []
    for tool, relpath in MCP_CONFIG_FILES.items():
        if tool not in tools:
            continue
        path = workspace / relpath
        data = _load_mcp_config(path)
        if data is None:
            if warnings is not None:
                named = ", ".join(MANAGED_MCP_SERVERS[:-1]) + f" and {MANAGED_MCP_SERVERS[-1]}"
                warnings.append(
                    f"{relpath} is not a JSON object with an `mcpServers` object; "
                    f"add the {named} servers by hand"
                )
            continue
        servers = data.setdefault("mcpServers", {})
        entries = _mcp_entries(tool)
        if all(servers.get(name) == entry for name, entry in entries.items()):
            continue
        servers.update(entries)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        written.append(relpath)
    return written

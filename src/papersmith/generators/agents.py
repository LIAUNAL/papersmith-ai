"""Agent frontmatter collection and per-runtime projection translators."""

from __future__ import annotations

import warnings as _warnings
from pathlib import Path
from typing import Callable

from ..core import fs
from .commands import _frontmatter_value, yaml_double_quote
from .constants import (
    ANTIGRAVITY_TOOL_MAP,
    FOREIGN_AGENTS,
    OPENCODE_PERMISSION_KEYS,
    OPENCODE_TOOL_PERMISSIONS,
    PI_TOOL_MAP,
)
from .mcp import GRANTABLE_MCP_SERVERS, managed_mcp_grant


def _smith_agent_files(agent_dir: Path) -> list[Path]:
    """The `*.md` definitions in ``agent_dir`` that are smith's, sorted.

    Raises ``OSError`` like :meth:`Path.glob`; callers keep their fail-soft
    handling.
    """
    return sorted(path for path in agent_dir.glob("*.md") if path.stem not in FOREIGN_AGENTS)


def _read_agent_summary(path: Path) -> dict[str, str]:
    if not fs.is_regular_file(path):
        return {"name": path.stem, "description": ""}
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return {"name": path.stem, "description": ""}
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {"name": path.stem, "description": ""}
    metadata: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            key, value = line.split(":", 1)
            metadata[key.strip()] = _frontmatter_value(value)
    return {
        "name": metadata.get("name", path.stem),
        "description": metadata.get("description", ""),
    }


def collect_agents(workspace: Path) -> list[dict[str, str]]:
    """Read only agent names/descriptions from the canonical front matter.

    Fail-soft by contract, like :func:`collect_commands`: this runs inside every
    rendered-context derivation, so a damaged or unreadable agent file must not
    break ``status`` or ``audit``. Such a file is reported by name with an empty
    description instead of raising.
    """
    agent_dir = workspace / ".claude" / "agents"
    if not fs.is_dir(agent_dir):
        return []
    try:
        candidates = _smith_agent_files(agent_dir)
    except OSError:
        return []
    return [_read_agent_summary(path) for path in candidates]


def _agents_block(workspace: Path) -> str:
    agents = collect_agents(workspace)
    if not agents:
        return "- No specialized agents have been installed yet."
    return "\n".join(
        f"- `{agent['name']}`{(' — ' + agent['description']) if agent['description'] else ''}"
        for agent in agents
    )


def _pi_tools_line(value: str) -> tuple[str, list[str]]:
    """Map a Claude `tools: A, B` line onto Pi tool names as a YAML list.

    Returns ``(yaml, notes)``; web names require pi-web-access at runtime.
    """
    mapped: list[str] = []
    notes: list[str] = []
    for item in value.split(","):
        tool = item.strip()
        if not tool:
            continue
        if managed_mcp_grant(tool):
            # pi-subagents' own grant (`mcp:<server>`) fails the launch when the
            # server is not connected, so a scout that works today would stop
            # working; Pi's agents discover through the web instead, and Pi's
            # main session still has the server (docs/harness-support-matrix.md).
            continue
        mapped.append(PI_TOOL_MAP.get(tool.lower(), tool.lower()))
    return "tools:\n" + "\n".join(f"  - {name}" for name in mapped), notes


def _pi_agent_name(metadata: dict[str, str], fallback: str) -> str | None:
    """The output stem, or None when it would escape `.pi/agents/`."""
    name = metadata.get("name", fallback).strip()
    if not name or name in (".", "..") or "/" in name or "\\" in name:
        return None
    return name


def _split_agent_source(
    source: str,
) -> tuple[dict[str, str], list[str], list[str], str | None]:
    """Split a Claude agent definition into ``(metadata, meta_lines, body_lines, reason)``.

    ``reason`` is a skip reason when the front matter is missing, unclosed, or
    lacks a ``name``; the other fields are then empty. Never raises.
    """
    lines = source.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, [], [], "malformed front matter"
    metadata: dict[str, str] = {}
    meta_lines: list[str] = []
    rest: list[str] | None = None
    for index, line in enumerate(lines[1:]):
        if line.strip() == "---":
            rest = lines[index + 2:]
            break
        meta_lines.append(line)
        if ":" in line:
            key, value = line.split(":", 1)
            metadata[key.strip()] = _frontmatter_value(value)
    if rest is None:
        return {}, [], [], "malformed front matter"
    if "name" not in metadata:
        return {}, [], [], "missing name"
    return metadata, meta_lines, rest, None


def _tools_header_value(meta_lines: list[str]) -> str | None:
    return next(
        (
            line.split(":", 1)[1]
            for line in meta_lines
            if ":" in line and line.split(":", 1)[0].strip().lower() == "tools"
        ),
        None,
    )


def _format_agent_doc(out_lines: list[str], body_lines: list[str]) -> str:
    body = "\n".join(body_lines).replace(".claude/skills/", "skills/")
    text = "---\n" + "\n".join(out_lines) + "\n---\n" + body
    if not text.endswith("\n"):
        text += "\n"
    return text


def _translate_agent_for_pi(
    source: str,
) -> tuple[dict[str, str] | None, str | None, list[str]]:
    """Project one Claude agent definition onto the Pi agent shape.

    Returns ``({"name": ..., "text": ...}, None, notes)`` or ``(None,
    skip_reason, [])`` -- never raises. Front matter travels verbatim except
    the `tools:` line, which is mapped through :data:`PI_TOOL_MAP`, and the
    `model:` line, which is dropped: it names a Claude model, and no Pi
    per-agent model mechanism is cited here, so the agent inherits. The
    body travels verbatim except `.claude/skills/` references, which
    become harness-neutral `skills/` (a symlink in every workspace).
    """
    metadata, meta_lines, rest, reason = _split_agent_source(source)
    if reason:
        return None, reason, []
    out_lines: list[str] = []
    notes: list[str] = []
    for line in meta_lines:
        key = line.split(":", 1)[0].strip().lower() if ":" in line else None
        if key == "model" and not line[:1].isspace():
            continue
        if key == "tools":
            tools_yaml, tool_notes = _pi_tools_line(line.split(":", 1)[1])
            out_lines.append(tools_yaml)
            notes.extend(tool_notes)
        else:
            out_lines.append(line)
    return {"name": metadata["name"], "text": _format_agent_doc(out_lines, rest)}, None, notes


def _opencode_permissions(tools_value: str) -> tuple[list[str], list[str]]:
    granted: set[str] = set()
    mcp_granted: set[str] = set()
    notes: list[str] = []
    for item in tools_value.split(","):
        tool = item.strip()
        if not tool:
            continue
        server = managed_mcp_grant(tool)
        if server:
            mcp_granted.add(server)
            continue
        keys = OPENCODE_TOOL_PERMISSIONS.get(tool.lower())
        if keys is None:
            notes.append(f"tool '{tool}' has no OpenCode permission; not granted")
            continue
        granted.update(keys)
    lines = ["permission:"]
    lines.extend(
        f"  {key}: {'allow' if key in granted else 'deny'}"
        for key in OPENCODE_PERMISSION_KEYS
    )
    # OpenCode lets every agent call every MCP tool by default (`<server>_<tool>`):
    # a grantable server is decided per agent, as Claude's allow-list does.
    lines.extend(
        f'  "{server}_*": {"allow" if server in mcp_granted else "deny"}'
        for server in GRANTABLE_MCP_SERVERS
    )
    return lines, notes


def _translate_agent_for_opencode(
    source: str,
) -> tuple[dict[str, str] | None, str | None, list[str]]:
    """Project one Claude agent definition onto the OpenCode agent shape.

    Returns ``(entry, None, notes)`` or ``(None, skip_reason, [])`` -- never
    raises. Only ``description`` travels from the source front matter; the
    output adds ``mode: subagent`` and a ``permission`` block derived from the
    source ``tools:`` line through :data:`OPENCODE_TOOL_PERMISSIONS`. Every key
    in :data:`OPENCODE_PERMISSION_KEYS` is written explicitly (``allow`` only
    when a source tool grants it, else ``deny``), and a tool with no mapping is
    never granted and is named in ``notes``. A source with no ``tools:`` line
    inherits every tool in Claude Code, so it gets no ``permission`` block and
    inherits OpenCode's defaults the same way.
    """
    metadata, meta_lines, rest, reason = _split_agent_source(source)
    if reason:
        return None, reason, []
    description = metadata.get("description", "").strip()
    if not description:
        return None, "missing description", []
    notes: list[str] = []
    out = [f"description: {yaml_double_quote(description)}", "mode: subagent"]
    tools_value = _tools_header_value(meta_lines)
    if tools_value is not None:
        perm_lines, perm_notes = _opencode_permissions(tools_value)
        out.extend(perm_lines)
        notes.extend(perm_notes)
    return {"name": metadata["name"], "text": _format_agent_doc(out, rest)}, None, notes


def _antigravity_tools(tools_value: str | None) -> tuple[list[str], list[str]]:
    granted: list[str] = []
    notes: list[str] = []
    for item in (tools_value or "").split(","):
        tool = item.strip()
        if not tool:
            continue
        if managed_mcp_grant(tool):
            # Antigravity documents no per-server grant for a file-defined
            # subagent, and an unmapped tool name may hang it: carried by none,
            # its agents discover through the web (docs/harness-support-matrix.md).
            continue
        names = ANTIGRAVITY_TOOL_MAP.get(tool.lower())
        if names is None:
            notes.append(f"tool '{tool}' has no Antigravity tool; not granted")
            continue
        granted.extend(name for name in names if name not in granted)
    return granted, notes


def _translate_agent_for_antigravity(
    source: str,
) -> tuple[dict[str, str] | None, str | None, list[str]]:
    """Project one Claude agent definition onto the Antigravity agent shape.

    Returns ``(entry, None, notes)`` or ``(None, skip_reason, [])`` -- never
    raises. The output carries ``name``, ``description``, an explicit ``tools``
    allow-list mapped through :data:`ANTIGRAVITY_TOOL_MAP`, and
    ``commandExecutionPolicy``: ``"sandbox"`` (the documented default) only when
    the agent holds ``run_command``, else the most restrictive value, ``"off"`` (always quoted).
    ``model`` is omitted so it inherits (documented default). A tool with no
    mapping is never granted and is named in ``notes``; a source with no
    ``tools:`` line gets no ``tools`` key, which Antigravity reads as empty.
    """
    metadata, meta_lines, rest, reason = _split_agent_source(source)
    if reason:
        return None, reason, []
    description = metadata.get("description", "").strip()
    if not description:
        return None, "missing description", []
    granted, notes = _antigravity_tools(_tools_header_value(meta_lines))
    out = [f"name: {metadata['name']}", f"description: {yaml_double_quote(description)}"]
    if granted:
        out.append("tools:")
        out.extend(f"  - {name}" for name in granted)
    # The docs (antigravity.google/docs/subagents) list the values off/auto/
    # eager/sandbox (default sandbox) but do not document what each one does,
    # so "off" for agents without run_command is our reading, not a sourced
    # guarantee; the `tools` allow-list is the enforced boundary.
    # Quoted: an unquoted `off` is a boolean in YAML 1.1 parsers.
    policy = "sandbox" if "run_command" in granted else "off"
    out.append(f"commandExecutionPolicy: {yaml_double_quote(policy)}")
    return {"name": metadata["name"], "text": _format_agent_doc(out, rest)}, None, notes


Translator = Callable[[str], tuple[dict[str, str] | None, str | None, list[str]]]


def _collect_projected_agents(
    workspace: Path,
    translate: Translator,
    *,
    warnings: list[str] | None,
) -> list[dict[str, str]]:
    """Project every smith `.claude/agents/*.md` definition through ``translate``.

    The definitions other tools own (:data:`FOREIGN_AGENTS`) are left out.

    ``translate`` returns ``(entry, skip_reason, notes)``. Fail-soft by
    contract, like :func:`collect_commands`: a definition that is not a regular
    file, is unreadable, has missing or malformed front matter, or whose name is
    absent or unsafe is skipped with a warning, never raised on.
    """
    agents: list[dict[str, str]] = []
    agent_dir = workspace / ".claude" / "agents"
    if not fs.is_dir(agent_dir):
        return agents
    try:
        candidates = _smith_agent_files(agent_dir)
    except OSError:
        return agents
    skipped: list[str] = []
    for path in candidates:
        if not fs.is_regular_file(path):
            skipped.append(f"skipping agent '{path.stem}': not a regular file")
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            skipped.append(f"skipping agent '{path.stem}': unreadable")
            continue
        entry, reason, notes = translate(source)
        if entry is None:
            skipped.append(f"skipping agent '{path.stem}': {reason}")
            continue
        name = _pi_agent_name({"name": entry["name"]}, path.stem)
        if name is None:
            skipped.append(f"skipping agent '{path.stem}': unsafe name")
            continue
        skipped.extend(f"agent '{path.stem}': {note}" for note in notes)
        agents.append({"name": name, "text": entry["text"]})
    if skipped:
        if warnings is not None:
            warnings.extend(skipped)
        else:
            _warnings.warn("\n".join(skipped), UserWarning, stacklevel=3)
    agents.sort(key=lambda item: item["name"])
    return agents


def collect_pi_agents(
    workspace: Path,
    *,
    warnings: list[str] | None = None,
) -> list[dict[str, str]]:
    """Project every `.claude/agents/*.md` definition onto Pi shape."""
    return _collect_projected_agents(workspace, _translate_agent_for_pi, warnings=warnings)


def collect_opencode_agents(
    workspace: Path,
    *,
    warnings: list[str] | None = None,
) -> list[dict[str, str]]:
    """Project every `.claude/agents/*.md` definition onto OpenCode shape."""
    return _collect_projected_agents(workspace, _translate_agent_for_opencode, warnings=warnings)


def collect_antigravity_agents(
    workspace: Path,
    *,
    warnings: list[str] | None = None,
) -> list[dict[str, str]]:
    """Project every `.claude/agents/*.md` definition onto Antigravity shape."""
    return _collect_projected_agents(
        workspace, _translate_agent_for_antigravity, warnings=warnings
    )

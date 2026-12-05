"""Workspace context derivation, template rendering, and drift checking."""

from __future__ import annotations

import warnings as _warnings
from pathlib import Path
from typing import Any, Mapping

from ..core import fs
from ..core.config import load_papersmith_yaml, load_workspace_config
from ..errors import UserError
from ..render import render_package_template
from .agents import (
    _agents_block,
    collect_antigravity_agents,
    collect_opencode_agents,
    collect_pi_agents,
)
from .commands import collect_commands, yaml_double_quote
from .constants import (
    AGENT_DIRS,
    ALL_TOOLS,
    COMMAND_PREFIXES,
    COMMAND_TOOLS,
    GITIGNORE_VARIANTS,
    PLUGIN_FILES,
    TOOL_OUTPUTS,
    TOOL_TEMPLATES,
)
from .managed import (
    MANAGED_BLOCK_BEGIN,
    MANAGED_BLOCK_END,
    MANAGED_BLOCK_FILES,
    managed_view,
    merge_managed,
)


def read_workspace_version(workspace: Path, default: str) -> str:
    """Read ``.papersmith/version`` without ever raising or blocking.

    The marker is a framework-managed path like any other, so it passes the same
    regular-file gate: a FIFO here would block every context derivation, and a
    non-UTF-8 marker would escape as an untyped ``UnicodeDecodeError`` from a
    read whose callers are all fail-soft.
    """
    text = fs.read_text(workspace / ".papersmith" / "version")
    return text.strip() if text and text.strip() else default


def context_for_workspace(workspace: Path) -> dict[str, Any]:
    config = load_workspace_config(workspace)
    yaml = load_papersmith_yaml(workspace)
    return {
        "name": yaml.get("name", config["project_name"]),
        "title": yaml.get("title", config["project_name"]),
        "topic": yaml.get("topic", "unspecified"),
        "version": read_workspace_version(workspace, str(yaml.get("version", "1"))),
        "tools": ", ".join(config["active_tools"]),
        "agents": _agents_block(workspace),
        **({"paper_kind": config["paper_kind"]} if config.get("paper_kind") else {}),
        **({"track_research_content": True} if yaml.get("track_research_content") is True else {}),
    }


def workspace_tools(workspace: Path) -> tuple[str, ...]:
    """The tool set a workspace declares. The only place this is decided.

    Returns the validated ``active_tools`` from ``.papersmith/config.json``.
    Fail-soft by contract: when that file is absent, unreadable, corrupt, or
    missing/malformed in ``active_tools``, this resolver emits exactly one
    aggregated :class:`UserWarning` and falls back to :data:`ALL_TOOLS`. It never
    raises, so a consumer that only needs the declared set always proceeds.

    That guarantee covers this resolver alone. ``status`` and ``audit`` still
    require a valid workspace config and raise ``UserError`` without one, because
    they read it independently of this fallback.
    """
    config_path = workspace / ".papersmith" / "config.json"
    try:
        return tuple(load_workspace_config(workspace)["active_tools"])
    except (UserError, OSError, UnicodeDecodeError) as exc:
        _warnings.warn(
            f"could not read the declared tool set from {config_path} ({exc}); "
            f"assuming all runtimes: {', '.join(ALL_TOOLS)}",
            UserWarning,
            stacklevel=2,
        )
        return ALL_TOOLS


def _context_with_defaults(context: dict[str, Any]) -> dict[str, Any]:
    result = dict(context)
    result.setdefault("name", "paper-workspace")
    result.setdefault("title", result["name"])
    result.setdefault("topic", "unspecified")
    result.setdefault("version", "0.1.0")
    result.setdefault("tools", ", ".join(ALL_TOOLS))
    result.setdefault("agents", "- No specialized agents have been installed yet.")
    # One statement of the paper-construction flow, shared by every harness:
    # the flow template of the workspace's line (``manifest.LINES``); a
    # workspace that records no known line keeps the experimental flow.
    from ..core import manifest  # ``manifest`` imports this package

    flow = manifest.flow_template(result.get("paper_kind"))
    result.setdefault("paper_flow", render_package_template(flow, {}).strip())
    # One statement of which language the agent replies in and which stays English.
    result.setdefault("language_rule", render_package_template("language.md.tpl", {}).strip())
    return result


def render_gitignore_block(ctx: dict[str, Any]) -> str:
    """The managed ``.gitignore`` block's body for ``ctx``'s setting.

    The template's shared lines, then the research-content variant the
    workspace chose. Lines starting with ``#@`` are template notes and the
    variant openers: they never reach the rendered file.
    """
    sections: dict[str | None, list[str]] = {None: []}
    current: str | None = None
    for line in render_package_template("gitignore.tpl", ctx).splitlines(keepends=True):
        if line.startswith("#@"):
            note = line[2:].strip()
            if note.startswith("research-content:"):
                current = note.partition(":")[2].strip()
                if current not in GITIGNORE_VARIANTS or current in sections:
                    raise UserError(f"gitignore.tpl: unknown or repeated variant {current!r}")
                sections[current] = []
            continue
        sections[current].append(line)
    if any(variant not in sections for variant in GITIGNORE_VARIANTS):
        raise UserError(f"gitignore.tpl must carry the variants {GITIGNORE_VARIANTS}")
    variant = "tracked" if ctx.get("track_research_content") is True else "private"
    return "".join(sections[None] + sections[variant])


def _render_tool_extras(
    tool: str,
    ctx: dict[str, Any],
    projected_agents: dict[str, list[dict[str, str]]],
    commands: list[dict[str, str]] | None,
) -> dict[str, str]:
    rendered: dict[str, str] = {}
    if tool == "pi":
        rendered[".pi/gentle-ai/persona.json"] = render_package_template("persona.json.tpl", ctx)
        rendered[PLUGIN_FILES["pi"]] = render_package_template("pi-extension.js.tpl", ctx)
    if tool == "opencode":
        rendered["opencode.json"] = render_package_template("opencode.json.tpl", ctx)
        rendered[PLUGIN_FILES["opencode"]] = render_package_template("opencode-plugin.js.tpl", ctx)
    agents = projected_agents.get(tool)
    if agents:
        agent_dir = AGENT_DIRS[tool]
        for agent in agents:
            rendered[f"{agent_dir}/{agent['name']}.md"] = agent["text"]
    if tool in COMMAND_TOOLS and commands:
        prefix = COMMAND_PREFIXES[tool]
        for command in commands:
            command_ctx = dict(ctx)
            command_ctx.update({
                "skill_name": command["name"],
                "skill_path": f"skills/{command['name']}/SKILL.md",
                "description_yaml": yaml_double_quote(command["description"]),
            })
            rendered[f"{prefix}/{command['name']}.md"] = render_package_template(
                "command.md.tpl", command_ctx
            )
    return rendered


def render_files(
    workspace: Path,
    context: dict[str, Any] | None = None,
    tools: list[str] | tuple[str, ...] = ALL_TOOLS,
    *,
    warnings: list[str] | None = None,
) -> dict[str, str]:
    ctx = _context_with_defaults(context or context_for_workspace(workspace))
    rendered: dict[str, str] = {
        ".gitignore": f"{MANAGED_BLOCK_BEGIN}\n{render_gitignore_block(ctx)}{MANAGED_BLOCK_END}\n"
    }
    commands = (
        collect_commands(workspace, warnings=warnings)
        if any(tool in COMMAND_TOOLS for tool in tools)
        else None
    )
    collectors = {
        "pi": collect_pi_agents,
        "opencode": collect_opencode_agents,
        "antigravity": collect_antigravity_agents,
    }
    projected_agents = {
        tool: collector(workspace, warnings=warnings)
        for tool, collector in collectors.items()
        if tool in tools
    }
    for tool in tools:
        if tool not in TOOL_OUTPUTS:
            raise UserError(f"unsupported runtime generator: {tool}")
        output, template = TOOL_TEMPLATES[tool]
        rendered[output] = render_package_template(template, ctx)
        rendered.update(_render_tool_extras(tool, ctx, projected_agents, commands))
    return rendered


def _resolve_target_content(
    relpath: str,
    path: Path,
    content: str,
    baseline: Mapping[str, str] | None,
) -> str | None:
    if relpath not in MANAGED_BLOCK_FILES or not fs.is_regular_file(path):
        return content
    try:
        existing = path.read_bytes()
    except OSError:
        return None
    return merge_managed(relpath, content, existing, (baseline or {}).get(relpath))


def _write_if_changed(path: Path, encoded: bytes) -> str:
    """Return ``'changed'``, ``'unchanged'``, or ``'unsynchronized'``."""
    if fs.is_regular_file(path):
        try:
            if path.read_bytes() == encoded:
                return "unchanged"
        except OSError:
            pass  # Present but unreadable: try to overwrite it below.
    elif fs.exists(path):
        return "unsynchronized"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(encoded)
    except OSError:
        return "unsynchronized"
    return "changed"


def apply_generated(
    workspace: Path,
    context: dict[str, Any] | None = None,
    tools: list[str] | tuple[str, ...] = ALL_TOOLS,
    *,
    warnings: list[str] | None = None,
    skipped: list[str] | None = None,
    baseline: Mapping[str, str] | None = None,
) -> list[str]:
    """Write every rendered file, never blocking on a damaged workspace.

    Every target passes the same regular-file gate the readers use. A rendered
    path occupied by a directory, socket, device, FIFO or dangling symlink is
    reported and skipped rather than opened: a write to a FIFO would block
    forever, and a device would accept unbounded bytes. An unsearchable parent
    is reported too, instead of aborting the run part-way through, after the kit
    copy has already mutated the workspace.

    A skipped path is left exactly as it was and named in ``skipped``, so its
    caller can keep it in the manifest baseline: ``workspace_framework_files``
    omits a path it cannot hash, so a baseline rewritten without it would drop
    the path from both sides of the comparison and ``status`` would report a
    false "no drift".

    A path in :data:`MANAGED_BLOCK_FILES` is merged rather than replaced (see
    :func:`merge_managed`). ``baseline`` is the stored manifest's digests, so a
    file written before the block existed and never edited can be told apart
    from one the workspace added lines to; without it every such file is
    treated as edited, which keeps lines rather than losing them. A file that
    cannot be merged is skipped and reported like any other.
    """
    changed: list[str] = []
    unsynchronized: list[str] = []
    for relpath, content in render_files(workspace, context, tools, warnings=warnings).items():
        path = workspace / relpath
        resolved = _resolve_target_content(relpath, path, content, baseline)
        if resolved is None:
            unsynchronized.append(relpath)
            continue
        outcome = _write_if_changed(path, resolved.encode("utf-8"))
        if outcome == "unsynchronized":
            unsynchronized.append(relpath)
        elif outcome == "changed":
            changed.append(relpath)
    if skipped is not None:
        skipped.extend(unsynchronized)
    if unsynchronized:
        reported = [f"skipping '{relpath}': not written" for relpath in unsynchronized]
        if warnings is not None:
            warnings.extend(reported)
        else:
            # One aggregated warning for the same reason collect_commands emits
            # one: the default filter dedupes by (module, line), so per-path
            # warnings would silently drop all but the first.
            _warnings.warn("\n".join(reported), UserWarning, stacklevel=2)
    return changed


def check_generated(
    workspace: Path,
    context: dict[str, Any] | None = None,
    tools: list[str] | tuple[str, ...] = ALL_TOOLS,
    *,
    warnings: list[str] | None = None,
) -> list[str]:
    """Rendered paths whose on-disk bytes are not verifiably current.

    Anything that is not a readable regular file counts as drift: the same gate
    the readers use, plus a guarded read, so this answers the same way
    ``status`` does for that path instead of raising where ``status`` reports.
    """
    drifted: list[str] = []
    for relpath, content in render_files(workspace, context, tools, warnings=warnings).items():
        path = workspace / relpath
        if not fs.is_regular_file(path):
            drifted.append(relpath)
            continue
        try:
            if managed_view(relpath, path.read_bytes()) != content.encode("utf-8"):
                drifted.append(relpath)
        except OSError:
            # A regular file whose mode denies the read: present, but not
            # verifiably current, which is drift.
            drifted.append(relpath)
    return drifted

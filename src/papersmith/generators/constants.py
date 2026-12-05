"""Shared constants, capability matrix, and per-runtime tool mappings."""

from __future__ import annotations

from dataclasses import dataclass

ALL_TOOLS = ("claude", "opencode", "pi", "antigravity")

#: Each runtime's *static* entrypoints. Used to answer "is this a known runtime?"
#: and, for a runtime a workspace does not declare, to name that runtime's
#: surplus static files in ``audit``. It is deliberately not a complete
#: rendered-path list and cannot become one: the dynamic
#: ``.opencode/commands/<name>.md``, ``.claude/commands/<name>.md`` and
#: ``.pi/prompts/<name>.md`` files are one per
#: discovered skill. :func:`render_files` is the single authority for
#: the path set.
TOOL_OUTPUTS = {
    "claude": ("CLAUDE.md",),
    "opencode": ("OPENCODE.md",),
    "pi": (".pi/APPEND_SYSTEM.md", ".pi/gentle-ai/persona.json"),
    "antigravity": (".agents/AGENTS.md",),
}

TOOL_TEMPLATES = {
    "claude": ("CLAUDE.md", "claude.md.tpl"),
    "opencode": ("OPENCODE.md", "opencode.md.tpl"),
    "pi": (".pi/APPEND_SYSTEM.md", "pi.md.tpl"),
    "antigravity": (".agents/AGENTS.md", "antigravity-rules.md.tpl"),
}

#: Static entrypoints an earlier release generated and a later one retired.
#:
#: Kept as a named table rather than dropped from history so the two questions a
#: retired path raises stay answerable. ``bridges.audit`` reports one that is
#: still on disk, because nothing regenerates it and no other check would ever
#: mention it again. ``core.upgrade`` removes one that this tool itself
#: baselined, for a runtime the workspace still declares: a path that was never
#: baselined is not this tool's output and is never removed, which is the same
#: boundary ``core.upgrade._orphaned`` holds for dynamic outputs.
RETIRED_STATIC = {
    "pi": ("PI.md",),
}

#: Baseline marker for a managed path a run could not synchronize or remove.
#: A sha256 digest is 64 hex characters, so this cannot collide with one, and
#: ``workspace_framework_files`` omits such a path from the live map — the
#: comparison therefore always mismatches and ``status`` reports it as drift
#: instead of losing it when the baseline is rewritten.
UNSYNCHRONIZED = "unsynchronized"

#: Agent definitions in `.claude/agents/` that another tool owns, by file stem.
#: Caztor writes `caztor.md` there and its own opencode and Antigravity copies
#: (`.opencode/agents/caztor.md`, `.agents/agents/caztor.md`), and never writes
#: `.pi/`; smith neither lists nor projects them, so `upgrade` cannot overwrite
#: Caztor's copies or create a Pi one.
FOREIGN_AGENTS = frozenset({"caztor"})

#: The agent files those tools write themselves, which smith must never remove
#: even when an older release baselined them as its own projections.
FOREIGN_AGENT_FILES = frozenset(
    f"{directory}/{name}.md" for name in FOREIGN_AGENTS
    for directory in (".claude/agents", ".opencode/agents", ".agents/agents")
)

COMMAND_TOOLS = ("opencode", "claude", "pi")

#: Where each command tool reads project slash commands from. Pi calls them
#: prompt templates; the body is the same `command.md.tpl` for all three.
COMMAND_PREFIXES = {
    "opencode": ".opencode/commands",
    "claude": ".claude/commands",
    "pi": ".pi/prompts",
}

#: Where each tool reads subagent definitions from. Claude's are the kit's own
#: source files (``.claude/agents``, copied not rendered); the other three are
#: projections :func:`render_files` writes from them.
AGENT_DIRS = {
    "claude": ".claude/agents",
    "opencode": ".opencode/agents",
    "pi": ".pi/agents",
    "antigravity": ".agents/agents",
}

#: The generated safety plugin/extension each tool loads, where it has one.
#: Claude has none: its guard is a documented opt-in hook (docs/guard-hooks.md).
PLUGIN_FILES = {
    "opencode": ".opencode/plugins/refuse-offpath-push.js",
    "pi": ".pi/extensions/refuse-offpath-push.js",
}

CAPABILITIES = ("skills", "commands", "agents", "plugins")


@dataclass(frozen=True)
class Capability:
    """One cell of the support matrix: whether the harness gets it, and where."""

    supported: bool
    artifact: str | None = None  # directory (commands, agents) or file (plugins)
    #: Documented caveat for an unsupported cell; never changes what is generated.
    note: str | None = None


#: Antigravity's only slash-command mechanism (workflows) is deprecated in favour
#: of skills and its workspace path is unverified, so no command files are
#: generated; skills already work as `/<skill-name>`.
CAPABILITY_NOTES = {
    ("antigravity", "commands"): "via skills (workflows deprecated)",
}


def _build_capabilities() -> dict[str, dict[str, Capability]]:
    """Derived from the same constants :func:`render_files` writes through, so
    a generated output with no entry (or an entry with no output) is a test
    failure rather than silent drift. Every tool in :data:`ALL_TOOLS` is served
    by the ``skills`` symlink roster (``manifest.HARNESS_SKILL_LINKS``); a test
    pins that agreement because ``manifest`` imports this module."""
    matrix: dict[str, dict[str, Capability]] = {}
    for tool in ALL_TOOLS:
        matrix[tool] = {
            "skills": Capability(True),
            "commands": Capability(
                tool in COMMAND_TOOLS,
                COMMAND_PREFIXES.get(tool),
                CAPABILITY_NOTES.get((tool, "commands")),
            ),
            "agents": Capability(tool in AGENT_DIRS, AGENT_DIRS.get(tool)),
            "plugins": Capability(tool in PLUGIN_FILES, PLUGIN_FILES.get(tool)),
        }
    return matrix


HARNESS_CAPABILITIES = _build_capabilities()

#: Pi's project settings. Pi installs the packages declared here once the
#: project is trusted, so the web tools the agent projection names are present
#: on every machine, not only where the operator installed them personally.
PI_SETTINGS_FILE = ".pi/settings.json"
PI_PACKAGES = ("npm:pi-web-access",)

#: Claude tool names to Pi tool names for the `.pi/agents/` projection.
#: Unknown names pass through lowercased rather than silently dropped, so a
#: new Claude tool shows up verbatim instead of vanishing. Web tools come from
#: the pi-web-access package, which the workspace declares in
#: :data:`PI_SETTINGS_FILE` (see :func:`seed_pi_settings`).
PI_TOOL_MAP = {
    "read": "read",
    "glob": "find",
    "grep": "grep",
    "write": "write",
    "edit": "edit",
    "bash": "bash",
    "websearch": "web_search",
    "webfetch": "fetch_content",
}

#: Claude tool names to the OpenCode permission keys that gate them, for the
#: `.opencode/agents/` projection. OpenCode has no `tools:` allow-list any more
#: (documented as deprecated); a subagent is restricted through `permission`
#: keys with `allow`/`deny` values. `Write` and `Edit` share the single `edit`
#: key, which OpenCode applies to every file modification. `Glob` also grants
#: `list` (directory listing), which is no wider than globbing. A tool absent
#: from this map is never granted: it is skipped with a warning.
OPENCODE_TOOL_PERMISSIONS = {
    "read": ("read",),
    "glob": ("glob", "list"),
    "grep": ("grep",),
    "write": ("edit",),
    "edit": ("edit",),
    "bash": ("bash",),
    "websearch": ("websearch",),
    "webfetch": ("webfetch",),
}

#: Every permission key the projection decides explicitly. A key no source tool
#: grants is written as `deny`, so a read-only agent can never inherit edit,
#: bash, network or sub-agent access from OpenCode's permissive defaults.
OPENCODE_PERMISSION_KEYS = (
    "read", "glob", "grep", "list", "edit", "bash", "webfetch", "websearch", "task",
)

#: Claude tool names to the Antigravity tool names listed in its hooks docs
#: (https://antigravity.google/docs/hooks), for the `.agents/agents/`
#: projection. Antigravity's `tools:` is an explicit allow-list (default
#: empty). `Write` and `Edit` map to the distinct file-write and file-replace
#: tools; `Glob` also grants `list_dir`, which is no wider than globbing. A tool
#: absent from this map is never granted: it is skipped with a note.
ANTIGRAVITY_TOOL_MAP = {
    "read": ("view_file",),
    "glob": ("find_by_name", "list_dir"),
    "grep": ("grep_search",),
    "write": ("write_to_file",),
    "edit": ("replace_file_content", "multi_replace_file_content"),
    "bash": ("run_command",),
    "websearch": ("search_web",),
    "webfetch": ("read_url_content",),
}

#: The research-content variants ``gitignore.tpl`` carries, each opened by its
#: ``#@ research-content: <variant>`` line. ``private`` keeps research content
#: local (the default); ``tracked`` versions it and ignores only build products,
#: for a workspace whose ``papersmith.yaml`` sets ``track_research_content: true``.
GITIGNORE_VARIANTS = ("private", "tracked")

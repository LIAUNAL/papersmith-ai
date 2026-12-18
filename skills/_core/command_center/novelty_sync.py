"""The novelty graph follows the specification: sync ``.papersmith/novelty_graph.json``.

The 3D novelty graph (``novelty_graph.py``) draws ``.papersmith/novelty_graph.json``
as an agent wrote it. When the proposal is iterated, the specification
(``.papersmith/model_spec.json``, kept on the latest revision by
``idea_sync.py``) moves on and the graph keeps drawing the ideas of an older
revision. This sync brings the graph's *idea nodes* to the specification's
current ideas:

- the problem tree's causes (``DC1``...) and effects (``EF1``...), group ``problem``;
- the pillars and the hypotheses, group ``novelty``.

An idea node is a node of group ``problem`` or ``novelty`` whose id has the
shape the specification gives its ideas (``DC1``, ``EF2``, ``C1``, ``P3``,
``H4``). For each current idea, a node that exists keeps its label (an agent
usually shortens it), takes the idea's text as ``desc`` and, for a pillar or a
hypothesis with a title, its name as ``label``; a missing one is added with the
link that places it (cause -> problem ``causes``, problem -> effect ``leads to``,
pillar -> core ``pillar of``, hypothesis -> each of its pillars ``tests``). An
idea node the specification no longer holds is removed, with its links. Every
other node and link (the core, the problem hub, the SOTA references, the
results) is kept as written. With no graph yet, one is built from the
specification: a core node, the problem hub and the ideas.

The write keeps the file's indent and is idempotent: a second run reports
nothing added, pruned or changed and writes nothing. Without a specification,
or one with no ideas, it writes nothing. "Update board" (``board_refresh.py``)
runs it after the ideas sync. Stdlib only::

    python skills/_core/command_center/novelty_sync.py --root . [--dry-run]
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

GRAPH_REL = ".papersmith/novelty_graph.json"
SPEC_REL = ".papersmith/model_spec.json"

#: The ids the specification gives its ideas.
IDEA_ID = re.compile(r"^(DC|EF|C|P|H)\d+$")
IDEA_GROUPS = frozenset({"problem", "novelty"})
LABEL_MAX = 60

CORE_ID = "core"
PROBLEM_ID = "problem"


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _entries(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def short_label(text: str) -> str:
    """The text, cut on a word boundary to fit a node label."""
    text = " ".join(text.split()).rstrip(".")
    if len(text) <= LABEL_MAX:
        return text
    cut = text[:LABEL_MAX].rsplit(" ", 1)[0].rstrip(",;:")
    return f"{cut}…"


def ideas(spec: Any) -> list[dict[str, Any]]:
    """The specification's current ideas, in order: causes, effects, pillars,
    hypotheses. Each is ``{id, kind, text, title, pillars}``."""
    novelty = spec.get("novelty") if isinstance(spec, dict) else None
    if not isinstance(novelty, dict):
        return []
    tree = novelty.get("problem_tree") if isinstance(novelty.get("problem_tree"), dict) else {}
    found: list[dict[str, Any]] = []

    def add(kind: str, entry: dict[str, Any], text: str, title: str = "",
            pillars: list[str] | None = None) -> None:
        ident = _text(entry.get("id"))
        if ident and IDEA_ID.match(ident) and not any(item["id"] == ident for item in found):
            found.append({"id": ident, "kind": kind, "text": text, "title": title,
                          "pillars": pillars or []})

    for cause in _entries(tree.get("causes")):
        add("cause", cause, _text(cause.get("text")))
    for effect in _entries(tree.get("effects")):
        add("effect", effect, _text(effect.get("text")))
    for pillar in _entries(novelty.get("pillars")):
        add("pillar", pillar, _text(pillar.get("summary")) or _text(pillar.get("details")),
            _text(pillar.get("name")))
    for hypothesis in _entries(novelty.get("hypotheses")):
        links = hypothesis.get("pillars")
        if not isinstance(links, list):
            links = [hypothesis.get("pillar")]
        add("hypothesis", hypothesis, _text(hypothesis.get("statement")), _text(hypothesis.get("title")),
            [_text(p) for p in links if _text(p)])
    return found


_GROUP = {"cause": "problem", "effect": "problem", "pillar": "novelty", "hypothesis": "novelty"}
_CATEGORY = {"cause": "Proposed cause", "effect": "Potential consequence", "pillar": "Pillar",
             "hypothesis": "Hypothesis"}


def _new_node(idea: dict[str, Any], revision: str) -> dict[str, Any]:
    label = idea["title"] or short_label(idea["text"]) or idea["id"]
    return {"id": idea["id"], "group": _GROUP[idea["kind"]], "label": label,
            "category": _CATEGORY[idea["kind"]], "badge": idea["id"], "desc": idea["text"],
            "rhetorical_question": "", "paragraph_text": "", "metrics": "", "novelty_claim": "",
            "thesis_ref": f"proposal {revision}".strip(), "section_ref": "", "paper_blocks": []}


def _hub(nodes: list[dict[str, Any]], group: str) -> str | None:
    """The first node of ``group`` that is not an idea node."""
    for node in nodes:
        if node.get("group") == group and not IDEA_ID.match(str(node.get("id", ""))):
            return str(node.get("id"))
    return None


def _empty_graph(spec: dict[str, Any]) -> dict[str, Any]:
    novelty = spec.get("novelty") if isinstance(spec.get("novelty"), dict) else {}
    tree = novelty.get("problem_tree") if isinstance(novelty.get("problem_tree"), dict) else {}
    title = _text(spec.get("title")) or "Proposal"
    central = tree.get("central")
    if isinstance(central, dict):
        central = central.get("text")
    problem = _text(central) or _text(novelty.get("problem_statement"))
    return {
        "title": f"Novelty graph — {title}",
        "summary": _text(spec.get("executive_summary")),
        "nodes": [
            {"id": CORE_ID, "group": "core", "label": title, "category": "Proposal",
             "badge": "CORE", "desc": _text(spec.get("executive_summary"))},
            {"id": PROBLEM_ID, "group": "problem", "label": short_label(problem) or "Central problem",
             "category": "Central problem", "badge": "PROBLEM", "desc": problem},
        ],
        "links": [{"source": PROBLEM_ID, "target": CORE_ID, "relation": "motivates"}],
    }


def _placing_links(idea: dict[str, Any], core: str | None, problem: str | None) -> list[dict[str, str]]:
    kind, ident = idea["kind"], idea["id"]
    if kind == "cause" and problem:
        return [{"source": ident, "target": problem, "relation": "causes"}]
    if kind == "effect" and problem:
        return [{"source": problem, "target": ident, "relation": "leads to"}]
    if kind == "pillar" and core:
        return [{"source": ident, "target": core, "relation": "pillar of"}]
    if kind == "hypothesis":
        return [{"source": ident, "target": pillar, "relation": "tests"} for pillar in idea["pillars"]]
    return []


def _ends(link: dict[str, Any]) -> tuple[str, str]:
    return str(link.get("source", "")), str(link.get("target", ""))


def sync_graph(graph: Any, spec: Any) -> tuple[dict[str, Any], dict[str, list[str]]]:
    """The graph brought to the specification's ideas, and ``{added, pruned,
    changed}`` (idea ids, in the specification's order). Pure: ``graph`` is not
    modified; ``None`` (or a graph without nodes) builds one."""
    current = ideas(spec)
    revision = ""
    if isinstance(spec, dict) and isinstance(spec.get("novelty"), dict):
        revision = _text(spec["novelty"].get("source_revision"))
    if isinstance(graph, dict) and isinstance(graph.get("nodes"), list):
        out = copy.deepcopy(graph)
    else:
        out = _empty_graph(spec if isinstance(spec, dict) else {})
    nodes = [node for node in out["nodes"] if isinstance(node, dict)]
    links = [link for link in out.get("links") or [] if isinstance(link, dict)]
    wanted = {idea["id"] for idea in current}

    pruned = [str(node.get("id")) for node in nodes
              if node.get("group") in IDEA_GROUPS and IDEA_ID.match(str(node.get("id", "")))
              and node.get("id") not in wanted]
    nodes = [node for node in nodes if str(node.get("id")) not in pruned]

    by_id = {str(node.get("id")): node for node in nodes}
    core, problem = _hub(nodes, "core"), _hub(nodes, "problem")
    added: list[str] = []
    changed: list[str] = []
    for idea in current:
        node = by_id.get(idea["id"])
        if node is None:
            node = _new_node(idea, revision)
            nodes.append(node)
            by_id[idea["id"]] = node
            added.append(idea["id"])
            links.extend(_placing_links(idea, core, problem))
            continue
        before = (node.get("label"), node.get("desc"))
        if idea["text"]:
            node["desc"] = idea["text"]
        if idea["kind"] in ("pillar", "hypothesis") and idea["title"]:
            node["label"] = idea["title"]
        if (node.get("label"), node.get("desc")) != before:
            changed.append(idea["id"])

    known = set(by_id)
    kept: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for link in links:
        source, target = _ends(link)
        key = (source, target, str(link.get("relation", link.get("label", ""))))
        if source in known and target in known and key not in seen:
            seen.add(key)
            kept.append(link)
    out["nodes"] = nodes
    out["links"] = kept
    return out, {"added": added, "pruned": pruned, "changed": changed}


def _indent(raw: str) -> int | None:
    match = re.search(r"\n( +)\"", raw)
    return len(match.group(1)) if match else (None if raw.strip() else 2)


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise


def sync(root: Path | str, *, dry_run: bool = False) -> dict[str, Any]:
    """Write the synced graph. ``state`` is ``synced`` (written), ``unchanged``
    or ``skipped`` (no specification or no ideas; ``detail`` says why)."""
    root = Path(root).expanduser().resolve()
    spec_path = root / SPEC_REL
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"state": "skipped", "detail": f"{SPEC_REL} not found"}
    except (OSError, ValueError) as error:
        return {"state": "failed", "detail": f"{SPEC_REL} unreadable: {error}"}
    if not ideas(spec):
        return {"state": "skipped", "detail": f"{SPEC_REL} holds no ideas yet"}
    graph_path = root / GRAPH_REL
    raw = ""
    graph = None
    try:
        raw = graph_path.read_text(encoding="utf-8")
        graph = json.loads(raw)
    except FileNotFoundError:
        pass
    except (OSError, ValueError) as error:
        return {"state": "failed", "detail": f"{GRAPH_REL} unreadable: {error}"}
    out, report = sync_graph(graph, spec)
    if not any(report.values()) and graph is not None and out == graph:
        return {"state": "unchanged", "detail": f"{GRAPH_REL} already follows the specification",
                **report, "written": False}
    if not dry_run:
        text = json.dumps(out, indent=_indent(raw) if raw else 2, ensure_ascii=False)
        _write_atomic(graph_path, text + ("\n" if not raw or raw.endswith("\n") else ""))
    detail = (f"{len(report['added'])} added, {len(report['pruned'])} pruned, "
              f"{len(report['changed'])} changed -> {GRAPH_REL}")
    return {"state": "synced", "detail": detail, **report, "written": not dry_run}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="novelty_sync.py", description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".")
    parser.add_argument("--dry-run", action="store_true", help="report, write nothing")
    args = parser.parse_args(argv)
    result = sync(args.root, dry_run=args.dry_run)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["state"] == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())

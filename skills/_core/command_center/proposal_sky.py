"""Draw the latest proposal revision inside the SOTA sky.

The proposal deliberation documents three steps for the picture that travels
with a published revision (``skills/proposal-deliberation/SKILL.md``, "The
graph"): merge the revision's overlay into the constellation, check the merged
atlas, render it. Until now an agent ran them by hand when asked to update the
board. The board refresh (``board_refresh.py``) runs them for the latest
published revision whose overlay exists, with the workspace's own scripts as
child processes of the current interpreter:

1. ``skills/proposal-deliberation/scripts/merge_proposal_sky.py
   sota-pool/atlas.json proposals/<revision>.sky.json --out <staging>``;
2. ``skills/plausibility/scripts/check_atlas.py <staging>``;
3. ``skills/plausibility/scripts/render_atlas.py <staging> --out <staging page>
   --title "Proposal rNN — in the SOTA sky"``.

Only when all three pass do the results replace
``sota-pool/atlas.with-proposal.json`` and ``proposals/<revision>.graph.html``,
so an overlay that fails never replaces a good picture. The picture is drawn
only when it is missing or older than its overlay or ``sota-pool/atlas.json``;
otherwise it is reported up to date. Every path is fixed; nothing comes from
request input.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from . import idea_sync

MERGER = ("skills", "proposal-deliberation", "scripts", "merge_proposal_sky.py")
CHECKER = ("skills", "plausibility", "scripts", "check_atlas.py")
RENDERER = ("skills", "plausibility", "scripts", "render_atlas.py")
MERGED_REL = "sota-pool/atlas.with-proposal.json"
TIMEOUT_SECONDS = 120
TEXT_MAX = 300


def _result(state: str, detail: str, **extra: Any) -> dict[str, Any]:
    return {"state": state, "detail": detail[:TEXT_MAX], **extra}


def _first_line(done: subprocess.CompletedProcess[str], fallback: str) -> str:
    lines = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
    return lines[0] if lines else fallback


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def draw(root: Path | str) -> dict[str, Any]:
    """Draw the latest revision's picture. ``state``: ``ok`` (drawn, or already
    up to date), ``skipped`` (no atlas, no published revision, no overlay, no
    scripts) or ``failed`` (a script refused; nothing was replaced)."""
    root = Path(root).expanduser().resolve()
    atlas = root / "sota-pool" / "atlas.json"
    if not atlas.is_file():
        return _result("skipped", "sota-pool/atlas.json not found")
    proposal, _ = idea_sync.latest_overlay(root)
    if proposal is None:
        return _result("skipped", "no published proposal revision")
    overlay = proposal.with_suffix(".sky.json")
    if not overlay.is_file():
        return _result("skipped", f"{overlay.name} not found")
    revision = idea_sync.revision_label(proposal)
    graph = proposal.with_suffix(".graph.html")
    if graph.is_file() and _mtime(graph) >= max(_mtime(overlay), _mtime(atlas)):
        return _result("ok", f"{revision} graph up to date ({graph.name})", revision=revision, drawn=False)
    scripts = [root.joinpath(*parts) for parts in (MERGER, CHECKER, RENDERER)]
    missing = [path.name for path in scripts if not path.is_file()]
    if missing:
        return _result("skipped", "missing " + ", ".join(missing) + " in the workspace's skills/")
    merger, checker, renderer = (str(path) for path in scripts)

    merged = root / MERGED_REL
    with tempfile.TemporaryDirectory(prefix=".proposal-sky-", dir=str(root / "sota-pool")) as holder:
        staged_atlas = Path(holder) / "atlas.with-proposal.json"
        staged_page = Path(holder) / "graph.html"

        def run(argv: list[str]) -> subprocess.CompletedProcess[str]:
            return subprocess.run([sys.executable, *argv], cwd=str(root), capture_output=True,
                                  text=True, timeout=TIMEOUT_SECONDS, check=False)

        try:
            done = run([merger, str(atlas), str(overlay), "--out", str(staged_atlas)])
            if done.returncode != 0:
                return _result("failed", f"merge refused: {_first_line(done, 'merge_proposal_sky.py failed')}",
                               revision=revision)
            done = run([checker, str(staged_atlas)])
            if done.returncode != 0:
                return _result("failed", f"check refused: {_first_line(done, 'check_atlas.py failed')}",
                               revision=revision)
            done = run([renderer, str(staged_atlas), "--out", str(staged_page),
                        "--title", f"Proposal {revision} — in the SOTA sky"])
            if done.returncode != 0:
                return _result("failed", f"render refused: {_first_line(done, 'render_atlas.py failed')}",
                               revision=revision)
        except subprocess.TimeoutExpired:
            return _result("failed", f"the proposal graph exceeded {TIMEOUT_SECONDS}s", revision=revision)
        except OSError as error:
            return _result("failed", f"could not start the scripts: {error}", revision=revision)
        os.replace(staged_atlas, merged)
        os.replace(staged_page, graph)
    return _result("ok", f"{revision} drawn in the SOTA sky -> proposals/{graph.name}",
                   revision=revision, drawn=True)


__all__ = ["MERGED_REL", "draw"]

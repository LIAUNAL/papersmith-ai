"""Managed-block marker inspection and merging for partially owned files."""

from __future__ import annotations

import hashlib
from typing import Literal, Mapping

#: Rendered files the framework owns only part of: a block between these two
#: marker lines. ``upgrade`` rewrites the block and keeps every line outside it,
#: and ``status``/``audit`` compare only the block. ``.gitignore`` is the one
#: rendered file a user is expected to edit -- their own data folders, their
#: editor's files -- and before 0.14.0 every upgrade overwrote it whole.
MANAGED_BLOCK_FILES = frozenset({".gitignore"})
MANAGED_BLOCK_BEGIN = (
    "# >>> papersmith managed block: `smith upgrade` rewrites every "
    "line up to the closing marker"
)
MANAGED_BLOCK_END = (
    "# <<< papersmith managed block ends: lines below this marker are this "
    "workspace's own, and upgrade keeps them"
)
#: Begin markers earlier releases wrote. 0.19.0 renamed the command in the
#: marker to `smith upgrade`; a block opened by the old wording is still the
#: framework's, and the next write replaces it with the current marker.
LEGACY_BLOCK_BEGINS = frozenset({
    "# >>> papersmith managed block: `papersmith upgrade` rewrites every "
    "line up to the closing marker",
})
#: Lines the managed block carried in earlier releases and no longer does. A
#: file with no markers (written before 0.14.0) is converted by keeping every
#: line the new block does not carry, so without this a template line whose
#: wording changed since would be kept below the block as if the workspace had
#: written it. 0.70.0 removed the `papersmith` command from a comment.
RETIRED_BLOCK_LINES: Mapping[str, frozenset[str]] = {
    ".gitignore": frozenset({
        "# `papersmith init`/`upgrade` and `scripts/setup-harnesses.sh`. `skills/` is",
    }),
}


def _block_span(lines: list[str]) -> tuple[int, int] | None | Literal[False]:
    """Where the managed block sits in ``lines``.

    ``(begin, end)`` line indices for exactly one begin marker followed by
    exactly one end marker; ``None`` when neither marker is present (a file
    rendered before the block existed, or one the framework never wrote);
    ``False`` for anything else -- a lone marker, a repeated one, or the two
    in the wrong order -- which cannot be told apart from the workspace's own
    lines and is therefore never guessed at.
    """
    stripped = [line.rstrip("\r\n") for line in lines]
    begins = [
        index for index, line in enumerate(stripped)
        if line == MANAGED_BLOCK_BEGIN or line in LEGACY_BLOCK_BEGINS
    ]
    ends = [index for index, line in enumerate(stripped) if line == MANAGED_BLOCK_END]
    if not begins and not ends:
        return None
    if len(begins) == 1 and len(ends) == 1 and begins[0] < ends[0]:
        return begins[0], ends[0]
    return False


def managed_view(relpath: str, data: bytes) -> bytes | None:
    """The part of a rendered file the framework owns.

    The whole file for every rendered path except those in
    :data:`MANAGED_BLOCK_FILES`, where it is the block alone when the markers
    are well formed. Drift is measured on this view, so lines a workspace added
    outside the block are never drift. A file with no markers is returned whole
    (it reads as drift until ``upgrade`` gives it a block, and its digest is
    what a manifest written before 0.14.0 recorded). ``None`` -- not
    verifiable -- for malformed markers or bytes that are not UTF-8: the file
    cannot be split into the framework's part and the workspace's, so it is
    drift until somebody repairs it, and a baseline must not record it as
    current.
    """
    if relpath not in MANAGED_BLOCK_FILES:
        return data
    try:
        lines = data.decode("utf-8").splitlines(keepends=True)
    except UnicodeDecodeError:
        return None
    span = _block_span(lines)
    if span is None:
        return data
    if span is False:
        return None
    begin, end = span
    block = "".join(lines[begin:end + 1])
    return (block if block.endswith("\n") else block + "\n").encode("utf-8")


def _merge_unmarked(
    relpath: str,
    rendered: str,
    lines: list[str],
    existing: bytes,
    baseline_digest: str | None,
) -> str:
    if baseline_digest is not None and hashlib.sha256(existing).hexdigest() == baseline_digest:
        return rendered
    carried = set(rendered.splitlines()) | RETIRED_BLOCK_LINES.get(relpath, frozenset())
    kept: list[str] = []
    for line in (raw.rstrip("\r\n") for raw in lines):
        if line in carried and line.strip():
            continue
        if not line.strip() and (not kept or not kept[-1].strip()):
            continue  # no leading blank line, and no run of them
        kept.append(line)
    while kept and not kept[-1].strip():
        kept.pop()
    if not kept:
        return rendered
    return rendered + "\n" + "\n".join(kept) + "\n"


def merge_managed(
    relpath: str,
    rendered: str,
    existing: bytes | None,
    baseline_digest: str | None = None,
) -> str | None:
    """What to write at ``relpath``, given what is already there.

    ``rendered`` unchanged for any path outside :data:`MANAGED_BLOCK_FILES`
    and for an absent file. Otherwise:

    * a well-formed block is replaced and every byte outside it is kept;
    * a file with no markers (written before 0.14.0, or by somebody else) is
      replaced whole when its digest is ``baseline_digest`` -- exactly what
      the framework last wrote, so there is nothing of the workspace's in it --
      and otherwise keeps every line the new block does not already carry,
      in order, below the block;
    * malformed markers, or bytes that are not UTF-8, return ``None``: the
      caller leaves the file alone and reports it, because there is no way to
      tell the framework's lines from the workspace's.
    """
    if relpath not in MANAGED_BLOCK_FILES or existing is None:
        return rendered
    try:
        lines = existing.decode("utf-8").splitlines(keepends=True)
    except UnicodeDecodeError:
        return None
    span = _block_span(lines)
    if span is False:
        return None
    if span is not None:
        begin, end = span
        return "".join(lines[:begin]) + rendered + "".join(lines[end + 1:])
    return _merge_unmarked(relpath, rendered, lines, existing, baseline_digest)

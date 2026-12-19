"""paper_method_name: the proposal keeps one name from its definition onward.
Stdlib `re` only (plus `paper_coherence`, `paper_identifiers`, `paper_region`);
pure over text.

The introduction presents the proposal once, with its full name and acronym
(`This work introduces <full name> (<ACRONYM>)`); the methods define the pair
explicitly; after that every section, table and figure refers to the proposal
by the acronym. A generic noun (`the proposed forecaster`, `the hybrid`) or the
full name written out again dilutes the identity the acronym gives the paper.

`proposal_name(main_tex)` is the `(full name, acronym)` pair: a recorded
`method-name` declaration reading `<full name> (<ACRONYM>)` first, otherwise
the one the abstract or introduction presents. `scan(latex, name)` reports the
offending spans of one block draft as `{line, token, text}`.
"""
from __future__ import annotations

import re

import paper_coherence
import paper_identifiers
import paper_region

#: Sections whose blocks must refer to the proposal by its acronym.
SECTIONS: frozenset[str] = frozenset({
    "materials-and-methods", "experimental-setup", "results-and-discussion", "limitations", "conclusions",
})

NOUNS = ("method", "model", "forecaster", "approach", "framework", "architecture", "network", "system",
         "pipeline")

_DECLARED = re.compile(r"^\s*(.+?)\s*\(\s*([A-Za-z][A-Za-z0-9-]{1,9})\s*\)\s*$", re.S)


def applies_to(block_id: str) -> bool:
    """True for a block of the methods, setup, results, limitations or conclusions."""
    return block_id.split(".")[0] in SECTIONS


def _declared(main_tex: str) -> tuple[str, str] | None:
    try:
        record = paper_region.read_region(main_tex.encode("utf-8"), "declarations")
        for entry in (record or {}).get("body", {}).get("records", []):
            if entry.get("kind") == "declaration" and entry.get("id") == "method-name":
                match = _DECLARED.match(str(entry.get("value", "")))
                if match and len(re.findall(r"[A-Z]", match.group(2))) >= 2:
                    return match.group(1), match.group(2)
    except Exception:  # noqa: BLE001 -- a damaged region never decides the name
        return None
    return None


def proposal_name(main_tex: str) -> tuple[str, str] | None:
    """The proposal's `(full name, acronym)`, or None when nothing qualifies."""
    declared = _declared(main_tex)
    if declared:
        return declared
    return paper_coherence.derive_name(paper_coherence.segments(main_tex.encode("utf-8")))


def scan(latex: str, name: tuple[str, str], *, methods: bool = False) -> list[dict]:
    """Each reference to the proposal in the prose of `latex` that is not its
    acronym, in document order: `the proposed <noun>` not followed by the
    acronym, and the full name written out (allowed in a `methods` block when
    the acronym follows in parentheses: the explicit definition)."""
    full, acronym = name
    cleaned = paper_identifiers.prose(latex)
    source_lines = latex.split("\n")
    acr = re.escape(acronym)
    generic = re.compile(r"\b(?:the|this)\s+proposed\s+(?:" + "|".join(NOUNS) + r")s?\b(?!\s*\(?\s*" + acr + r"\b)",
                         re.IGNORECASE)
    again = re.compile(paper_coherence.name_pattern(full), re.IGNORECASE)
    defined = re.compile(r"\s*\(\s*(?:\\\w+\s*\{)?" + acr + r"\b")
    spots = [(m.start(), m.group(0)) for m in generic.finditer(cleaned)]
    for m in again.finditer(cleaned):
        if methods and defined.match(cleaned, m.end()):
            continue
        spots.append((m.start(), m.group(0)))
    found = []
    for start, token in sorted(spots):
        line = cleaned.count("\n", 0, start) + 1
        found.append({"line": line, "token": " ".join(token.split()), "text": source_lines[line - 1].strip()[:120]})
    return found

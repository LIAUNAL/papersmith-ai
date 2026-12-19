"""paper_identifiers: the papersmith workflow identifiers a manuscript must not
name. Stdlib `re` only; pure over text.

The reader of the paper does not know the workflow that produced it, so a
hypothesis code (`H11`), a pillar code (`P2`), an experiment code (`E14`), a
binding marker (`[exp:E3]`), a gate name (`G-EXP-POC`) or the revision tag of a
workflow artifact ("protocol v05") must be said in plain words instead.

`scan(latex)` first blanks what is not prose, keeping every offset and line
number: comments, math, and the arguments of references, citations, links and
file inclusions (a label may legitimately be called `H1`). It then reports each
identifier as `{line, token, text}`.

`PATTERNS` and `DROPS` are restated in `paper_coherence` (which imports only
`re`); `tests/test_paper_workflow_identifiers.py` holds the two equal.
"""
from __future__ import annotations

import re

#: What counts as an identifier: hypothesis / pillar / experiment codes,
#: binding markers, gate names and workflow revision tags.
PATTERNS: tuple[str, ...] = (
    r"(?<![A-Za-z0-9\\-])(?:H|P|E)\d{1,3}[a-z]?(?![A-Za-z0-9])",
    r"\[(?:exp|tests|claims|out-of-scope):[^\]\n]*\]",
    r"(?<![A-Za-z0-9])G-[A-Z][A-Z-]+",
    r"(?i:\b(?:proposal|protocol|revision))\s+[rv]\d{2,3}\b",
)

#: What is not prose, blanked before matching (flags inline).
DROPS: tuple[str, ...] = (
    r"(?<!\\)%[^\n]*",
    r"(?s)\\begin\{(equation|align|alignat|gather|multline|flalign|eqnarray|math|displaymath)\*?\}.*?\\end\{\1\*?\}",
    r"(?s)(?<!\\)\$\$.*?(?<!\\)\$\$",
    r"(?s)(?<!\\)\$.*?(?<!\\)\$",
    r"(?s)\\\[.*?\\\]",
    r"(?s)\\\(.*?\\\)",
    r"\\(?:ref|eqref|autoref|cref|Cref|label|cite[A-Za-z]*|url|nolinkurl|includegraphics|input|include)\*?"
    r"\s*(?:\[[^\]]*\]\s*)*\{[^}]*\}",
    r"\\href\s*\{[^}]*\}",
)

_COMPILED_DROPS = tuple(re.compile(pattern) for pattern in DROPS)
_COMPILED = tuple(re.compile(pattern) for pattern in PATTERNS)


def _blank(match: re.Match) -> str:
    return re.sub(r"[^\n]", " ", match.group(0))


def prose(latex: str) -> str:
    """`latex` with every non-prose span blanked, offsets and newlines kept."""
    for pattern in _COMPILED_DROPS:
        latex = pattern.sub(_blank, latex)
    return latex


def scan(latex: str) -> list[dict]:
    """Each workflow identifier in the prose of `latex`, in document order:
    `{line, token, text}` (`text` is the source line, trimmed)."""
    cleaned = prose(latex)
    source_lines = latex.split("\n")
    matches = sorted((m for pattern in _COMPILED for m in pattern.finditer(cleaned)),
                     key=lambda m: (m.start(), -(m.end() - m.start())))
    found = []
    last_end = -1
    for match in matches:
        if match.start() < last_end:
            continue  # inside a marker (or other hit) already reported
        last_end = match.end()
        line = cleaned.count("\n", 0, match.start()) + 1
        found.append({
            "line": line,
            "token": match.group(0),
            "text": source_lines[line - 1].strip()[:120],
        })
    return found

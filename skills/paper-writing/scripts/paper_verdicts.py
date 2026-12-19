"""paper_verdicts: the hypothesis verdicts the results and the conclusions must
not state. Stdlib `re` only; pure over text.

Those two sections report the concepts and the measured results, what is new
and its contrast with the comparators. A sentence that pairs a hypothesis with
a verdict (supported, not supported, inconclusive, rejected, confirmed...)
states a verdict instead of the result it rests on, and a restriction belongs
to the limitations section.

`scan(latex)` blanks what is not prose, keeping every offset and line number
(`paper_identifiers.prose`: comments, math, the arguments of references,
citations, links and file inclusions), then reports each such sentence as
`{line, token, text}`.
"""
from __future__ import annotations

import re

import paper_identifiers

#: Sections whose blocks may not state a hypothesis verdict.
SECTIONS: frozenset[str] = frozenset({"results-and-discussion", "conclusions"})

HYPOTHESIS = re.compile(r"\bhypothes[ie]s\b", re.IGNORECASE)
VERDICT = re.compile(
    r"\b(?:(?:not\s+|un|partially\s+)?supported|inconclusive|rejected|confirmed|refuted|falsified|verdicts?)\b",
    re.IGNORECASE,
)


def applies_to(block_id: str) -> bool:
    """True for a block of the results-and-discussion or conclusions section."""
    return block_id.split(".")[0] in SECTIONS


def scan(latex: str) -> list[dict]:
    """Each sentence of the prose of `latex` that pairs a hypothesis word with a
    verdict term, in document order: `{line, token, text}`."""
    cleaned = paper_identifiers.prose(latex)
    source_lines = latex.split("\n")
    found = []
    for match in re.finditer(r"[^.!?]+(?:[.!?]+|\Z)", cleaned):
        sentence = match.group(0)
        hypothesis = HYPOTHESIS.search(sentence)
        verdict = VERDICT.search(sentence)
        if not (hypothesis and verdict):
            continue
        start = match.start() + hypothesis.start()
        line = cleaned.count("\n", 0, start) + 1
        found.append({
            "line": line,
            "token": verdict.group(0),
            "text": source_lines[line - 1].strip()[:120],
        })
    return found

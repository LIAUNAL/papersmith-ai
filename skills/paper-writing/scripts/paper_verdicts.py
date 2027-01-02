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

`scan_wording` finds the word itself: a hypothesis is the workspace's
instrument, so the manuscript never prints it for its own plan. A sentence that
cites a source may name a hypothesis of the literature. `scan_unmet` finds a
rule, criterion or threshold of the plan reported as unmet, or a result told as
"not established": the sentence gives the measured result and its interval
instead, and the limitations state the scope. `exempt(paper_dir)` names the
lines whose reporting guidelines ask for the prespecified hypotheses.

The `*_PATTERN` strings and `UNMET_SECTIONS` are restated in `paper_coherence`
(which imports only `re`); `tests/test_paper_plan_language.py` holds them equal.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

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


#: Lines (`paper_kind`) whose reporting guidelines, or whose own contracts, ask
#: for the hypotheses: their manuscripts keep the word.
EXEMPT_KINDS: frozenset[str] = frozenset({
    "experiment-intervention", "observational-measurement", "lab-simulation",
    "qualitative-participatory", "restructure",
})
#: Sections where a plan reported as unmet is refused; the methods and the
#: related work keep "the stopping criterion was not met" and the like.
UNMET_SECTIONS: tuple[str, ...] = ("abstract", "results-and-discussion", "limitations", "conclusions")

WORD_PATTERN = r"(?i)\bhypothes(?:[ie]s|i[sz](?:e[sd]?|ing))\b"
UNMET_PATTERN = (
    r"(?i)\b(?:(?:rule|criterion|condition|threshold|target|expectation|requirement)s?\b[^,;:]{0,60}?"
    r"\b(?:(?:is|are|was|were) (?:not|never) (?:met|satisfied|fulfilled|reached|passed)|(?:is|are|was|were) unmet|"
    r"(?:did|does|do) not hold)"
    r"|(?:(?:did|does|do|could) not|failed to) (?:meet|satisfy|fulfil|fulfill|reach|pass) (?:the|its|their|this|that)\b"
    r"(?! (?:inclusion|exclusion|eligibility))[^,;:]{0,40}?\b(?:rule|criterion|criteria|condition|threshold|target|"
    r"expectation|requirement)s?"
    r"|(?:is|are|was|were) not (?:yet )?established)\b"
)
#: A sentence end: a stop followed by a space and a capital, a command or the
#: end of the text, and not the stop of a common abbreviation.
END_PATTERN = (r"(?<!\bal)(?<!\bFig)(?<!\bEq)(?<!\bvs)(?<!e\.g)(?<!i\.e)[.!?]+(?=\s+[A-Z\\$(]|\s*\Z)")

_WORD = re.compile(WORD_PATTERN)
_UNMET = re.compile(UNMET_PATTERN)
_END = re.compile(END_PATTERN)


def exempt(paper_dir: Path) -> bool:
    """True when the workspace's line reports its prespecified hypotheses."""
    config = Path(paper_dir).resolve().parent / ".papersmith" / "config.json"
    try:
        kind = json.loads(config.read_text(encoding="utf-8")).get("paper_kind")
    except (OSError, ValueError, AttributeError):
        return False
    return kind in EXEMPT_KINDS


def _hits(latex: str, pattern: re.Pattern, *, cited_is_free: bool) -> list[dict]:
    cleaned = paper_identifiers.prose(latex)
    source_lines = latex.split("\n")
    found, start = [], 0
    for end in [m.end() for m in _END.finditer(cleaned)] + [len(cleaned)]:
        match = pattern.search(cleaned, start, end)
        if match and not (cited_is_free and "\\cite" in latex[start:end]):
            line = cleaned.count("\n", 0, match.start()) + 1
            found.append({"line": line, "token": match.group(0), "text": source_lines[line - 1].strip()[:120]})
        start = end
    return found


def scan_wording(latex: str) -> list[dict]:
    """Each sentence that prints the word hypothesis and cites no source."""
    return _hits(latex, _WORD, cited_is_free=True)


def scan_unmet(latex: str) -> list[dict]:
    """Each sentence that reports a plan as unmet or a result as not established."""
    return _hits(latex, _UNMET, cited_is_free=False)

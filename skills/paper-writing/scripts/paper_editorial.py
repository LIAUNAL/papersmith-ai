"""paper_editorial: defects a reader outside the project sees and no per-block
check can, reported by `verify` under its `editorial` key. Every check is a
warning: none changes `clean`.

In report order (`EDITORIAL_CHECKS`):

- `compared-not-reviewed`: a method `couplings.json` declares under
  `entities.methods` is named in the results (text, tables or a printed
  figure) and never introduced before them: for a published method, no
  sentence or table row that names it carries a citation; for one marked
  `"own": true` (this paper's method or a variant built for it), nothing
  earlier names it.
- `code-style-name`: a name with an underscore (`consensus_mreg`) is printed.
  A declared entity name, a path, a file name and the back matter pass.
- `spelling-variant`: British and American spellings. The variant is
  `couplings.json` `spelling`, else the babel option; with neither, only a
  paper that mixes both is reported, on its rarer side.
- `missing-limitation`: a compromise of the methods that the Limitations
  section does not name: one declared in `couplings.json` `compromises`, or a
  clause that says it is reported among the limitations.
- `figure-load`: a printed TikZ diagram with more than `MAX_ARROWS` arrows or
  `MAX_BOXES` boxes (bordered nodes and drawn rectangles). `\\foreach` is expanded; an arrow or a box a macro draws
  is not seen.
- `definition-near-use`: a term such as `\\mathcal{L}_{\\mathrm{vd}}` defined
  by a numbered equation and used by no other equation of its subsection,
  only by one in a later subsection.
- `results-follow-contributions`: the results take up the contributions
  (`facts.contributions`) in another order than the declared one.
- `author-names`: an author with no ORCID iD, and a cited surname printed
  without its particle (`Swaef et al.` for `De Swaef`).
- `pipeline-voice`: a sentence outside the AI-use declaration says an AI agent
  or a language model wrote, ran or built part of the work.
- `citation-command-fits-style`: `\\citet` or another author-naming command
  under a reference style that prints no names, in the paper or in a venue it
  is adapted to. `venue build` refuses the same (`CITATION_COMMAND_UNPRINTABLE`).
- `contribution-caveat`: a contribution item of the introduction carries a
  concessive word (but, although, though, however, yet, despite).
- `abstract-names`: the abstract does not name the proposal (the first method
  marked `"own": true`) or a declared dataset, by its name or an alias.
- `constant-rationale`: a number fixed in a displayed equation of the methods or
  the set-up has no sentence, there or in the supplement, that gives it with a
  reason or a citation. The evidence lists every such number.
- `inputs-listed`: a view `data-facts.json` measures is not named where the
  data are described, or a printed figure shows only some of a dataset's views.
- `simpler-variant-discussed`: an ablation or another arm that is not a
  published method equals or beats the proposal in a results table, and no
  later sentence names both. The evidence keeps every case and the sentences
  that claim a joint gain, for the reviewer to judge.
- `number-dense-paragraph`: a paragraph of the results with more than
  `MAX_NUMBERS` numbers, which belong in a table.
- `conclusion-repeats-results`: at least four numbers of the conclusions, and
  more than half of them, are printed in the results.
- `pointer-holds-the-number`: a sentence gives at least two decimals, or one of
  three digits, and cites tables or figures that print none of them while
  another one prints all; or a ranking (`10 of 15`) does not say of what.
- `title-comma`: the title carries a comma.
- `list-outside-contributions`: a list environment besides the contribution list
  of the introduction and one roster in the methods.
- `word-echo`: one content word `ECHO_TIMES` times or more within
  `ECHO_SENTENCES` consecutive sentences of a paragraph. The methods and the
  set-up are not read.
- `citation-only-cell`: a cell of a related-work table that holds a citation
  and no name.
- `diagram-is-a-table`: a printed diagram that is a matrix of text joined by
  fewer than `MIN_FLOW_ARROWS` arrows.
- `repeated-citation`: a source cited more than once in one section, or in more
  than `MAX_CITING_SECTIONS` sections. Citations inside tables and figures do
  not count, and the abstract and the back matter are not read.
- `uncited-paragraph`: a paragraph of the introduction or the related work with
  no citation. The proposal with its contribution list, the roadmap, the opening
  and closing paragraphs of the related work and the lead-in of a table pass.
- `long-float-note`: the note of a table or figure of more than
  `MAX_NOTE_WORDS` words, about three typeset lines.
- `short-subsection`: a subsection of the methods, the set-up or the results
  with fewer than `MIN_SUBSECTION_PARAGRAPHS` paragraphs, floats apart.
- `unexplained-dash`: a table with a cell that holds only a dash, and neither
  its caption nor its note says what the dash means.
- `undefined-unit`: an abbreviated unit (`pp`, `bps`) printed before the text
  spells it out, or in a table or figure that does not spell it out.
- `conclusion-paragraphs`: conclusions of more than `MAX_CONCLUSION_PARAGRAPHS`
  paragraphs.
- `unexplained-p-value`: a table or figure with a statistical test that labels
  its values with a bare `p`, does not say what a paired test compares, or does
  not give the level below which a difference is significant.

`run` is pure over its inputs; `gather` is the only disk read.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_bib  # noqa: E402
import paper_coherence  # noqa: E402
import paper_consistency  # noqa: E402
import paper_venue  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_core" / "implementation"))
from impl_refusals import Refused  # noqa: E402

EDITORIAL_CHECKS: tuple[str, ...] = (
    "compared-not-reviewed", "code-style-name", "spelling-variant", "missing-limitation", "figure-load",
    "definition-near-use", "results-follow-contributions", "author-names", "pipeline-voice",
    "citation-command-fits-style", "contribution-caveat", "abstract-names", "constant-rationale", "inputs-listed",
    "simpler-variant-discussed", "number-dense-paragraph", "conclusion-repeats-results", "pointer-holds-the-number",
    "title-comma", "list-outside-contributions", "word-echo", "citation-only-cell", "diagram-is-a-table",
    "repeated-citation", "uncited-paragraph", "long-float-note", "short-subsection",
    "unexplained-dash", "undefined-unit", "conclusion-paragraphs", "unexplained-p-value",
    "related-work-headings",
)
UNMEASURED_REASONS: tuple[str, ...] = (
    "NO_DECLARED_METHODS", "RESULTS_SECTION_ABSENT", "LIMITATIONS_SECTION_ABSENT", "NO_PRINTED_DIAGRAM",
    "METHODS_SECTION_ABSENT", "NO_DECLARED_CONTRIBUTIONS", "TITLE_BLOCK_UNREAD", "NO_CONTRIBUTION_ITEMS",
    "NO_DECLARED_ENTITIES", "ABSTRACT_ABSENT", "NO_MEASURED_VIEWS", "NO_DECLARED_PROPOSAL",
    "CONCLUSIONS_SECTION_ABSENT", "TITLE_UNREAD", "CHECK_FAILED",
)
#: An overview diagram a reader can take in at once.
MAX_ARROWS = MAX_BOXES = 15
#: A results paragraph a reader can follow without a table.
MAX_NUMBERS = 8
#: The same content word this many times in this many consecutive sentences reads as an echo.
ECHO_TIMES, ECHO_SENTENCES = 5, 3
#: A text matrix joined by fewer arrows than this is a table, not a diagram.
MIN_FLOW_ARROWS = 4
#: A source cited in more sections than this carries the paper: point back to where it was introduced.
MAX_CITING_SECTIONS = 3
#: A shorter run of words is a heading or a fragment, not a paragraph.
MIN_PARAGRAPH_WORDS = 20
#: Three typeset lines of a note, set below the body size.
MAX_NOTE_WORDS = 60
#: One or two paragraphs do not hold an analysis of their own.
MIN_SUBSECTION_PARAGRAPHS = 3
#: The proposal, the findings in one or two, the consequence and the future work.
MAX_CONCLUSION_PARAGRAPHS = 5

_RESULTS = paper_coherence.RESULTS_SECTIONS
_AFTER_RESULTS = _RESULTS + ("limitations", "conclusions", "back-matter", "other")


def _entry(check: str, findings: list, rule: str, *, evidence: dict | None = None, reason: str | None = None) -> dict:
    return {"check": check, "classification": "mechanical", "severity": "warning",
            "verdict": "unmeasured" if reason else "warn" if findings else "pass",
            "findings": [] if reason else findings, "evidence": evidence or {}, "rule": rule, "unmeasured_reason": reason}


def _names(text: str, names: list[str]) -> bool:
    return any(re.search(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", text) for n in names)


# ------------------------------------------------------- compared, not reviewed

def _units(text: str) -> list[str]:
    """The raw sentences and table rows of `text`, citations kept."""
    rows = [row for m in paper_consistency._TABULAR_RE.finditer(text) for row in re.split(r"\\\\", m.group(2))]
    inner = [c for _, _, c in paper_coherence.captions(text)]
    prose = re.sub(r"\s+", " ", paper_coherence._prose(text))
    return rows + inner + paper_coherence.sentences(prose)


def check_compared_not_reviewed(segs, inputs: dict) -> dict:
    rule = ("a declared method is named in the results and not introduced before them: a published one needs a "
            "sentence or table row with its name and a citation, one marked own needs a mention")
    methods = paper_consistency._entities(inputs, "methods")
    if not methods:
        return _entry("compared-not-reviewed", [], rule, reason="NO_DECLARED_METHODS")
    results = [(s, paper_consistency._readable(t)) for s, t in segs if s in _RESULTS]
    if not any(t.strip() for _, t in results):
        return _entry("compared-not-reviewed", [], rule, reason="RESULTS_SECTION_ABSENT")
    places = results + sorted((inputs.get("figures") or {}).items())
    # A heading the classifier does not know (`Baselines`) counts while it stands before the results.
    first = next(i for i, (s, _) in enumerate(segs) if s in _RESULTS)
    before = [u for i, (s, t) in enumerate(segs) if s not in _AFTER_RESULTS or (s == "other" and i < first)
              for u in _units(t)]
    findings = []
    for method in methods:
        names = [method["name"], *paper_consistency._aliases(method)]
        where = [place for place, text in places if _names(text, names)]
        if not where:
            continue
        mentions = [u for u in before if _names(paper_consistency._readable(u), names)]
        if not mentions:
            missing = "a mention"
        elif not method.get("own") and not any(paper_consistency._CITE_KEYS_RE.search(u) for u in mentions):
            missing = "a citation"
        else:
            continue
        findings.append({"method": method["name"], "where": list(dict.fromkeys(where)),
                         "missing": f"{missing} before the results"})
    return _entry("compared-not-reviewed", findings, rule)


# ------------------------------------------------------------- code-style names

_CODE_NAME_RE = re.compile(r"(?<![\w./-])[A-Za-z][A-Za-z0-9-]*(?:_[A-Za-z0-9-]+)+(?![\w/]|\.[A-Za-z])")
_NOT_PRINTED_RE = re.compile(
    r"\\(?:ref|eqref|autoref|[cC]ref|label|cite[a-z]*|input|include|includegraphics|url|path|href|bibliography"
    r"|bibliographystyle|nolinkurl)\*?\s*(?:\[[^\]]*\]\s*)*\{[^}]*\}")
_MATH_RE = re.compile(r"(?<!\\)\$[^$]*\$|\\\(.*?\\\)|\\\[.*?\\\]"
                      r"|\\begin\{(equation|align|gather|multline|eqnarray)\*?\}.*?\\end\{\1\*?\}", re.S)


def check_code_style_name(segs, inputs: dict) -> dict:
    rule = "a name with an underscore is printed; give it a readable name, or declare it under entities as its name"
    declared = {e["name"] for kind in paper_consistency.ENTITY_KINDS for e in paper_consistency._entities(inputs, kind)}
    found: dict = {}
    texts = [(s, t) for s, t in segs if s != "back-matter"] + sorted((inputs.get("companions") or {}).items())
    for where, text in texts:
        text = re.sub(r"\S+@\S+", " ", paper_venue._NOT_TYPESET_RE.sub(" ", text))
        readable = _MATH_RE.sub(" ", _NOT_PRINTED_RE.sub(" ", text)).replace("\\_", "_").replace("\\allowbreak", "")
        for match in _CODE_NAME_RE.finditer(readable):
            if match.group(0) not in declared:
                found.setdefault(match.group(0), []).append(where)
    for where, text in sorted((inputs.get("figures") or {}).items()):
        for match in _CODE_NAME_RE.finditer(text):
            if match.group(0) not in declared:
                found.setdefault(match.group(0), []).append(where)
    findings = [{"name": name, "count": len(places), "where": list(dict.fromkeys(places))}
                for name, places in sorted(found.items())]
    return _entry("code-style-name", findings, rule)


# ------------------------------------------------------------ spelling variants

def _pairs() -> dict[str, str]:
    """`british word -> american word`. `-ize` is also correct in British
    English, so only the `-ise` side is evidence of a variant."""
    pairs = {}
    for british, american in (
            ("colour", "color"), ("behaviour", "behavior"), ("favour", "favor"), ("neighbour", "neighbor"),
            ("labour", "labor"), ("flavour", "flavor"), ("honour", "honor")):
        for end in ("", "s", "ed", "ing", "al", "hood", "hoods", "able", "ful"):
            pairs[british + end] = american + end
    for british, american in (
            ("programme", "program"), ("programmes", "programs"), ("grey", "gray"), ("greyscale", "grayscale"),
            ("centre", "center"), ("centres", "centers"), ("centred", "centered"), ("fibre", "fiber"),
            ("fibres", "fibers"), ("litre", "liter"), ("litres", "liters"), ("metre", "meter"), ("metres", "meters"),
            ("learnt", "learned"), ("whilst", "while"), ("judgement", "judgment"), ("defence", "defense"), ("licence", "license"),
            ("artefact", "artifact"), ("artefacts", "artifacts"), ("ageing", "aging"), ("sulphur", "sulfur"),
            ("modelling", "modeling"), ("modelled", "modeled"), ("labelling", "labeling"), ("labelled", "labeled"),
            ("unlabelled", "unlabeled"), ("signalling", "signaling"), ("travelling", "traveling"),
            ("cancelled", "canceled"), ("channelled", "channeled"), ("mould", "mold"), ("plough", "plow"),
            ("analyse", "analyze"), ("analysed", "analyzed"), ("analysing", "analyzing"), ("catalyse", "catalyze")):
        pairs[british] = american
    for stem in ("normal", "general", "regular", "optim", "minim", "maxim", "summar", "standard", "visual", "real",
                 "recogn", "organ", "emphas", "character", "parametr", "initial", "penal", "util", "local",
                 "discret", "quant", "synchron", "categor", "random", "harmon", "special", "token", "vector",
                 "parallel", "stabil", "custom", "priorit"):
        for end in ("ise", "ised", "ises", "ising", "isation", "isations", "iser"):
            pairs[stem + end] = stem + "iz" + end[2:]
    return pairs


_BRITISH = _pairs()
_AMERICAN = {american: british for british, american in _BRITISH.items()
             if american != british and not re.search(r"i[sz](?:e[drs]?|ing|ations?)$", american)
             # Words British English writes the same way, in another sense or beside the British one.
             and american not in ("program", "programs", "meter", "meters", "license", "learned", "while", "judgment")}
_OPTIONS = {"british": "british", "ukenglish": "british", "american": "american", "usenglish": "american"}
_BABEL_RE = re.compile(r"\\usepackage\[([^\]]*)\]\{babel\}|\\setmainlanguage\[([^\]]*)\]\{english\}")


def check_spelling_variant(segs, inputs: dict) -> dict:
    rule = "the text keeps one English variant: couplings.json spelling, else the babel option, else its commoner one"
    declared = inputs.get("spelling")
    declared = declared if declared in ("american", "british") else None
    if declared is None:
        options = re.findall(r"[A-Za-z]+", " ".join(x for m in _BABEL_RE.findall(paper_venue.strip_comments(inputs.get("tex") or "")) for x in m))
        declared = next((_OPTIONS[o.lower()] for o in options if o.lower() in _OPTIONS), None)
    found: dict = {"british": {}, "american": {}}
    texts = [(s, t) for s, t in segs if s != "back-matter"] + sorted((inputs.get("companions") or {}).items())
    for where, text in texts:
        readable = paper_consistency._readable(paper_consistency._QUOTED_RE.sub(" ", text))
        for match in re.finditer(r"(?<![\w@./-])[A-Za-z]{4,}(?![\w@])", readable):
            word = match.group(0)
            # A capital inside a sentence is a proper name: `Centre for Maize Research`.
            if not word.islower() and not re.search(r"(?:^|[.!?:]\s+|\n\s*)$", readable[:match.start()]):
                continue
            for variant, table in (("british", _BRITISH), ("american", _AMERICAN)):
                if word.lower() in table:
                    found[variant].setdefault(word.lower(), []).append(where)
    totals = {variant: sum(map(len, words.values())) for variant, words in found.items()}
    kept = declared or ("american" if totals["american"] >= totals["british"] else "british")
    other = "british" if kept == "american" else "american"
    findings = [] if declared is None and not all(totals.values()) else [
        {"word": word, "suggest": (_BRITISH if other == "british" else _AMERICAN)[word], "count": len(places),
         "where": list(dict.fromkeys(places))} for word, places in sorted(found[other].items())]
    return _entry("spelling-variant", findings, rule, evidence={"variant": kept, "declared": declared is not None, **totals})


# ---------------------------------------------------------- missing limitations

_POINTS_RE = re.compile(r"\b(?:report|list|stat|discuss|declar|nam|not|describ|count|giv|acknowledg)(?:ed|en) "
                        r"(?:here )?(?:among|in|under|with|as (?:one of|part of)) (?:the|our) limitations?\b", re.I)
_LIMITS_TITLE_RE = re.compile(r"\\(?:sub)+section\*?\{[^}]*\b(?:limitation|threats to validity)[^}]*\}"
                              r"(.*?)(?=\\(?:sub)*section\b|\Z)", re.S | re.I)
_POINTER_STOP = frozenset("""a an the of in on for to and or as is are was were be been it its this that these those we our
    with by from at which step reported report listed stated discussed declared named noted described counted given
    among under limitation limitations section one part also therefore hence both all acknowledged details detail issue
    issues point points aspect aspects remaining case cases further more these""".split())


def check_missing_limitation(segs, inputs: dict) -> dict:
    rule = ("a compromise declared in couplings.json, or a clause that says it is reported among the limitations, "
            "is not named in the Limitations section")
    # A `\\subsection{Limitations}` inside another section, in a file with no block markers.
    nested = [m.group(1) for s, t in segs if s != "limitations" for m in _LIMITS_TITLE_RE.finditer(t)]
    segs = [(s, t if s == "limitations" else _LIMITS_TITLE_RE.sub(" ", t)) for s, t in segs]
    limits = " ".join(map(paper_coherence._plain, [t for s, t in segs if s == "limitations"] + nested)).lower()
    if not limits.strip():
        return _entry("missing-limitation", [], rule, reason="LIMITATIONS_SECTION_ABSENT")
    findings = []
    declared = inputs.get("compromises")
    for item in declared if isinstance(declared, list) else []:
        terms = item.get("terms") if isinstance(item, dict) else None
        terms = [t for t in terms if isinstance(t, str) and t.strip()] if isinstance(terms, list) else []
        if terms and not any(re.search(r"(?<!\w)" + re.escape(t.lower()), limits) for t in terms):
            findings.append({"compromise": str(item.get("id") or terms[0]), "terms": terms, "source": "couplings.json"})
    stems = {w[:6] for w in re.findall(r"[a-z]+", limits)}
    for section, sentence in paper_coherence._section_sentences(segs):
        if section in ("limitations", "back-matter", "abstract"):
            continue
        for clause in re.split(r"[,;:()]", sentence):
            if not _POINTS_RE.search(clause):
                continue
            words = [w for w in re.findall(r"[a-z]{4,}", clause.lower()) if w not in _POINTER_STOP]
            if words and not any(w[:6] in stems for w in words):
                findings.append({"compromise": " ".join(words), "section": section,
                                 "sentence": paper_coherence._excerpt(sentence)})
    return _entry("missing-limitation", findings, rule)


# ----------------------------------------------------------------- figure load

_STYLE_RE = re.compile(r"([\w-]+)/\.(?:style|append style)(?:\s+(?:n|2) args)?\s*=\s*\{")
_ARROW_RE = re.compile(r"<?-\s*\{?\s*(?:>|Stealth|Latex|Triangle|To\b|Straight|latex|stealth|Computer)|->|<-|-\||\barrow(?:key)?s?\b(?!\w)")
_FOREACH_RE = re.compile(r"\\foreach\s+[^{]*?in\s*\{")


def _group(text: str, start: int, pair: str = "{}") -> int:
    """Index past the bracket closing the one at `start`, or the end."""
    depth = 0
    for i in range(start, len(text)):
        depth += (text[i] == pair[0]) - (text[i] == pair[1])
        if depth == 0:
            return i + 1
    return len(text)


def _expand(text: str) -> str:
    """`\\foreach` bodies repeated once per item, at most 200 times; `{1,...,9}`
    and `{0,2,...,8}` count their range."""
    for _ in range(20):
        match = _FOREACH_RE.search(text)
        if not match:
            return text
        end = _group(text, match.end() - 1)
        listed = text[match.end():end - 1]
        items, depth = 1, 0
        for char in listed:
            depth += (char in "{([") - (char in "})]")
            items += char == "," and depth == 0
        span = re.fullmatch(r"\s*(-?\d+)\s*,(?:\s*(-?\d+)\s*,)?\s*\\?\.\.\.\s*,\s*(-?\d+)\s*", listed.replace("\\dots", "..."))
        if span:
            start, second, last = int(span[1]), span[2], int(span[3])
            items = abs(last - start) // (abs(int(second) - start) if second and int(second) != start else 1) + 1
        items = min(items, 200)
        body = re.compile(r"\s*").match(text, end).end()
        close = _group(text, body) if text[body:body + 1] == "{" else (text.find(";", body) + 1 or len(text))
        inner = text[body + 1:close - 1] if text[body:body + 1] == "{" else text[body:close]
        text = text[:match.start()] + (inner + "\n") * items + text[close:]
    return text


def _styles(tex: str) -> dict[str, str]:
    return {m.group(1): tex[m.end():_group(tex, m.end() - 1) - 1] for m in _STYLE_RE.finditer(tex)}


def _has(options: str, styles: dict, test, seen: frozenset = frozenset()) -> bool:
    """Whether `options`, or a style it uses, satisfies `test`."""
    if test(options):
        return True
    words = {re.split(r"[=/]", part, maxsplit=1)[0].strip() for part in re.split(r",(?![^{]*\})", options)}
    return any(_has(styles[w], styles, test, seen | {w}) for w in words & set(styles) if w not in seen)


def diagram_load(tex: str) -> dict:
    """`{"arrows", "boxes"}` of a TikZ source."""
    tex = re.sub(r"(?<!\\)%.*", "", tex)
    styles = _styles(tex)
    begin = tex.find("\\begin{tikzpicture}")
    body = _expand(tex[begin:] if begin != -1 else tex)
    # A style's own definition is not a drawing.
    body = re.sub(r"[\w-]+/\.style", " ", body)
    arrows = boxes = 0
    tipped = lambda options: _has(options, styles, lambda o: _ARROW_RE.search(o) is not None)  # noqa: E731
    for match in re.finditer(r"\\(?:draw|path)(?![A-Za-z])\s*(\[)?", body):
        end = _group(body, match.end() - 1, "[]") if match.group(1) else match.end()
        tip = bool(match.group(1)) and tipped(body[match.end():end - 1])
        path = body[end:(body.find(";", end) + 1) or len(body)]
        # `\\path[->] (a) edge (b) edge (c);` draws one arrow per edge.
        edges = [path[e.end():_group(path, e.end() - 1, "[]") - 1] if e.group(1) else ""
                 for e in re.finditer(r"(?<![A-Za-z])edge\s*(?:(\[)|(?=\(|node))", path)]
        arrows += sum(tip or tipped(options) for options in edges) if edges else tip
        boxes += match.group(0).startswith("\\draw") and re.search(
            r"\)\s*rectangle\b", path) is not None
    for match in re.finditer(r"(?<![A-Za-z])node\s*(?:\([^)]*\)\s*)?\[", body):
        end = _group(body, match.end() - 1, "[]")
        label = re.compile(r"\s*(?:\([^)]*\)\s*)?(?:at\s*\((?:[^()]|\([^()]*\))*\)\s*)?\{").match(body, end)
        text = body[label.end():_group(body, label.end() - 1) - 1] if label else ""
        boxes += bool(text.strip()) and _has(
            body[match.end():end - 1], styles, lambda o: re.search(r"(?<![\w-])draw(?!\s*=\s*none)(?![\w-])", o) is not None)
    return {"arrows": arrows, "boxes": boxes}


def check_figure_load(segs, inputs: dict) -> dict:
    rule = f"a printed diagram has more than {MAX_ARROWS} arrows or {MAX_BOXES} boxes; split it or drop what the text says"
    diagrams = inputs.get("diagrams") or {}
    if not diagrams:
        return _entry("figure-load", [], rule, reason="NO_PRINTED_DIAGRAM")
    loads = {name: diagram_load(tex) for name, tex in sorted(diagrams.items())}
    findings = [{"figure": name, **load} for name, load in loads.items()
                if load["arrows"] > MAX_ARROWS or load["boxes"] > MAX_BOXES]
    return _entry("figure-load", findings, rule, evidence={"measured": loads})


# --------------------------------------------------------- definition near use

_EQUATION_RE = re.compile(r"\\begin\{(equation|align|gather|multline|eqnarray)\}(.*?)\\end\{\1\}", re.S)
_TERM = r"\\(?:mathcal|mathscr|mathfrak)\{[A-Z]\}\s*_\s*(?:\{(?:[^{}]|\{[^{}]*\})*\}|[A-Za-z0-9])"
_DEFINED_RE = re.compile(r"(?:^|\\q?quad|\\\\|,|\\begin\{aligned\}|\\label\{[^}]*\})\s*&?\s*(" + _TERM + r")\s*&?\s*(?::?=|\\coloneqq|\\triangleq)")


def check_definition_near_use(segs, inputs: dict) -> dict:
    rule = ("a term defined by a numbered equation is used by no other equation of its subsection, only by one in a "
            "later subsection")
    methods = "\n".join(t for s, t in segs if s in paper_coherence.METHODS_SECTIONS)
    if not methods.strip():
        return _entry("definition-near-use", [], rule, reason="METHODS_SECTION_ABSENT")
    equations = []
    for number, part in enumerate(re.split(r"\\subsection\*?\{", methods)):
        title = part[:_group("{" + part, 0) - 2] if number else ""
        for match in _EQUATION_RE.finditer(part):
            label = re.search(r"\\label\{([^}]*)\}", match.group(2))
            equations.append((number, title, label.group(1) if label else "", match.group(2)))
    key = lambda term: re.sub(r"\s+", "", term)  # noqa: E731
    used = [{key(t) for t in re.findall(_TERM, body)} for *_, body in equations]
    findings = []
    for i, (number, title, label, body) in enumerate(equations):
        for term in dict.fromkeys(_DEFINED_RE.findall(body)):
            first = next((j for j in range(i + 1, len(equations)) if key(term) in used[j]), None)
            if first is not None and equations[first][0] > number:
                findings.append({"term": key(term), "defined_in": title, "equation": label,
                                 "used_in": equations[first][1], "first_use": equations[first][2],
                                 "equations_between": first - i - 1})
    return _entry("definition-near-use", findings, rule)


# ------------------------------------------------ results follow contributions

def check_results_follow_contributions(segs, inputs: dict) -> dict:
    rule = "the results take up the contributions in the order couplings.json facts.contributions declares"
    declared = [c for c in inputs.get("contributions") or [] if isinstance(c, str) and c.strip()]
    if len(declared) < 2:
        return _entry("results-follow-contributions", [], rule, reason="NO_DECLARED_CONTRIBUTIONS")
    text = "\n\n".join(t for s, t in segs if s in _RESULTS)
    if not text.strip():
        return _entry("results-follow-contributions", [], rule, reason="RESULTS_SECTION_ABSENT")
    patterns = {c: re.compile(r"(?<!\w)" + r"[\s~-]+".join(map(re.escape, re.split(r"[\s-]+", c.strip()))), re.I)
                for c in declared}
    order = []
    # A text that names two contributions announces or compares; one that names a single one takes it up. Where
    # subsection titles name contributions, they and the text before the first of them decide: a paragraph under
    # another title mentions a contribution in passing.
    parts = re.split(r"\\(?:sub)+section\*?\{", paper_coherence._prose(text))
    titles = [part[:_group("{" + part, 0) - 2] for part in parts[1:]]
    titled = any(p.search(title) for p in patterns.values() for title in titles)
    for unit in [parts[0], *titles] if titled else re.split(r"\n\s*\n", "\n\n".join(parts)):
        named = [c for c, p in patterns.items() if p.search(unit)]
        if len(named) == 1 and named[0] not in order:
            order.append(named[0])
    expected = [c for c in declared if c in order]
    findings = [{"order": order, "declared": declared}] if order != expected else []
    return _entry("results-follow-contributions", findings, rule, evidence={"order": order})


# ---------------------------------------------------------------- author names

_PARTICLES = ("de", "del", "della", "di", "da", "dos", "du", "van", "von", "der", "den", "ter", "ten", "la", "le", "el", "al")


def _particle_surnames(entries: dict) -> dict[str, str]:
    """`{bare surname: full surname}` for the first authors of `refs.bib`
    whose surname opens with a particle, unless another author's surname is
    the bare form itself."""
    firsts, whole = {}, set()
    for entry in entries.values():
        for i, name in enumerate(re.split(r"\s+and\s+", entry.get("author") or "")):
            name = paper_bib.plain_text(name).strip()
            words = name.split()
            surname = name.split(",")[0].strip() if "," in name else " ".join(
                words[next((j for j, w in enumerate(words) if j and w.lower() in _PARTICLES), len(words) - 1):])
            parts = surname.split()
            lead = next((j for j, w in enumerate(parts) if w.lower() not in _PARTICLES), 0)
            if lead and i == 0:
                firsts[" ".join(parts[lead:])] = surname
            elif not lead and surname:
                whole.add(surname)
    return {bare: full for bare, full in firsts.items() if bare not in whole}


def check_author_names(segs, inputs: dict) -> dict:
    rule = ("every author carries an ORCID iD, or the title block says the author has none; a cited surname keeps the "
            "particle it has in refs.bib")
    findings, reason, block = [], None, None
    tex = inputs.get("tex") or ""
    # A frame leaves an empty `\author{}` in the preamble; the last filled one is the paper's.
    for match in re.finditer(r"\\author\s*\{(?!\s*\})", tex):
        try:
            block, reason = paper_venue.parse_author_block(tex[match.start():]), None
        except Refused:
            block, reason = None, "TITLE_BLOCK_UNREAD"
    authors = (block or {}).get("authors", [])
    if not authors or any("\\thanks" in a["name"] or "\\orcid" in a["name"] for a in authors):
        authors, reason = [], "TITLE_BLOCK_UNREAD"
    for author in authors:
        surname = [w for w in author["name"].split() if w.strip(".,") not in ("Jr", "Sr", "II", "III", "IV")][-1]
        waived = surname.lower() in ("anonymous", "authors") or re.search(
            r"%[^\n]*\bno ORCID\b[^\n]*" + re.escape(surname), tex)
        if not author["orcid"] and not waived:
            findings.append({"author": author["name"], "problem": "no ORCID iD"})
    surnames = _particle_surnames(inputs.get("bibliography") or {})
    for section, text in segs:
        readable = re.sub(r"\s+", " ", paper_consistency._readable(text))
        for bare, full in surnames.items():
            particle = full[:-len(bare)].strip()
            for match in re.finditer(r"(?<![\w-])" + re.escape(bare) + r"(?=(?:'s)?\s+(?:et al|and [A-Z]|\(?(?:19|20)\d\d))", readable):
                if not readable[:match.start()].rstrip().lower().endswith(particle.lower()):
                    findings.append({"surname": bare, "expected": full, "section": section,
                                     "problem": "the surname lost its particle"})
    unique = [f for i, f in enumerate(findings) if f not in findings[:i]]
    if reason and not unique:
        return _entry("author-names", [], rule, reason=reason)
    return _entry("author-names", unique, rule, evidence={"title_block": reason or "read"})


# --------------------------------------------------------------- pipeline voice

#: A paper about language models runs them, and says so. So only what the authors make (the code, the manuscript,
#: the runs) counts, a bare `language model` only as its author, and a tool used `with` only when it is a product.
_AGENT = (r"(?:(?:generative |autonomous )?AI (?:coding )?(?:agents?|assistants?|tools?)|coding (?:agents?|assistants?)"
          r"|ChatGPT|GPT-?\d\S*|Claude(?: Code)?(?! (?-i:[A-Z]))|Codex|Copilot|Gemini|papersmith)")
_MODEL = r"(?:(?:large )?language models?|LLMs?|AI)\b(?! (?:agents?|assistants?|tools?)\b)"
_WORK = (r"(?:(?:implementations?|codes?|code generation|scripts?|software|runs|replications?|manuscript|paper|article"
         r"|figures?|tables?)\b|(?:this|our) text\b)")
_PAPER = r"(?:this|our|the) (?:manuscript|paper|article|code|implementation)\b"
_MADE = (r"(?:written|drafted|produced|executed|implemented|generated|coded|prepared|built|developed|performed"
         r"|polished|edited|revised)")
_PIPELINE_RE = re.compile(
    rf"\b{_WORK}[^.]{{0,120}}?\b{_MADE} (?:and \w+ )?(?:by|with|using) (?:an? |the |several )?{_AGENT}"
    rf"|\b{_PAPER}(?: \w+){{0,3}} {_MADE} by (?:an? )?{_MODEL}"
    rf"|\b{_AGENT} (?:wrote|drafted|produced|executed|implemented|generated|coded|prepared|built|polished|edited) "
    rf"(?:the|our|this|all)\b[^.]{{0,20}}?\b{_WORK}"
    rf"|\bwe (?:used|prompted|asked|employed) (?:an? )?(?:{_AGENT}|{_MODEL}) to (?:write|draft|implement|code|polish"
    rf"|edit|revise|run) (?:the|our|this|all)\b[^.]{{0,20}}?\b{_WORK}"
    rf"|\bwe (?:wrote|drafted|implemented|built|developed|coded) (?:the|our|this|all) (?:\w+ ){{1,3}}(?:with|using) "
    rf"(?:an? )?(?:AI coding |coding )?(?:Claude Code|Codex|Copilot|papersmith|agents?\b|assistants?\b)", re.I)
_AI_USE_RE = re.compile(r"\\section\*?\{[^}]*(?:generative AI|AI-assisted|AI use|use of (?:generative )?(?:AI|artificial "
                        r"intelligence))[^}]*\}.*?(?=\\section\b|\\end\{document\}|\Z)", re.S | re.I)


def check_pipeline_voice(segs, inputs: dict) -> dict:
    rule = ("a sentence outside the AI-use declaration says an AI agent or a language model made part of the work; "
            "the declaration is the one place for it")
    # The declaration of a file with no block markers is known by its title alone.
    segs = paper_coherence.segments(_AI_USE_RE.sub(" ", inputs.get("tex") or "").encode())
    findings = [{"section": section, "sentence": paper_coherence._excerpt(sentence)}
                for section, sentence in paper_coherence._section_sentences(segs)
                if section != "back-matter" and _PIPELINE_RE.search(sentence)]
    return _entry("pipeline-voice", findings, rule)


# ----------------------------------------------------------- citation commands

def check_citation_command(segs, inputs: dict) -> dict:
    rule = "an author-naming citation command is used under a reference style that prints no author names"
    tex = inputs.get("tex") or ""
    style = re.search(r"\\bibliographystyle\{([^}]+)\}", paper_venue.strip_comments(tex))
    styles = {"main.tex": style.group(1).strip() if style else None, **(inputs.get("venue_styles") or {})}
    findings = [{"where": where, "style": bst, "count": len(found),
                 "citations": list(dict.fromkeys(f"{c['command']}{{{c['keys']}}}" for c in found))}
                for where, bst in styles.items() if (found := paper_venue.author_citations(tex, bst))]
    return _entry("citation-command-fits-style", findings, rule, evidence={"styles": styles})


# ----------------------------------------------------------- contribution caveat

#: `only` is left out: in a contribution it states a scope (`only on synthetic data`) more often than a concession.
_CAVEAT_RE = re.compile(r"\b(?:but|although|though|however|yet|despite)\b", re.I)
_NO_CAVEAT_RE = re.compile(r"\bnot only\b.{0,200}?\bbut(?: also)?\b|\ball but\b|\b(?:not|as) yet\b", re.I | re.S)
_ENUMERATOR_RE = re.compile(r"\((?:i{1,3}|iv|v|[1-9]|[a-e])\)")
_CONTRIBUTION_BLOCK_RE = re.compile(
    r"^%% paper-writing block introduction\.block-4[ab]? begin\b.*?$(.*?)^%% paper-writing block introduction\.block-4[ab]? end\b",
    re.S | re.M)
_LIST_RE = re.compile(r"\\begin\{(itemize|enumerate)\}(.*?)\\end\{\1\}", re.S)


def _contribution_items(segs, tex: str) -> list[str]:
    """The contribution statements of the introduction: the items of its
    contribution blocks; with no markers, of the list its contributions
    announce (else its last one), or of an inline `(i) ... (ii)`."""
    blocks = "\n".join(paper_venue.strip_comments(m) for m in _CONTRIBUTION_BLOCK_RE.findall(tex))
    if not blocks:
        intro = "\n".join(t for s, t in segs if s == "introduction")
        lists = list(_LIST_RE.finditer(intro))
        announced = [m for m in lists if re.search(r"contribut", intro[max(0, m.start() - 400):m.start()], re.I)]
        inline = [x for x in paper_coherence.sentences(re.sub(r"\s+", " ", paper_coherence._prose(intro)))
                  if len(_ENUMERATOR_RE.findall(x)) > 1]
        blocks = (announced or lists[-1:])[0].group(0) if lists else inline[-1] if inline else ""
    parts = re.split(r"\\item\b(?:\s*\[[^\]]*\])?", blocks)
    if len(parts) > 1:
        return [re.sub(r"\\end\{(?:itemize|enumerate)\}.*", "", p, flags=re.S) for p in parts[1:]]
    if len(_ENUMERATOR_RE.findall(blocks)) > 1:
        return _ENUMERATOR_RE.split(blocks)[1:]
    return paper_coherence.sentences(re.sub(r"\s+", " ", paper_coherence._prose(blocks)))


def check_contribution_caveat(segs, inputs: dict) -> dict:
    rule = ("a contribution item carries a concessive word (but, although, though, however, yet, despite): state what the "
            "contribution is, and leave its limit to the one place that states limits")
    items = [re.sub(r"\s+", " ", paper_consistency._readable(i)).strip() for i in _contribution_items(segs, inputs.get("tex") or "")]
    items = [i for i in items if i]
    if not items:
        return _entry("contribution-caveat", [], rule, reason="NO_CONTRIBUTION_ITEMS")
    findings = [{"item": n, "words": sorted({w.lower() for w in words}), "text": paper_coherence._excerpt(item)}
                for n, item in enumerate(items, start=1) if (words := _CAVEAT_RE.findall(_NO_CAVEAT_RE.sub(" ", item)))]
    return _entry("contribution-caveat", findings, rule, evidence={"items": len(items)})


# --------------------------------------------------------------- abstract names

def check_abstract_names(segs, inputs: dict) -> dict:
    rule = ("the abstract names the proposal (the first entities.methods entry marked own) and every declared dataset by "
            "its declared name or one of its aliases")
    proposal = _proposal(inputs)
    wanted = ([("method", proposal)] if proposal else []) + [
        ("dataset", e) for e in paper_consistency._entities(inputs, "datasets")]
    if not wanted:
        return _entry("abstract-names", [], rule, reason="NO_DECLARED_ENTITIES")
    text = re.sub(r"\s+", " ", " ".join(paper_consistency._readable(t) for s, t in segs if s == "abstract"))
    if not text.strip():
        return _entry("abstract-names", [], rule, reason="ABSTRACT_ABSENT")
    findings = [{"kind": kind, "name": entity["name"], "problem": "not named"} for kind, entity in wanted
                if not _names(text, [entity["name"], *paper_consistency._aliases(entity)])]
    return _entry("abstract-names", findings, rule)


def _proposal(inputs: dict) -> dict | None:
    return next((e for e in paper_consistency._entities(inputs, "methods") if e.get("own")), None)


# ----------------------------------------------------------- constant rationale

_DISPLAY_RE = re.compile(r"\\begin\{((?:equation|align|gather|multline|eqnarray)\*?)\}(.*?)\\end\{\1\}|\\\[(.*?)\\\]", re.S)
#: What is written inside these is an index, an exponent, a size or a word, not a constant of the method.
_SCRIPT_RE = re.compile(r"[_^]\s*(?:\{(?:[^{}]|\{[^{}]*\})*\}|\\?\w+)")
_NOT_A_VALUE_RE = re.compile(r"\\(?:label|tag|text|textrm|mathrm|operatorname|mathbf|bm|hspace|vspace|quad|qquad)\*?\{(?:[^{}]|\{[^{}]*\})*\}"
                             r"|\\\\\[[^\]]*\]|\\(?:begin|end)\{[^}]*\}(?:\{[^}]*\})?")
_POWER_RE = re.compile(r"(?:(\d+(?:\.\d+)?)\s*\\(?:times|cdot)\s*)?10\^\{?\s*(-?\d+)\s*\}?")
_VALUE_RE = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?!\.?\d)")
_THOUSANDS_RE = re.compile(r"(?<=\d)(?:\{,\}|\\,|,)(?=\d{3}(?!\d))")
_REASON_RE = re.compile(
    r"\b(?:because|since(?! (?:19|20)\d\d)|so that|so (?:the|an?|no|it|they|each)\b|thus|hence|keeps?|avoids?|prevents?|ensures?|guards?|"
    r"which (?:makes|gives|matches|maps|bounds)|to (?:make|match|bound|limit|stay|balance|map|give|leave|exclude)|chosen|selected|"
    r"follow(?:s|ing|ed)?|as in|taken from|default (?:of|in|value|setting)|tuned|search(?:ed)?|grid|sensitivity|fixed (?:before|in advance|a priori)|"
    r"corresponds?|equals?|convention|standard|recommended|tertiles?|quantiles?|percentiles?|median)\b", re.I)


def _constants(text: str) -> list[str]:
    """The numbers an equation fixes, 0, 1 and 2 apart (identities, halves
    and squares), and a power of ten as one value."""
    text = _THOUSANDS_RE.sub("", re.sub(r"\\sqrt\s*\[[^\]]*\]", " ", _NOT_A_VALUE_RE.sub(" ", text)))
    found = [f"{m.group(1) + 'e' if m.group(1) else '1e'}{m.group(2)}" for m in _POWER_RE.finditer(text)]
    rest = _SCRIPT_RE.sub(" ", _POWER_RE.sub(" ", text))
    return list(dict.fromkeys(found + [v for v in _VALUE_RE.findall(rest) if float(v) not in (0, 1, 2)]))


def check_constant_rationale(segs, inputs: dict) -> dict:
    rule = ("a number fixed in a displayed equation of the methods or the set-up has no sentence that gives its value with a reason or a "
            "citation; say why this value, or where it comes from")
    places = paper_coherence.METHODS_SECTIONS + ("experimental-setup",)
    text = "\n".join(t for s, t in segs if s in places)
    if not text.strip():
        return _entry("constant-rationale", [], rule, reason="METHODS_SECTION_ABSENT")
    fixed: dict[str, str] = {}
    for match in _DISPLAY_RE.finditer(text):
        body = match.group(2) or match.group(3) or ""
        label = re.search(r"\\label\{([^}]*)\}", body)
        for value in _constants(body):
            fixed.setdefault(value, label.group(1) if label else "")
    prose = _DISPLAY_RE.sub(" ", text) + "\n" + "\n".join((inputs.get("companions") or {}).values())
    units = _units(prose)
    findings = []
    for value, label in fixed.items():
        said = [u for u in units if float(value) in map(float, _constants(u))]
        if not any(_REASON_RE.search(u) or paper_consistency._CITE_KEYS_RE.search(u) for u in said):
            findings.append({"value": value, "equation": label,
                             "problem": "stated with no reason" if said else "never mentioned in the text",
                             "text": paper_coherence._excerpt(said[0]) if said else ""})
    return _entry("constant-rationale", findings, rule, evidence={"constants": [
        {"value": v, "equation": l} for v, l in fixed.items()]})


# --------------------------------------------------------------- inputs listed

def _spoken(name: str) -> re.Pattern:
    words = re.findall(r"[A-Za-z]+|\d+", name)
    return re.compile(r"(?<![A-Za-z0-9])" + r"[\W_]*".join(map(re.escape, words)) + r"(?![A-Za-z0-9])", re.I)


def check_inputs_listed(segs, inputs: dict) -> dict:
    rule = ("a view datasets/<slug>/data-facts.json measures is not named where the data are described, or a printed figure "
            "shows some of a dataset's views and leaves others out")
    views = {}
    for entity in paper_consistency._entities(inputs, "datasets"):
        measured = ((inputs.get("facts") or {}).get(entity.get("slug")) or {}).get("views")
        if isinstance(measured, dict) and measured:
            views[entity["name"]] = {name: _spoken(name) for name in measured if re.search(r"[A-Za-z]", name)}
    if not views:
        return _entry("inputs-listed", [], rule, reason="NO_MEASURED_VIEWS")
    data = " ".join(paper_consistency._readable(t) for s, t in segs if s not in _AFTER_RESULTS and s != "abstract")
    data += " " + " ".join(paper_consistency._readable(t) for t in (inputs.get("companions") or {}).values())
    findings = []
    for dataset, names in views.items():
        missing = [name for name, pattern in names.items() if not pattern.search(data)]
        if missing:
            findings.append({"dataset": dataset, "where": "text", "missing_views": missing})
        others = [p for other, ps in views.items() if other != dataset for p in ps.values()]
        for figure, text in sorted((inputs.get("figures") or {}).items()):
            shown = [name for name, pattern in names.items() if pattern.search(text)]
            if not _names(text, [dataset]) or len(shown) < 2 or len(shown) == len(names):
                continue
            findings.append({"dataset": dataset, "where": figure, "missing_views": [n for n in names if n not in shown]})
    return _entry("inputs-listed", findings, rule, evidence={"views": {d: list(v) for d, v in views.items()}})


# ------------------------------------------------------ simpler variant discussed

_LOWER_RE = re.compile(r"\\downarrow|↓|\b(?:r?mse|mae|mape|errors?|loss|ece|nll|brier|ranks?|param(?:eter)?s?|time|latency|flops)\b", re.I)
_HIGHER_RE = re.compile(r"\\uparrow|↑|\b(?:accuracy|acc|f1|(?:macro|micro)-?f1|auroc|auc|auprc|r2|kappa|qwk|precision|recall|sensitivity"
                        r"|specificity|dice|iou|mcc)\b", re.I)
_JOINT_RE = re.compile(r"\b(?:jointly|(?:with)?in (?:one|a single) (?:model|network|objective)|end[- ]to[- ]end)\b", re.I)
_NESTED_RE = re.compile(r"\\begin\{tabular\}(?:\[[^\]]*\])?\{(?:[^{}]|\{[^{}]*\})*\}((?:(?!\\begin\{tabular\}|&).)*?)\\end\{tabular\}", re.S)
_BOLD_RE = re.compile(r"\\(?:textbf|bfseries|mathbf|boldsymbol|bm)\b")


def _result_tables(text: str) -> list[tuple[str, list[list[tuple[str, str]]]]]:
    """Every table as (caption, rows of (raw cell, readable cell)), a stacked
    header cell read as one."""
    text = _NESTED_RE.sub(lambda m: m.group(1).replace("\\\\", " "), text)
    out = []
    for match in paper_consistency._TABULAR_RE.finditer(text):
        start = max(text.rfind("\\begin{table", 0, match.start()), 0)
        end = text.find("\\end{table", match.end())
        caption = " ".join(c for _, _, c in paper_coherence.captions(text[start:end if end != -1 else match.end()]))
        rows = [[(c, paper_consistency._readable(c).strip()) for c in re.split(r"(?<!\\)&", row)]
                for row in re.split(r"\\\\", match.group(2))]
        rows = [row for row in rows if len(row) > 1]
        if len(rows) > 1:
            out.append((paper_consistency._readable(caption), rows))
    return out


def _figure(cell: tuple[str, str]) -> float | None:
    """The cell's leading number; a range (`0.9--0.95`) has no single one."""
    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", cell[1])
    match = re.match(r"\W*?([-−]?\d+(?:\.\d+)?)(?!\s*(?:--|–)\s*\d)(?![\d.]*\d)", text)
    return float(match.group(1).replace("−", "-")) if match else None


def _is_proposal(label: str, proposal: list[str]) -> bool:
    """`RGMVF`, `RGMVF (ours)`: the proposal's own row, not a variant named after it."""
    bare = re.sub(r"\s*\([^)]*\)|[*†‡]", "", label).strip().lower()
    return bare in [p.lower() for p in proposal]


def _discusses(arm: str, names: list[str], ours: list[str]) -> re.Pattern:
    """What a sentence about `arm` says: its name, or for an ablation named
    by what it removes (`RGMVF w/o gate`), the removal in plain words."""
    patterns = [_spoken(n).pattern for n in names]
    removed = re.search(r"(?:\bw/o|\bwithout|\bno|\bminus|[-−–])\s*([A-Za-z][\w -]*)", arm)
    if removed and not any(arm.lower() == o.lower() for o in ours):
        patterns.append(r"\b(?:without|w/o|no|remov\w+|dropp\w+|ablat\w+|minus)\b[^.]{0,40}?" + _spoken(removed.group(1)).pattern)
    return re.compile("|".join(patterns), re.I)


def _beaten_by(tables, proposal: list[str], published: list[str]) -> dict[str, list[str]]:
    """`{arm: [where it equals or beats the proposal]}`, arms in rows or in
    columns. The better direction is read from the measure's name or arrow in
    the header, the row label or the caption; with neither, from the bold."""
    found: dict[str, list[str]] = {}
    for caption, rows in tables:
        for grid in (rows, [list(column) for column in zip(*rows)] if len({len(r) for r in rows}) == 1 else []):
            mine = next((row for row in grid[1:] if _is_proposal(row[0][1], proposal)), None)
            if mine is None:
                continue
            for arm in grid[1:]:
                if arm is mine or not arm[0][1] or _is_proposal(arm[0][1], proposal) or _names(arm[0][1], published):
                    continue
                for head, ours, theirs in zip(grid[0][1:], mine[1:], arm[1:]):
                    a, b = _figure(ours), _figure(theirs)
                    if a is None or b is None:
                        continue
                    sign = next((1 if _HIGHER_RE.search(t) and not _LOWER_RE.search(t) else -1
                                 for t in (head[0] + " " + head[1], caption)
                                 if bool(_HIGHER_RE.search(t)) != bool(_LOWER_RE.search(t))), 0)
                    bold = bool(_BOLD_RE.search(theirs[0]))
                    if (b - a) * sign >= 0 if sign else bold:
                        found.setdefault(arm[0][1], []).append(f"{head[1] or caption[:60]}: {b:g} against {a:g}")
            break
    return found


def check_simpler_variant(segs, inputs: dict) -> dict:
    rule = ("a simpler arm (an ablation, or a row no entities.methods entry marks as published) equals or beats the proposal "
            "in a results table and no sentence of the results, the limitations or the conclusions names both: say what the "
            "full method adds over it")
    proposal = _proposal(inputs)
    if not proposal:
        return _entry("simpler-variant-discussed", [], rule, reason="NO_DECLARED_PROPOSAL")
    results = "\n".join(t for s, t in segs if s in _RESULTS)
    if not results.strip():
        return _entry("simpler-variant-discussed", [], rule, reason="RESULTS_SECTION_ABSENT")
    ours = [proposal["name"], *paper_consistency._aliases(proposal)]
    methods = paper_consistency._entities(inputs, "methods")
    published = [n for e in methods if not e.get("own") for n in (e["name"], *paper_consistency._aliases(e))]
    said = [re.sub(r"\s+", " ", paper_consistency._readable(x)) for s, x in paper_coherence._section_sentences(segs)
            if s in _RESULTS + ("limitations", "conclusions")]
    beaten = _beaten_by(_result_tables(results), ours, published)
    findings = []
    for arm, where in beaten.items():
        entity = next((e for e in methods if _is_proposal(arm, [e["name"], *paper_consistency._aliases(e)])), None)
        names = [entity["name"], *paper_consistency._aliases(entity)] if entity else [re.sub(r"\s*\(.*", "", arm) or arm]
        pattern = _discusses(arm, names, ours)
        if not any(pattern.search(x) and _names(x, ours) for x in said):
            findings.append({"arm": arm, "where": where[:6]})
    joint = [{"section": s, "sentence": paper_coherence._excerpt(x)} for s, x in paper_coherence._section_sentences(segs)
             if s in ("abstract", "introduction", "conclusions") and _JOINT_RE.search(x)] if beaten else []
    return _entry("simpler-variant-discussed", findings, rule, evidence={
        "equalled_or_beaten_by": {arm: where[:6] for arm, where in beaten.items()}, "joint_claims": joint[:6]})


# ------------------------------------------------------------------ assembling

# ------------------------------------------------------- numbers and their place

_DECIMAL_RE = re.compile(r"(?<![\w.])\d+\.\d+(?![\w]|\.\d)")
_FLOAT_RE = re.compile(r"\\begin\{((?:table|figure)\*?)\}(.*?)\\end\{\1\}", re.S)
_LABEL_RE = re.compile(r"\\label\{([^}]*)\}")
_RANKING_RE = re.compile(r"\b(\d+ (?:out )?of (?:the |all )?\d+)(?=\s*(?:[;:)]|[.,](?!\d)|$|\b(?:and|while|but|with|when|against)\b))")


def _numbers(text: str) -> list[str]:
    """The quantities of a paragraph: no pointer, citation, subscript or identifier."""
    text = _SCRIPT_RE.sub(" ", _THOUSANDS_RE.sub("", text))
    text = paper_coherence._POINTER_RE.sub(" ", paper_coherence._plain(text))
    return re.findall(r"(?<![\w.-])\d+(?:\.\d+)?(?![A-Za-z_])", text)


def check_number_dense(segs, inputs: dict) -> dict:
    rule = f"a results paragraph gives more than {MAX_NUMBERS} numbers: move them to a table and keep the ones the argument needs"
    text = "\n\n".join(t for s, t in segs if s in _RESULTS)
    if not text.strip():
        return _entry("number-dense-paragraph", [], rule, reason="RESULTS_SECTION_ABSENT")
    findings = []
    for paragraph in re.split(r"\n\s*\n", paper_coherence._prose(text)):
        count = len(_numbers(paragraph))
        if count > MAX_NUMBERS:
            findings.append({"numbers": count, "text": paper_coherence._excerpt(paper_coherence._plain(paragraph))})
    return _entry("number-dense-paragraph", findings, rule)


def check_conclusion_repeats(segs, inputs: dict) -> dict:
    rule = "most numbers of the conclusions are already in the results: say what they mean instead"
    ending = " ".join(paper_coherence._prose(t) for s, t in segs if s == "conclusions")
    results = " ".join(t for s, t in segs if s in _RESULTS)
    if not ending.strip() or not results.strip():
        return _entry("conclusion-repeats-results", [], rule,
                      reason="RESULTS_SECTION_ABSENT" if ending.strip() else "CONCLUSIONS_SECTION_ABSENT")
    said, known = set(_numbers(ending)), set(map(float, _numbers(paper_consistency._readable(results))))
    shared = sorted(n for n in said if float(n) in known)
    findings = [{"shared": shared, "numbers": len(said)}] if len(shared) >= 4 and 2 * len(shared) > len(said) else []
    return _entry("conclusion-repeats-results", findings, rule, evidence={"numbers": len(said), "shared": len(shared)})


def check_pointer_holds(segs, inputs: dict) -> dict:
    rule = ("a number stands beside a table or figure that does not print it while another one does, or a ranking "
            "names no set it was taken over")
    body = "\n\n".join(t for _, t in segs)
    held: dict[str, set[float]] = {}
    for _, content in _FLOAT_RE.findall(body):
        text = paper_consistency._readable(content)
        for name in paper_consistency._GRAPHICS_RE.findall(content):
            text += " " + (inputs.get("figures") or {}).get(f"Figures/{Path(name.strip()).name.removesuffix('.pdf')}.pdf", "")
        for label in _LABEL_RE.findall(content):
            held[label] = set(map(float, _DECIMAL_RE.findall(text)))
    findings = []
    for section, text in segs:
        if section not in _RESULTS + ("limitations", "conclusions", "abstract", "introduction"):
            continue
        for sentence in paper_coherence.sentences(re.sub(r"\s+", " ", paper_coherence._prose(text))):
            plain = paper_coherence._plain(sentence)
            findings += [{"section": section, "ranking": m, "text": paper_coherence._excerpt(plain)}
                         for m in _RANKING_RE.findall(plain)]
            cited = [x for group in re.findall(r"\\(?:auto|c|C)?ref\*?\{([^}]*)\}", sentence) for x in re.split(r"\s*,\s*", group)]
            cited = [x for x in cited if x in held]
            values = sorted(set(_DECIMAL_RE.findall(plain)))
            if not cited or (len(values) < 2 and not any(len(v) > 4 for v in values)):
                continue
            wanted = set(map(float, values))
            if any(wanted & held[x] or not held[x] for x in cited):
                continue
            printed = [x for x, numbers in held.items() if wanted <= numbers]
            if printed:
                findings.append({"section": section, "cites": cited, "numbers": values, "printed_by": printed,
                                 "text": paper_coherence._excerpt(plain)})
    return _entry("pointer-holds-the-number", findings, rule, evidence={"artifacts": len(held)})


# ----------------------------------------------------------------- title comma

_TITLE_NOTE_RE = re.compile(
    r"\\(?:thanks|footnote|footnotetext|tnotetext|tnoteref|thanksref|thanksmark|fnref)\s*(?:\[[^\]]*\]\s*)?\{")


def check_title_comma(segs, inputs: dict) -> dict:
    rule = "the title carries a comma: write one noun phrase, and move what does not fit to the keywords"
    tex = paper_venue.strip_comments(inputs.get("tex") or "")
    title = ""
    # A frame leaves an empty `\title{}` in the preamble; the last filled one is the paper's.
    for match in re.finditer(r"\\[tT]itle\s*(?=[\[{])", tex):
        start = match.end()
        if tex[start] == "[":
            start = _group(tex, start, "[]")
            start += len(tex[start:]) - len(tex[start:].lstrip())
        if tex[start:start + 1] != "{":
            continue
        end = _group(tex, start)
        body = tex[start + 1:end - 1]
        # An unclosed brace would read the rest of the file as the title.
        if tex[start:end].count("{") == tex[start:end].count("}") and body.strip():
            title = body
    while note := _TITLE_NOTE_RE.search(title):
        title = title[:note.start()] + title[_group(title, note.end() - 1):]
    # A comma of a formula, a thin space or a number is not one of the sentence.
    title = re.sub(r"\$[^$]*\$|\\\(.*?\\\)", "x", title, flags=re.S).replace("\\,", " ").replace("{,}", "")
    title = re.sub(r"\s+", " ", paper_consistency._readable(title)).strip()
    if not title:
        return _entry("title-comma", [], rule, reason="TITLE_UNREAD")
    commas = title.count(",")
    return _entry("title-comma", [{"commas": commas, "text": title}] if commas else [], rule)


# -------------------------------------------------- list outside contributions

#: Text LaTeX never prints.
_HIDDEN_RE = re.compile(r"\\begin\{comment\}.*?\\end\{comment\}|\\iffalse\b.*?\\fi\b", re.S)
#: Lists a section may hold: the introduction its contributions, the methods
#: their roster. A section not named here (back matter, supplement, the
#: criteria lists of other paper lines) is not read.
_LISTS_ALLOWED = {"introduction": 1, "materials-and-methods": 1, "abstract": 0, "related-work": 0,
                  "experimental-setup": 0, "results-and-discussion": 0, "limitations": 0, "conclusions": 0}


def check_list_outside_contributions(segs, inputs: dict) -> dict:
    rule = ("an itemize, enumerate or description list besides the contribution list of the introduction and the one roster "
            "of the methods: write a cohesive paragraph")
    found: dict[str, list[str]] = {}
    for section, text in segs:
        if section in _LISTS_ALLOWED:
            text = _HIDDEN_RE.sub(" ", text)
            found.setdefault(section, []).extend(
                text[m.start():m.start() + 400]
                for m in re.finditer(r"\\begin\{(?:itemize|enumerate|description)\}", text))
    findings = [{"section": section, "text": paper_coherence._excerpt(
                    re.sub(r"\s+", " ", paper_consistency._readable(listed)).strip())}
                for section, lists in found.items() for listed in lists[_LISTS_ALLOWED[section]:]]
    return _entry("list-outside-contributions", findings, rule)


# ------------------------------------------------------------------- word echo

#: The methods and the set-up repeat a defined term on purpose, so they are not read.
_ECHO_SECTIONS = ("abstract", "introduction", "related-work", "results-and-discussion", "limitations", "conclusions")
_ECHO_IGNORED = frozenset(
    "section sections figure figures table tables equation equations appendix across because before between during "
    "through whereas whether within without against another further rather second should towards".split())
_LISTING_RE = re.compile(r"\\begin\{(algorithm|algorithmic|lstlisting|verbatim)(\*?)\}.*?\\end\{\1\2\}", re.S)
_ECHO_SUFFIXES = ("alities", "ality", "ities", "ally", "ings", "ing", "ies", "ity", "als", "ed", "es", "ly", "al", "s")


def _stem(word: str) -> str:
    for suffix in _ECHO_SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 5:
            return word[:-len(suffix)]
    return word


def check_word_echo(segs, inputs: dict) -> dict:
    rule = (f"one content word {ECHO_TIMES} times or more within {ECHO_SENTENCES} consecutive sentences: say it once and "
            "let a pronoun, the short name or the sentence's own order carry the rest")
    findings = []
    for section, text in segs:
        if section not in _ECHO_SECTIONS:
            continue
        text = _LISTING_RE.sub(" ", _HIDDEN_RE.sub(" ", text))
        for paragraph in re.split(r"\n\s*\n", paper_coherence._prose(text)):
            sentences = paper_coherence.sentences(re.sub(r"\s+", " ", paragraph))
            words = [[w for w in re.findall(r"[a-z]{6,}", paper_consistency._readable(s).lower()) if w not in _ECHO_IGNORED]
                     for s in sentences]
            worst: dict[str, dict] = {}
            for i in range(max(1, len(sentences) - ECHO_SENTENCES + 1)):
                window = [w for listed in words[i:i + ECHO_SENTENCES] for w in listed]
                stems: dict[str, list[str]] = {}
                for word in window:
                    stems.setdefault(_stem(word), []).append(word)
                for stem, forms in stems.items():
                    if len(forms) >= ECHO_TIMES and len(forms) > worst.get(stem, {}).get("times", 0):
                        worst[stem] = {"section": section, "forms": sorted(set(forms)), "times": len(forms),
                                       "text": paper_coherence._excerpt(sentences[i])}
            findings.extend(worst.values())
    return _entry("word-echo", findings, rule)


# ---------------------------------------------------------- citation-only cell

_CITE_RE = re.compile(r"\\(?:text|paren|auto|foot)?cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}")
_GRID_RE = re.compile(r"\\begin\{(tabular[xy]?|tabulary|longtable)(\*?)\}(.*?)\\end\{\1\2\}", re.S)
_ROW_END_RE = re.compile(r"\\\\\*?(?:\s*\[[^\]]*\])?|\\tabularnewline\b")
#: Rules, spacing and colours of a row, and the arguments of a cell command before its text.
_ROW_LAYOUT_RE = re.compile(
    r"\\(?:cmidrule\s*(?:\[[^\]]*\])?\s*(?:\([^)]*\))?\s*\{[^}]*\}|cline\s*\{[^}]*\}|addlinespace\s*(?:\[[^\]]*\])?"
    r"|(?:row|cell)color\s*(?:\[[^\]]*\])?\s*\{[^}]*\}|multicolumn\s*\{[^}]*\}\s*\{[^}]*\}"
    r"|multirow\s*(?:\[[^\]]*\])?\s*\{[^}]*\}\s*(?:\[[^\]]*\])?\s*\{[^}]*\}|makecell\s*(?:\[[^\]]*\])?)")


def check_citation_only_cell(segs, inputs: dict) -> dict:
    rule = ("a cell of a related-work table holds a citation and nothing else: open it with the name or key concept of the "
            "work, then the citation")
    findings = []
    for section, text in segs:
        if section != "related-work":
            continue
        for table in _GRID_RE.finditer(_HIDDEN_RE.sub(" ", text)):
            for row in _ROW_END_RE.split(table.group(3)):
                row = _ROW_LAYOUT_RE.sub(" ", row)
                for cell in re.split(r"(?<!\\)&", row):
                    cites = _CITE_RE.findall(cell)
                    if cites and not re.search(r"\w", paper_consistency._readable(_CITE_RE.sub(" ", cell))):
                        findings.append({"section": section, "cites": ",".join(cites)})
    return _entry("citation-only-cell", findings, rule)


# ---------------------------------------------------------- diagram is a table

_EVERY_PATH_RE = re.compile(r"every (?:path|edge)/\.(?:append )?style\s*=\s*\{")


def check_diagram_is_a_table(segs, inputs: dict) -> dict:
    rule = (f"a printed diagram is a matrix of text joined by fewer than {MIN_FLOW_ARROWS} arrows: it reads as a table; draw "
            "the flow with short labels and sketches, or print a table")
    diagrams = inputs.get("diagrams") or {}
    if not diagrams:
        return _entry("diagram-is-a-table", [], rule, reason="NO_PRINTED_DIAGRAM")
    findings = []
    for name, tex in sorted(diagrams.items()):
        source = re.sub(r"(?<!\\)%.*", "", tex)
        if re.search(r"matrix of nodes|\\begin\{tabular", source):
            arrows = diagram_load(tex)["arrows"]
            if any(re.search(r"->|-\{|-Latex|-Stealth|-stealth|-latex", source[m.end() - 1:_group(source, m.end() - 1)])
                   for m in _EVERY_PATH_RE.finditer(source)):
                arrows = max(arrows, len(re.findall(r"\\(?:draw|path)(?![A-Za-z])", source)))
            if arrows < MIN_FLOW_ARROWS:
                findings.append({"figure": name, "arrows": arrows})
    return _entry("diagram-is-a-table", findings, rule)


# ----------------------------------------------------------- citation cadence

#: The sections whose prose is read. A line that reports its included studies in
#: `results` cites each of them as often as it needs.
_CITING_SECTIONS = ("introduction", "related-work", "materials-and-methods", "experimental-setup",
                    "results-and-discussion", "limitations", "conclusions")
_LIST_RE = re.compile(r"\\begin\{(itemize|enumerate|description)\}.*?\\end\{\1\}", re.S)
_HEADING_RE = re.compile(r"\\(?:sub)*(?:section|paragraph)\*?\s*(?:\[[^\]]*\])?\{[^{}]*\}")
_ROADMAP_RE = re.compile(r"\b(?:remainder|rest) of (?:this|the) (?:paper|article|work|manuscript)\b"
                         r"|\b(?:paper|article|manuscript) is (?:organi[sz]ed|structured)\b", re.I)
_FLOAT_LEAD_RE = re.compile(r"(?:Table|Tab\.|Figure|Fig\.)[\s~]*\\(?:c|C|auto)?ref\{|\\(?:c|C|auto)ref\{(?:tab|fig):")
_LIST_MARK = "\x00"


def _citing_prose(segs, wanted: tuple) -> dict[str, str]:
    """`{section: text}` in document order, floats and hidden text removed."""
    out: dict[str, str] = {}
    for section, text in segs:
        if section in wanted:
            out[section] = out.get(section, "") + "\n\n" + text
    return {section: _FLOAT_RE.sub(" ", _HIDDEN_RE.sub(" ", text)) for section, text in out.items()}


def _cited_keys(text: str) -> list[str]:
    return [key.strip() for group in _CITE_RE.findall(text) for key in group.split(",") if key.strip()]


def check_repeated_citation(segs, inputs: dict) -> dict:
    rule = (f"a source is cited more than once in one section, or in more than {MAX_CITING_SECTIONS} sections: cite it where "
            "the section first uses it, then refer back in words or point to the section that introduced it")
    findings, where = [], {}
    for section, text in _citing_prose(segs, _CITING_SECTIONS).items():
        counts: dict[str, int] = {}
        for key in _cited_keys(text):
            counts[key] = counts.get(key, 0) + 1
        for key, times in counts.items():
            where.setdefault(key, []).append(section)
            if times > 1:
                findings.append({"section": section, "key": key, "times": times})
    findings.extend({"key": key, "sections": sections} for key, sections in where.items() if len(sections) > MAX_CITING_SECTIONS)
    return _entry("repeated-citation", findings, rule)


def check_uncited_paragraph(segs, inputs: dict) -> dict:
    rule = ("a paragraph of the introduction or the related work cites nothing: support what it says about the field, or the "
            "methods and data it names, with a reference")
    findings = []
    for section, text in _citing_prose(segs, ("introduction", "related-work")).items():
        text = _HEADING_RE.sub("\n\n", _LIST_RE.sub(_LIST_MARK, text))
        text = re.sub(r"\s*" + _LIST_MARK, _LIST_MARK, text)
        paragraphs = [p for p in re.split(r"\n\s*\n", text)
                      if len(re.findall(r"[A-Za-z]{2,}", paper_consistency._readable(p))) >= MIN_PARAGRAPH_WORDS
                      and not _FLOAT_LEAD_RE.match(p.strip())]
        if section == "related-work":
            paragraphs = paragraphs[1:-1]
        findings.extend({"section": section, "text": paper_coherence._excerpt(re.sub(r"\s+", " ", p).strip())}
                        for p in paragraphs
                        if not _cited_keys(p) and _LIST_MARK not in p and not _ROADMAP_RE.search(p))
    return _entry("uncited-paragraph", findings, rule)


# ------------------------------------------------------- notes and subsections

_NOTE_RE = re.compile(r"\\(?:textit|emph|textbf)\{\s*Notes?\s*[:.]?\s*\}\s*[:.]?|\\(?:item|small|footnotesize)\s+Notes?[:.]")
_SUBSECTION_RE = re.compile(r"\\subsection\*?\s*(?:\[[^\]]*\])?\{([^{}]*)\}")


def check_long_float_note(segs, inputs: dict) -> dict:
    rule = (f"the note of a table or figure runs over {MAX_NOTE_WORDS} words, about three lines: keep in it what decodes the "
            "float and discuss the rest in the text")
    findings = []
    for section, text in segs:
        for match in _FLOAT_RE.finditer(_HIDDEN_RE.sub(" ", text)):
            note = _NOTE_RE.search(match.group(0))
            if note is None:
                continue
            body = match.group(0)[note.end():match.group(0).rindex("\\end{")]
            words = len(paper_consistency._readable(body).split())
            if words > MAX_NOTE_WORDS:
                label = re.search(r"\\label\{([^{}]*)\}", match.group(0))
                findings.append({"section": section, "float": label.group(1) if label else "", "words": words})
    return _entry("long-float-note", findings, rule)


def check_short_subsection(segs, inputs: dict) -> dict:
    rule = (f"a subsection of the methods, the set-up or the results has fewer than {MIN_SUBSECTION_PARAGRAPHS} paragraphs: join it to the one it "
            "belongs with and open that one by saying what the two share")
    findings = []
    for section, text in _citing_prose(segs, ("materials-and-methods", "experimental-setup") + _RESULTS).items():
        parts = _SUBSECTION_RE.split(text)
        for title, body in zip(parts[1::2], parts[2::2]):
            body = _HEADING_RE.sub("\n\n", body)
            count = sum(len(re.findall(r"[A-Za-z]{2,}", paper_consistency._readable(p))) >= MIN_PARAGRAPH_WORDS
                        for p in re.split(r"\n\s*\n", body))
            if 0 < count < MIN_SUBSECTION_PARAGRAPHS:
                findings.append({"section": section, "subsection": title, "paragraphs": count})
    return _entry("short-subsection", findings, rule)


#: A heading of any depth below the section, or a label in bold or italics that opens a paragraph and ends in a stop.
_BODY_BREAK_RE = re.compile(r"\\(?P<kind>(?:sub)+section|(?:sub)?paragraph)\*?\s*(?:\[[^\]]*\])?\{(?P<title>[^{}]*)\}"
                            r"|(?:\A|\n[ \t]*\n)\s*(?:\\noindent\b\s*)?\\(?:textbf|textit|emph)\{(?P<label>[^{}]*[.:])\}")


def check_related_work_headings(segs, inputs: dict) -> dict:
    rule = ("the related work is one body of connected prose: remove the heading or the run-in label and let the first sentence "
            "of the paragraph name the family and what links it to the one before")
    findings = [{"section": section, "kind": m["kind"] or "run-in label", "title": m["title"] if m["kind"] else m["label"]}
                for section, text in _citing_prose(segs, ("related-work",)).items() for m in _BODY_BREAK_RE.finditer(text)]
    return _entry("related-work-headings", findings, rule)


# ------------------------------------------------ dashes, units, conclusions

_TABULAR_RE = re.compile(r"\\begin\{(tabular[xy]?\*?|longtable|tabulary)\}.*?\\end\{\1\}", re.S)
_DASH_CELL_RE = re.compile(r"(?:&|\\\\(?:\[[^\]]*\])?)\s*(?:-{1,3}|[\u2013\u2014]|\\text(?:en|em)dash(?:\{\})?|\$-\$)\s*(?=&|\\\\|\\end\{)")
_DASH_TOLD_RE = re.compile(r"\bdash(?:es)?\b|\bgui(?:o|\u00f3)n(?:es)?\b|\brayas?\b|(?<![\w-])-{2,3}(?![\w-])|[\u2013\u2014]\s*[:=,]", re.I)
#: Abbreviated units a reader outside the field does not decode, and the words that spell them.
_UNITS = {"pp": r"percentage[\s~-]+points?", "bps": r"basis[\s~-]+points?"}


def check_unexplained_dash(segs, inputs: dict) -> dict:
    rule = "a table prints a dash in place of a value and neither its caption nor its note says what the dash means"
    findings = []
    for section, text in segs:
        for match in _FLOAT_RE.finditer(_HIDDEN_RE.sub(" ", text)):
            body = match.group(0)
            cells = sum(len(_DASH_CELL_RE.findall(table.group(0))) for table in _TABULAR_RE.finditer(body))
            if cells and not _DASH_TOLD_RE.search(_TABULAR_RE.sub(" ", body)):
                label = re.search(r"\\label\{([^{}]*)\}", body)
                findings.append({"section": section, "float": label.group(1) if label else "", "cells": cells})
    return _entry("unexplained-dash", findings, rule)


def check_undefined_unit(segs, inputs: dict) -> dict:
    rule = ("an abbreviated unit is printed before it is spelled out, or in a table or figure that does not spell it out: "
            "write it in full once in the text and once in every float that prints it")
    findings = []
    for unit, words in _UNITS.items():
        printed, spelled = re.compile(rf"(?<![\w\\{{]){unit}\b(?!\.?[\s~]*\d)"), re.compile(words, re.I)
        told = False
        for section, text in segs:
            text = _HIDDEN_RE.sub(" ", text)
            for match in _FLOAT_RE.finditer(text):
                if printed.search(match.group(0)) and not spelled.search(match.group(0)):
                    label = re.search(r"\\label\{([^{}]*)\}", match.group(0))
                    findings.append({"section": section, "unit": unit, "float": label.group(1) if label else ""})
            if told:
                continue
            prose = _FLOAT_RE.sub(" ", text)
            used, full = printed.search(prose), spelled.search(prose)
            if used is None and full is None:
                continue
            if used is not None and (full is None or full.start() > used.start()):
                findings.append({"section": section, "unit": unit,
                                 "text": paper_coherence._excerpt(re.sub(r"\s+", " ", prose[max(0, used.start() - 60):used.end() + 40]).strip())})
            told = True
    return _entry("undefined-unit", findings, rule)


def check_conclusion_paragraphs(segs, inputs: dict) -> dict:
    rule = (f"the conclusions run over {MAX_CONCLUSION_PARAGRAPHS} paragraphs: the proposal, the findings, the consequence and "
            "the future work take one each, and findings of several contributions share theirs")
    text = _HEADING_RE.sub("\n\n", _citing_prose(segs, ("conclusions",)).get("conclusions", ""))
    count = sum(len(re.findall(r"[A-Za-z]{2,}", paper_consistency._readable(p))) >= MIN_PARAGRAPH_WORDS
                for p in re.split(r"\n\s*\n", text))
    findings = [{"section": "conclusions", "paragraphs": count}] if count > MAX_CONCLUSION_PARAGRAPHS else []
    return _entry("conclusion-paragraphs", findings, rule)


# ------------------------------------------------------------------- p-values

#: `$p$`, `\textit{p}` or `\emph{p}`, whether or not the word `value` follows.
_P_RE = re.compile(r"(?:\$p\$|\\(?:textit|emph)\{p\}|(?<![\w\\$])p(?=[\s~-]+val))(?P<value>[\s~-]*(?:values?|valor(?:es)?)\b)?", re.I)
_TEST_RE = re.compile(r"\b(?:wilcoxon|friedman|nemenyi|mcnemar|delong|diebold|holm|bonferroni|mann[\s-]+whitney|signed[\s-]+rank|significan\w*)\b|"
                      r"\bt\$?[\s-]+tests?\b|\b(?:paired|permutation|statistical|post[\s-]+hoc)\s+tests?\b|\bp\$?\}?[\s~-]+(?:values?|valor(?:es)?)\b", re.I)
_PAIRED_RE = re.compile(r"\b(?:wilcoxon|mcnemar|delong|diebold|mann[\s-]+whitney|nemenyi|signed[\s-]+rank|paired|pairwise|paread[oa]s?|por\s+pares)\b|\bt\$?[\s-]+tests?\b", re.I)
_AGAINST_RE = re.compile(r"\b(?:vs|versus|against|between|relative\s+to|compar\w+\s+(?:with|to|con)|contra|frente\s+a|entre)\b", re.I)
_LEVEL_RE = re.compile(r"(?:\b(?:below|under|less\s+than|smaller\s+than|at(?:\s+the)?|level(?:\s+of)?|por\s+debajo\s+de|menor(?:es)?\s+(?:que|a|de)|inferior(?:es)?\s+a|nivel(?:\s+de(?:l)?)?)|"
                       r"<|\\leq?\b|\\alpha\s*=)[\s~$]*(?:0?\.\d+|\d+\s*\\?%)", re.I)


def check_unexplained_p_value(segs, inputs: dict) -> dict:
    rule = ("a table or figure with a statistical test labels its values p and not p-value, does not say which method the paired "
            "test runs against, or does not say below which p-value a difference is significant: say the three in the "
            "header, the caption or the note")
    findings = []
    for section, text in segs:
        for match in _FLOAT_RE.finditer(_HIDDEN_RE.sub(" ", text)):
            body = match.group(0)
            labels = [m.group("value") for m in _P_RE.finditer(body)]
            if not labels or _TEST_RE.search(body) is None:
                continue
            told = _TABULAR_RE.sub(" ", body)
            missing = [name for name, absent in (
                ("the label p-value", None in labels),
                ("what the test compares", _PAIRED_RE.search(body) is not None and _AGAINST_RE.search(body) is None),
                ("the significance level", _LEVEL_RE.search(told) is None)) if absent]
            label = re.search(r"\\label\{([^{}]*)\}", body)
            findings.extend({"section": section, "float": label.group(1) if label else "", "missing": name} for name in missing)
    return _entry("unexplained-p-value", findings, rule)


_FUNCTIONS = {
    "compared-not-reviewed": check_compared_not_reviewed, "code-style-name": check_code_style_name,
    "spelling-variant": check_spelling_variant, "missing-limitation": check_missing_limitation,
    "figure-load": check_figure_load, "definition-near-use": check_definition_near_use,
    "results-follow-contributions": check_results_follow_contributions, "author-names": check_author_names,
    "pipeline-voice": check_pipeline_voice, "citation-command-fits-style": check_citation_command,
    "contribution-caveat": check_contribution_caveat, "abstract-names": check_abstract_names,
    "constant-rationale": check_constant_rationale, "inputs-listed": check_inputs_listed,
    "simpler-variant-discussed": check_simpler_variant, "number-dense-paragraph": check_number_dense,
    "conclusion-repeats-results": check_conclusion_repeats, "pointer-holds-the-number": check_pointer_holds,
    "title-comma": check_title_comma, "list-outside-contributions": check_list_outside_contributions,
    "word-echo": check_word_echo, "citation-only-cell": check_citation_only_cell,
    "diagram-is-a-table": check_diagram_is_a_table, "repeated-citation": check_repeated_citation,
    "uncited-paragraph": check_uncited_paragraph, "long-float-note": check_long_float_note,
    "short-subsection": check_short_subsection, "unexplained-dash": check_unexplained_dash,
    "undefined-unit": check_undefined_unit, "conclusion-paragraphs": check_conclusion_paragraphs,
    "unexplained-p-value": check_unexplained_p_value, "related-work-headings": check_related_work_headings,
}


def run(main_tex: bytes, inputs: dict) -> list[dict]:
    """One entry per `EDITORIAL_CHECKS` member, in that order. A check that
    raises on unusual bytes reads `unmeasured` (`CHECK_FAILED`)."""
    inputs = {"tex": main_tex.decode("utf-8", errors="replace"), **inputs}
    entries = []
    for check in EDITORIAL_CHECKS:
        try:
            entries.append(_FUNCTIONS[check](paper_coherence.segments(main_tex), inputs))
        except Exception as exc:  # noqa: BLE001 -- reported, never raised
            entries.append(_entry(check, [], f"the check could not run ({type(exc).__name__}: {exc})"[:300],
                                  reason="CHECK_FAILED"))
    return entries


def gather(paper_dir: Path, consistency: dict) -> dict:
    """The inputs `paper_consistency.gather` already read, plus the
    `couplings.json` records, the bibliography and the TikZ source of every
    printed diagram."""
    paper_dir = Path(paper_dir).resolve()
    record = paper_consistency._json(paper_dir / "couplings.json")
    facts = record.get("facts") if isinstance(record.get("facts"), dict) else {}
    contributions = facts.get("contributions")
    try:
        bibliography = paper_bib.parse_bib((paper_dir / "refs.bib").read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        bibliography = {}
    try:
        tex = re.sub(r"(?<!\\)%.*", "", (paper_dir / "main.tex").read_text(encoding="utf-8", errors="replace"))
    except OSError:
        tex = ""
    diagrams = {}
    for name in dict.fromkeys(paper_consistency._GRAPHICS_RE.findall(tex)):
        stem = Path(name.strip()).name.removesuffix(".pdf")
        source = paper_dir / "Figures" / f"{stem}.tex"
        if source.is_file():
            diagrams[f"Figures/{stem}.tex"] = source.read_text(encoding="utf-8", errors="replace")
    venue_styles = {}
    for path in sorted((paper_dir / "venues").glob("*/requirements.json")):
        style = paper_consistency._json(path).get("reference_style")
        if isinstance(style, dict) and isinstance(style.get("bst"), str):
            venue_styles[f"venues/{path.parent.name}"] = style["bst"]
    return {**consistency, "venue_styles": venue_styles, "spelling": record.get("spelling"), "compromises": record.get("compromises"),
            "contributions": contributions if isinstance(contributions, list) else [],
            "bibliography": bibliography, "diagrams": diagrams}

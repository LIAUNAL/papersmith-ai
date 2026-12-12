"""paper_consistency: the manuscript against its own data, sources, names and
symbols, reported by `verify` under its `consistency` key.

Four checks, in report order (`CONSISTENCY_CHECKS`):

- `cited-source-overlap` (hard: a `fail` makes `clean` false): a sentence
  with a `\\cite` shares `OVERLAP_MIN` or more consecutive words with the
  ingested Markdown (`guidance/**/<key>/<key>.md`) of a source it cites. Not
  counted: quoted text, the source's own title, the names `couplings.json`
  declares under `entities`, and the back matter. A cited source that is not
  ingested is listed under `evidence.not_ingested`, never a failure.
  `check_draft` refuses the same run as `CITED_SOURCE_OVERLAP` in `write`.
- `data-facts` (warning): a count of samples, views, features or classes
  written next to one declared dataset differs from
  `datasets/<slug>/data-facts.json`, which `/datasets prepare` and `/datasets
  facts` measure. A quantity the facts leave `null` is never judged, and the
  size of one view is accepted as a feature count.
- `entity-registry` (warning): a declared dataset, method or metric is
  written under one of its `aliases` or respelled, or the datasets are listed
  in another order than the declared one. Reads the text, captions and tables
  of `main.tex`, the `.tex` files of `paper/supplementary/` and, when
  `pdftotext` is installed, the text of the `paper/Figures/` PDFs it prints.
- `symbol-clash` (warning): inside the methods, a letter that names an index
  or its bound (`q=1,\\dots,Q`) also names a quantity (`\\mathbf{q}`,
  `\\mathcal{Q}`), or one symbol is defined twice with meanings that share no
  word. Lexical: two definitions of one idea under two symbols are not seen.

`run` is pure over its inputs; `gather` is the only disk read.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_coherence  # noqa: E402
import paper_guidance  # noqa: E402
import paper_latex  # noqa: E402
import paper_style  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_core" / "implementation"))
from impl_refusals import Refused  # noqa: E402

CONSISTENCY_CHECKS: tuple[str, ...] = ("cited-source-overlap", "data-facts", "entity-registry", "symbol-clash")
HARD_CHECKS = ("cited-source-overlap",)
UNMEASURED_REASONS: tuple[str, ...] = (
    "NO_DECLARED_DATASETS", "DATA_FACTS_ABSENT", "NO_DECLARED_ENTITIES", "METHODS_SECTION_ABSENT", "CHECK_FAILED",
)
#: Consecutive words shared with the cited source that count as copied. One
#: below the eight-token style tripwire: here the writer was reading this text.
OVERLAP_MIN = 7
ENTITY_KINDS = ("datasets", "methods", "metrics")
#: The papersmith paper's citation sits in the fixed AI-use sentence.
KIT_KEY = "perezrosero2026papersmith"

_CITE_KEYS_RE = re.compile(r"\\cite[a-z]*\*?\s*(?:\[[^\]]*\]\s*){0,2}\{([^}]*)\}")
#: Quoted text, within one paragraph: the LaTeX, typographic and straight
#: double quotes, `single' quotes (an apostrophe inside a word closes
#: nothing, an inch mark opens nothing), \enquote and the quote environments.
_QUOTED_RE = re.compile(
    r"\\begin\{(quote|quotation|displayquote)\}.*?\\end\{\1\}|\\enquote\*?\{[^{}]*\}"
    r"|``(?:(?!\n\s*\n).)*?''|“(?:(?!\n\s*\n).)*?”"
    r"|(?<![\\\w])\"(?:(?!\n\s*\n)[^\"])*?(?<!\\)\"|(?<!`)`(?!`)(?:(?!\n\s*\n)[^`])*?(?<!')'(?![\w'])", re.S)
_COMMENT_RE = re.compile(r"(?<!\\)%.*")
_HEADING_RE = re.compile(r"^#{1,2}\s+(.+)$", re.M)
_FILE_ARG_RE = re.compile(r"\\(?:includegraphics|input|include|url|bibliography|href)\*?\s*(?:\[[^\]]*\]\s*)?\{[^}]*\}")


def _entry(check: str, findings: list, rule: str, *, evidence: dict | None = None, reason: str | None = None) -> dict:
    hard = check in HARD_CHECKS
    verdict = "unmeasured" if reason else ("fail" if hard else "warn") if findings else "pass"
    return {"check": check, "classification": "mechanical", "severity": "error" if hard else "warning",
            "verdict": verdict, "findings": findings, "evidence": evidence or {}, "rule": rule,
            "unmeasured_reason": reason}


def _entities(inputs: dict, kind: str) -> list[dict]:
    found = (inputs.get("entities") or {}).get(kind)
    return [e for e in found if isinstance(e, dict) and _is_name(e.get("name"))] if isinstance(found, list) else []


def _is_name(value) -> bool:
    return isinstance(value, str) and re.search(r"[^\W_]", value) is not None


def _aliases(entity: dict) -> list[str]:
    """The usable aliases: a hand edit `couplings` never validated may hold
    anything, and must not switch a check off."""
    found = entity.get("aliases")
    return [a for a in found if _is_name(a)] if isinstance(found, list) else []


def _sentences(text: str) -> list[str]:
    return paper_coherence.sentences(re.sub(r"\s+", " ", text))


# ---------------------------------------------------------------- cited source

def _longest_runs(tokens: list[str], source: list[str], index: dict) -> list[tuple[int, int]]:
    """Maximal `(start, end)` runs of at least `OVERLAP_MIN` tokens shared
    with `source`; `index` maps each `OVERLAP_MIN`-gram to its positions."""
    runs, i = [], 0
    while i + OVERLAP_MIN <= len(tokens):
        best = 0
        for start in index.get(tuple(tokens[i:i + OVERLAP_MIN]), ()):
            size = OVERLAP_MIN
            while i + size < len(tokens) and start + size < len(source) and tokens[i + size] == source[start + size]:
                size += 1
            best = max(best, size)
        if best:
            runs.append((i, i + best))
        i += best or 1
    return runs


def _contains(tokens: list[str], part: list[str]) -> bool:
    return bool(part) and any(tokens[i:i + len(part)] == part for i in range(len(tokens) - len(part) + 1))


def _without_names(run: list[str], names: list[list[str]]) -> int:
    """How many words of `run` are left outside every declared name; a bare
    number is not a word."""
    covered = set()
    for name in names:
        for i in range(len(run) - len(name) + 1):
            if name and run[i:i + len(name)] == name:
                covered |= set(range(i, i + len(name)))
    return sum(1 for i, token in enumerate(run) if i not in covered and not token.isdigit())


def overlap_findings(text: str, inputs: dict, *, section: str = "") -> tuple[list[dict], set, set]:
    """`(findings, keys compared, keys cited but not ingested)` for the raw
    LaTeX `text`. Quotations leave before the split into sentences: one may
    hold several."""
    text = paper_coherence._prose(_QUOTED_RE.sub(" quotedpassage ", _COMMENT_RE.sub("", text)))
    sources = inputs.get("sources") or {}
    titles = inputs.get("titles") or {}
    cache = inputs.setdefault("_indexes", {})
    names = [paper_style.normalize_tokens(str(n)) for kind in ENTITY_KINDS for e in _entities(inputs, kind)
             for n in [e["name"], *_aliases(e)]]
    findings, compared, missing = [], set(), set()
    for sentence in _sentences(text):
        keys = [k.strip() for group in _CITE_KEYS_RE.findall(sentence) for k in group.split(",") if k.strip()]
        if not keys:
            continue
        tokens = paper_style.normalize_tokens(sentence)
        for key in dict.fromkeys(keys):
            if key == KIT_KEY:
                continue
            if key not in sources:
                missing.add(key)
                continue
            compared.add(key)
            if key not in cache:
                source = paper_style.normalize_tokens(sources[key])
                index: dict = {}
                for i in range(len(source) - OVERLAP_MIN + 1):
                    index.setdefault(tuple(source[i:i + OVERLAP_MIN]), []).append(i)
                cache[key] = (source, index)
            heading = _HEADING_RE.search(sources[key])
            title = paper_style.normalize_tokens(str(titles.get(key) or (heading.group(1) if heading else "")))
            for start, end in _longest_runs(tokens, *cache[key]):
                run = tokens[start:end]
                if _contains(title, run) or _without_names(run, names) < OVERLAP_MIN:
                    continue
                findings.append({"section": section, "cite_key": key, "words": len(run), "span": " ".join(run),
                                 "sentence": paper_coherence._excerpt(sentence)})
    return findings, compared, missing


def check_cited_source_overlap(segs, inputs: dict) -> dict:
    rule = (f"a sentence shares {OVERLAP_MIN} or more consecutive words with the ingested text of a source it cites, "
            "outside quotations, the source's title and the declared names")
    findings, compared, missing = [], set(), set()
    for section, text in segs:
        if section == "back-matter":
            continue
        found, seen, absent = overlap_findings(text, inputs, section=section)
        findings += found
        compared |= seen
        missing |= absent
    return _entry("cited-source-overlap", findings, rule,
                  evidence={"compared": sorted(compared), "not_ingested": sorted(missing),
                            "limits": [x for x in inputs.get("limits") or [] if x.startswith("guidance/")]})


def check_draft(paper_dir: Path, latex: str, *, section: str = "") -> None:
    """Refuses `CITED_SOURCE_OVERLAP` when a drafted sentence copies a run
    from a source it cites: the `write` gate's half of the check above, with
    the same exemptions (the back matter, comments, quotations)."""
    if section == "back-matter" or not _CITE_KEYS_RE.search(latex):
        return
    findings, _, _ = overlap_findings(latex, gather(Path(paper_dir), figures=False))
    if findings:
        first = findings[0]
        raise Refused("CITED_SOURCE_OVERLAP",
                      f"{len(findings)} sentence(s) copy the source they cite; {first['cite_key']!r} shares "
                      f"{first['words']} consecutive words: {first['span']!r}. Restate the idea, or quote it")


# ------------------------------------------------------------------ data facts

_WORD_NUMBERS = {w: i for i, w in enumerate(
    "one two three four five six seven eight nine ten eleven twelve".split(), start=1)}
_QUANTITIES = (("rows", r"samples?|rows?|records?|observations?|plots?"), ("views", r"views?|modalities"),
               ("features", r"features?|variables?|indices"), ("classes", r"classes|levels|tertiles|categories"))
_COUNT_RE = re.compile(
    r"(?<![\w.,-])(\d{1,3}(?:,\d{3})+|\d+|" + "|".join(_WORD_NUMBERS) + r")\s+(?:[a-z][a-z-]+\s+)?("
    + "|".join(pattern for _, pattern in _QUANTITIES) + r")\b", re.I)
_BARE_NUMBER_RE = re.compile(r"(?<![\w.,-])\d{1,3}(?:,\d{3})+(?![\w.])|(?<![\w.,-])\d+(?![\w]|\.\d)")
#: A count qualified by one of these is a part of the data, not its size.
_PART_RE = re.compile(r"\b(?:test|training|validation|fold|folds|per|each|remaining|dropped|corrupted|missing|held)\b", re.I)
#: `3 of the 6 views`, `at least two views`: a share or a bound, not the total.
_SHARE_RE = re.compile(r"(?:\bof|\bleast|\bmost|\bonly|\bthan|\bto)\s*$", re.I)
_TABULAR_RE = re.compile(r"\\begin\{(tabularx?|longtable)\*?\}(.*?)\\end\{\1\*?\}", re.S)


def _is_part(sentence: str, match: re.Match) -> bool:
    """A count that cannot be the dataset's size: `one view`, a year, a
    split, a share or a bound."""
    number, before, after = match.group(1), sentence[:match.start()], sentence[match.end():].lstrip()
    return (number.lower() in ("one", "1") or re.fullmatch(r"(?:19|20)\d\d", number) is not None
            or _PART_RE.search(match.group(0)) is not None or _PART_RE.match(after) is not None
            or _SHARE_RE.search(before) is not None)


def _number(text: str) -> int:
    return _WORD_NUMBERS.get(text.lower()) or int(text.replace(",", ""))


def _quantity(noun: str) -> str | None:
    return next((name for name, pattern in _QUANTITIES if re.fullmatch(pattern, noun, re.I)), None)


def _readable(text: str) -> str:
    text = re.sub(r"(?<=\d)(?:\\,|\{,\}|~)(?=\d{3}\b)", ",", text)
    return paper_coherence._plain(_FILE_ARG_RE.sub(" ", text).replace("\\_", "_"))


def _tables(text: str) -> list[list[list[str]]]:
    """Every table as rows of readable cells; the first non-empty row is the header."""
    tables = []
    for match in _TABULAR_RE.finditer(text):
        rows = [[_readable(cell) for cell in re.split(r"(?<!\\)&", row)] for row in re.split(r"\\\\", match.group(2))]
        rows = [row for row in rows if len(row) > 1]
        if rows:
            tables.append(rows)
    return tables


def _named(text: str, names: list[str]) -> list[str]:
    return [n for n in names if re.search(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", text)]


def _cell_counts(header: str, cell: str) -> list[tuple[str, int]]:
    """Counts a cell states itself (`59 features`), or its bare numbers read
    through the header's quantities when there is one number per quantity."""
    stated = [(_quantity(m.group(2)), _number(m.group(1))) for m in _COUNT_RE.finditer(cell)]
    if stated:
        return stated
    wanted = [q for q in (_quantity(w) for w in re.findall(r"[A-Za-z]+", header)) if q]
    numbers = [_number(n) for n in _BARE_NUMBER_RE.findall(cell)]
    return list(zip(wanted, numbers)) if wanted and len(wanted) == len(numbers) else []


def check_data_facts(segs, inputs: dict) -> dict:
    rule = ("a count of samples, views, features or classes written beside one declared dataset differs from "
            "datasets/<slug>/data-facts.json")
    datasets = _entities(inputs, "datasets")
    if not datasets:
        return _entry("data-facts", [], rule, reason="NO_DECLARED_DATASETS")
    facts = {e["name"]: (inputs.get("facts") or {}).get(e.get("slug")) for e in datasets}
    known = {name: value for name, value in facts.items() if isinstance(value, dict)}
    if not known:
        return _entry("data-facts", [], rule, reason="DATA_FACTS_ABSENT")
    names, findings = [e["name"] for e in datasets], []

    def judge(section: str, name: str, quantity: str, written: int, excerpt: str) -> None:
        measured = known[name]
        value = len(measured["views"]) if quantity == "views" and isinstance(measured.get("views"), dict) \
            else measured.get(quantity)
        if not isinstance(value, int) or written == value:
            return
        if quantity == "rows" and written == measured.get("groups"):
            return  # `9,596 plots`: the prose may count the units the rows repeat
        if quantity == "features" and written in (measured.get("views") or {}).values():
            return
        findings.append({"section": section, "dataset": name, "quantity": quantity, "written": written,
                         "measured": value, "text": paper_coherence._excerpt(excerpt)})

    for section, text in segs:
        for rows in _tables(text):
            for row in rows[1:]:
                name = _named(row[0], names)
                if len(name) != 1 or name[0] not in known:
                    continue
                for header, cell in zip(rows[0][1:], row[1:]):
                    for quantity, written in _cell_counts(header, cell):
                        judge(section, name[0], quantity, written, f"{row[0]} | {header}: {cell}")
        prose = [paper_coherence._prose(text)] + [inner for _, _, inner in paper_coherence.captions(text)]
        for sentence in (s for part in prose for s in _sentences(_readable(part))):
            name = _named(sentence, names)
            if len(name) != 1 or name[0] not in known:
                continue
            for match in _COUNT_RE.finditer(sentence):
                if not _is_part(sentence, match):
                    judge(section, name[0], _quantity(match.group(2)), _number(match.group(1)), sentence)
    return _entry("data-facts", findings, rule,
                  evidence={"measured": sorted(known), "without_facts": sorted(set(names) - set(known))})


# ------------------------------------------------------------- entity registry

def _variant_re(name: str) -> re.Pattern:
    parts = re.findall(r"[A-Za-z]+|\d+", name)
    return re.compile(r"(?<![\w-])" + r"[\s_~-]*".join(map(re.escape, parts)) + r"(?![\w-])", re.I)


def _respelled(name: str, variant: str) -> bool:
    """A variant of the name's own letters. Case alone counts only for a name
    with two capitals or more (`WBMD`), since a single-capital name
    (`Forage`) may also be an ordinary word."""
    if variant == name:
        return False
    if variant.lower() == name.lower():
        return sum(c.isupper() for c in name) > 1
    return True


def _name_findings(where: str, text: str, inputs: dict) -> list[dict]:
    found = {}
    for kind in ENTITY_KINDS:
        for entity in _entities(inputs, kind):
            name = entity["name"]
            for alias in _aliases(entity):
                if re.search(r"(?<![\w-])" + re.escape(alias) + r"(?![\w-])", text):
                    found[(name, alias)] = kind
            for match in _variant_re(name).finditer(text):
                if _respelled(name, match.group(0)):
                    found[(name, match.group(0))] = kind
    return [{"where": where, "kind": kind, "name": name, "variant": variant}
            for (name, variant), kind in found.items()]


def _order_finding(where: str, order: list[str], declared: list[str], text: str) -> list[dict]:
    order = list(dict.fromkeys(order))
    if len(declared) < 2 or set(order) != set(declared) or order == declared:
        return []
    return [{"where": where, "kind": "datasets", "order": order, "declared": declared,
             "text": paper_coherence._excerpt(text.strip())}]


def _enumerations(text: str, names: list[str]) -> list[tuple[list[str], str]]:
    """Runs of names separated only by commas, slashes, `and` or `or`."""
    one = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
    run = re.compile(rf"(?<![\w-])(?:{one})(?:\s*(?:,\s*(?:and|or)|,|/|and|or)\s+(?:{one}))+(?![\w-])")
    return [(re.findall(one, m.group(0)), m.group(0)) for m in run.finditer(text)]


def check_entity_registry(segs, inputs: dict) -> dict:
    rule = ("a declared dataset, method or metric appears under an alias or another spelling, or the datasets are "
            "listed in another order than couplings.json declares")
    if not any(_entities(inputs, kind) for kind in ENTITY_KINDS):
        return _entry("entity-registry", [], rule, reason="NO_DECLARED_ENTITIES")
    datasets = [e["name"] for e in _entities(inputs, "datasets")]
    findings = []
    texts = [(section, text) for section, text in segs] + sorted((inputs.get("companions") or {}).items())
    for where, text in texts:
        readable = _readable(text)
        findings += _name_findings(where, readable, inputs)
        if not datasets:
            continue
        for order, span in _enumerations(readable, datasets):
            findings += _order_finding(where, order, datasets, span)
        for rows in _tables(text):
            first = [n for row in rows for n in _named(row[0], datasets)[:1]]
            findings += _order_finding(where, first, datasets, "table rows")
    for where, text in sorted((inputs.get("figures") or {}).items()):
        findings += _name_findings(where, text, inputs)
        spots = {n: re.search(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", text) for n in datasets}
        seen = sorted((m.start(), n) for n, m in spots.items() if m)
        findings += _order_finding(where, [n for _, n in seen], datasets, "figure text")
    unique = list({json.dumps(f, sort_keys=True): f for f in findings}.values())
    return _entry("entity-registry", unique, rule,
                  evidence={"companions": sorted(inputs.get("companions") or {}),
                            "figures": sorted(inputs.get("figures") or {}), "limits": inputs.get("limits") or []})


# ---------------------------------------------------------------- symbol clash

_INDEX_RE = re.compile(r"(?<![A-Za-z\\])([a-z])\s*=\s*[01]\s*,\s*\\[lc]?dots\s*,\s*([A-Z])(?![A-Za-z])")
_DECORATED = r"\\(?:mathbf|boldsymbol|mathcal|bm)\s*\{\s*%s\s*\}"
_STRONG_DEF_RE = re.compile(
    r"\$([^$]{1,40})\$\s*,?\s*(?:denotes|represents|stands for|is defined as)\s+([^.;:$]+)")


def check_symbol_clash(segs, inputs: dict) -> dict:
    rule = ("inside the methods, an index letter or its bound also names a quantity, or one symbol is defined twice "
            "with meanings that share no word")
    methods = "\n".join(text for section, text in segs if section in paper_coherence.METHODS_SECTIONS)
    if not methods.strip():
        return _entry("symbol-clash", [], rule, reason="METHODS_SECTION_ABSENT")
    findings = []
    bounds = dict.fromkeys(letter for pair in _INDEX_RE.findall(methods) for letter in pair)
    for letter in bounds:
        if letter == "N":  # \mathcal{N} is the normal distribution
            continue
        match = re.search(_DECORATED % letter, methods)
        if not match or re.search(re.escape(match.group(0)) + r"\s*=\s*\\\{\s*[01]\s*,", methods):
            continue  # unused, or the index set itself: \mathcal{K}=\{1,...,K\}
        if "mathcal" in match.group(0) and re.search(
                rf"(?<![A-Za-z\\{{]){letter.lower()}\s*\\in\s*" + re.escape(match.group(0)), methods):
            continue  # the index runs over it: k\in\mathcal{K}
        findings.append({"symbols": [letter, match.group(0)],
                         "text": "an index (or its bound) and a quantity share one letter"})
    table: dict = {}
    for match in _STRONG_DEF_RE.finditer(re.sub(r"\s+", " ", paper_coherence._prose(methods))):
        symbol = re.sub(r"\s+", "", match.group(1))
        words = paper_coherence._meaning_words(match.group(2))
        if not words:
            continue
        first = table.setdefault(symbol, words)
        if not {w[:5] for w in first} & {w[:5] for w in words}:
            findings.append({"symbols": [symbol], "meanings": [" ".join(first), " ".join(words)],
                             "text": paper_coherence._excerpt(match.group(0))})
    return _entry("symbol-clash", findings, rule, evidence={"indexes": list(bounds)})


# ------------------------------------------------------------------ assembling

_FUNCTIONS = {"cited-source-overlap": check_cited_source_overlap, "data-facts": check_data_facts,
              "entity-registry": check_entity_registry, "symbol-clash": check_symbol_clash}


def run(main_tex: bytes, inputs: dict) -> list[dict]:
    """One entry per `CONSISTENCY_CHECKS` member, in that order. A check that
    raises on unusual bytes reads `unmeasured` (`CHECK_FAILED`) and never
    aborts the `verify` report it rides on."""
    entries = []
    for check in CONSISTENCY_CHECKS:
        try:
            entries.append(_FUNCTIONS[check](paper_coherence.segments(main_tex), inputs))
        except Exception as exc:  # noqa: BLE001 -- reported, never raised
            entries.append(_entry(check, [], f"the check could not run ({type(exc).__name__}: {exc})"[:300],
                                  reason="CHECK_FAILED"))
    return entries


def _json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


_GRAPHICS_RE = re.compile(r"\\includegraphics\*?\s*(?:\[[^\]]*\]\s*)?\{([^}]*)\}")


def _figure_texts(paper_dir: Path) -> tuple[dict, list[str]]:
    """The text of every PDF in `Figures/` that `main.tex` prints; a file left
    behind by an earlier version is not part of the paper."""
    try:
        tex = (paper_dir / "main.tex").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}, []
    printed = {Path(name.strip()).name.removesuffix(".pdf")
               for name in _GRAPHICS_RE.findall(re.sub(r"(?<!\\)%.*", "", tex))}
    folder = paper_dir / "Figures"
    pdfs = [pdf for pdf in sorted(folder.glob("*.pdf")) if pdf.stem in printed] if folder.is_dir() else []
    texts = {f"Figures/{pdf.name}": paper_latex.pdf_text(pdf) for pdf in pdfs}
    limits = [f"{name}: its text was not read (is pdftotext installed?)" for name, text in texts.items() if text is None]
    return {name: text for name, text in texts.items() if text is not None}, limits


def gather(paper_dir: Path, *, figures: bool = True) -> dict:
    """Every disk read the checks need, from the workspace holding
    `paper_dir`: the declared entities, the ingested sources, the sidecar's
    titles, the measured data facts, the supplement and the figures' text.
    Anything absent or unreadable is left out, never an error."""
    paper_dir = Path(paper_dir).resolve()
    root = paper_dir.parent
    entities = _json(paper_dir / "couplings.json").get("entities")
    entities = entities if isinstance(entities, dict) else {}
    sources, limits = {}, []
    try:
        ingested = paper_guidance.ingested_papers(root / "guidance")
    except OSError as exc:
        ingested, limits = {}, [f"guidance/ was not read ({type(exc).__name__})"]
    for papers in ingested.values():
        for paper in papers:
            try:
                text = Path(paper["markdown"]).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            sources.setdefault(paper["folder"], text)
    records = _json(paper_dir / ".paper-writing" / "references.json")
    records = records.get("references") if isinstance(records.get("references"), dict) else records
    inputs = {
        "entities": entities, "sources": sources,
        "titles": {k: v.get("title") for k, v in records.items() if isinstance(v, dict)},
        "facts": {}, "companions": {}, "figures": {}, "limits": limits,
    }
    for entity in _entities(inputs, "datasets"):
        slug = entity.get("slug")
        if isinstance(slug, str) and re.fullmatch(r"[a-z0-9-]+", slug):
            facts = _json(root / "datasets" / slug / "data-facts.json")
            if facts:
                inputs["facts"][slug] = facts
    if figures:
        supplement = paper_dir / "supplementary"
        for path in sorted(supplement.rglob("*.tex")) if supplement.is_dir() else []:
            inputs["companions"][path.relative_to(paper_dir).as_posix()] = re.sub(
                r"(?<!\\)%.*", "", path.read_text(encoding="utf-8", errors="replace"))
        inputs["figures"], unread = _figure_texts(paper_dir)
        limits += unread
    return inputs

"""paper_coherence: deterministic, advisory coherence checks over `main.tex`
(issues #180 and #183), reported by `verify` under its own `coherence` key.

Every function is pure over bytes and the already-read declaration record:
this module imports only `re`, opens nothing and writes nothing, the same
lock `paper_verify.py` is held to (`tests/test_paper_coherence.py` applies it
here too). It reports; it never repairs.

**Severity.** Every check is a warning: its verdict is `pass`, `warn` or
`unmeasured`, it never enters `verify`'s `holds`/`fails`/`unmeasured` counts
and never changes `clean`, so a paper that verified clean before still does.
Each heuristic below is lexical and can be wrong; a finding is a prompt to
reread the sentence, never a verdict on the science.

Checks, in report order (`COHERENCE_CHECKS`):

- `caption-results` (#180): a caption carries a result value. Flagged: a
  number with `\\pm` or `±`; a p-value (`p < 0.05`); a number or percentage
  within four words after a metric word (accuracy, AUC, F1, error, RMSE,
  improvement, reduction, ...); a percentage followed by a comparative
  (`12% higher`) or preceded by `by` (`by 12%`). A bare number or percentage
  that decodes the key (`dropout 50%`, `k = 5`, `$\\lambda = 0.1$`) is not
  flagged.
- `caption-interpretation` (#180): a caption uses an interpretive verb
  (shows, indicates, reveals, demonstrates, suggests, confirms, proves,
  outperforms, ...). `shown` and `illustrates` describe and are not flagged.
- `caption-duplicates` (#180): a caption sentence of at least
  `DUPLICATE_N` words repeats the body: at least `DUPLICATE_SHARE` of its
  word `DUPLICATE_N`-grams (lowercased word tokens) also occur in the body
  prose outside captions.
- `caption-identifiers` (#180): a caption carries an identifier-like token:
  a word mixing letters and digits (`K1`, `S8`, `r0h0`, `subject-v300`).
  Not flagged: panel letters, pure numbers, a number with a unit (`5ms`,
  `10Hz`), ordinals, compounds of a number and a word (`32-channel`),
  common technical names (`F1`, `L1`, `L2`, `R2`, `2D`, `3D`), and anything
  inside `\\ref`, `\\label`, `\\cite` or `\\eqref`. Product names such
  as `XYZ1234` are flagged too: advisory, for the author to keep or move.
- `overclaiming` (#183): an abstract or introduction sentence uses an
  overclaiming word (solves, proves, guarantees, always, outperforms all,
  eliminates, perfectly, ...).
- `claims-findings` (#183): an abstract or introduction sentence asserts a
  number or a comparison (outperforms, improves, higher, reduces, ...) and
  no results sentence shares a quoted number with it or at least
  `CLAIM_SHARED_TERMS` of its key terms (lowercased words of four letters or
  more, minus stopwords and the comparison words themselves). Pointers
  (`Section 3`, `Table 2`) and enumerations (`(1)`) are not numbers.
  `unmeasured`, `CLAIM_SECTIONS_ABSENT` or `RESULTS_SECTION_ABSENT`.
- `not-performed` (#183): a sentence reports excluded or not-performed work
  ("we did not", "was not performed", "excluded", "left out", "beyond the
  scope", ...). The limitations section, whose job that is, is exempt.
- `symbol-redefinition` (#183): a symbol table is read from the methods
  section (`$x$ denotes ...`, `where $x$ is ...`, `$x$ represents ...`), and
  a sentence in another section defining the same symbol with a meaning
  that shares less than half of its content words is flagged.
  `unmeasured`, `METHODS_SECTION_ABSENT` or `NO_SYMBOL_DEFINED`.
- `naming-consistency` (#183): the declared contribution names
  (`couplings.json` `facts.contributions`) and property/chain words
  (`chain.links[].word`) are compared with every same-length run of words in
  the prose; a run whose crude stems match a declared name but whose text
  differs (`Adaptive-Caching`, `Bounded Retries`, or `adaptive caching` for
  the title-cased `Adaptive Caching`) is flagged; the first letter alone and
  lowercasing a sentence-cased name are not. Abbreviations are not matched.
  `unmeasured`, `NO_DECLARED_NAMES`, when none are declared.
- `iteration-history`: the paper describes only the final, approved
  experiments, models and results. A sentence in any section, the limitations
  and conclusions included, that narrates the iteration behind them is
  flagged: rounds or attempts (`after several rounds`, `round 2`,
  `first attempt`), pilot or preliminary runs, a proof of concept, or what
  was tried first (`we initially tried`). An algorithm's own iterations
  (`500 iterations per fold`) are not.
- `workflow-identifiers`: the manuscript names no papersmith workflow
  identifier. A sentence of any section, captions included, that carries a
  hypothesis, pillar or experiment code (`H11`, `P2`, `E14`), a binding marker
  (`[exp:E3]`), a gate name (`G-EXP-POC`) or a workflow revision tag
  (`protocol v05`) is flagged: the reader does not know the workflow, so the
  sentence names what the identifier stands for. Math, comments and the
  arguments of references, citations, links and file inclusions are not read.
  The patterns restate `paper_identifiers.PATTERNS` and `DROPS`
  (`tests/test_paper_workflow_identifiers.py` holds them equal), because this
  module imports only `re`.
- `plan-language`: the hypotheses and the decision rules stay in the
  workspace. Flagged: a sentence of any section that prints the word
  hypothesis and cites no source, and a sentence of the abstract, the results,
  the limitations or the conclusions that reports a rule, a criterion or a
  result as not met or not established. `unmeasured`,
  `LINE_REPORTS_HYPOTHESES`, on the lines whose guidelines ask for them. The
  patterns restate `paper_verdicts`.
- `method-name`: the proposal keeps one identity from its definition onward.
  The name is the full name and acronym the introduction (or abstract) gives
  in its first presentation sentence (`This work introduces <full name>
  (<ACRONYM>)`). Flagged: the materials-and-methods section has no `<full
  name> (<ACRONYM>)` definition; the results-and-discussion or the
  conclusions section never uses the acronym; no table or float caption of
  the results uses it; the full name written out again after the methods
  define it; `the <head noun>` (the full name's last word, `the hybrid`)
  used in the methods after the definition, the experimental setup, the
  results, the limitations or the conclusions, unless the next word continues
  a declared contribution name. `unmeasured`, `NO_PROPOSAL_NAME`, when the
  introduction names no proposal; `METHODS_SECTION_ABSENT` without a methods
  section. The write-time twin is `DRAFT_METHOD_NAME_INCONSISTENT`
  (`paper_method_name`).
- `future-work-uncited`: in the conclusions (a section titled with
  `conclusion` or `future`), a sentence that proposes future work (`future
  work`, `could be extended`, `we plan to`, `a promising direction`, ...)
  without a `\\cite` in that sentence: every direction for overcoming a
  stated limitation carries a reference that supports it.

**Study checks** (S7, decision D9; `run_study`, reported under `verify`'s
own `study` key, apart from this roster): only for a workspace with a study
protocol, the caller handing in the disk read of
`skills/_core/empirical/analysis_log.manuscript_inputs`. `primary-outcome-switch`
is the one hard check here: the primary outcome the `outcomes` fact names
(`primary: O1`) must be the locked protocol's, a difference from the first
approval passing only through an amendment of the lock. Three warnings
follow it: `exploratory-as-confirmatory` (a results sentence cites an
outcome, `(Outcome O2)`, that only exploratory analysis-log entries support
and does not say so), `outcome-not-in-protocol` (the log analysed an
outcome the locked protocol does not name) and `protocol-outcome-not-analysed`
(a protocol outcome has no confirmatory log entry).

Sections are found two ways: a block marker `<section>.<block>` names its
section; elsewhere `\\begin{abstract}` and each `\\section{...}` title
(classified by keyword) set it.
"""
from __future__ import annotations

import re

COHERENCE_CHECKS: tuple[str, ...] = (
    "caption-results",
    "caption-interpretation",
    "caption-duplicates",
    "caption-identifiers",
    "overclaiming",
    "claims-findings",
    "not-performed",
    "symbol-redefinition",
    "naming-consistency",
    "iteration-history",
    "workflow-identifiers",
    "plan-language",
    "method-name",
    "future-work-uncited",
)
COHERENCE_VERDICTS: tuple[str, ...] = ("pass", "warn", "unmeasured")
COHERENCE_UNMEASURED_REASONS: tuple[str, ...] = (
    "NO_CAPTION",
    "CLAIM_SECTIONS_ABSENT",
    "RESULTS_SECTION_ABSENT",
    "METHODS_SECTION_ABSENT",
    "NO_SYMBOL_DEFINED",
    "NO_DECLARED_NAMES",
    "NO_PROPOSAL_NAME",
    "LINE_REPORTS_HYPOTHESES",
    "CHECK_FAILED",
)
SEVERITY = "warning"

DUPLICATE_N = 5
DUPLICATE_SHARE = 0.5
CLAIM_SHARED_TERMS = 2
_METRIC_WINDOW = 4
_EXCERPT = 240

CLAIM_SECTIONS = ("abstract", "introduction")
RESULTS_SECTIONS = ("results-and-discussion",)
METHODS_SECTIONS = ("materials-and-methods",)
NOT_PERFORMED_EXEMPT = ("limitations",)
FUTURE_WORK_SECTIONS = ("conclusions",)

# --------------------------------------------------------------------------
# Manuscript reading
# --------------------------------------------------------------------------

_MARKER_RE = re.compile(r"^%% paper-writing block ([\w.-]+) (begin|end)\b.*$")
_SECTION_RE = re.compile(r"\\section\*?\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}")
_COMMENT_RE = re.compile(r"(?<!\\)%.*$")
_SECTION_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("abstract", "abstract"),
    ("introduction", "introduction"),
    ("related", "related-work"),
    ("limitation", "limitations"),
    ("conclusion", "conclusions"),
    ("future", "conclusions"),
    ("result", "results-and-discussion"),
    ("discussion", "results-and-discussion"),
    ("evaluation", "results-and-discussion"),
    ("finding", "results-and-discussion"),
    ("experiment", "experimental-setup"),
    ("setup", "experimental-setup"),
    ("set-up", "experimental-setup"),
    ("method", "materials-and-methods"),
    ("material", "materials-and-methods"),
    ("approach", "materials-and-methods"),
    ("model", "materials-and-methods"),
    ("acknowledg", "back-matter"),
    ("appendi", "back-matter"),
)


def _classify_title(title: str) -> str:
    lowered = title.lower()
    for keyword, section in _SECTION_KEYWORDS:
        if keyword in lowered:
            return section
    return "other"


def _document_body(text: str) -> str:
    begin = text.find("\\begin{document}")
    end = text.find("\\end{document}")
    if begin != -1:
        text = text[begin + len("\\begin{document}"):end if end > begin else None]
    return text


def segments(main_tex: bytes) -> list[tuple[str, str]]:
    """`[(section, text)]` in document order, comments and markers removed.
    A block marker `<section>.<id>` sets the section for its body; outside
    any qualified block, `\\begin{abstract}` and `\\section{...}` set it."""
    text = _document_body(main_tex.decode("utf-8", errors="replace"))
    out: list[tuple[str, list[str]]] = []
    heading = "other"
    block_section: str | None = None

    def emit(section: str, line: str) -> None:
        if out and out[-1][0] == section:
            out[-1][1].append(line)
        else:
            out.append((section, [line]))

    for raw in text.split("\n"):
        marker = _MARKER_RE.match(raw)
        if marker:
            block_id, edge = marker.groups()
            if edge == "begin":
                block_section = block_id.split(".", 1)[0] if "." in block_id else None
            else:
                block_section = None
            continue
        line = _COMMENT_RE.sub("", raw)
        if "\\begin{abstract}" in line:
            heading = "abstract"
            line = line.replace("\\begin{abstract}", " ")
        if "\\end{abstract}" in line:
            emit(block_section or heading, line.replace("\\end{abstract}", " "))
            heading = "other"
            continue
        match = _SECTION_RE.search(line)
        if match:
            heading = _classify_title(match.group(1))
            line = line[:match.start()] + line[match.end():]
        emit(block_section or heading, line)
    return [(section, "\n".join(lines)) for section, lines in out]


def _balanced(text: str, start: int) -> int:
    """Index just past the `}` matching the `{` at `start`, or -1."""
    depth = 0
    i = start
    while i < len(text):
        char = text[i]
        if char == "\\":
            i += 2
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return -1


_CAPTION_OPEN_RE = re.compile(r"\\caption\*?\s*(?:\[[^\]]*\]\s*)?\{")


def captions(text: str) -> list[tuple[int, int, str]]:
    """`[(start, end, inner)]` for every `\\caption{...}` in `text`."""
    found = []
    for match in _CAPTION_OPEN_RE.finditer(text):
        end = _balanced(text, match.end() - 1)
        if end == -1:
            continue
        found.append((match.start(), end, text[match.end():end - 1]))
    return found


_REF_RE = re.compile(r"\\(?:ref|eqref|autoref|cref|Cref|label|cite[a-z]*)\*?\s*(?:\[[^\]]*\]\s*)*\{[^}]*\}")
_CMD_ARG_KEEP_RE = re.compile(r"\\(?:textbf|textit|emph|text|mathrm|mathbf|underline|textsc)\s*\{([^{}]*)\}")
_CMD_RE = re.compile(r"\\[A-Za-z@]+\*?")
_ENV_DROP_RE = re.compile(
    r"\\begin\{(figure|table|tabular|tabularx|equation|align|gather|multline|eqnarray|tikzpicture)\*?\}"
    r".*?\\end\{\1\*?\}", re.S)


def _plain(text: str, *, keep_math: bool = True) -> str:
    """LaTeX to readable prose: refs and citations dropped, formatting
    commands unwrapped, other commands removed, `~` to a space."""
    text = _REF_RE.sub(" ", text)
    for _ in range(3):
        text = _CMD_ARG_KEEP_RE.sub(r"\1", text)
    if not keep_math:
        text = re.sub(r"\$[^$]*\$", " ", text)
    text = text.replace("\\%", "%").replace("~", " ").replace("\\pm", " ± ")
    text = _CMD_RE.sub(" ", text)
    text = text.replace("{", " ").replace("}", " ").replace("$", " ")
    return re.sub(r"\s+", " ", text).strip()


_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\\$])")


def sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENTENCE_SPLIT_RE.split(text) if s.strip()]


def _prose(text: str) -> str:
    """Section text without floats or display math, captions included in
    neither: what a reader reads as running prose."""
    return _ENV_DROP_RE.sub(" ", text)


def _excerpt(sentence: str) -> str:
    return sentence if len(sentence) <= _EXCERPT else sentence[:_EXCERPT - 3] + "..."


def _section_sentences(segs, wanted=None, *, keep_math: bool = False) -> list[tuple[str, str]]:
    out = []
    for section, text in segs:
        if wanted is not None and section not in wanted:
            continue
        for sentence in sentences(_plain(_prose(text), keep_math=keep_math)):
            out.append((section, sentence))
    return out


def _result(check: str, verdict: str, findings: list, *, evidence: dict | None = None,
            reason: str | None = None, rule: str) -> dict:
    if verdict not in COHERENCE_VERDICTS:
        raise AssertionError(f"{verdict!r} is not one of {COHERENCE_VERDICTS}")
    if (verdict == "unmeasured") != (reason is not None):
        raise AssertionError("unmeasured_reason is set exactly when the verdict is unmeasured")
    if reason is not None and reason not in COHERENCE_UNMEASURED_REASONS:
        raise AssertionError(f"{reason!r} is not a declared coherence reason")
    return {
        "check": check, "classification": "mechanical", "severity": SEVERITY,
        "verdict": verdict, "findings": findings, "evidence": evidence or {},
        "rule": rule, "unmeasured_reason": reason,
    }


def _verdict(findings: list) -> str:
    return "warn" if findings else "pass"


# --------------------------------------------------------------------------
# #180: captions
# --------------------------------------------------------------------------

_METRIC_WORDS = (
    "accuracy", "auc", "auroc", "f1", "error", "errors", "rmse", "mae", "mse", "precision",
    "recall", "score", "scores", "improvement", "improves", "improved", "gain", "gains",
    "reduction", "reduces", "reduced", "increase", "increases", "increased", "decrease",
    "decreases", "decreased", "correlation", "speedup", "speed-up", "kappa", "bleu", "loss",
)
_NUMBER = r"[-+]?\d+(?:\.\d+)?"
_PM_RE = re.compile(_NUMBER + r"\s*±\s*" + _NUMBER)
_PVALUE_RE = re.compile(r"\bp\s*[<>=≤]\s*0?\.\d+")
_PERCENT_COMPARATIVE_RE = re.compile(
    r"(?:\bby\s+" + _NUMBER + r"\s*%|" + _NUMBER
    + r"\s*%\s+(?:higher|lower|more|less|better|worse|faster|slower|fewer|greater|smaller|larger))",
    re.I)
_WORD_OR_NUMBER_RE = re.compile(r"[A-Za-z][A-Za-z0-9-]*|" + _NUMBER + r"\s*%?")


def _metric_values(text: str) -> list[str]:
    tokens = [m.group(0).strip() for m in _WORD_OR_NUMBER_RE.finditer(text)]
    hits = []
    for i, token in enumerate(tokens):
        if token.lower() not in _METRIC_WORDS:
            continue
        for follower in tokens[i + 1:i + 1 + _METRIC_WINDOW]:
            if re.fullmatch(_NUMBER + r"\s*%?", follower):
                hits.append(f"{token} ... {follower}")
                break
    return hits


def result_values(caption: str) -> list[str]:
    """The result values a caption carries (`caption-results`' rule)."""
    plain = _plain(caption)
    hits = [m.group(0) for m in _PM_RE.finditer(plain)]
    hits += [m.group(0) for m in _PVALUE_RE.finditer(plain)]
    hits += [m.group(0) for m in _PERCENT_COMPARATIVE_RE.finditer(plain)]
    hits += _metric_values(plain)
    return hits


_INTERPRETIVE_RE = re.compile(
    r"\b(shows?|showed|showing|indicates?|indicated|indicating|reveals?|revealed|revealing|"
    r"demonstrates?|demonstrated|demonstrating|suggests?|suggested|suggesting|confirms?|"
    r"confirmed|confirming|proves?|proved|outperforms?|outperformed)\b", re.I)


def interpretive_verbs(caption: str) -> list[str]:
    return [m.group(0) for m in _INTERPRETIVE_RE.finditer(_plain(caption))]


_TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*")
_UNIT_RE = re.compile(
    r"\d+(?:\.\d+)?(?:ms|s|hz|khz|mhz|ghz|mm|cm|m|km|kg|g|mg|ml|nm|um|px|db|k|v|mv|w|kw|kb|mb|gb|tb|h|"
    r"min|d|x|bit|bits|fps)", re.I)
_ORDINAL_RE = re.compile(r"\d+(?:st|nd|rd|th)", re.I)
_TECHNICAL_TOKENS = frozenset({"f1", "l1", "l2", "r2", "1d", "2d", "3d", "4d", "co2", "h2o", "mp3", "mp4",
                               "utf-8", "sha256", "int8", "fp16", "fp32", "float32", "float64",
                               "int32", "int64", "x86", "arm64", "covid-19", "sars-cov-2"})


def identifiers(caption: str) -> list[str]:
    """Identifier-like tokens (`caption-identifiers`' rule)."""
    text = _REF_RE.sub(" ", caption)
    text = re.sub(r"\\[A-Za-z@]+\*?", " ", text)
    found = []
    for match in _TOKEN_RE.finditer(text):
        token = match.group(0)
        if not (re.search(r"[A-Za-z]", token) and re.search(r"\d", token)):
            continue
        if token.lower() in _TECHNICAL_TOKENS or _UNIT_RE.fullmatch(token) or _ORDINAL_RE.fullmatch(token):
            continue
        parts = re.split(r"[-_]", token)
        if all(part.isdigit() or part.isalpha() for part in parts):
            continue  # a compound such as `32-channel` or `3-layer`, never a code
        found.append(token)
    return found


_NGRAM_WORD_RE = re.compile(r"[a-z0-9]+")


def _ngrams(text: str, n: int) -> set:
    words = _NGRAM_WORD_RE.findall(text.lower())
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def check_captions(segs) -> list[dict]:
    """The four caption checks, in `COHERENCE_CHECKS` order."""
    found = []
    body_parts = []
    for section, text in segs:
        last = 0
        for start, end, inner in captions(text):
            found.append((section, inner))
            body_parts.append(text[last:start])
            last = end
        body_parts.append(text[last:])
    rules = {
        "caption-results": "a number with ±, a p-value, a number within four words after a metric "
                           "word, or a comparative percentage",
        "caption-interpretation": "an interpretive verb (shows, indicates, reveals, demonstrates, "
                                  "suggests, confirms, proves, outperforms)",
        "caption-duplicates": f"at least {int(DUPLICATE_SHARE * 100)}% of a caption sentence's word "
                              f"{DUPLICATE_N}-grams occur in the body",
        "caption-identifiers": "a token mixing letters and digits, units, ordinals and common "
                               "technical names excepted",
    }
    if not found:
        return [_result(check, "unmeasured", [], reason="NO_CAPTION", rule=rules[check])
                for check in ("caption-results", "caption-interpretation",
                              "caption-duplicates", "caption-identifiers")]
    body = _plain(_prose("\n".join(body_parts)))
    body_grams = _ngrams(body, DUPLICATE_N)
    results, verbs, duplicates, ids = [], [], [], []
    for section, inner in found:
        caption_text = _excerpt(_plain(inner))
        values = result_values(inner)
        if values:
            results.append({"section": section, "caption": caption_text, "values": values})
        hits = interpretive_verbs(inner)
        if hits:
            verbs.append({"section": section, "caption": caption_text, "verbs": hits})
        for sentence in sentences(_plain(inner)):
            grams = _ngrams(sentence, DUPLICATE_N)
            if not grams:
                continue
            share = len(grams & body_grams) / len(grams)
            if share >= DUPLICATE_SHARE:
                duplicates.append({"section": section, "sentence": _excerpt(sentence),
                                   "overlap": round(share, 2)})
        tokens = identifiers(inner)
        if tokens:
            ids.append({"section": section, "caption": caption_text, "tokens": tokens})
    evidence = {"captions": len(found)}
    return [
        _result("caption-results", _verdict(results), results, evidence=evidence,
                rule=rules["caption-results"]),
        _result("caption-interpretation", _verdict(verbs), verbs, evidence=evidence,
                rule=rules["caption-interpretation"]),
        _result("caption-duplicates", _verdict(duplicates), duplicates,
                evidence={**evidence, "n": DUPLICATE_N, "share": DUPLICATE_SHARE},
                rule=rules["caption-duplicates"]),
        _result("caption-identifiers", _verdict(ids), ids, evidence=evidence,
                rule=rules["caption-identifiers"]),
    ]


# --------------------------------------------------------------------------
# #183: claims, not-performed work, symbols, names
# --------------------------------------------------------------------------

_OVERCLAIM_RE = re.compile(
    r"\b(solves?|solved|proves?|proved|proven|guarantees?|guaranteed|always|never fails|"
    r"outperforms? (?:all|every|any)|eliminates?|eliminated|perfectly|definitively|undoubtedly|"
    r"conclusively|unequivocally|completely solves?)\b", re.I)


def check_overclaiming(segs) -> dict:
    rule = "an overclaiming word in the abstract or introduction (solves, proves, guarantees, " \
           "always, outperforms all, eliminates, perfectly, ...)"
    claims = _section_sentences(segs, CLAIM_SECTIONS)
    if not claims:
        return _result("overclaiming", "unmeasured", [], reason="CLAIM_SECTIONS_ABSENT", rule=rule)
    findings = []
    for section, sentence in claims:
        words = [m.group(0) for m in _OVERCLAIM_RE.finditer(sentence)]
        if words:
            findings.append({"section": section, "sentence": _excerpt(sentence), "words": words})
    return _result("overclaiming", _verdict(findings), findings,
                   evidence={"sentences": len(claims)}, rule=rule)


_COMPARATIVE_WORDS = frozenset({
    "outperform", "outperforms", "outperformed", "improve", "improves", "improved", "improvement",
    "better", "higher", "lower", "faster", "slower", "reduce", "reduces", "reduced", "reduction",
    "increase", "increases", "increased", "exceed", "exceeds", "exceeded", "surpass", "surpasses",
    "surpassed", "beats", "superior", "fewer", "smaller", "larger", "greater",
})
_STOPWORDS = frozenset({
    "this", "that", "these", "those", "with", "from", "into", "than", "then", "when", "which",
    "while", "their", "there", "where", "were", "been", "being", "have", "has", "had", "does",
    "also", "both", "each", "more", "most", "less", "such", "only", "over", "under", "between",
    "across", "about", "after", "before", "other", "same", "show", "shows", "showed", "paper",
    "work", "study", "approach", "method", "methods", "propose", "proposed", "results", "result",
    "find", "found", "here", "they", "them", "what", "will", "would", "could", "should", "using",
    "used", "uses", "data", "time", "well", "very", "much", "many", "even", "within", "without",
    "through", "baseline", "baselines", "compared", "against", "while",
})
_NUMBER_IN_TEXT_RE = re.compile(r"\d+(?:\.\d+)?")
_KEYWORD_RE = re.compile(r"[a-z][a-z-]{3,}")


def _key_terms(sentence: str) -> set:
    return {w for w in _KEYWORD_RE.findall(sentence.lower())
            if w not in _STOPWORDS and w not in _COMPARATIVE_WORDS}


_POINTER_RE = re.compile(
    r"\b(?:Sections?|Sec\.|Figures?|Figs?\.|Tables?|Tab\.|Equations?|Eqs?\.|Appendix|Chapter|"
    r"Algorithm|Hypothesis|Hypotheses|H)\s*\d+(?:\.\d+)*|\(\d+\)")


def _quoted_numbers(sentence: str) -> set:
    """Numbers a sentence asserts: pointers (`Section 3`, `Table 2`) and
    enumerations (`(1)`) are not quantities."""
    return set(_NUMBER_IN_TEXT_RE.findall(_POINTER_RE.sub(" ", sentence)))


def _is_claim(sentence: str) -> bool:
    words = set(re.findall(r"[a-z]+", sentence.lower()))
    return bool(_quoted_numbers(sentence)) or bool(words & _COMPARATIVE_WORDS)


def check_claims_findings(segs) -> dict:
    rule = (f"an abstract or introduction sentence with a number or a comparison maps to a results "
            f"sentence sharing a quoted number or at least {CLAIM_SHARED_TERMS} key terms")
    claim_sentences = _section_sentences(segs, CLAIM_SECTIONS)
    if not claim_sentences:
        return _result("claims-findings", "unmeasured", [], reason="CLAIM_SECTIONS_ABSENT", rule=rule)
    claims = [(s, t) for s, t in claim_sentences if _is_claim(t)]
    results = [t for _, t in _section_sentences(segs, RESULTS_SECTIONS)]
    if not results:
        return _result("claims-findings", "unmeasured", [], reason="RESULTS_SECTION_ABSENT", rule=rule)
    result_terms = [(_key_terms(t), _quoted_numbers(t)) for t in results]
    findings = []
    for section, sentence in claims:
        terms = _key_terms(sentence)
        numbers = _quoted_numbers(sentence)
        need = min(CLAIM_SHARED_TERMS, len(terms)) or 1
        mapped = any((numbers & r_numbers) or len(terms & r_terms) >= need
                     for r_terms, r_numbers in result_terms)
        if not mapped:
            findings.append({"section": section, "sentence": _excerpt(sentence),
                             "key_terms": sorted(terms)})
    return _result("claims-findings", _verdict(findings), findings,
                   evidence={"claims": len(claims), "result_sentences": len(results)}, rule=rule)


_NOT_PERFORMED_RE = re.compile(
    r"\b(we (?:did|do) not|(?:was|were|is|are|has|have) not (?:been )?"
    r"(?:performed|conducted|evaluated|run|tested|explored|considered|included|assessed|analy[sz]ed)|"
    r"excluded|left out|omitted|beyond the scope|outside the scope|out of scope|not addressed)\b",
    re.I)


def check_not_performed(segs) -> dict:
    rule = ("a sentence about excluded or not-performed work (we did not, was not performed, "
            "excluded, left out, beyond the scope, ...); the limitations section is exempt")
    findings = []
    for section, sentence in _section_sentences(segs):
        if section in NOT_PERFORMED_EXEMPT:
            continue
        phrases = [m.group(0) for m in _NOT_PERFORMED_RE.finditer(sentence)]
        if phrases:
            findings.append({"section": section, "sentence": _excerpt(sentence), "phrases": phrases})
    return _result("not-performed", _verdict(findings), findings,
                   evidence={"exempt_sections": list(NOT_PERFORMED_EXEMPT)}, rule=rule)


# The paper reports the final, approved experiments only: the rounds,
# pilots and proofs of concept that led to them stay in the workspace.
_ITERATION_RE = re.compile(
    r"\b((?:after|across|over|through) (?:several|multiple|successive|many|repeated|a few) "
    r"(?:rounds|iterations|attempts|trials|versions)|"
    r"(?:first|second|third|earlier|previous|initial|prior|intermediate|preliminary) "
    r"(?:rounds?|attempts?|iterations? of (?:the|our) (?:model|method|experiments?|design))|"
    r"(?:round|iteration) \d+|"
    r"pilot (?:studies|study|runs?|experiments?|tests?|trials?)|"
    r"preliminary (?:runs?|experiments?|tests?|trials?|versions?)|"
    r"we (?:initially|first|originally) (?:tried|attempted|tested|used|ran|trained|considered)|"
    r"proofs? of concept|proof-of-concept|PoC)\b",
    re.I)


def check_iteration_history(segs) -> dict:
    rule = ("a sentence about the iteration that led to the final experiments (rounds, attempts, "
            "pilot or preliminary runs, a proof of concept, what was tried first); the paper "
            "describes only the final, approved experiments, models and results")
    findings = []
    for section, sentence in _section_sentences(segs):
        phrases = [m.group(0) for m in _ITERATION_RE.finditer(sentence)]
        if phrases:
            findings.append({"section": section, "sentence": _excerpt(sentence), "phrases": phrases})
    return _result("iteration-history", _verdict(findings), findings, rule=rule)


#: Restated from `paper_identifiers` (this module imports only `re`).
WORKFLOW_IDENTIFIER_PATTERNS: tuple[str, ...] = (
    r"(?<![A-Za-z0-9\\-])(?:H|P|E)\d{1,3}[a-z]?(?![A-Za-z0-9])",
    r"\[(?:exp|tests|claims|out-of-scope):[^\]\n]*\]",
    r"(?<![A-Za-z0-9])G-[A-Z][A-Z-]+",
    r"(?i:\b(?:proposal|protocol|revision))\s+[rv]\d{2,3}\b",
)
WORKFLOW_NON_PROSE: tuple[str, ...] = (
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
_WORKFLOW_RES = tuple(re.compile(p) for p in WORKFLOW_IDENTIFIER_PATTERNS)
_WORKFLOW_DROP_RES = tuple(re.compile(p) for p in WORKFLOW_NON_PROSE)


def workflow_identifier_hits(text: str) -> list[tuple[str, str]]:
    """`[(token, sentence)]` for each workflow identifier in the prose of
    `text`, math, comments and reference arguments blanked first."""
    for pattern in _WORKFLOW_DROP_RES:
        text = pattern.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)
    hits = []
    for sentence in sentences(text):
        last_end = -1
        for m in sorted((m for p in _WORKFLOW_RES for m in p.finditer(sentence)),
                        key=lambda m: (m.start(), -(m.end() - m.start()))):
            if m.start() < last_end:
                continue
            last_end = m.end()
            hits.append((m.group(0), sentence))
    return hits


def check_workflow_identifiers(segs) -> dict:
    rule = ("a sentence that names a papersmith workflow identifier (a hypothesis, pillar or experiment "
            "code such as H11, a binding marker, a gate name, a workflow revision tag); the reader does "
            "not know the workflow, so the sentence names what the identifier stands for")
    findings = []
    for section, text in segs:
        for token, sentence in workflow_identifier_hits(text):
            findings.append({"section": section, "token": token, "sentence": _excerpt(_plain(sentence))})
    return _result("workflow-identifiers", _verdict(findings), findings, rule=rule)


#: Restated from `paper_verdicts` (this module imports only `re`).
PLAN_WORD_PATTERN = r"(?i)\bhypothes(?:[ie]s|i[sz](?:e[sd]?|ing))\b"
PLAN_UNMET_PATTERN = (
    r"(?i)\b(?:(?:rule|criterion|condition|threshold|target|expectation|requirement)s?\b[^,;:]{0,60}?"
    r"\b(?:(?:is|are|was|were) (?:not|never) (?:met|satisfied|fulfilled|reached|passed)|(?:is|are|was|were) unmet|"
    r"(?:did|does|do) not hold)"
    r"|(?:(?:did|does|do|could) not|failed to) (?:meet|satisfy|fulfil|fulfill|reach|pass) (?:the|its|their|this|that)\b"
    r"(?! (?:inclusion|exclusion|eligibility))[^,;:]{0,40}?\b(?:rule|criterion|criteria|condition|threshold|target|"
    r"expectation|requirement)s?"
    r"|(?:is|are|was|were) not (?:yet )?established)\b"
)
PLAN_END_PATTERN = (r"(?<!\bal)(?<!\bFig)(?<!\bEq)(?<!\bvs)(?<!e\.g)(?<!i\.e)[.!?]+(?=\s+[A-Z\\$(]|\s*\Z)")
PLAN_UNMET_SECTIONS: tuple[str, ...] = ("abstract", "results-and-discussion", "limitations", "conclusions")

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
_PLAN_WORD = re.compile(PLAN_WORD_PATTERN)
_PLAN_UNMET = re.compile(PLAN_UNMET_PATTERN)
_PLAN_END = re.compile(PLAN_END_PATTERN)


def check_plan_language(segs, applies: bool = True) -> dict:
    rule = ("a sentence that prints the word hypothesis for this work's own plan (any section), or that "
            "reports a rule, criterion or result as not met (abstract, results, limitations, conclusions); "
            "the paper gives the measured result with its interval, states its scope once in the "
            "limitations and the improvement in the future work, and keeps every number")
    if not applies:
        return _result("plan-language", "unmeasured", [], reason="LINE_REPORTS_HYPOTHESES", rule=rule)
    findings = []
    for section, text in segs:
        cleaned = text
        for pattern in _WORKFLOW_DROP_RES:
            cleaned = pattern.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), cleaned)
        start = 0
        for end in [m.end() for m in _PLAN_END.finditer(cleaned)] + [len(cleaned)]:
            hit = _PLAN_WORD.search(cleaned, start, end)
            if hit and "\\cite" in text[start:end]:
                hit = None
            if hit is None and section in PLAN_UNMET_SECTIONS:
                hit = _PLAN_UNMET.search(cleaned, start, end)
            if hit:
                findings.append({"section": section, "token": hit.group(0),
                                 "sentence": _excerpt(_plain(cleaned[start:end]))})
            start = end
    return _result("plan-language", _verdict(findings), findings, rule=rule)


_NAME_STOPWORDS = frozenset({"of", "and", "the", "for", "in", "a", "an", "with", "on", "to"})
_ACRONYM_RE = re.compile(r"\(([A-Za-z][A-Za-z0-9-]{1,9})\)")
_NAME_SECTIONS = ("materials-and-methods", "experimental-setup", "results-and-discussion",
                  "limitations", "conclusions")


def derive_name(segs) -> tuple[str, str] | None:
    """`(full name, acronym)` from the first abstract or introduction sentence
    that contains `introduc`: the parenthesised token of 2 to 10 characters
    with at least two capitals, and the run of words before it whose initials
    its letters cover (hyphens and `--` split a word). None when none."""
    for wanted in ("introduction", "abstract"):
        for _section, sentence in _section_sentences(segs, {wanted}, keep_math=False):
            if "introduc" not in sentence.lower():
                continue
            for match in _ACRONYM_RE.finditer(sentence):
                acronym = match.group(1)
                if len(re.findall(r"[A-Z]", acronym)) < 2:
                    continue
                letters = "".join(re.findall(r"[A-Za-z]", acronym)).upper()
                before = re.split(r"[,;:.()]", sentence[:match.start()])[-1].split()
                for size in range(1, min(len(before), 12) + 1):
                    run = before[-size:]
                    parts = [w for token in run for w in re.split(r"-+", token) if w]
                    for drop in (False, True):
                        kept = [w for w in parts if not (drop and w.lower() in _NAME_STOPWORDS)]
                        if "".join(w[0] for w in kept).upper() == letters and not (drop and kept == parts):
                            return " ".join(run), acronym
    return None


def name_pattern(full: str) -> str:
    """Regex source matching `full` with any run of spaces, `~` or hyphens
    between its words."""
    return r"[\s~\-]+".join(re.escape(w) for w in re.split(r"[\s\-]+", full) if w)


def _acr_pattern(acronym: str) -> str:
    return r"\b" + re.escape(acronym) + r"\b"


_FLOAT_RE = re.compile(r"\\begin\{(table|tabular|tabularx|figure)\*?\}.*?\\end\{\1\*?\}", re.S)


def check_method_name(segs, name: tuple[str, str] | None, record: dict) -> dict:
    rule = ("the proposal's full name and acronym are defined together in the methods, and afterwards "
            "every section, table and figure uses the acronym: not the full name again, not a generic "
            "noun such as `the hybrid`")
    if not name:
        return _result("method-name", "unmeasured", [], reason="NO_PROPOSAL_NAME", rule=rule)
    full, acronym = name
    texts: dict[str, str] = {}
    for section, text in segs:
        texts[section] = texts.get(section, "") + "\n" + text
    if "materials-and-methods" not in texts:
        return _result("method-name", "unmeasured", [], reason="METHODS_SECTION_ABSENT", rule=rule,
                       evidence={"name": full, "acronym": acronym})
    full_re = re.compile(name_pattern(full), re.I)
    define_re = re.compile(name_pattern(full) + r"\s*\(\s*(?:\\\w+\s*\{)?" + re.escape(acronym) + r"\}?\s*\)", re.I)
    acr_re = re.compile(_acr_pattern(acronym))
    findings: list[dict] = []
    methods_plain = _plain(texts["materials-and-methods"], keep_math=False)
    defined = define_re.search(methods_plain)
    if not defined:
        findings.append({"section": "materials-and-methods", "kind": "definition-missing",
                         "sentence": f"{full} ({acronym})"})
    for section in ("results-and-discussion", "conclusions"):
        if section in texts and not acr_re.search(_plain(texts[section], keep_math=False)):
            findings.append({"section": section, "kind": "acronym-unused", "sentence": acronym})
    if "results-and-discussion" in texts:
        floats = [m.group(0) for m in _FLOAT_RE.finditer(texts["results-and-discussion"])]
        floats += [c[2] for c in captions(texts["results-and-discussion"])]
        if floats and not any(acr_re.search(_plain(f, keep_math=False)) for f in floats):
            findings.append({"section": "results-and-discussion", "kind": "floats-without-acronym",
                             "sentence": acronym})
    if defined:
        head = re.split(r"[\s\-]+", full.strip())[-1]
        head_re = re.compile(r"\b[Tt]he\s+" + re.escape(head) + r"\b(?:\s+([A-Za-z0-9-]+))?", re.I)
        continuing = {_stem(w.lower()) for n in declared_names(record)
                      for i, w in enumerate(_NAME_WORD_RE.findall(n))
                      if i and _stem(_NAME_WORD_RE.findall(n)[i - 1].lower()) == _stem(head.lower())}
        for section in _NAME_SECTIONS:
            if section not in texts:
                continue
            plain = _plain(texts[section], keep_math=False)
            start = defined.end() if section == "materials-and-methods" else 0
            for match in full_re.finditer(plain, start):
                tail = plain[match.end():match.end() + 40]
                if re.match(r"\s*\(\s*(?:\\\w+\s*\{)?" + re.escape(acronym), tail):
                    continue
                findings.append({"section": section, "kind": "full-name-again",
                                 "sentence": _excerpt(plain[max(0, match.start() - 40):match.end() + 40])})
            for match in head_re.finditer(plain, start):
                follower = match.group(1)
                if follower and (follower == acronym or _stem(follower.lower()) in continuing):
                    continue
                findings.append({"section": section, "kind": "generic-head-noun",
                                 "sentence": _excerpt(plain[max(0, match.start() - 40):match.end() + 40])})
    return _result("method-name", _verdict(findings), findings, rule=rule,
                   evidence={"name": full, "acronym": acronym})


_FUTURE_RE = re.compile(
    r"\b(future (?:work|research|studies|directions?)|in the future|further (?:work|research)|"
    r"(?:could|can|may|might) be (?:extended|explored|investigated|addressed|improved)|"
    r"we (?:plan|intend|aim) to|we will|remains? to be (?:explored|studied|investigated)|"
    r"(?:a )?promising (?:direction|avenue)|next steps?)\b",
    re.I)
_CITE_RE = re.compile(r"\\(?:cite|citep|citet|parencite|textcite|autocite)\w*\*?\s*(?:\[[^\]]*\]\s*)*\{")


def check_future_work_uncited(segs) -> dict:
    rule = ("a future-work sentence with no citation: every direction proposed to overcome a "
            "stated limitation carries a reference that supports it")
    findings = []
    for section, text in segs:
        if section not in FUTURE_WORK_SECTIONS:
            continue
        raw = re.sub(r"\s+", " ", _prose(text)).strip()
        for raw_sentence in _SENTENCE_SPLIT_RE.split(raw):
            sentence = _plain(raw_sentence)
            markers = [m.group(0) for m in _FUTURE_RE.finditer(sentence)]
            if markers and not _CITE_RE.search(raw_sentence):
                findings.append({"section": section, "sentence": _excerpt(sentence), "markers": markers})
    return _result("future-work-uncited", _verdict(findings), findings,
                   evidence={"sections": list(FUTURE_WORK_SECTIONS)}, rule=rule)


_SYMBOL_DEF_RES = (
    re.compile(r"\$([^$]{1,40})\$\s*,?\s*(?:denotes|represents|stands for|is defined as|is(?=\s+(?:the|a|an)\s))\s+([^.;:$]+)"),
    re.compile(r"\bwhere\s+\$([^$]{1,40})\$\s*(?:denotes|represents|stands for|is)\s+([^.;:$]+)"),
)
_MEANING_STOP_RE = re.compile(r",|\band\b|\bwhere\b|\bwith\b")
_ARTICLES = frozenset({"the", "a", "an", "of", "for", "to", "in", "on", "at", "by", "its", "our"})


def _normalize_symbol(symbol: str) -> str:
    return re.sub(r"\s+", "", symbol)


def _meaning_words(meaning: str) -> tuple:
    head = _MEANING_STOP_RE.split(meaning, maxsplit=1)[0]
    words = [w for w in re.findall(r"[a-z][a-z-]*", head.lower()) if w not in _ARTICLES]
    return tuple(words[:8])


def symbol_definitions(text: str) -> list[tuple[str, tuple, str]]:
    """`[(symbol, meaning words, sentence)]` for every definition in `text`."""
    found = []
    flat = re.sub(r"\s+", " ", _REF_RE.sub(" ", text))
    for pattern in _SYMBOL_DEF_RES:
        for match in pattern.finditer(flat):
            meaning = _meaning_words(match.group(2))
            if meaning:
                found.append((_normalize_symbol(match.group(1)), meaning, match.group(0).strip()))
    return found


def check_symbol_redefinition(segs) -> dict:
    rule = ("a symbol defined in the methods ($x$ denotes ..., where $x$ is ...) is defined in "
            "another section with a meaning sharing less than half of its content words")
    methods = [text for section, text in segs if section in METHODS_SECTIONS]
    if not methods:
        return _result("symbol-redefinition", "unmeasured", [], reason="METHODS_SECTION_ABSENT", rule=rule)
    table: dict = {}
    for text in methods:
        for symbol, meaning, _ in symbol_definitions(_prose(text)):
            table.setdefault(symbol, meaning)
    if not table:
        return _result("symbol-redefinition", "unmeasured", [], reason="NO_SYMBOL_DEFINED", rule=rule)
    findings = []
    for section, text in segs:
        if section in METHODS_SECTIONS:
            continue
        for symbol, meaning, sentence in symbol_definitions(_prose(text)):
            if symbol not in table:
                continue
            first, later = set(table[symbol]), set(meaning)
            if len(first & later) / max(len(first | later), 1) < 0.5:
                findings.append({"symbol": symbol, "section": section,
                                 "methods_meaning": " ".join(table[symbol]),
                                 "meaning": " ".join(meaning), "sentence": _excerpt(sentence)})
    return _result("symbol-redefinition", _verdict(findings), findings,
                   evidence={"symbol_table": {k: " ".join(v) for k, v in sorted(table.items())}},
                   rule=rule)


def _stem(word: str) -> str:
    word = word.lower()
    for suffix, replacement in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", ""), ("e", "")):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[:-len(suffix)] + replacement
    return word


_NAME_WORD_RE = re.compile(r"[A-Za-z0-9]+")


def declared_names(record: dict) -> list[str]:
    """Contribution names and property/chain words the paper declares in
    `couplings.json`, deduplicated in declaration order."""
    names = []
    facts = record.get("facts") if isinstance(record, dict) else None
    for name in (facts or {}).get("contributions") or []:
        if isinstance(name, str):
            names.append(name)
    chain = record.get("chain") if isinstance(record, dict) else None
    for link in (chain or {}).get("links") or []:
        if isinstance(link, dict) and isinstance(link.get("word"), str):
            names.append(link["word"])
    return list(dict.fromkeys(n.strip() for n in names if n.strip()))


def _differs(name: str, variant: str) -> bool:
    """A variant differs beyond case (hyphenation, plural, inflection), or
    changes the case of a title-cased name (`Adaptive Caching` written
    `adaptive caching`). The first letter alone never counts, and a
    sentence-cased name (`Verbatim-evidence substrate`) may be lowercased."""
    if name.lower() != variant.lower():
        return True
    return name[1:] != variant[1:] and any(char.isupper() for char in name[1:])


def check_naming_consistency(segs, record: dict) -> dict:
    rule = ("a run of words whose stems match a declared contribution or property name but whose "
            "text differs (hyphenation, plural, or the case of a title-cased name)")
    names = declared_names(record)
    if not names:
        return _result("naming-consistency", "unmeasured", [], reason="NO_DECLARED_NAMES", rule=rule)
    findings = []
    seen = set()
    for section, text in segs:
        plain = _plain(_prose(text), keep_math=False)
        words = list(_NAME_WORD_RE.finditer(plain))
        stems = [_stem(m.group(0)) for m in words]
        for name in names:
            target = [_stem(w) for w in _NAME_WORD_RE.findall(name)]
            size = len(target)
            if not size:
                continue
            for i in range(len(words) - size + 1):
                if stems[i:i + size] != target:
                    continue
                variant = plain[words[i].start():words[i + size - 1].end()]
                if not _differs(name, variant):
                    continue
                key = (name, variant, section)
                if key not in seen:
                    seen.add(key)
                    findings.append({"name": name, "variant": variant, "section": section})
    return _result("naming-consistency", _verdict(findings), findings,
                   evidence={"declared": names}, rule=rule)


_DERIVE = object()


def run(main_tex: bytes, record: dict | None = None, name=_DERIVE, plan_language: bool = True) -> list[dict]:
    """One entry per `COHERENCE_CHECKS` member, in that order. `name` is the
    proposal's `(full name, acronym)` when the caller resolved it (a recorded
    declaration); by default it is derived from the introduction.
    `plan_language` is False on a line that reports prespecified hypotheses."""
    segs = segments(main_tex)
    if name is _DERIVE:
        name = derive_name(segs)
    entries = check_captions(segs) + [
        check_overclaiming(segs),
        check_claims_findings(segs),
        check_not_performed(segs),
        check_symbol_redefinition(segs),
        check_naming_consistency(segs, record or {}),
        check_iteration_history(segs),
        check_workflow_identifiers(segs),
        check_plan_language(segs, plan_language),
        check_method_name(segs, name, record or {}),
        check_future_work_uncited(segs),
    ]
    assert [e["check"] for e in entries] == list(COHERENCE_CHECKS)
    return entries


def run_guarded(main_tex: bytes, record: dict | None = None, name=_DERIVE,
                plan_language: bool = True) -> list[dict]:
    """`run`, but advisory all the way down: a failure on unusual manuscript
    bytes reports every check `unmeasured` (`CHECK_FAILED`) instead of
    aborting the `verify` report these warnings ride on."""
    try:
        return run(main_tex, record, name, plan_language)
    except Exception as exc:  # noqa: BLE001 -- an advisory check must never fail verify
        rule = f"the coherence checks could not run ({type(exc).__name__})"
        return [_result(check, "unmeasured", [], reason="CHECK_FAILED", rule=rule) for check in COHERENCE_CHECKS]


# --------------------------------------------------------------------------
# S7, decision D9: the manuscript diffed against the study protocol
# --------------------------------------------------------------------------

#: The study checks, in report order, reported under `verify`'s own `study`
#: key and only for a workspace with a study protocol (`study` input not
#: None): an applied-AI or review paper gets no entry at all. The first is a
#: hard check (`severity` `error`, verdict `pass|fail|unmeasured`, a `fail`
#: makes the report unclean); the other three are advisory warnings. Restated
#: in `paper_verify.STUDY_CHECKS`; `tests/test_paper_protocol_switch.py`
#: holds the two equal.
STUDY_CHECKS: tuple[str, ...] = (
    "primary-outcome-switch",
    "exploratory-as-confirmatory",
    "outcome-not-in-protocol",
    "protocol-outcome-not-analysed",
)
STUDY_UNMEASURED_REASONS: tuple[str, ...] = (
    "PROTOCOL_NOT_LOCKED",
    "PROTOCOL_LOCK_NOT_CURRENT",
    "PROTOCOL_PARSER_UNAVAILABLE",
    "OUTCOMES_FACT_UNDECLARED",
    "PRIMARY_OUTCOME_UNNAMED",
    "ANALYSIS_LOG_ABSENT",
    "ANALYSIS_LOG_CORRUPT",
    "RESULTS_SECTION_ABSENT",
    "CHECK_FAILED",
)
#: The `outcomes` fact names the paper's primary outcome by its protocol id.
_FACT_PRIMARY_RE = re.compile(r"\bprimary\b(?:\s+outcomes?)?\W{0,4}(O[1-9][0-9]*)\b", re.IGNORECASE)
#: The prose cites an outcome as the protocol does: `(Outcome O1)`, `[outcome:O1]`.
_OUTCOME_CITE_RE = re.compile(r"\b[Oo]utcome\s*:?\s*(O[1-9][0-9]*)\b")
_EXPLORATORY_RE = re.compile(r"\b(?:exploratory|post[- ]hoc|hypothesis[- ]generating|not pre-?specified|unplanned)\b",
                             re.IGNORECASE)


def _study_result(check: str, verdict: str, findings: list, *, rule: str, evidence: dict | None = None,
                  reason: str | None = None) -> dict:
    hard = check == STUDY_CHECKS[0]
    if verdict not in (("pass", "fail", "unmeasured") if hard else COHERENCE_VERDICTS):
        raise AssertionError(f"{verdict!r} is not a verdict of {check}")
    if (verdict == "unmeasured") != (reason is not None) or (reason and reason not in STUDY_UNMEASURED_REASONS):
        raise AssertionError(f"{reason!r} is not a declared study reason for verdict {verdict!r}")
    return {"check": check, "classification": "mechanical", "severity": "error" if hard else SEVERITY,
            "verdict": verdict, "findings": findings, "evidence": evidence or {}, "rule": rule,
            "unmeasured_reason": reason}


def fact_primary(outcomes_fact: str | None) -> list[str]:
    """The distinct outcome ids the `outcomes` fact names as primary."""
    return list(dict.fromkeys(m.group(1).upper() for m in _FACT_PRIMARY_RE.finditer(outcomes_fact or "")))


def _protocol_gap(study: dict) -> str | None:
    """Why the locked protocol cannot be compared, or None."""
    parser = (study.get("parser") or {}).get("code")
    if parser:
        return parser if parser in STUDY_UNMEASURED_REASONS else "CHECK_FAILED"
    state = (study.get("protocol") or {}).get("state")
    if state == "absent":
        return "PROTOCOL_NOT_LOCKED"
    if state not in ("current", "changed") or study.get("locked") is None:
        return "PROTOCOL_LOCK_NOT_CURRENT"
    return None


def check_primary_outcome_switch(outcomes_fact: str | None, study: dict) -> dict:
    rule = ("the `outcomes` fact names the paper's primary outcome by its protocol id (`primary: O1`); it must "
            "be the locked protocol's primary outcome, and a primary that differs from the one first approved "
            "passes only because an amendment of the lock moved it there")
    gap = _protocol_gap(study)
    if gap:
        return _study_result(STUDY_CHECKS[0], "unmeasured", [], reason=gap, rule=rule,
                             evidence={"protocol": study.get("protocol")})
    if outcomes_fact is None:
        return _study_result(STUDY_CHECKS[0], "unmeasured", [], reason="OUTCOMES_FACT_UNDECLARED", rule=rule)
    named = fact_primary(outcomes_fact)
    if len(named) != 1:
        return _study_result(STUDY_CHECKS[0], "unmeasured", [], reason="PRIMARY_OUTCOME_UNNAMED", rule=rule,
                             evidence={"named": named})
    manuscript, locked = named[0], study["locked"].get("primary")
    history = study.get("history") or []
    switches = [{"amendment": after["amendment"], "from": before["primary"], "to": after["primary"],
                 "measure_from": before["measure"], "measure_to": after["measure"], "by": after.get("by"),
                 "reason": after.get("reason")}
                for before, after in zip(history, history[1:])
                if before["primary"] is not None and after["primary"] is not None
                and (before["primary"], before["measure"]) != (after["primary"], after["measure"])]
    evidence = {"manuscript": manuscript, "locked": locked, "approved": history[0]["primary"] if history else None,
                "declared_switches": switches, "protocol": study.get("protocol")}
    if manuscript == locked:
        return _study_result(STUDY_CHECKS[0], "pass", [], rule=rule, evidence=evidence)
    earlier = next((s for s in reversed(switches) if s["from"] == manuscript), None)
    message = (f"the manuscript's primary outcome is {manuscript}, the primary before amendment "
               f"{earlier['amendment']} ({earlier['reason']}); the amended protocol's primary outcome is {locked}"
               if earlier else
               f"the manuscript's primary outcome is {manuscript}, the locked protocol's is {locked}, and no "
               "amendment declares the switch: report the locked primary outcome, or amend the protocol "
               "(`study_cli.py protocol amend --by <operator> --reason <why>`) and say so in the paper")
    return _study_result(STUDY_CHECKS[0], "fail", [{"manuscript": manuscript, "locked": locked,
                                                    "message": message}], rule=rule, evidence=evidence)


def _log_gap(study: dict) -> str | None:
    state = (study.get("log") or {}).get("state")
    return {"absent": "ANALYSIS_LOG_ABSENT", "corrupt": "ANALYSIS_LOG_CORRUPT", "torn": "ANALYSIS_LOG_CORRUPT"}.get(state)


def check_exploratory_as_confirmatory(segs, study: dict) -> dict:
    rule = ("a results sentence that cites an outcome (`(Outcome O2)`, `[outcome:O2]`) only exploratory analysis "
            "log entries support must say so (exploratory, post hoc, hypothesis-generating)")
    gap = _log_gap(study)
    results = [(s, t) for s, t in segs if s in RESULTS_SECTIONS or s.startswith("result")]
    if gap or not results:
        return _study_result(STUDY_CHECKS[1], "unmeasured", [], rule=rule,
                             reason=gap or "RESULTS_SECTION_ABSENT")
    counts = study["log"].get("outcomes") or {}
    findings = []
    for section, sentence in _section_sentences(results):
        if _EXPLORATORY_RE.search(sentence):
            continue
        for outcome in dict.fromkeys(_OUTCOME_CITE_RE.findall(sentence)):
            tally = counts.get(outcome) or {}
            if tally.get("exploratory") and not tally.get("confirmatory"):
                findings.append({"outcome": outcome, "section": section, "excerpt": _excerpt(sentence)})
    return _study_result(STUDY_CHECKS[1], _verdict(findings), findings, rule=rule)


def check_outcome_not_in_protocol(study: dict) -> dict:
    rule = "every outcome the analysis log analysed is an outcome of the locked protocol, or the paper reports it as exploratory"
    gap = _protocol_gap(study) or _log_gap(study)
    if gap:
        return _study_result(STUDY_CHECKS[2], "unmeasured", [], reason=gap, rule=rule)
    locked = study["locked"]
    planned = ([locked["primary"]] if locked.get("primary") else []) + list(locked.get("secondary") or [])
    findings = [{"outcome": outcome, "exploratory": tally.get("exploratory", 0)}
                for outcome, tally in (study["log"].get("outcomes") or {}).items() if outcome not in planned]
    return _study_result(STUDY_CHECKS[2], _verdict(findings), findings, rule=rule, evidence={"protocol": planned})


def check_protocol_outcome_not_analysed(study: dict) -> dict:
    rule = "every outcome of the locked protocol has a confirmatory analysis in the log (none is left unreported)"
    gap = _protocol_gap(study) or _log_gap(study)
    if gap:
        return _study_result(STUDY_CHECKS[3], "unmeasured", [], reason=gap, rule=rule)
    locked = study["locked"]
    planned = ([locked["primary"]] if locked.get("primary") else []) + list(locked.get("secondary") or [])
    counts = study["log"].get("outcomes") or {}
    findings = [{"outcome": outcome} for outcome in planned if not (counts.get(outcome) or {}).get("confirmatory")]
    return _study_result(STUDY_CHECKS[3], _verdict(findings), findings, rule=rule, evidence={"protocol": planned})


def run_study(main_tex: bytes, outcomes_fact: str | None, study: dict | None) -> list[dict]:
    """One entry per `STUDY_CHECKS` member, or `[]` when the workspace has no study protocol.

    `outcomes_fact`: the paper's fixed `outcomes` fact (`paper_declarations.read_fact`);
    `study`: `skills/_core/empirical/analysis_log.manuscript_inputs(root)`, read by the caller,
    or `{"unavailable": <why>}` when the workspace is a study but that module is
    missing or raised: every check is then `unmeasured` (`CHECK_FAILED`), never dropped."""
    if study is None:
        return []
    if isinstance(study, dict) and study.get("unavailable"):
        why = str(study["unavailable"])
        return [_study_result(check, "unmeasured", [], reason="CHECK_FAILED",
                              rule=f"the study checks could not run: {why}", evidence={"unavailable": why})
                for check in STUDY_CHECKS]
    segs = segments(main_tex)
    entries = [check_primary_outcome_switch(outcomes_fact, study), check_exploratory_as_confirmatory(segs, study),
               check_outcome_not_in_protocol(study), check_protocol_outcome_not_analysed(study)]
    assert [e["check"] for e in entries] == list(STUDY_CHECKS)
    return entries


def run_study_guarded(main_tex: bytes, outcomes_fact: str | None, study: dict | None) -> list[dict]:
    """`run_study`, but a failure on unusual input reports every check `unmeasured` (`CHECK_FAILED`)."""
    try:
        return run_study(main_tex, outcomes_fact, study)
    except Exception as exc:  # noqa: BLE001 -- a malformed input must not abort the verify report
        rule = f"the study checks could not run ({type(exc).__name__})"
        return [_study_result(check, "unmeasured", [], reason="CHECK_FAILED", rule=rule) for check in STUDY_CHECKS]

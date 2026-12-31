"""The manuscript against the approved plan: what the final judge must answer.

The operator approves a plan in pieces: the problem tree, the pillars, the
hypotheses and the concept layers (`.papersmith/model_spec.json`), the sections
of the latest proposal revision (`proposals/`), the experiments of the latest
protocol (`experiments/`) and, for an empirical line, the sections of the latest
study protocol (`protocol/`). `plan_items` reads them into one closed list. The
final judge answers every item in the round's `plan`, and
`skills/paper-writing/scripts/paper_review.py`, the one writer of the rounds,
refuses a round that leaves one out. So nothing approved is lost between the
plan, the experiments and the text without the operator knowing.

An answer is `{"id", "paper", "experiments", "quotes", "absent", "note"}`:

- `paper`: `kept`, `partly`, `changed`, `missing` or `internal` (a section of
  the plan that was never meant for the reader; only a `section` may be);
- `experiments`: `tested`, `partly`, `not tested` or `not needed` (never for a
  hypothesis or an experiment);
- `quotes`: at least one passage of `paper/main.tex` for `kept`, `partly` and
  `changed`, compared word by word after dropping the LaTeX;
- `absent`: what the item promised and the paper does not hold; `kept` allows
  none, `partly` needs at least one;
- `note`: the reason, required for every gap and for `internal`.

A **gap** is an answer whose `paper` is `partly`, `changed` or `missing`, or
whose `experiments` is `partly` or `not tested`. Only the operator closes one:
`restore` (it goes back into the paper or the experiments, and stays owed until
a later round finds no gap) or `accept` (the operator agrees with the change or
the absence). A decision is stored with the operator's words. It is carried to
later rounds while the plan's item and the gap stay the same; an `accept` never
covers a gap that grew.

Standard library only; reads the workspace and writes nothing.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

SPEC_REL = ".papersmith/model_spec.json"
REVIEW_REL = ".papersmith/paper_review.json"
MAX_BYTES = 4 * 1024 * 1024
MIN_QUOTE_WORDS = 5
PAPER = ("kept", "partly", "changed", "missing", "internal")
EXPERIMENTS = ("tested", "partly", "not tested", "not needed")
DECISIONS = ("restore", "accept")
QUOTED = ("kept", "partly", "changed")
#: Kinds whose experiments can never be answered `not needed`.
MEASURED = ("hypothesis", "experiment")

_PROPOSAL = re.compile(r"research-concept(?:-.+)?-r(\d+)\.md")
_EXPERIMENTS = re.compile(r"experiments-.+-v(\d+)\.md")
_STUDY = re.compile(r"study-protocol-.+-v(\d+)\.md")
_HEADING = re.compile(r"(#{2,3}) +(.+?)\s*#*\s*$")
_LABEL = re.compile(r"\*\*([A-Z][^*\n]{2,90}?)[.:]?\*\*")
_EXPERIMENT = re.compile(r"\[exp:([A-Za-z0-9_-]+)\]")
_FENCE = re.compile(r"\s*(```|~~~)")
#: Bookkeeping of a revision, never a promise to the reader.
_BOOKKEEPING = {"changes", "change log", "changelog", "reference sources", "references", "web evidence"}


class PlanError(Exception):
    """The plan on disk cannot be read; `detail` says which file and why."""

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


def _read(path: Path) -> str:
    try:
        if path.stat().st_size > MAX_BYTES:
            raise PlanError(f"{path.name} is larger than {MAX_BYTES} bytes")
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise PlanError(f"{path.name} cannot be read: {exc}") from exc


def _latest(folder: Path, pattern: re.Pattern) -> Path | None:
    if not folder.is_dir():
        return None
    found = [(int(m.group(1)), p.name, p) for p in folder.iterdir() if p.is_file() and (m := pattern.fullmatch(p.name))]
    return max(found)[2] if found else None


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:80] or "untitled"


def _line(value) -> str:
    return " ".join(value.split()) if isinstance(value, str) else ""


def _dicts(value) -> list[dict]:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def _spec_items(root: Path) -> list[dict]:
    path = root / SPEC_REL
    if not path.is_file():
        return []
    try:
        spec = json.loads(_read(path))
    except ValueError as exc:
        raise PlanError(f"{SPEC_REL} is not valid JSON: {exc}") from exc
    spec = spec if isinstance(spec, dict) else {}
    novelty = spec.get("novelty") if isinstance(spec.get("novelty"), dict) else {}
    tree = novelty.get("problem_tree") if isinstance(novelty.get("problem_tree"), dict) else {}
    central = tree.get("central") if isinstance(tree.get("central"), dict) else {}
    out: list[dict] = []

    def add(kind: str, name, *parts, covers=()):
        text = ". ".join(p.rstrip(".") for p in map(_line, parts) if p)
        if text:
            out.append({"id": f"{kind}:{_slug(str(name))}", "kind": kind, "text": text, "source": SPEC_REL,
                        "covers": [c for c in map(_line, covers) if c]})

    add("problem", "central", central.get("text") or novelty.get("problem_statement"))
    for kind, key in (("cause", "causes"), ("effect", "effects")):
        for n, node in enumerate(_dicts(tree.get(key)), 1):
            add(kind, node.get("id") or n, node.get("text"))
    for n, node in enumerate(_dicts(novelty.get("pillars")), 1):
        add("pillar", node.get("id") or n, node.get("name"), node.get("summary"), node.get("details"))
    for n, node in enumerate(_dicts(novelty.get("hypotheses")), 1):
        add("hypothesis", node.get("id") or n, node.get("title"), node.get("statement"))
    concept = spec.get("conceptual_map") if isinstance(spec.get("conceptual_map"), dict) else {}
    for n, node in enumerate(_dicts(concept.get("layers")), 1):
        add("layer", n, node.get("name"), node.get("description"),
            covers=[f"{_line(x.get('name'))}: {_line(x.get('desc'))}".strip(": ") for x in _dicts(node.get("nodes"))])
    return out


def _sections(path: Path, source: str) -> list[dict]:
    """One item per `##`/`###` heading, with the bold labels of its paragraphs."""
    out: list[dict] = []
    current, fenced = None, False
    for line in _read(path).splitlines():
        if _FENCE.match(line):
            fenced = not fenced
        heading = None if fenced else _HEADING.match(line)
        if heading:
            title = heading.group(2)
            current = None
            if title.lower().strip(" .") not in _BOOKKEEPING:
                current = {"id": f"section:{_slug(title)}", "kind": "section", "text": title, "source": source, "covers": [],
                           "body": hashlib.sha256()}
                out.append(current)
        elif current is not None:
            current["body"].update(_line(line).encode("utf-8"))
            label = _LABEL.match(line)
            if label:
                current["covers"].append(_line(label.group(1)))
    return out


def _experiments(path: Path, source: str) -> list[dict]:
    out = []
    for item in _sections(path, source):
        found = _EXPERIMENT.search(item["text"])
        if found:
            out.append({**item, "id": f"experiment:{_slug(found.group(1))}", "kind": "experiment"})
    return out


def _digest(item: dict) -> str:
    """What a decision is bound to: the words of the item and, for a section, its whole text."""
    text = item.pop("body").hexdigest() if "body" in item else ""
    body = json.dumps([item["kind"], item["text"], item["covers"], text], ensure_ascii=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


def plan(root: Path) -> dict:
    """`{"sources": {...}, "items": [...]}`: every piece of the approved plan, each
    with a stable `id` and the `digest` a decision is bound to. No plan, no items."""
    root = Path(root)
    items, sources = _spec_items(root), {}
    if items:
        sources["spec"] = SPEC_REL
    for key, folder, pattern, reader in (("proposal", "proposals", _PROPOSAL, _sections),
                                         ("experiments", "experiments", _EXPERIMENTS, _experiments),
                                         ("study", "protocol", _STUDY, _sections)):
        path = _latest(root / folder, pattern)
        if path is not None:
            sources[key] = f"{folder}/{path.name}"
            items += reader(path, sources[key])
    seen: dict[str, int] = {}
    for item in items:
        seen[item["id"]] = seen.get(item["id"], 0) + 1
        if seen[item["id"]] > 1:
            item["id"] += f"-{seen[item['id']]}"
        item["digest"] = _digest(item)
    return {"sources": sources, "items": items}


def _words(text: str) -> str:
    """The words of a passage without its LaTeX: comments, commands and marks dropped."""
    text = re.sub(r"(?<!\\)%.*", " ", text)
    text = re.sub(r"\\(?:cite[a-z]*|ref|eqref|label|autoref|cref)\*?(?:\[[^\]]*\])*\{[^}]*\}", " ", text)
    text = re.sub(r"\\[a-zA-Z]+\*?|\\.", " ", text)
    words = " ".join(re.findall(r"[^\W_]+", text.lower()))
    return f" {words} "


def _texts(value) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) and v.strip() for v in value)


def validate(answers, items: list[dict], manuscript: str) -> list[str]:
    """Why the judge's answers are not a full comparison, in words the judge can act on."""
    if not isinstance(answers, list):
        return ["plan must be a list with one answer per item of `review --plan`"]
    errors, given, known = [], set(), {i["id"]: i for i in items}
    words = _words(manuscript)
    for n, answer in enumerate(answers, 1):
        item = known.get(answer.get("id")) if isinstance(answer, dict) and isinstance(answer.get("id"), str) else None
        if item is None:
            errors.append(f"plan[{n}] names no item of the plan")
            continue
        name = item["id"]
        if name in given:
            errors.append(f"{name} is answered twice")
            continue
        given.add(name)
        paper, tested = answer.get("paper"), answer.get("experiments")
        quotes, absent = answer.get("quotes", []), answer.get("absent", [])
        if paper not in PAPER:
            errors.append(f"{name}: paper must be one of {', '.join(PAPER)}")
        if tested not in EXPERIMENTS:
            errors.append(f"{name}: experiments must be one of {', '.join(EXPERIMENTS)}")
        if paper == "internal" and item["kind"] != "section":
            errors.append(f"{name}: a {item['kind']} is a promise to the reader, never internal")
        if tested == "not needed" and item["kind"] in MEASURED:
            errors.append(f"{name}: the experiments of a {item['kind']} cannot be `not needed`")
        if not _texts(quotes) or not _texts(absent):
            errors.append(f"{name}: quotes and absent must be lists of text")
            continue
        if paper in QUOTED and not quotes:
            errors.append(f"{name}: {paper} needs a quote of the manuscript")
        for quote in quotes:
            found = _words(quote)
            if len(found.split()) < MIN_QUOTE_WORDS:
                errors.append(f"{name}: a quote needs at least {MIN_QUOTE_WORDS} words: {quote[:80]!r}")
            elif found not in words:
                errors.append(f"{name}: the manuscript does not hold {quote[:80]!r}")
        if paper == "kept" and absent:
            errors.append(f"{name}: something is absent, so it is not kept")
        if paper == "partly" and not absent:
            errors.append(f"{name}: partly needs what is absent")
        note = answer.get("note", "")
        if not isinstance(note, str) or (not note.strip() and (paper == "internal" or is_gap(answer))):
            errors.append(f"{name}: a note must give the reason")
    left = [i["id"] for i in items if i["id"] not in given]
    if left:
        errors.append(f"unanswered items: {', '.join(left)}")
    return errors


def is_gap(answer: dict) -> bool:
    return answer.get("paper") in ("partly", "changed", "missing") or answer.get("experiments") in ("partly", "not tested")


def _same_gap(before: dict, now: dict) -> bool:
    """Whether a decision still covers the gap: same item of the plan, and nothing more lost."""
    return (before.get("digest") == now["digest"] and before.get("paper") == now["paper"]
            and before.get("experiments") == now["experiments"]
            and {a.lower() for a in now["absent"]} <= {str(a).lower() for a in before.get("absent", [])})


def shape(answers: list[dict], current: dict, previous: dict | None) -> dict:
    """What the round stores: the answers in plan order, with the earlier decisions that still hold."""
    by_id = {a["id"]: a for a in answers}
    before = {i.get("id"): i for i in _dicts((previous or {}).get("items"))}
    items = []
    for item in current["items"]:
        answer = by_id[item["id"]]
        entry = {**item, "paper": answer["paper"], "experiments": answer["experiments"],
                 "quotes": [_line(q) for q in answer.get("quotes", [])], "absent": [_line(a) for a in answer.get("absent", [])],
                 "note": _line(answer.get("note")), "gap": is_gap(answer), "decision": None}
        old = before.get(item["id"])
        if entry["gap"] and old and isinstance(old.get("decision"), dict):
            if old["decision"].get("decision") == "restore" or _same_gap(old, entry):
                entry["decision"] = old["decision"]
        items.append(entry)
    return {"sources": current["sources"], "items": items}


def undecided(compared) -> list[str]:
    items = _dicts(compared.get("items")) if isinstance(compared, dict) else []
    return [i.get("id") for i in items if i.get("gap") and not i.get("decision")]


def state(root: Path) -> dict:
    """Where the comparison stands, for `verify` and the dashboard:

    - `no-plan`: the workspace holds no plan to compare;
    - `not-compared`: a plan and no round that compared it;
    - `stale`: the plan changed after the last comparison;
    - `undecided`: gaps wait for the operator (`undecided` names them);
    - `restore`: gaps the operator wants back in the paper (`restore` names them);
    - `closed`: no gap, or every gap accepted by the operator;
    - `unreadable`: a file of the plan or of the rounds cannot be read (`detail`).
    """
    root = Path(root)
    out = {"state": "no-plan", "round": None, "items": 0, "gaps": 0, "undecided": [], "restore": [], "accepted": [],
           "internal": [], "changed": [], "sources": {}}
    try:
        current = plan(root)
        path = root / REVIEW_REL
        document = json.loads(_read(path)) if path.is_file() else {}
    except (PlanError, ValueError) as exc:
        return {**out, "state": "unreadable", "detail": getattr(exc, "detail", f"{REVIEW_REL} is not valid JSON")}
    if not current["items"]:
        return out
    out.update(items=len(current["items"]), sources=current["sources"])
    rounds = [r for r in _dicts(document.get("rounds") if isinstance(document, dict) else None) if isinstance(r.get("plan"), dict)]
    if not rounds:
        return {**out, "state": "not-compared"}
    items = _dicts(rounds[-1]["plan"].get("items"))
    gaps = [i for i in items if i.get("gap")]
    chosen = {d: [i.get("id") for i in gaps if isinstance(i.get("decision"), dict) and i["decision"].get("decision") == d]
              for d in DECISIONS}
    old, new = ({i.get("id"): i.get("digest") for i in x} for x in (items, current["items"]))
    changed = sorted(k for k in {**old, **new} if old.get(k) != new.get(k))
    out.update(round=rounds[-1].get("round"), gaps=len(gaps), undecided=undecided(rounds[-1]["plan"]),
               restore=chosen["restore"], accepted=chosen["accept"], changed=changed,
               internal=[i.get("id") for i in items if i.get("paper") == "internal"])
    out["state"] = ("undecided" if out["undecided"] else "stale" if changed else "restore" if out["restore"] else "closed")
    return out


def sentence(found: dict) -> str:
    """The state in one line, for the boards."""
    names = lambda ids: f"{', '.join(ids[:4])}{'...' if len(ids) > 4 else ''}"
    return {
        "no-plan": "No approved plan on disk to compare with the paper",
        "not-compared": f"The final judge has not compared the paper with the plan ({found['items']} items)",
        "stale": f"The plan changed after the last comparison: {names(found['changed'])}",
        "undecided": f"{len(found['undecided'])} gap(s) with the plan wait for the operator: {names(found['undecided'])}",
        "restore": f"{len(found['restore'])} item(s) of the plan to put back: {names(found['restore'])}",
        "closed": f"The paper holds the plan: {found['items']} items, {len(found['accepted'])} change(s) accepted by the operator",
        "unreadable": f"The comparison with the plan cannot be read: {found.get('detail', '')}",
    }[found["state"]]

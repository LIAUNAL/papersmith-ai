"""The revision cycle's analysis, plan, iterations and draft evaluation (odd/tasks/paper-revision-cycle.md, S5).

- ``analyze_round``: each journal reviewer's observations, crosswalked with the latest round of the
  final judge's ``revisions`` (``.papersmith/paper_review.json``). The crosswalk is lexical (word overlap)
  and is labelled ``basis: lexical``. The ``revision-analyst`` agent refines it: ``semantic_packet`` writes
  the observations and the judge's revisions for the agent to read, and its verdicts in
  ``.papersmith/revisions/semantic/round-N.json`` replace the lexical status of the observations they cover
  (``basis: semantic``). Verdicts for another judge round are stale and ignored.
- ``generate_plan`` / ``revise_plan`` / ``approve_plan``: an iterable improvement plan in
  ``.papersmith/revisions/plan.json``. Revisions add, edit or drop items and keep their history. Approving
  archives the plan and creates a new iteration snapshot. The downstream phases (problem tree, hypotheses,
  experiments, PDF) are listed as ``next_steps``; this module does not run them.
- ``record_submission``: the manuscript as sent to the journal, once. Snapshots are never removed.
- ``evaluate_draft``: the base draft's structure, sections missing and a paper-type suggestion. Its style,
  style, AI-use and approval judgements live in ``draft_judgment`` (the draft-judge agent); the
  restructuring of problem tree and hypotheses from a draft is still ``pending``.
- ``coauthor-import`` / ``coauthor-show`` / ``coauthor-set``: the comments of a coauthor's annotated PDF
  (``coauthor_round``), answered one by one before the paper is submitted.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from skills._core.command_center import coauthor_round
from skills._core.command_center import paper_revisions as pr

PLAN_FILE = ".papersmith/revisions/plan.json"
PLANS_DIR = ".papersmith/revisions/plans"
ITERATIONS_DIR = ".papersmith/revisions/iterations"
JUDGE_FILE = ".papersmith/paper_review.json"
COVER_THRESHOLD = 0.3
MAX_OBSERVATIONS = 80
UNRESOLVED = ("pending", "not done")
CORE_SECTIONS = ("Introduction", "Methods", "Results", "Conclusions")
PENDING_JUDGES = ["restructuring the problem tree, hypotheses and experiments (not built yet)"]
SEMANTIC_DIR = ".papersmith/revisions/semantic"
VERDICTS = ("covered", "partly covered", "new", "not a concern")
NEEDS_RANK = ("covered", "partly covered")
NEXT_STEPS = [
    "Refresh the problem tree, pillars and hypotheses from the new iteration (Update board, /proposal-deliberation).",
    "Run /experimental-deliberation and the experiments only where a finding or a design decision changed.",
    "Recompile paper/main.pdf and review it with the final judge (/paper-writing, PDF tab).",
]

_STOPWORDS = frozenset(
    "the and that with for from this have has are was were not but about into their there which should must "
    "could would also only than then them they your our its una uno los las del por para con que como sobre "
    "este esta sus son muy mas pero the".split()
)
_CUE = re.compile(
    r"\b(should|must|lacks?|missing|unclear|weak\w*|insufficient\w*|add|clarif\w*|not|no|needs?|fails?|"
    r"limited|overclaim\w*|debe\w*|falta\w*|sin|incluir|aclar\w*|justif\w*|mejor\w*)\b",
    re.IGNORECASE,
)


class CycleError(Exception):
    """A refused operation: ``code`` is machine-readable, ``message`` for people."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tokens(text: str) -> set[str]:
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    return {word for word in re.findall(r"[a-z0-9]+", folded) if len(word) >= 4 and word not in _STOPWORDS}


def _squash(text: str) -> str:
    return " ".join(text.split()).lower()


def _similarity(left: str, right: str) -> float:
    a, b = _tokens(left), _tokens(right)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def extract_observations(text: str) -> list[str]:
    """The reviewer's observations: bullet or numbered lines, and sentences that raise a concern."""
    found: list[str] = []
    seen: set[str] = set()
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        bullet = re.match(r"^(?:[-*+]|\d+[.)])\s+(.*)$", line)
        pieces = [bullet.group(1)] if bullet else re.split(r"(?<=[.!?])\s+", line)
        for piece in pieces:
            sentence = piece.strip()
            if not sentence or (not bullet and not _CUE.search(sentence)):
                continue
            key = sentence.lower()
            if key in seen:
                continue
            seen.add(key)
            found.append(sentence)
            if len(found) >= MAX_OBSERVATIONS:
                return found
    return found


def _judge(root: Path) -> dict[str, Any] | None:
    path = Path(root) / JUDGE_FILE
    if not path.is_file():
        return None
    try:
        rounds = json.loads(path.read_text(encoding="utf-8")).get("rounds") or []
    except (ValueError, AttributeError):
        return None
    if not rounds or not isinstance(rounds[-1], dict):
        return None
    return rounds[-1]


def _reviewer_text(root: Path, round_number: int, reviewer: dict[str, Any]) -> tuple[str | None, int | None]:
    latest = reviewer["versions"][-1] if reviewer["versions"] else None
    if latest is None:
        return None, None
    version = latest.get("version")
    path = Path(root) / pr.REVISIONS_DIR / "rounds" / f"round-{round_number}" / reviewer["id"] / f"v{int(version):02d}" / "text.md"
    if not path.is_file():
        return None, version
    return path.read_text(encoding="utf-8", errors="replace"), version


def _packet_file(root: Path, round_number: int) -> Path:
    return Path(root) / SEMANTIC_DIR / f"round-{round_number}.packet.json"


def _verdict_file(root: Path, round_number: int) -> Path:
    return Path(root) / SEMANTIC_DIR / f"round-{round_number}.json"


def _check_round(round_number: int) -> None:
    if round_number not in pr.ROUNDS:
        raise CycleError("INVALID_ROUND", "the round is 1, 2 or 3")


def semantic_packet(root: Path, round_number: int) -> dict[str, Any]:
    """The material the revision-analyst agent reads: every observation of the round and the judge's revisions."""
    _check_round(round_number)
    analysis = analyze_round(root, round_number)
    if analysis["judge_round"] is None:
        raise CycleError("NO_JUDGE_ROUND", "the final judge has no round to compare the reviews against")
    observations = [{"id": o["id"], "reviewer": r["id"], "text": o["text"]}
                    for r in analysis["reviewers"] for o in r["observations"]]
    if not observations:
        raise CycleError("NO_OBSERVATIONS", "no reviewer text is ingested for this round")
    judge = _judge(root) or {}
    revisions = [{"rank": r.get("rank"), "text": str(r.get("text", "")), "status": r.get("status")}
                 for r in (judge.get("revisions") or []) if isinstance(r, dict)]
    packet = {"schema": 1, "round": round_number, "judge_round": analysis["judge_round"], "generated_at": _now(),
              "verdicts": list(VERDICTS), "observations": observations, "judge_revisions": revisions}
    path = _packet_file(root, round_number)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(packet, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"packet": str(path), "observations": len(observations), "judge_revisions": len(revisions),
            "judge_round": analysis["judge_round"], "verdict_file": str(_verdict_file(root, round_number))}


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def check_semantic(root: Path, round_number: int) -> dict[str, Any]:
    """Validate the agent's verdicts against the packet. Invalid verdicts are reported and never applied.

    ``status`` is ``none`` (no verdict file), ``stale`` (the judge has a newer round than the packet),
    ``invalid`` (the file does not parse) or ``applied``.
    """
    _check_round(round_number)
    verdict_path = _verdict_file(root, round_number)
    if not verdict_path.is_file():
        return {"status": "none", "problems": [], "verdicts": {}}
    packet_path = _packet_file(root, round_number)
    if not packet_path.is_file():
        raise CycleError("NO_PACKET", "the verdicts have no packet to check against: run semantic-packet first")
    packet = _read_json(packet_path)
    try:
        data = _read_json(verdict_path)
    except ValueError as error:
        return {"status": "invalid", "problems": [f"the verdict file does not parse: {error}"], "verdicts": {}}
    judge = _judge(root)
    if judge is None or judge.get("round") != packet["judge_round"]:
        return {"status": "stale", "problems": [], "verdicts": {}}
    ids = {o["id"] for o in packet["observations"]}
    ranks = {int(r["rank"]) for r in packet["judge_revisions"] if str(r.get("rank", "")).isdigit()}
    problems: list[str] = []
    if data.get("round") != round_number:
        problems.append(f"the verdicts are for round {data.get('round')!r}, not {round_number}")
    verdicts: dict[str, dict[str, Any]] = {}
    for entry in data.get("verdicts") or []:
        if not isinstance(entry, dict) or entry.get("id") not in ids:
            problems.append(f"unknown observation: {entry.get('id') if isinstance(entry, dict) else entry!r}")
            continue
        oid, verdict = entry["id"], entry.get("verdict")
        if verdict not in VERDICTS:
            problems.append(f"{oid}: verdict {verdict!r} is not one of {', '.join(VERDICTS)}")
            continue
        if not str(entry.get("reason", "")).strip():
            problems.append(f"{oid}: a reason is required")
            continue
        rank = entry.get("judge_rank")
        if verdict in NEEDS_RANK and (not isinstance(rank, int) or rank not in ranks):
            problems.append(f"{oid}: {verdict} needs the judge_rank of one of the judge's revisions")
            continue
        sources = [o["text"] for o in packet["observations"] if o["id"] == oid]
        sources += [str(r.get("text", "")) for r in packet["judge_revisions"] if r.get("rank") == rank]
        quote = _squash(str(entry.get("quote", "")))
        if not quote or not any(quote in _squash(source) for source in sources):
            problems.append(f"{oid}: the quote must appear word for word in the observation or the cited revision")
            continue
        verdicts[oid] = {"verdict": verdict, "judge_rank": rank if verdict in NEEDS_RANK else None,
                         "reason": str(entry["reason"]).strip()}
    return {"status": "applied", "problems": problems, "verdicts": verdicts}


def analyze_round(root: Path, round_number: int) -> dict[str, Any]:
    """Each reviewer's observations for one round, each marked against the judge's latest round.

    The lexical crosswalk marks every observation; the revision-analyst's verdicts, when valid and current,
    replace the mark of the observations they cover (``basis: semantic``).
    """
    _check_round(round_number)
    state = pr.state(root)
    reviewers = state["rounds"][round_number - 1]["reviewers"]
    judge = _judge(root)
    judge_round = judge.get("round") if judge else None
    revisions = [r for r in (judge.get("revisions") or []) if isinstance(r, dict)] if judge else []
    semantic = {"status": "none", "problems": [], "verdicts": {}}
    if judge is not None and _verdict_file(root, round_number).is_file():
        try:
            semantic = check_semantic(root, round_number)
        except CycleError as missing:
            semantic = {"status": "no packet", "problems": [missing.message], "verdicts": {}}
    result: list[dict[str, Any]] = []
    for reviewer in reviewers:
        text, version = _reviewer_text(root, round_number, reviewer)
        observations: list[dict[str, Any]] = []
        for index, sentence in enumerate(extract_observations(text) if text else [], start=1):
            oid = f"{reviewer['id']}-o{index}"
            entry: dict[str, Any] = {"id": oid, "text": sentence, "basis": "lexical",
                                     "judge_rank": None, "judge_status": None, "similarity": 0.0}
            if judge is None:
                entry["status"] = "no judge round"
            else:
                best = max(revisions, key=lambda r: _similarity(sentence, str(r.get("text", ""))), default=None)
                score = round(_similarity(sentence, str(best.get("text", "")) if best else ""), 3)
                entry["similarity"] = score
                if best is not None and score >= COVER_THRESHOLD:
                    entry.update(status="covered", judge_rank=best.get("rank"), judge_status=best.get("status"))
                else:
                    entry["status"] = "new"
            verdict = semantic["verdicts"].get(oid)
            if verdict is not None:
                entry.update(status=verdict["verdict"], judge_rank=verdict["judge_rank"], basis="semantic",
                             reason=verdict["reason"])
            observations.append(entry)
        result.append({"id": reviewer["id"], "label": reviewer["label"], "version": version,
                       "text_extracted": text is not None, "observations": observations})
    applied = bool(semantic["verdicts"])
    return {"round": round_number, "judge_round": judge_round, "basis": "semantic" if applied else "lexical",
            "semantic": {"status": semantic["status"], "applied": len(semantic["verdicts"]),
                         "problems": semantic["problems"]},
            "reviewers": result}


def load_plan(root: Path) -> dict[str, Any] | None:
    path = Path(root) / PLAN_FILE
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _save_plan(root: Path, plan: dict[str, Any]) -> None:
    path = Path(root) / PLAN_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


def generate_plan(root: Path, round_number: int) -> dict[str, Any]:
    """A draft plan from the round's analysis: observations not yet answered, and unresolved judge revisions."""
    analysis = analyze_round(root, round_number)
    judge = _judge(root)
    revisions = [r for r in (judge.get("revisions") or []) if isinstance(r, dict)] if judge else []
    unresolved = {int(r["rank"]): r for r in revisions if str(r.get("status")) in UNRESOLVED and "rank" in r}
    items: list[dict[str, Any]] = []
    linked: set[int] = set()
    counter = 0

    def add(source: str, text: str, judge_rank: int | None) -> None:
        nonlocal counter
        counter += 1
        items.append({"id": f"p{counter}", "source": source, "text": text, "judge_rank": judge_rank,
                      "action": "", "status": "open"})

    for reviewer in analysis["reviewers"]:
        for observation in reviewer["observations"]:
            status, rank = observation["status"], observation["judge_rank"]
            if status in ("new", "no judge round"):
                add(f"reviewer:{reviewer['id']}", observation["text"], None)
            elif status == "partly covered":
                if rank in unresolved:
                    linked.add(int(rank))
                add(f"reviewer:{reviewer['id']}", observation["text"], int(rank) if rank is not None else None)
            elif status == "covered" and rank in unresolved:
                linked.add(int(rank))
                add(f"reviewer:{reviewer['id']}", observation["text"], int(rank))
    for rank, revision in sorted(unresolved.items()):
        if rank not in linked:
            add(f"judge:{rank}", str(revision.get("text", "")), rank)

    plan = {"schema": 1, "round": round_number, "status": "draft", "generated_at": _now(),
            "items": items, "history": [{"at": _now(), "action": "generate",
                                         "detail": f"{len(items)} item(s) from round {round_number}"}]}
    _save_plan(root, plan)
    return plan


def revise_plan(root: Path, op: str, *, item_id: str | None = None, text: str | None = None,
                action: str | None = None, status: str | None = None) -> dict[str, Any]:
    """Add, edit or drop a plan item. Items are never removed: a dropped item stays in the plan with its history."""
    plan = load_plan(root)
    if plan is None:
        raise CycleError("NO_PLAN", "there is no plan yet: generate it from a round first")
    if plan["status"] != "draft":
        raise CycleError("PLAN_APPROVED", "the plan is approved: generate a new plan to change it")
    if op == "add":
        if not text or not text.strip():
            raise CycleError("EMPTY_ITEM", "a plan item needs text")
        number = 1 + max((int(item["id"][1:]) for item in plan["items"]), default=0)
        plan["items"].append({"id": f"p{number}", "source": "operator", "text": text.strip(), "judge_rank": None,
                              "action": action or "", "status": "open"})
        detail = text.strip()
    else:
        item = next((i for i in plan["items"] if i["id"] == item_id), None)
        if item is None:
            raise CycleError("ITEM_NOT_FOUND", f"no plan item {item_id!r}")
        if op == "edit":
            if text is not None and text.strip():
                item["text"] = text.strip()
            if action is not None:
                item["action"] = action
            if status is not None:
                if status not in ("open", "addressed", "deferred"):
                    raise CycleError("INVALID_STATUS", "status is open, addressed or deferred")
                item["status"] = status
        elif op == "drop":
            item["status"] = "dropped"
        else:
            raise CycleError("INVALID_OPERATION", "operation is add, edit or drop")
        detail = item_id
    plan["history"].append({"at": _now(), "action": op, "detail": detail})
    _save_plan(root, plan)
    return plan


def _manuscript_files(root: Path) -> dict[str, Path]:
    files: dict[str, Path] = {}
    for name in ("paper/main.tex", "paper/refs.bib", "paper/main.pdf"):
        path = Path(root) / name
        if path.is_file():
            files[name] = path
    sections = Path(root) / "sections"
    if sections.is_dir():
        for path in sorted(sections.glob("*.md")):
            files[f"sections/{path.name}"] = path
    return files


def _snapshot(root: Path, directory: Path, manifest: dict[str, Any], plan: dict[str, Any] | None) -> dict[str, Any]:
    files = _manuscript_files(root)
    if "paper/main.tex" not in files:
        raise CycleError("MANUSCRIPT_MISSING", "paper/main.tex does not exist: there is no manuscript to snapshot")
    directory.mkdir(parents=True)
    recorded: dict[str, dict[str, Any]] = {}
    for relative, source in files.items():
        target = directory / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        data = target.read_bytes()
        recorded[relative] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    plan_sha = None
    if plan is not None:
        plan_bytes = json.dumps(plan, ensure_ascii=False, indent=2).encode("utf-8")
        (directory / "plan.json").write_bytes(plan_bytes)
        plan_sha = hashlib.sha256(plan_bytes).hexdigest()
    manifest = {**manifest, "created_at": _now(), "plan_sha256": plan_sha, "files": recorded}
    (directory / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def _iterations(root: Path) -> Path:
    return Path(root) / ITERATIONS_DIR


def approve_plan(root: Path, *, label: str = "iteration") -> dict[str, Any]:
    """Approve the draft plan: archive it, snapshot the manuscript as the next iteration, and list the next steps."""
    plan = load_plan(root)
    if plan is None:
        raise CycleError("NO_PLAN", "there is no plan yet: generate it from a round first")
    if plan["status"] != "draft":
        raise CycleError("PLAN_APPROVED", "this plan is already approved")
    if not any(item["status"] == "open" for item in plan["items"]):
        raise CycleError("PLAN_EMPTY", "the plan has no open item to approve")
    number = 1 + sum(1 for d in _iterations(root).glob("*-iteration") if d.is_dir()) if _iterations(root).is_dir() else 1
    plan.update(status="approved", approved_at=_now(), iteration=number)
    plan["history"].append({"at": _now(), "action": "approve", "detail": f"iteration {number}"})
    _save_plan(root, plan)
    directory = _iterations(root) / f"{number:02d}-iteration"
    manifest = _snapshot(root, directory, {"schema": 1, "label": label, "iteration": number,
                                           "round": plan["round"]}, plan)
    archive = Path(root) / PLANS_DIR
    archive.mkdir(parents=True, exist_ok=True)
    (archive / f"plan-{number:02d}.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"iteration": number, "path": str(directory), "files": sorted(manifest["files"]),
            "next_steps": NEXT_STEPS}


def record_submission(root: Path, *, journal: str = "", note: str = "") -> dict[str, Any]:
    """The manuscript as sent to the journal, recorded once as iteration 00."""
    directory = _iterations(root) / "00-submission"
    if directory.exists():
        raise CycleError("ALREADY_SUBMITTED", "the submission is already recorded and is never replaced")
    manifest = _snapshot(root, directory, {"schema": 1, "label": "submission", "iteration": 0,
                                           "journal": journal, "note": note}, None)
    return manifest


def list_iterations(root: Path) -> list[dict[str, Any]]:
    found = []
    base = _iterations(root)
    if not base.is_dir():
        return found
    for directory in sorted(base.iterdir()):
        manifest = directory / "manifest.json"
        if directory.is_dir() and manifest.is_file():
            found.append(json.loads(manifest.read_text(encoding="utf-8")))
    return found


def evaluate_draft(root: Path) -> dict[str, Any]:
    """Structure, sections found and missing, and a paper-type suggestion for the base draft."""
    draft = pr.state(root)["draft"]["latest"]
    if draft is None:
        raise CycleError("NO_DRAFT", "no draft has been uploaded yet")
    path = Path(root) / pr.REVISIONS_DIR / "draft" / f"v{int(draft['version']):02d}" / "text.md"
    if not path.is_file():
        raise CycleError("DRAFT_TEXT_MISSING", f"the draft's text was not extracted ({draft.get('text_status')})")
    text = path.read_text(encoding="utf-8", errors="replace")
    headings = re.findall(r"^#{1,4}\s+(.+)$", text, flags=re.MULTILINE)
    headings += re.findall(r"\\(?:section|chapter)\*?\{([^}]+)\}", text)
    found = [name for name in CORE_SECTIONS if any(name.lower() in h.lower() for h in headings)]
    missing = [name for name in CORE_SECTIONS if name not in found]
    from skills._core.paper_types import score as paper_type_score

    suggestion = paper_type_score.score(text[:20000])
    return {"format": draft.get("format"), "words": len(re.findall(r"\w+", text)), "headings": headings[:60],
            "sections_found": found, "sections_missing": missing,
            "paper_type": {"suggested": suggestion.get("suggested"), "confidence": suggestion.get("confidence")},
            "pending": list(PENDING_JUDGES)}


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="revision_cycle", description="Revision cycle: analysis, plan, iterations.")
    parser.add_argument("--root", default=".", help="the workspace root")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("analyze").add_argument("round", type=int)
    commands.add_parser("semantic-packet").add_argument("round", type=int)
    commands.add_parser("semantic-check").add_argument("round", type=int)
    commands.add_parser("plan-generate").add_argument("round", type=int)
    commands.add_parser("plan-show")
    revise = commands.add_parser("plan-revise")
    revise.add_argument("op", choices=["add", "edit", "drop"])
    revise.add_argument("--id", dest="item_id")
    revise.add_argument("--text")
    revise.add_argument("--action")
    approve = commands.add_parser("plan-approve")
    approve.add_argument("--label", default="iteration")
    submit = commands.add_parser("submit")
    submit.add_argument("--journal", default="")
    submit.add_argument("--note", default="")
    commands.add_parser("iterations")
    commands.add_parser("evaluate-draft")
    take = commands.add_parser("coauthor-import", help="read the comments of an annotated PDF into a table")
    take.add_argument("pdf")
    take.add_argument("--by", default="", help="who annotated it")
    commands.add_parser("coauthor-show", help="one coauthor round, the latest by default").add_argument(
        "round", type=int, nargs="?")
    answer = commands.add_parser("coauthor-set", help="record what was done with one comment")
    answer.add_argument("round", type=int)
    answer.add_argument("comment_id", metavar="id")
    answer.add_argument("--state", required=True, choices=list(coauthor_round.STATES))
    answer.add_argument("--answer")
    answer.add_argument("--block", help="the block it concerns, when the import guessed wrong")
    args = parser.parse_args(argv)
    root = Path(args.root).expanduser().resolve()
    try:
        if args.command == "analyze":
            output = analyze_round(root, args.round)
        elif args.command == "semantic-packet":
            output = semantic_packet(root, args.round)
        elif args.command == "semantic-check":
            output = check_semantic(root, args.round)
        elif args.command == "plan-generate":
            output = generate_plan(root, args.round)
        elif args.command == "plan-show":
            output = load_plan(root)
        elif args.command == "plan-revise":
            output = revise_plan(root, args.op, item_id=args.item_id, text=args.text, action=args.action)
        elif args.command == "plan-approve":
            output = approve_plan(root, label=args.label)
        elif args.command == "submit":
            output = record_submission(root, journal=args.journal, note=args.note)
        elif args.command == "iterations":
            output = list_iterations(root)
        elif args.command == "coauthor-import":
            output = coauthor_round.import_pdf(root, Path(args.pdf), by=args.by)
        elif args.command == "coauthor-show":
            output = coauthor_round.load(root, args.round)
        elif args.command == "coauthor-set":
            output = coauthor_round.set_comment(root, args.round, args.comment_id, state=args.state, answer=args.answer,
                                                block=args.block)
        else:
            output = evaluate_draft(root)
    except (CycleError, coauthor_round.CoauthorError) as refusal:
        print(json.dumps({"ok": False, "code": refusal.code, "message": refusal.message}, ensure_ascii=False))
        return 2
    print(json.dumps({"ok": True, "result": output}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

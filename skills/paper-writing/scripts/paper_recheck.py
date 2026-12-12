"""paper_recheck: judge the blocks a whole-paper revision left unjudged.

`write` judges a draft before it reaches `main.tex`. A revision that touches
most of the paper also moves prose with `substitute` and `humanize`, which
judge nothing, and has no bound draft to hand to `write`. `recheck` closes that
gap over the text already on disk:

- with no block, it lists every written block as `judged`, `stale` (its text or
  its contract changed since it was judged) or `unjudged`;
- with a block, it runs the deterministic prose checks and returns the
  disqualifiers the contract judge must rule on, the same list
  `write --precheck` gives;
- with the judge's account (`--audit`), it reconciles it the way `write` does
  and records the outcome against the block's digest and its contract's.

It never edits `main.tex`, spends no attempt of `write`'s budget, and does not
reconcile evidence: a claim a revision adds still needs its source, so a block
with new claims goes through `write`.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_audit  # noqa: E402
import paper_block  # noqa: E402
import paper_region  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_core" / "implementation"))
from impl_refusals import Refused  # noqa: E402


def _ledger_path(paper_dir: Path) -> Path:
    return Path(paper_dir) / ".paper-writing" / "judgments.json"


def read_ledger(paper_dir: Path) -> dict:
    try:
        data = json.loads(_ledger_path(paper_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def record(paper_dir: Path, block_id: str, digest: str, contract_prose: str, *, via: str, fired: list = (),
           clock=paper_region.default_clock) -> dict:
    """One judged block: its text's digest, its contract's, and the bullets that fired (empty: clear)."""
    entry = {"digest": digest, "contract": hashlib.sha256(contract_prose.encode("utf-8")).hexdigest(),
             "via": via, "fired": list(fired), "judged_at": clock()}
    path = _ledger_path(paper_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({**read_ledger(paper_dir), block_id: entry}, ensure_ascii=False, indent=1), encoding="utf-8")
    return entry


def block_text(paper_dir: Path, block_id: str) -> tuple[str, str]:
    """`(body, digest)` of a written block. `BLOCK_ABSENT` when it is not open, `RECHECK_BLOCK_EMPTY` with no text."""
    data = paper_block.resolve_main_tex(paper_dir).read_bytes()
    pair = paper_block.parse(data).pairs.get(block_id)
    if pair is None:
        raise Refused("BLOCK_ABSENT", f"{block_id} has no marker pair in main.tex")
    begin, end = pair
    body = data[begin["end"]:end["start"]]
    if not body.strip():
        raise Refused("RECHECK_BLOCK_EMPTY", f"{block_id} is open and empty: `write` it first")
    return body.decode("utf-8"), hashlib.sha256(body).hexdigest()


def overview(paper_dir: Path, contracts: dict[str, str]) -> dict:
    """Every written block with its state. `contracts` maps a block id to its contract's prose; a block no contract
    declares reads `undeclared`."""
    data = paper_block.resolve_main_tex(paper_dir).read_bytes()
    ledger = read_ledger(paper_dir)
    blocks = []
    for block_id, (begin, end) in paper_block.parse(data).pairs.items():
        body = data[begin["end"]:end["start"]]
        if not body.strip():
            continue
        entry, prose = ledger.get(block_id), contracts.get(block_id)
        changed = []
        if entry:
            changed += ["text"] if entry["digest"] != hashlib.sha256(body).hexdigest() else []
            changed += ["contract"] if prose is not None and entry["contract"] != hashlib.sha256(
                prose.encode("utf-8")).hexdigest() else []
        state = "undeclared" if prose is None else "unjudged" if not entry else "stale" if changed \
            else "fired" if entry["fired"] else "judged"
        blocks.append({"block": block_id, "state": state, **({"changed": changed} if changed else {}),
                       **({"via": entry["via"]} if entry else {})})
    states = [b["state"] for b in blocks]
    return {"blocks": blocks, "counts": {s: states.count(s) for s in ("judged", "fired", "stale", "unjudged", "undeclared")},
            "owed": [b["block"] for b in blocks if b["state"] in ("fired", "stale", "unjudged")]}


def recheck(paper_dir: Path, contract, audit_account: dict | None) -> dict:
    """One block. `contract` is the `paper_write.BlockContract` `write` would use."""
    import paper_write  # noqa: PLC0415
    body, digest = block_text(paper_dir, contract.block_id)
    draft = {"latex": body, "bindings": []}
    language = paper_write._stage_prose_checks(paper_dir, contract, draft)
    common = {"block": contract.block_id, "digest": digest, "evidence": "not reconciled", "language": language}
    if audit_account is None:
        bullets = paper_audit.extract_disqualifiers(contract.contract_prose, source_name=contract.contract_source)
        return {"outcome": "to-judge", **common, "latex": body,
                "disqualifiers": paper_audit.applicable_disqualifiers(bullets, contract.block_id, contract.declared_blocks)}
    result = paper_write._stage_contract_audit(contract, draft, audit_account)
    fired = [{"bullet": e["bullet"], "span": e["span"]} for e in result["fired"]]
    record(paper_dir, contract.block_id, digest, contract.contract_prose, via="recheck", fired=fired)
    return {"outcome": "fired" if fired else "judged", **common, "fired": fired, "verdicts": result["verdicts"]}

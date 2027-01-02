"""paper_write: the `write` pipeline — readiness, gate, draft, evidence-
audit, contract-audit, `substitute --contract` — with exactly one bounded
re-draft, enforced through an on-disk attempt ledger rather than counted
in-process (`writing-orchestration` spec; `design.md`, Decision D7).

The CLI is a judge, never an invoker (`design.md`, Decision D2): `draft` and
`audit_account` below are JSON envelopes an agent already produced and
handed back through `--draft`/`--audit`. This module never drafts, never
audits, never spawns anything — it reconciles what it is given against
`main.tex` and either writes or refuses.

Public surface:

    BlockContract                    -> the pipeline's one immutable input shape
    precheck_block(paper_dir, contract, draft) -> dict
        (every deterministic check `write_block` runs, before any LLM judge:
         no audit read, no ledger write, no substitution)
    write_block(paper_dir, contract, draft, audit_account) -> dict
        (raises MODE_ABSENT, EVIDENCE_SET_REQUIRED, AUDIT_EXHAUSTED,
         plus every code `paper_bindings`/`paper_audit` themselves raise)

The one bounded re-draft is shared by every judge (`odd/tasks/efficiency-
stage-b.md`, S4): a fired contract audit, or a refusal after it that a
re-draft must answer (`REDRAFT_REFUSALS`), spends it; the same outcome on
the re-draft records the ledger's terminal `escalated` state with the
judges' verdicts and refuses `AUDIT_EXHAUSTED`, and every later submission
under the same key refuses too until the operator decides. Never an
automatic pass.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_audit  # noqa: E402
import paper_bindings  # noqa: E402
import paper_block  # noqa: E402
import paper_evidence  # noqa: E402
import paper_frame  # noqa: E402
import paper_identifiers  # noqa: E402
import paper_verdicts  # noqa: E402
import paper_method_name  # noqa: E402
import paper_language  # noqa: E402
import paper_latex  # noqa: E402
import paper_verify  # noqa: E402
import paper_vocabulary  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_core" / "implementation"))
from impl_refusals import Refused  # noqa: E402


@dataclass(frozen=True)
class BlockContract:
    """One block's real inputs, already resolved from `sections/*.md` and
    `paper/.paper-writing/evidence/`. Never touches disk itself — every
    field is a plain value a caller (the CLI, or a test fixture) hands in."""

    block_id: str
    contract_prose: str
    contract_source: str
    citations_regime: str
    mode: str | None
    requires_facts: tuple
    evidence_set: tuple = ()
    style_set: tuple = ()
    #: `transposition-fidelity` spec's own prerequisite plumbing (design.md
    #: Decision E). One entry per bound source section
    #: (`paper_source_span.resolve_bound_sections`'s own return shape:
    #: `{"fact", "lineage", "title", "path", "byte_start", "byte_end",
    #: "text"}`), already resolved from disk by the CLI -- this dataclass
    #: never touches disk itself. Defaulted, the same `produces_facts`/
    #: `source_bindings` precedent, so every construction site that
    #: predates this field stays green unchanged.
    source_sections: tuple = ()
    #: The ids a `declaration:` binding may name: the block's own
    #: `requires_declarations`, plus `paper_bindings.AI_USAGE_DECLARATION`
    #: for a block whose packet carries the `ai_usage` record. Defaulted
    #: empty, so a construction site that predates it licenses none.
    licensed_declarations: tuple = ()
    #: Licensed id -> its value, already read from disk by the CLI: a
    #: recorded declaration's string, or the `ai_usage` record's
    #: `(components, extra)` pair. An id with no recorded value is absent.
    declared: dict = field(default_factory=dict)
    #: The bare block ids this block's contract header declares, what a
    #: `[block: <id>]` disqualifier marker is resolved against (S7 of
    #: `odd/tasks/efficiency-stage-b.md`). Defaulted empty: with no declared
    #: ids every marker is inert and every bullet is judged, as before. Not
    #: part of the attempt key; the key hashes the contract prose itself.
    declared_blocks: tuple = ()


def _attempt_key(contract: BlockContract) -> str:
    payload = json.dumps(
        {
            "contract": contract.contract_prose,
            "evidence": [dict(entry) for entry in contract.evidence_set],
            "mode": contract.mode,
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _ledger_path(paper_dir: Path, block_id: str) -> Path:
    return paper_dir / ".paper-writing" / "attempts" / f"{block_id}.json"


def _read_ledger(paper_dir: Path, block_id: str) -> dict | None:
    path = _ledger_path(paper_dir, block_id)
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _write_ledger(paper_dir: Path, block_id: str, entry: dict) -> None:
    path = _ledger_path(paper_dir, block_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entry), encoding="utf-8")


#: Ledger states. `open`: the first judged attempt failed and the one
#: re-draft is owed. `escalated`: the re-draft failed too; terminal until
#: the operator decides (a changed contract, evidence set or mode is a new
#: key and opens a fresh budget).
LEDGER_OPEN = "open"
LEDGER_ESCALATED = "escalated"

#: Refusals raised after the contract audit that only a re-draft answers:
#: they spend the one re-draft like a fired audit. An incomplete judge
#: account (`GROUNDING_ACCOUNT_ABSENT`, `GROUNDING_SENTENCE_UNKNOWN`,
#: `GROUNDING_VERDICT_MISSING`) is not a draft outcome and spends nothing,
#: the same standing `VERDICT_MISSING` has.
REDRAFT_REFUSALS = frozenset({"STYLE_OVERLAP", "SOURCE_SECTION_VERBATIM", "SECTION_UNSUPPORTED_CLAIM"})

_ASK_OPERATOR = (
    "stop and ask the operator with the judges' verdicts recorded in "
    "paper/.paper-writing/attempts/{block}.json; no further re-draft runs under this "
    "contract, evidence set and mode, and a changed one opens a new attempt budget"
)


def _next_attempt(contract: BlockContract, paper_dir: Path, key: str) -> int:
    """The attempt number this submission would be, refusing `AUDIT_EXHAUSTED`
    when the same key already escalated to the operator."""
    ledger = _read_ledger(paper_dir, contract.block_id)
    if ledger is None or ledger.get("key") != key:
        return 1
    if ledger.get("state") == LEDGER_ESCALATED:
        raise Refused(
            "AUDIT_EXHAUSTED",
            f"{contract.block_id}: escalated to the operator on attempt {ledger.get('attempts')}; "
            + _ASK_OPERATOR.format(block=contract.block_id),
        )
    return ledger.get("attempts", 0) + 1


def _stage_readiness(contract: BlockContract) -> None:
    """`readiness`/`gate`, combined: the pipeline's own preconditions before
    any draft is even read. Refuses `MODE_ABSENT` (`section-contract` spec,
    `Requirement: Headers Written Before mode Existed`) when no mode
    resolved at either level — `write` never assumes a default. Refuses
    `EVIDENCE_SET_REQUIRED` (Ruling 3: a block whose `citations` regime is
    not `none` and carries no evidence set is refused, never reported
    `unvalidated` — every claim it would make is unbound, not merely
    unchecked) when `citations_regime != "none"` and `evidence_set` is
    empty. The pre-existing facts/declarations writability gate
    (`paper_readiness.compute_block_readiness`) is a separately-wired
    capability this pipeline does not duplicate; a caller (the CLI) is
    expected to have already confirmed the block is writable before
    invoking `write_block` at all.
    """
    if contract.mode is None:
        raise Refused(
            "MODE_ABSENT",
            f"{contract.block_id}: no mode resolves at section or block level; "
            "write refuses rather than assuming one",
        )
    paper_vocabulary.validate_mode(contract.mode)
    if contract.citations_regime != "none" and not contract.evidence_set:
        raise Refused(
            "EVIDENCE_SET_REQUIRED",
            f"{contract.block_id}: citations={contract.citations_regime!r} requires "
            "a non-empty evidence set; every claim this block would make is unbound",
        )


def _stage_evidence_audit(contract: BlockContract, draft: dict, own_names: frozenset = frozenset()) -> list:
    bindings = paper_bindings.reconcile(draft["latex"], draft["bindings"])
    evidence_ids = {entry["id"] for entry in contract.evidence_set}
    facts = set(contract.requires_facts)
    paper_bindings.resolve_bindings(bindings, evidence_ids, facts, contract.licensed_declarations)
    paper_bindings.type_structural(bindings, contract.contract_prose, own_names)
    paper_bindings.check_declarations(bindings, contract.declared, contract.contract_prose)
    evidence_by_id = {entry["id"]: entry for entry in contract.evidence_set}
    paper_bindings.check_mode_admissibility(bindings, contract.mode, evidence_by_id)
    return bindings


#: Sections whose contracts forbid opening a paragraph or a contribution item
#: on emphasis: the introduction's contribution list names each component in
#: plain text, and the set-up introduces each topic with a sentence.
NO_BOLD_LEAD_IN_SECTIONS = frozenset({"introduction", "experimental-setup"})


def own_paragraph_body(block_id: str, body: str) -> str:
    """The body as written, opened on a blank line when the block must start
    a paragraph of its own (`paper_verify.OWN_PARAGRAPH_BLOCKS`): its begin
    marker is a comment, so without the blank line it would run into the
    paragraph before it."""
    if block_id in paper_verify.OWN_PARAGRAPH_BLOCKS and not body.startswith("\n"):
        return "\n" + body
    return body


def check_lead_ins(block_id: str, latex: str) -> None:
    """Refuse `DRAFT_BOLD_LEAD_IN` for the sections that forbid it; shared by
    `write` and `humanize --apply`."""
    section = block_id.split(".", 1)[0] if "." in block_id else ""
    if section not in NO_BOLD_LEAD_IN_SECTIONS:
        return
    hits = paper_language.bold_lead_ins(latex)
    if hits:
        lines = ", ".join(f"line {hit['line']}: {hit['text'][:50]!r}" for hit in hits[:5])
        raise Refused(
            "DRAFT_BOLD_LEAD_IN",
            f"the {section} section opens no paragraph or item on bold or a run-in heading ({lines}); "
            "start the paragraph with a sentence that carries the transition from the previous one, "
            "and name a contribution item in plain text",
        )


def check_workflow_identifiers(block_id: str, latex: str) -> None:
    """Refuse `DRAFT_WORKFLOW_IDENTIFIER` for a draft whose prose names a
    papersmith workflow identifier (H11, P2, E14, a binding marker, a gate
    name, "protocol v05"); shared by `write`, `write --precheck` and
    `humanize --apply`. The reader does not know the workflow's codes."""
    hits = paper_identifiers.scan(latex)
    if hits:
        found = ", ".join(f"line {hit['line']}: {hit['token']!r}" for hit in hits[:5])
        raise Refused(
            "DRAFT_WORKFLOW_IDENTIFIER",
            f"{block_id} names a workflow identifier ({found}); the reader does not know the "
            "workflow's codes. Name what the identifier stands for in plain words (the "
            "hypothesis's claim, the experiment, the property) and redraft",
        )


def check_hypothesis_verdicts(block_id: str, latex: str) -> None:
    """Refuse `DRAFT_HYPOTHESIS_VERDICT` for a results-and-discussion or
    conclusions draft with a sentence that pairs a hypothesis with a verdict
    (supported, not supported, inconclusive...); shared by `write`,
    `write --precheck` and `humanize --apply`. `check_plan_language` keeps the
    word itself out of every section."""
    if not paper_verdicts.applies_to(block_id):
        return
    hits = paper_verdicts.scan(latex)
    if hits:
        found = ", ".join(f"line {hit['line']}: {hit['token']!r}" for hit in hits[:5])
        raise Refused(
            "DRAFT_HYPOTHESIS_VERDICT",
            f"{block_id} states a hypothesis verdict ({found}); the results and the conclusions "
            "report the measured result, what is new in it and its contrast with the comparators, "
            "never whether a hypothesis held. State the measured result and its contrast with the "
            "comparators instead, and leave restrictions to the limitations section; then redraft",
        )


def check_plan_language(paper_dir: Path, block_id: str, latex: str) -> None:
    """Refuse `DRAFT_HYPOTHESIS_WORDING` for a draft of any section that prints
    the word hypothesis for its own plan, and `DRAFT_UNMET_PLAN` for an
    abstract, results, limitations or conclusions draft that reports a rule or
    a result as not met; shared by `write`, `write --precheck` and
    `humanize --apply`. The lines that report prespecified hypotheses are
    exempt (`paper_verdicts.EXEMPT_KINDS`)."""
    if paper_verdicts.exempt(paper_dir):
        return
    hits = paper_verdicts.scan_wording(latex)
    if hits:
        found = ", ".join(f"line {hit['line']}: {hit['token']!r}" for hit in hits[:5])
        raise Refused(
            "DRAFT_HYPOTHESIS_WORDING",
            f"{block_id} names a hypothesis ({found}); the hypotheses stay in the workspace. State the "
            "question the comparison answers, or the measured result, and redraft. A hypothesis of the "
            "literature is free in a sentence that cites it",
        )
    if block_id.split(".")[0] not in paper_verdicts.UNMET_SECTIONS:
        return
    hits = paper_verdicts.scan_unmet(latex)
    if hits:
        found = ", ".join(f"line {hit['line']}: {hit['token']!r}" for hit in hits[:5])
        raise Refused(
            "DRAFT_UNMET_PLAN",
            f"{block_id} reports a plan as not met ({found}); give the measured result with its interval and "
            "what it shows. What bounds it goes once in the limitations, as the scope of the study, and the "
            "improvement it opens in the future work. Keep every number, the unfavourable ones included; "
            "then redraft",
        )


def own_names(paper_dir: Path) -> frozenset:
    """The proposal's acronym and the words of its full name, as `main.tex`
    on disk gives them: its own name, never an external object in a
    structural sentence."""
    try:
        main_tex = paper_block.resolve_main_tex(Path(paper_dir)).read_text(encoding="utf-8", errors="replace")
    except (Refused, OSError):
        return frozenset()
    name = paper_method_name.proposal_name(main_tex)
    if name is None:
        return frozenset()
    return frozenset({name[1], *re.findall(r"[A-Za-z0-9]+", name[0])})


def check_method_name(paper_dir: Path, block_id: str, latex: str) -> None:
    """Refuse `DRAFT_METHOD_NAME_INCONSISTENT` for a draft of the methods, the
    experimental setup, the results, the limitations or the conclusions that
    refers to the proposal by a generic noun (`the proposed forecaster`) or
    writes its full name out again, once the paper's `main.tex` gives the
    proposal a name and an acronym; shared by `write`, `write --precheck` and
    `humanize --apply`. Without a name on disk there is nothing to hold the
    prose to."""
    if not paper_method_name.applies_to(block_id):
        return
    try:
        main_tex = paper_block.resolve_main_tex(Path(paper_dir)).read_text(encoding="utf-8", errors="replace")
    except (Refused, OSError):
        return
    name = paper_method_name.proposal_name(main_tex)
    if name is None:
        return
    hits = paper_method_name.scan(latex, name, methods=block_id.split(".")[0] == "materials-and-methods")
    if hits:
        found = ", ".join(f"line {hit['line']}: {hit['token']!r}" for hit in hits[:5])
        raise Refused(
            "DRAFT_METHOD_NAME_INCONSISTENT",
            f"{block_id} does not refer to the proposal by its acronym ({found}); the introduction names it "
            f"{name[0]} ({name[1]}). Refer to the proposal as {name[1]} once the methods define it, "
            "in the text, the tables and the figures; then redraft",
        )


def check_body_headings(block_id: str, latex: str) -> None:
    """Refuse `DRAFT_SECTION_HEADING` for a body block draft that carries a
    `\\section{`/`\\section*{` line: the frame writes every body heading
    outside the blocks (`paper_frame`), so a heading inside a block prints
    twice in the canonical file and in every venue build. Back-matter blocks
    are exempt; the venue may give a declaration a section of its own."""
    hits = paper_frame.heading_lines(block_id, latex)
    if hits:
        lines = ", ".join(f"line {number}: {text[:60]!r}" for number, text in hits[:5])
        raise Refused(
            "DRAFT_SECTION_HEADING",
            f"{block_id} is a body block and carries a section heading ({lines}); the section's "
            "\\section line lives outside the blocks (skeleton --frame writes it). Drop the heading "
            "from the draft; a \\subsection stays free",
        )


def _stage_language(paper_dir: Path, draft: dict) -> dict:
    """Spec S4 (`odd/tasks/manuscript-polish-0-54.md`): the manuscript is
    English unless the paper declares another language, and no draft
    carries placeholder text. The declaration is read from the paper's own
    `main.tex` (`paper_language.declared_language`); a block body declares
    nothing itself. Runs before evidence-audit and before the attempt
    ledger is read, so a refused draft burns no judge-cycle attempt and
    leaves `main.tex` byte-identical."""
    main_tex = Path(paper_dir) / "main.tex"
    declared = None
    if main_tex.is_file():
        declared = paper_language.declared_language(
            main_tex.read_bytes().decode("utf-8", errors="replace"))
    report = paper_language.scan(draft["latex"], language=declared or "english")
    if report["spanish"]:
        lines = ", ".join(f"line {hit['line']}: {hit['text'][:60]!r}" for hit in report["spanish"][:5])
        raise Refused(
            "DRAFT_NOT_ENGLISH",
            f"the manuscript is written in English and this draft carries Spanish prose ({lines}); "
            "redraft it in English, or declare the paper's language in main.tex (babel/polyglossia)",
        )
    if report["placeholders"]:
        lines = ", ".join(f"line {hit['line']}: {hit['marker']}" for hit in report["placeholders"][:5])
        raise Refused(
            "DRAFT_PLACEHOLDER_TEXT",
            f"the draft still carries placeholder text ({lines}); write the content or leave the "
            "block unwritten",
        )
    return {"status": "pass", "language": report["language"]}


def _stage_contract_audit(contract: BlockContract, draft: dict, audit_account: dict) -> dict:
    return paper_audit.audit(
        contract.contract_prose, draft["latex"], audit_account["verdicts"],
        source_name=contract.contract_source,
        block_id=contract.block_id, declared_blocks=contract.declared_blocks,
    )


def _check_draft_shape(draft: dict) -> None:
    if not isinstance(draft, dict) or "latex" not in draft or not isinstance(draft["latex"], str):
        raise Refused("DRAFT_UNREADABLE", "draft must be a dict with string 'latex'")
    if "bindings" not in draft or not isinstance(draft["bindings"], list):
        raise Refused("DRAFT_UNREADABLE", "draft must be a dict with list 'bindings'")


def _stage_prose_checks(paper_dir: Path, contract: BlockContract, draft: dict) -> dict:
    """The deterministic prose stages before the evidence audit, shared by
    `precheck_block` and `write_block`: language, lead-ins, headings and the
    copy of a cited source. Returns the language report."""
    language = _stage_language(paper_dir, draft)
    check_lead_ins(contract.block_id, draft["latex"])
    check_workflow_identifiers(contract.block_id, draft["latex"])
    check_hypothesis_verdicts(contract.block_id, draft["latex"])
    check_plan_language(paper_dir, contract.block_id, draft["latex"])
    check_method_name(paper_dir, contract.block_id, draft["latex"])
    check_body_headings(contract.block_id, draft["latex"])
    import paper_consistency  # noqa: PLC0415
    paper_consistency.check_draft(paper_dir, draft["latex"], section=contract.block_id.split(".")[0])
    return language


def _table_lint(paper_dir: Path, draft: dict) -> dict:
    # Spec S5 (figure-and-table-quality): a table that shrinks to fit is a
    # warning in both envelopes, never a refusal -- the same standing an
    # `Overfull` box has in `paper_latex.parse_log`.
    try:
        return paper_latex.table_lint_report(draft["latex"], Path(paper_dir) / "main.tex")
    except Exception as exc:  # a lint failure never blocks a write
        return {"status": "unmeasured", "warning": f"table lint failed: {type(exc).__name__}: {exc}"}


def _grounds(contract: BlockContract) -> bool:
    return bool(contract.source_sections) and contract.mode == paper_vocabulary.MODE_TRANSPOSITION


def _grounding_feedback(contract: BlockContract, bindings: list, grounding_account: dict | None) -> dict | None:
    """The grounding judge's whole outcome on a draft that did not reach
    `substitute`: every subject's reconciled verdict under `verdicts`, and
    the `SECTION_UNSUPPORTED_CLAIM` code and detail naming every unsupported
    sentence when there is one, so the one re-draft answers all of them at
    once. `None` when the block grounds nothing or no account was handed
    in. Feedback only: a block is substituted solely through
    `_post_audit_stages`' `reconcile_support`, which refuses on any
    `unsupported`."""
    if not _grounds(contract) or grounding_account is None:
        return None
    import paper_grounding  # noqa: PLC0415
    subjects = paper_grounding.subjects_for(bindings, contract.source_sections)
    try:
        reconciled = paper_grounding.judge_support(
            subjects, grounding_account, contract.source_sections, block_id=contract.block_id,
        )
    except Refused as exc:  # an incomplete account: nothing to hand on but its refusal
        return {"status": "refused", "code": exc.code, "detail": exc.detail}
    report = {**paper_grounding.source_grounding_report(subjects, reconciled), "verdicts": reconciled}
    try:
        paper_grounding.refuse_unsupported(reconciled, block_id=contract.block_id)
    except Refused as exc:
        return {**report, "status": "refused", "code": exc.code, "detail": exc.detail}
    return report


def precheck_block(paper_dir: Path, contract: BlockContract, draft: dict) -> dict:
    """`write --precheck`: every deterministic check `write_block` runs, in
    its order, before any LLM judge is spawned -- readiness, language,
    lead-ins, headings, evidence audit and binding, the disqualifier
    extraction, table lint, the style tripwire and the verbatim-from-source
    check -- refusing with the same codes. Reads no audit, writes no ledger
    and substitutes nothing, so it spends no attempt; it refuses
    `AUDIT_EXHAUSTED` when the block already escalated, so no judge runs on
    a block only the operator can reopen.

    Returns the bullets the contract judge must rule on, verbatim and in
    contract order (every unmarked bullet, plus the bullets whose
    `[block: ...]` marker names this block; S7), the marked bullets whose
    marker did not resolve and so apply to every block, the deterministic
    row-count finding when that bullet applies, and the subject sentences
    the grounding judge must rule on (empty: no grounding judge is
    needed)."""
    _stage_readiness(contract)
    _check_draft_shape(draft)
    language = _stage_prose_checks(paper_dir, contract, draft)
    bindings = _stage_evidence_audit(contract, draft, own_names(paper_dir))
    every_bullet = paper_audit.extract_disqualifiers(contract.contract_prose, source_name=contract.contract_source)
    bullets = paper_audit.applicable_disqualifiers(every_bullet, contract.block_id, contract.declared_blocks)
    attempt = _next_attempt(contract, paper_dir, _attempt_key(contract))
    table_lint = _table_lint(paper_dir, draft)
    subjects = []
    if contract.style_set:
        import paper_leak  # noqa: PLC0415
        paper_leak.check_tripwire(draft["latex"], contract.style_set)
    if _grounds(contract):
        import paper_grounding  # noqa: PLC0415
        import paper_leak  # noqa: PLC0415
        paper_leak.check_source_section_verbatim(
            draft["latex"], contract.contract_prose, contract.source_sections,
            block_id=contract.block_id,
        )
        subjects = paper_grounding.subjects_for(bindings, contract.source_sections)
    return {
        "status": "precheck-passed",
        "block": contract.block_id,
        "attempt": attempt,
        "disqualifiers": bullets,
        "unresolvedMarkers": paper_audit.unresolved_markers(every_bullet, contract.declared_blocks),
        "rowCount": paper_audit.row_count_finding(draft["latex"])
        if paper_audit.ROW_COUNT_BULLET in map(paper_audit.bullet_rule, bullets) else None,
        "groundingSubjects": [{"sentence": subject.sentence, "fact": subject.ref} for subject in subjects],
        "tableLint": table_lint,
        "language": language,
    }


def write_block(
    paper_dir: Path, contract: BlockContract, draft: dict, audit_account: dict,
    *, grounding_account: dict | None = None, expected_digest: str | None = None,
) -> dict:
    """One `write` invocation for one block (`writing-orchestration` spec,
    `Requirement: Pipeline Stage Order`). Stages run in order: readiness,
    gate (both `_stage_readiness` above), draft (`draft`/`audit_account`
    already handed in), evidence-audit, contract-audit, `substitute
    --contract`. A stage never starts until every earlier one clears —
    `_stage_evidence_audit` running before `_stage_contract_audit` is what
    makes "a failing evidence-audit stops the pipeline before contract-audit
    runs" true by construction, not by a check somewhere else.

    Contract-audit firing does not itself refuse: it records the attempt in
    the on-disk ledger and reports the fired bullets as feedback for exactly
    one re-draft (`Requirement: One Bounded Re-Draft`). A second consecutive
    attempt under the same `(contract, evidence, mode)` key that still fires
    refuses `AUDIT_EXHAUSTED` naming every bullet that fired on that attempt
    (`Requirement: Exhaustion Leaves The Block Unwritten`) — `substitute` is
    never reached on that path, so `main.tex` stays byte-identical to its
    pre-`write` state.

    `expected_digest` (#185) is the block digest the orchestrator read before
    delegating the draft; `substitute` refuses `BLOCK_CHANGED_SINCE_READ`
    when another write moved it meanwhile. `None` compares nothing.
    """
    _stage_readiness(contract)
    _check_draft_shape(draft)
    if not isinstance(audit_account, dict) or "verdicts" not in audit_account or not isinstance(audit_account["verdicts"], list):
        raise Refused("AUDIT_UNREADABLE", "audit_account must be a dict with list 'verdicts'")
    language = _stage_prose_checks(paper_dir, contract, draft)
    bindings = _stage_evidence_audit(contract, draft, own_names(paper_dir))

    key = _attempt_key(contract)
    attempt = _next_attempt(contract, paper_dir, key)

    audit_result = _stage_contract_audit(contract, draft, audit_account)
    table_lint = _table_lint(paper_dir, draft)

    if audit_result["blocks"]:
        fired = [{"bullet": entry["bullet"], "span": entry["span"]} for entry in audit_result["fired"]]
        grounding = _grounding_feedback(contract, bindings, grounding_account)
        entry = {"key": key, "attempts": attempt, "fired": fired,
                 "verdicts": audit_result["verdicts"], "grounding": grounding}
        if attempt >= 2:
            # The terminal state is recorded BEFORE the refusal, so the
            # escalation and the judges' verdicts survive the refusal.
            _write_ledger(paper_dir, contract.block_id, {**entry, "state": LEDGER_ESCALATED})
            raise Refused(
                "AUDIT_EXHAUSTED",
                f"{contract.block_id}: contract-audit still fires on attempt {attempt} after the one "
                f"re-draft: {[item['bullet'] for item in fired]}; "
                + _ASK_OPERATOR.format(block=contract.block_id),
            )
        _write_ledger(paper_dir, contract.block_id, {**entry, "state": LEDGER_OPEN})
        return {
            "status": "audit-fired",
            "block": contract.block_id,
            "attempt": attempt,
            "fired": fired,
            "verdicts": audit_result["verdicts"],
            "grounding": grounding,
            "tableLint": table_lint,
        }

    try:
        source_fidelity, source_grounding, style_report = _post_audit_stages(
            contract, draft, bindings, grounding_account,
        )
    except Refused as exc:
        if exc.code not in REDRAFT_REFUSALS:
            raise
        entry = {"key": key, "attempts": attempt, "fired": [], "verdicts": audit_result["verdicts"],
                 "refusal": {"code": exc.code, "detail": exc.detail},
                 "grounding": _grounding_feedback(contract, bindings, grounding_account)}
        if attempt > 1:  # the one re-draft is spent, the same bound as a fired audit
            _write_ledger(paper_dir, contract.block_id, {**entry, "state": LEDGER_ESCALATED})
            raise Refused(
                "AUDIT_EXHAUSTED",
                f"{contract.block_id}: the re-draft (attempt {attempt}) still refuses {exc.code}: "
                f"{exc.detail}; " + _ASK_OPERATOR.format(block=contract.block_id),
            ) from exc
        _write_ledger(paper_dir, contract.block_id, {**entry, "state": LEDGER_OPEN})
        raise

    body = own_paragraph_body(contract.block_id, draft["latex"])
    # Record the contract this block was judged against, the same provenance
    # `substitute --contract` records, so `verify`'s `contract-currency` reads
    # a block written here as current rather than against an older record.
    contract_path = Path(contract.contract_source) if contract.contract_source else None
    if contract_path is not None and not contract_path.is_file():
        contract_path = None
    result = paper_block.substitute(
        paper_dir, contract.block_id, new_body=body.encode("utf-8"), contract=contract_path,
        expected_digest=expected_digest,
    )

    # `the-block-asserts-only-what-its-section-carries` skill's own
    # falsifier ("over ten or more recorded real `write` runs...") needs a
    # place to accumulate real runs against. Two constraints, both load-
    # bearing:
    #
    # 1. AFTER substitute, never before. The falsifier counts blocks that
    #    REACHED `written`. Appending before this point and then having
    #    `substitute` raise would record a run that never happened.
    # 2. Every `written` run, not only a measured one. This call sits here
    #    -- after every grounding branch above, unconditionally -- rather
    #    than inside the `contract.mode == MODE_TRANSPOSITION` branch,
    #    because an `argument`-mode block (or one with no `source_sections`)
    #    still leaves `source_grounding` at the interim `{"status":
    #    "unmeasured", "subjects": 0}` envelope and is still a real write
    #    run that belongs in the "ten or more" denominator the falsifier
    #    counts against.
    paper_evidence.append_grounding_run(paper_dir, contract.block_id, source_grounding)
    import paper_recheck  # noqa: PLC0415
    paper_recheck.record(paper_dir, contract.block_id, result["digest"], contract.contract_prose, via="write")

    import paper_ai_metrics  # noqa: PLC0415
    style_quality = paper_ai_metrics.analyze_style(draft["latex"])

    return {
        "status": "written",
        "block": contract.block_id,
        "verdicts": audit_result["verdicts"],
        "styleChannel": style_report,
        "sourceFidelity": source_fidelity,
        "sourceGrounding": source_grounding,
        "styleQuality": style_quality,
        # Deprecated alias of `styleQuality`, removed in the next release.
        "aiStylometry": style_quality,
        "tableLint": table_lint,
        "language": language,
        **result,
    }


def _post_audit_stages(
    contract: BlockContract, draft: dict, bindings: list, grounding_account: dict | None,
) -> tuple:
    """The stages after the contract audit clears and before `substitute`,
    in order: style tripwire, verbatim-from-source check, grounding
    reconciliation. Returns `(source_fidelity, source_grounding,
    style_report)`; any refusal propagates to `write_block`, which decides
    whether it spends the one re-draft."""
    if contract.style_set:
        # Local import, not module-level: `paper_write.py` is a Work Unit 1
        # file and must stay importable (and `write_block` callable with an
        # empty style set, the only value WU1 itself ever populates) even
        # when `paper_leak.py` is absent -- WU2's own rollback boundary
        # ("Unit 1 stands alone with an empty style channel"). Only a
        # non-empty `style_set` -- which only the WU2-wired CLI path
        # (`cmd_write`'s `--style`) ever produces -- reaches this branch.
        # `design.md`'s own Data Flow: "paper_leak.tripwire (styled only)
        # -> paper_write ledger" runs here, after contract-audit clears and
        # before `substitute`, independent of the A/B/S register/overlap
        # proof (`paper_leak.register_distance_holds`/
        # `relative_overlap_holds`), which is a Unit-level proof of the
        # mechanism itself (`design.md`, Testing Strategy table), not a
        # per-write runtime check -- the same role `_run_against_mutant`
        # plays for the byte-identity guards, exercised by
        # `StyleLeakDetectionTests`, never by a real `write` call.
        import paper_leak  # noqa: PLC0415
        paper_leak.check_tripwire(draft["latex"], contract.style_set)

    # Ruling 2's real caller: every real `write` that reaches this point
    # (contract-audit cleared) reports the style channel's own status in
    # the returned envelope, never only through a standalone unit test.
    # `register_result`/`overlap_result` stay `None` here -- that pair is
    # the proof harness's own measurement over recorded A/B/S transcripts
    # (`design.md`, Decision D6; `StyleLeakDetectionTests`), never computed
    # for a single real `write` call, which only ever runs the tripwire
    # above. An empty `style_set` still reaches this call, which is what
    # makes "unmeasured" a real reported status rather than an omitted key.
    style_report = style_channel_report(contract.style_set, None, None)

    # `transposition-fidelity` spec, `Requirement: The Guard Fires Inside
    # write, Before Substitution, Never Only From A Read-Only Verb` +
    # `Requirement: Only A Transposition-Mode Block Is Checked, Mode
    # Derived From The Contract On Disk, Never Listed` (design.md, Decisions
    # C/D; WU2). Runs AFTER the style tripwire above and BEFORE
    # `substitute`, so a draft failing both checks always names
    # `STYLE_OVERLAP` deterministically (design.md, Data Flow). Guarded on
    # `contract.mode == MODE_TRANSPOSITION`, the SAME derivation
    # `MODE_ABSENT` rests on -- no block id, no section title, no list.
    # Lazily imported, exactly as the style tripwire above, so
    # `paper_write.py` stays importable without `paper_leak.py` present.
    # `block_id` is passed straight through rather than caught and
    # re-raised here: a caller-side `except Refused as exc: raise
    # Refused(exc.code, ...)` would replace the refusal's own literal CODE
    # argument with a runtime value, which is exactly the shape this
    # repository's roster derivation (`reachable_paper_refusal_codes`) reads
    # statically and refuses to silently widen past -- measured directly
    # against this stage during apply.
    source_sections_report = None
    if contract.mode == paper_vocabulary.MODE_TRANSPOSITION and contract.source_sections:
        import paper_leak  # noqa: PLC0415
        source_sections_report = paper_leak.check_source_section_verbatim(
            draft["latex"], contract.contract_prose, contract.source_sections,
            block_id=contract.block_id,
        )

    # `transposition-fidelity` spec, `Requirement: A Block With No Measured
    # Bound Section Reports Unmeasured, Never Refused` (design.md Decision
    # E). `source_fidelity_report` adds no comparison and no refusal of its
    # own -- that is `check_source_section_verbatim`'s job, above -- this
    # call only shapes the envelope, mirroring `style_channel_report`'s
    # shipped shape rather than inventing a second reporting convention.
    source_fidelity = source_fidelity_report(contract.source_sections, source_sections_report)

    # `transposition-grounding` spec, `Requirement: The Subject Set Is An
    # Intersection...` + `Requirement: The Account Is Reconciled...` +
    # `Requirement: The Guard Fires After The Verbatim Check And Before
    # Substitution` (design.md D1/D3/D6/D8). Same `contract.mode ==
    # MODE_TRANSPOSITION` derivation `MODE_ABSENT` and the verbatim check
    # above both already rest on -- no block id, no list. Lazily imported,
    # exactly as `paper_leak` above, so `paper_write.py` stays importable
    # without `paper_grounding.py` present. Runs AFTER
    # `check_source_section_verbatim` clears and BEFORE `substitute`, so a
    # draft failing both checks always names `SOURCE_SECTION_VERBATIM`
    # first -- copying is decided before meaning (D6). An `argument`-mode
    # block, or a block with no `source_sections` at all, reports the
    # interim `unmeasured`/0 envelope WITHOUT ever importing
    # `paper_grounding` (`Scenario: An argument-mode block has no
    # subjects").
    source_grounding = {"status": "unmeasured", "subjects": 0}
    if contract.source_sections and contract.mode == paper_vocabulary.MODE_TRANSPOSITION:
        import paper_grounding  # noqa: PLC0415
        subjects = paper_grounding.subjects_for(bindings, contract.source_sections)
        reconciled = paper_grounding.reconcile_support(
            subjects, grounding_account, contract.source_sections, block_id=contract.block_id,
        )
        source_grounding = paper_grounding.source_grounding_report(subjects, reconciled)
    return source_fidelity, source_grounding, style_report


def source_fidelity_report(source_sections: tuple, measured: dict | None = None) -> dict:
    """`transposition-fidelity` spec, `Requirement: A Block With No
    Measured Bound Section Reports Unmeasured, Never Refused` (design.md
    Decision E) + `Requirement: The Floor And Threshold Are Reported, Never
    Inferred Silently` (Decision C). Mirrors `style_channel_report`'s own
    shape: no bound section resolved for this block -> `unmeasured`, never
    a silent pass and never inferred only from the absence of a refusal.

    `measured` is `check_source_section_verbatim`'s own return value
    (`{"sections": [...]}`) when the caller ran that check -- `None` when
    `source_sections` is empty (nothing to check) or when the caller never
    ran the check at all (WU1's own rollback boundary: a caller construct
    predating WU2 that still passes only `source_sections`). This function
    adds no comparison and no refusal of its own, only the envelope shape.
    """
    if not source_sections:
        return {"status": "unmeasured"}
    return {"status": "measured", "sections": measured["sections"] if measured is not None else []}


def style_channel_report(recorded_samples: list, register_result: dict | None, overlap_result: dict | None) -> dict:
    """Ruling 2 (orchestrator, this change): an empty `R` — every
    style-reference resolved `noEquivalent` — means register distance
    measures nothing and overlap is vacuously satisfied, so the style
    channel reports `unmeasured` rather than a silent pass. Joins
    `unprovenanced`/`unclassified`/`ambiguous` in this skill's own
    uncertainty vocabulary (`design.md`, Decision D8's sibling for the style
    channel)."""
    if not recorded_samples:
        return {"status": "unmeasured"}
    return {"status": "measured", "register": register_result, "overlap": overlap_result}

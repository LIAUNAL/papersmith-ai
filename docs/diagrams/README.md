# The Pi flow diagram

`papersmith-pi-flow.html` is this repository's flow of record, drawn from the
repository's own files. Its numbered lanes are the eleven phases the dashboard
shows under *Pipeline y Avance* (`phase_actions.STAGES`), from `1 · Harness` to
`11 · Audit (transversal)`, and a lettered lane is a sub-lane of the phase whose
number it carries:

- `2a`: the optional idea shaping before `/plausibility` (`/idea-shaping`,
  `smith idea` in a terminal, or the dashboard's *Idea* tab): the operator's
  choice of sources (`banco-lia`, another bank MCP, or none), recorded with the
  profile, experience, interests, topics and draft in
  `.papersmith/idea_brief.json`; the read-only `idea-guide` agent, which reads
  that brief and proposes three topics and a draft; and the operator's approval
  of the draft once it passes the plausibility prompt gate, launched as
  `/plausibility <draft>`. It absorbed the earlier thematic help (the phase-2
  keyword box and the `banco-lia` MCP's `search_bank`), which is now step 4 of
  the *Idea* tab;
- `3`: ingestion, and below `guidance/` the `/pixelrag` skill, which turns an
  extracted figure into evidence bound to the image's sha256 (keyless, local);
- `4a`: the proposal's ordered steps on the *Mapa Conceptual* tab — the central
  problem and its pillars, then the hypotheses, then the mathematics, then the
  SOTA citations (`.papersmith/citations.json`, each with a verbatim quote of its
  abstract; `citations_cli.py check · routes`, then `smith atlas coverage`), then
  the judge-reviewer (the `paper-reviewer` classifying the contribution type,
  `.papersmith/model_spec.json`), each locked until the one before it exists —
  and the `/math-tutor`; its last row holds `smith ui` and the topbar's
  *Update board*: each dashboard start regenerates the board's derived
  artifacts (the ideas sync, the SOTA atlas page, the atlas manuscript layer, the manuscript
  graph, the novelty graph and the wiring health; `--no-refresh` skips it),
  and the button (`POST /api/board/refresh`) does it again and reports the
  current phase, its missing steps and the open or failed gates;
- `5` and `5a` to `5g`: Phase 5 in the order the harness entrypoints state it —
  the protocol (`/experimental-deliberation`), the datasets (toy set, then the
  official preparation), the replication of the comparison methods and the proof
  of concept with its `Results/discussion.json` (gates sub-phase 5.8), the
  proof-of-concept verification gate `G-EXP-POC` (the operator, in the Novedad
  tab's card, the Experimentos stepper or `smith novelty --gate poc`; sub-phase
  5.9), the full experiments that only start after it (their discussion gates
  5.12 and `experiments-reviewer`'s `Results/reviewer_report.json` gates 5.13),
  the credentials, the remote rehearsal and launch, and the findings: their
  contribution type and the `G-NOVELTY` operator gate
  (`.papersmith/novelty_gate.json`, `smith novelty`), which releases the writing;
  `/remote-parallelism` hangs off the credentials and `/experiments-tutor`
  off the reviewer's report, while `/hyperparameter-search` and
  `/experiment-diagrams` are named in the *Flow rules* card;
- `2`, below the SOTA pool: the paper type. On the report's acceptance
  `/paper-type` hands the idea to the `paper-type-advisor`, which relates every
  catalogue type to it, and records the type and variant the operator agrees in
  `.papersmith/paper_type.json`; when that type belongs to another line,
  `smith kind set` moves the workspace there;
- `6` to `10`: scaffolding, declarations, writing, figures and the paper. Lane 6
  also names the eight lines a workspace can follow (`smith init --kind
  <line>`, `manifest.LINES`): the experimental line these lanes draw, the review
  line (`/systematic-review`, `review_cli.py`, the nine PRISMA 2020 section
  contracts) and six empirical lines, each with a flow page of its own (below).
  Lane 8 draws the write loop of one block: `style-sampler` and the `redactor`
  (which self-checks its draft against the disqualifiers), `write --precheck`
  (every deterministic check, before any judge), `contract-auditor` and
  `section-grounding-auditor` judging the same draft in parallel, and
  `paper_cli.py write`, which writes the block only when both pass; when the
  one shared re-draft fails again it records `escalated` and refuses
  `AUDIT_EXHAUSTED`, drawn as the operator's stop on a third row. It also draws
  `ai-auditor` (the writing quality behind `ai_audit` and `humanize`). Lane 9
  draws `figure-auditor`, which measures a figure (`figure audit`,
  `figure-review probe` and `measure`), and `figure-visual-reviewer`, which
  judges the same figure by eye; the orchestrator runs both, and G4 names both.
  Lane 10 draws the PDF preview tab, which carries the style and redundancy panel and
  the final judge panel: the `paper-reviewer` returns one round, `/paper-writing`
  records it with `paper_cli.py review --input <round.json>` in
  `.papersmith/paper_review.json`, and the tab shows the verdict per round
  and types the next round's request from its *Launch the final judge* button.
  Its second row is the tab's editor: Caztor, the LaTeX editor (files, LaTeX
  source, PDF and assistant chat) the tab shows while its *LaTeX editor* switch
  is on, and the *Change Control* panel, which hands the operator's marks to
  Caztor's chat;
- `10a`: journal choice, venue adaptation and Spanish translation after the
  compiled PDF. `/journal-finder` ranks international journals from OpenAlex
  works and sources, with the SJR quartile from the bundled SCImago 2025
  snapshot (a newer `sjr-import` wins) and a review time estimated from Crossref
  and then PubMed, or, with `--scope national`, the Colombian journals of the
  Publindex IBN 2026 list (categories A1, A2 and B) by measured review time; the
  operator chooses a journal in the PDF Preview tab; the `venue-adapter` agent
  states each requirement with a quote and a url; the operator approves the plan
  bound to its sha256, text changes go only through `write`, and `venue build`
  assembles `paper/venues/<slug>/main.pdf` without writing `paper/main.tex`. For
  a journal that only receives Spanish, `paper_cli.py translate` (`plan`,
  `store`, `build`, `audit`, `status`) translates the verified English paper
  into `paper/translations/es/` block by block through the `translator` and
  `translation-style-reviewer` agents, each block behind a fidelity gate. It is
  a serpentine of three rows, so that every turn between rows is a short
  vertical edge, plus a fourth row for the translation entered straight down
  from the venue PDF; `venue-adapter` is mapped to `paper` in `AGENT_STAGES`.

The dashboard's workspace board transcribes it — `PIPELINE_STAGES`,
`PIPELINE_CHAIN`, `GATE_SOURCES` and `AGENT_STAGES` in
`skills/_core/command_center/state_extractor.py` — with one tramo per phase and
Phase 5 as five tramos (protocol, proof of concept, full experiments,
credentials, remote run), in the same order. `tests/test_command_center_state.py`
holds the transcription and `tests/test_flow_consistency.py` holds the lane
numbering against the eleven phases, so the drawing and the board cannot drift
apart without a failing test. The human stops are drawn inline and are not
verdict gates on the board: the operator's choice of idea-shaping sources and
the approval of its draft, the plausibility report's acceptance, the two deliberation acceptances, the
proof-of-concept verification, the launch authorization and `G-NOVELTY`. An
acceptance is the operator's decision, not a verdict computed from artifacts —
`G-EXP-POC` and `G-NOVELTY` do record theirs in `novelty_gate.json` — so
`GATE_SOURCES` carries the verdict gates that land in the audit lane and none of
the stops.

| File | What it is |
| --- | --- |
| `papersmith-pi-flow.html` | The artifact: self-contained, offline, no network at view time |
| `papersmith-pi-flow.png` | The same drawing as an image, for readers who do not open HTML |
| `papersmith-pi-flow.build.mjs` | The source |
| `locales/es.json` | The translation table the rendered page embeds, vendored from Archify 3.0.1 (MIT) |

The source is here, and not only in the throwaway `.archify/` folder it was
authored in, because a diagram whose source lives outside the repository cannot
be regenerated from a clone — and one nobody can regenerate stops being evidence
and becomes an assertion. It was untracked until 0.11.0.

## Regenerating

Requirements: Node, and the Archify skill at the version the artifact was
rendered with (**3.0.1** — the bytes are the renderer's, so the version is part
of the recipe). The candidate records the repository revision it describes in
`meta.repository.revision` (`REVISION` in the build), and every node's
`sources` names the path and line range it was transcribed from, so the drawing
is checkable against the code rather than trusted. The strict provenance gate
reads each range at that revision, not in the working tree, so the build reads
the agent definitions from it too (`git show`); move `REVISION` to the commit
you transcribe and keep the ranges true there.

```bash
SCRATCH=$(mktemp -d)
node docs/diagrams/papersmith-pi-flow.build.mjs "$SCRATCH/candidate.json"
node ~/.claude/skills/archify/bin/archify.mjs finalize architecture \
  "$SCRATCH/candidate.json" "$SCRATCH/papersmith-pi-flow.html" \
  --repo-root . --quality showcase --out-dir "$SCRATCH/evidence" --json
cp "$SCRATCH/papersmith-pi-flow.html" docs/diagrams/papersmith-pi-flow.html
cp "$SCRATCH/papersmith-pi-flow.html" skills/_core/command_center/static/papersmith-flow.html
```

When the browser check cannot start Chrome (it reports
`viewer/browser-check-runtime`), point it at a Chrome or Chromium binary with
`ARCHIFY_CHROME=<path>`, and add `ARCHIFY_CHROME_NO_SANDBOX=1` where the sandbox
cannot start (a kernel that restricts unprivileged user namespaces makes
Chromium abort with "No usable sandbox"); Playwright's Chromium under
`~/.cache/ms-playwright/` works.

The dashboard serves the second copy in its *Flujo Archify* tab, and
`tests/test_command_center_neutral_defaults.py` holds the two byte-identical.

`finalize` runs the four gates — showcase validation, delivery, strict
provenance check, and a real-browser check — and a passing receipt means all
four passed. A non-zero exit is never success.

`--out-dir` keeps each run's browser evidence apart from the last one: reusing a
directory whose artifact bytes have changed is refused, and that refusal is
about evidence ownership rather than about the drawing. Two gates have measured
teeth worth knowing before editing the layout: `layout/constraint` refuses a node
label wider than its cell or a connection shorter than 24px, and
`composition/desktop-readability` refuses a figure whose projected node text
falls under 6px at a 1440px viewport. That second cap is arithmetic rather than
"roughly": the rendered edge labels are 8px and the desktop budget is 930px, so
the projected text is `8 * 930 / width`, and reaching 6px puts the ceiling at
exactly 1240px. Six columns cannot get under it -- at the 24px connection
minimum and the 186px node width the longest command label needs, six columns
floor at `30 + 6*186 + 5*24 + 70 = 1312` -- which is why the flow is drawn in
five and why the plausibility gate is a `security` edge from `novelty-screener`
to `sota-pool/` rather than a node of its own.

The component count has a cap as well, and it is the renderer's rather than a
gate's: Archify's grid search, which routes an edge around nodes it has no
relationship with, gives up on a scene of more than 80 obstacles
(`maximumObstacleCount`), and an authored `via` cannot replace it, because only
two automatic routes may cross (with a halo) -- an authored crossing is a
showcase error. The flow is at 133 components, so every edge has to be routable
without the grid: between row neighbours, straight down a column, or through
the corridor between two rows. That is why the dashed `replication` ->
`expBuild` arrow is gone (its relation lives in the `expBuild` tag and in the
*Flow rules* card), and why a label sits only on an edge that leaves its row:
`composition/label-gap` refuses a label on the 24px gap between row neighbours.
Any new edge that only the grid can route fails at the current size.

## The PNG

The page draws at whatever width the viewport gives it, so the frame is a
capture decision rather than part of the artifact. The committed PNG is 1400px
wide at **device pixel ratio 1**, captured full-page with `?embed=1` (which is
what drops the viewer's own chrome); it is 1400x5514 for the current drawing. A browser driver needs those three
parameters; the ratio is the one that is easy to get wrong, because the default
capture comes out at 2× and a 2800px file is four times the bytes for a drawing
nobody reads at that size.

# The review flow diagram

`papersmith-review-flow.html` is the flow of a review workspace (`smith init
--kind review`, `paper_kind: review` in `.papersmith/config.json`), drawn from
the repository's own files the same way as the Pi flow. Its ten numbered lanes
are the ten review steps the dashboard shows under *Pipeline y Avance* for a
review workspace (`REVIEW_STAGES` and `REVIEW_LABELS` in
`skills/_core/command_center/review_board.py`, the steps of
`src/papersmith/templates/paper-flow-review.md.tpl`), from `1 · Harness` to
`10 · Reporting check and audit (transversal)`. Each lane draws the step's
`/systematic-review` command (or `/paper-writing`, `/figure-review`,
`/skill-audit`), the `review_cli.py` verbs it runs, the agents it hands work to
(`diagram-author` for the protocol flow figure, the writing and figure agents,
and `paper-reviewer` as the final judge with the systematic-review rubric), and
the records it writes under `review/` (`scope.json`, `protocol.json`,
`protocol.lock.json`, `searches.jsonl`, `records.jsonl`, `screening.jsonl`,
`prioritization.json`, `signoffs.json`, `appraisal.jsonl`, `extraction.jsonl`,
`prisma.json`, `biblio.json`) and `paper/Figures/prisma-flow.svg`.

The three operator gates are drawn as gate nodes, and the edge that leaves each
one enters the step it unlocks (`REVIEW_PHASE_GATES`): **G-PROTOCOL**
(`protocol approve`, `review/protocol.lock.json`) before identification,
**G-SCREENING** (`signoff --gate screening`) before appraisal and extraction,
and **G-SYNTHESIS** (`signoff --gate synthesis`) before the writing. The
operator's settling of screening conflicts (`screen --final`) is drawn as a
gate node too. An agent never passes any of them.

Step 8 draws the block write the Pi flow draws: the `redactor`, `write
--precheck`, `contract-auditor`, and the operator's stop when a block still
fails after its one re-draft (`AUDIT_EXHAUSTED`).

The labels are English only: the Pi flow embeds no translation table any more,
so there is no Spanish variant of either drawing.

| File | What it is |
| --- | --- |
| `papersmith-review-flow.html` | The artifact: self-contained, offline, no network at view time |
| `papersmith-review-flow.build.mjs` | The source |

The dashboard serves a copy, `skills/_core/command_center/static/papersmith-review-flow.html`,
in the *Flujo Archify* tab of a review workspace (`/api/flow` reads the line on
every request); an experimental workspace keeps the Pi flow, and a workspace's
own `docs/papersmith-flow.html` wins for both lines.
`tests/test_review_flow_diagram.py` holds the two copies byte-identical, the
lanes against the board's ten steps, and every `review_cli.py` verb and
`review/` record the source names against `review_cli.py`.

## Regenerating the review flow

The recipe is the Pi flow's, with Archify **3.0.1**; the candidate pins the
repository revision it describes in `meta.repository.revision`, so move it to
the commit whose files you transcribe and keep every node's `sources` line
ranges true at that commit, or the strict provenance check refuses it.

```bash
SCRATCH=$(mktemp -d)
node docs/diagrams/papersmith-review-flow.build.mjs "$SCRATCH/candidate.json"
node ~/.claude/skills/archify/bin/archify.mjs finalize architecture \
  "$SCRATCH/candidate.json" "$SCRATCH/papersmith-review-flow.html" \
  --repo-root . --quality showcase --out-dir "$SCRATCH/evidence" --json
cp "$SCRATCH/papersmith-review-flow.html" docs/diagrams/papersmith-review-flow.html
cp "$SCRATCH/papersmith-review-flow.html" skills/_core/command_center/static/papersmith-review-flow.html
```

The drawing has 71 components, under the 80-obstacle limit of Archify's grid
search, and keeps the Pi flow's five columns of 182px for the same readability
cap. There is no PNG of it yet.

# The empirical lines' flow diagrams

Each empirical line has a flow page of its own,
`papersmith-<kind>-flow.html` for `observational-measurement`, `hardware`,
`lab-simulation`, `data-resource`, `experiment-intervention` and
`qualitative-participatory`. Unlike the two flows above, nothing in them is
transcribed by hand: they are generated from the line's board table,
`LINE_TABLES` in `skills/_core/command_center/empirical_board.py`, so a page
cannot say something its board does not.

- One lane per board step, numbered and labelled as the dashboard's *Pipeline y
  Avance* shows them. A lane reads left to right: the skills the step runs
  (`/<skill>`, or *Operator* when it runs none), the records it writes, and the
  operator gates the board lists under it (a gate drawn only for a validation
  with people, or only for some variants, says so in its tag).
- The first node of each lane carries the chain down column 0: a `security`
  edge labelled *waits for G-…* into a step that waits for a gate
  (`phase_gates`), a dashed *waits for nothing* edge into a step that waits for
  nothing (`ungated`), the main path otherwise. A lane with more than five
  nodes turns at column 4 into a second row, right to left, so every edge is
  between row neighbours or straight down a column and the pages keep the Pi
  flow's five columns of 182px.
- The cards hold the line (`smith init --kind <kind>`, its summary, its extra
  reporting checklists), the waits, every gate's criteria and who acts per step.
- Every step and gate node cites its `Step(...)` or `Gate(...)` definition by
  line range at the pinned revision.

The dashboard serves the copy in `skills/_core/command_center/static/` in the
*Flujo Archify* tab of a workspace of that line: `LineTable.flow_html` is
`papersmith-<kind>-flow.html`, derived from the line's kind, and a workspace's
own `docs/papersmith-flow.html` still wins. `tests/test_line_flow_diagrams.py`
holds the two copies byte-identical, each page's lanes and step nodes against
the table's steps and labels in order, its gate nodes and *waits for* edges
against the table's gates, every cited range against the definition it names,
and `/api/flow` against a workspace of each line.

| File | What it is |
| --- | --- |
| `papersmith-<kind>-flow.html` | One line's page: self-contained, offline |
| `papersmith-line-flow.build.mjs` | The layout: one Archify candidate per line from the dump |
| `../../scripts/line_flow_candidates.py` | The dump: every `LINE_TABLES` entry with its definitions' line ranges |

## Regenerating the line flows

Commit the board change first: `scripts/line_flow_candidates.py` takes the
line ranges at `--revision` (default `HEAD`) with `ast`, and refuses when a
cited definition reads differently in the working tree, because the strict
provenance gate checks the ranges at that revision. Then, with Archify
**3.5.0** (the six pages moved to it in 0.93.0; the Pi and review flows are
still rendered with 3.0.1):

```bash
SCRATCH=$(mktemp -d)
PYTHONPATH=$PWD/src:$PWD python scripts/line_flow_candidates.py "$SCRATCH/lines.json"
node docs/diagrams/papersmith-line-flow.build.mjs "$SCRATCH/lines.json" "$SCRATCH"
for kind in observational-measurement hardware lab-simulation data-resource \
            experiment-intervention qualitative-participatory; do
  node ~/.claude/skills/archify/bin/archify.mjs finalize architecture \
    "$SCRATCH/$kind/candidate.json" "$SCRATCH/$kind/papersmith-$kind-flow.html" \
    --repo-root . --quality showcase --out-dir "$SCRATCH/$kind/evidence" --json
  cp "$SCRATCH/$kind/papersmith-$kind-flow.html" docs/diagrams/
  cp "$SCRATCH/$kind/papersmith-$kind-flow.html" skills/_core/command_center/static/
done
```

A new empirical line needs nothing here but its `LINE_TABLES` entry and its
kind in the loop above (and in the test's `KINDS`). The pages have 34 to 44
components, under the 80-obstacle limit of Archify's grid search, though no
edge needs it. There are no PNGs of them.

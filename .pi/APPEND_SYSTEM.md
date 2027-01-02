# Papersmith AI — Pi runtime append

Pi appends this file to the project system prompt, and a trusted project copy
takes precedence over the operator's own `~/.pi/agent/APPEND_SYSTEM.md` — the two
are never combined. It does not duplicate guidance; it only routes to the
canonical sources of truth so a single set of docs drives every harness.

## Canonical context

- **Project context**: `openspec/project-context.md`
- **Domain guidelines**: `guidance/paper-guide/` (user drop-zone; loaded automatically by `proposal-deliberation`, optional at rest)
- **Available capabilities (skills)**: `skills/*/SKILL.md`
- **Release procedure**: `docs/releasing.md`
- **Repository maintenance (issues and PRs)**: `maintainer/skills/backlog-steward/SKILL.md` (repo-only; never shipped to workspaces)

## Skills

Skills live once at the repository-root `skills/` tree and are projected into
`.pi/skills` by `npm run setup:harnesses`. Read each skill's `SKILL.md`
before invoking it; it is the source of truth for that capability.

## Invoking skills

Every top-level skill under `skills/` is also generated as a Pi prompt template
in `.pi/prompts/<name>.md`, so it can be invoked as `/<name>`. Each template
loads that skill's `SKILL.md` and passes your text through as `$ARGUMENTS`. The
directory is a framework artifact: regenerate it with `python scripts/sync-repo-harness.py`
(`--check` reports drift), so do not edit it by hand.
Each template scores `$ARGUMENTS` with the prompt gate's deterministic
check before following its skill, and reads `skills/prompt-gate/SKILL.md` only
when that check does not pass.

## Agents

Subagent definitions are projected from `.claude/agents/` into `.pi/agents/` by
`python scripts/sync-repo-harness.py`. Pi core has no sub-agents: those files are
read only when the third-party `pi-subagents` package is installed. Edit the
source in `.claude/agents/`, never the projection.

## Safety extension

`.pi/extensions/refuse-offpath-push.js` is generated. It registers a `tool_call`
handler that relays `bash` commands to
`skills/remote-execution/scripts/hooks/refuse_offpath_push.py` and blocks only
when the guard exits with status `2`; it fails open when the guard, python or
the event is unusable. It is a tripwire, not a gate. See `docs/guard-hooks.md`.

## Language

Reply to the human in the language they write in (Spanish or English).
Everything else stays English regardless of the conversation language: skills,
agent definitions, delegations and messages between agents, tool inputs, and
every generated artifact (code, comments, docs, commit messages, the data files
the dashboard displays under `.papersmith/` and `sota-pool/`, and paper
internals unless the paper declares another language). The dashboard's language
selector translates its own labels, never a workspace file, so a file written in
Spanish shows Spanish under English; only the conversation with an agent
follows the human's language.

## Paper construction flow

These are the eleven phases the command center (`smith ui`) shows under
"Pipeline y Avance", in order. Each phase card runs its stage: a slash command
`/<skill> <text>` typed into an agent, a `smith` command, or a link to the
panel that owns the work. The dashboard locks each phase until the one before
it is verified from its evidence on disk, with an explicit override, and every
skill refuses when its input is missing. Each `smith ui` start regenerates the
board's derived artifacts (the ideas sync, the latest proposal revision drawn
in the SOTA sky, the SOTA atlas page, the manuscript graph, the novelty graph
and its source, the citations check, the wiring health; `--no-refresh` skips
it), and the topbar's
"Update board" button does it again and reports the current phase, the steps
it still owes and the open or failed gates. `smith ui --refresh-only` runs the
same refresh without serving: run it after publishing a proposal revision or
an experimental protocol, never rebuild the board's artifacts by hand.
`--export-snapshot` and `--publish-pages` run it before the snapshot. These phases are the experimental
(applied-AI) line. A workspace created with another `smith init --kind` (review,
observational-measurement, hardware, lab-simulation, data-resource,
experiment-intervention, qualitative-participatory, restructure) follows its own line's flow
instead.

1. **Harness**: `smith status .` and `smith audit . --check-drift`;
   `/upgrade-project` when the workspace runs an older release.
2. **Plausibility**: `/plausibility <the idea in at least two sentences>`. It
   scouts about 25 SOTA references, draws `sota-pool/atlas.html` and grades the
   claims. Nothing is ingested until the operator accepts the report.
   On acceptance, `/paper-type` scores the idea against smith's paper types,
   discusses the suggestion and records the type the operator agrees in
   `.papersmith/paper_type.json`. An agreed applied-AI type keeps these
   phases; another type moves the workspace with `smith kind set <type> --by
   <name>` to its line's own flow.
   - **Idea shaping (optional, 2a)**: with only a vague idea, `/idea-shaping`
     (or `smith idea` in a terminal, or the dashboard's Idea tab) first asks
     which knowledge bank to use, if any, then the operator's profile,
     experience and interests; the `idea-guide` agent proposes three topics
     with their evidence and a two-sentence draft that the operator approves
     and launches as `/plausibility <draft>`. The answers live in
     `.papersmith/idea_brief.json`.
3. **Ingestion**: `/paper-ingestion <PDF or URL>` (or `smith ingest`)
   turns the accepted top 5 into Markdown under `guidance/`, with equations
   as LaTeX.
4. **Proposal deliberation**: `/proposal-deliberation` keeps managed revisions
   `proposals/research-concept-<slug>-rNN.md` (or slugless
   `research-concept-rNN.md`), built in this order: the
   central problem and its pillars, then the hypotheses each pillar predicts,
   then the mathematics in `$$ … \tag{N} $$` display blocks. Each step stays
   locked until the one before it exists on disk; the dashboard's
   Mapa Conceptual & Modelo tab shows the three steps with a "Generar y
   deliberar" button that types the step's `/proposal-deliberation` into the
   agent.
   - **Concept map and mathematics**: before implementing a revision, discuss
     its pillars, hypotheses and concept layers and its equations with
     `/math-tutor`, the Socratic tutor that also reads hand-written pages.
   - **Concept trees**: `novelty.problem_tree` in
     `.papersmith/model_spec.json` holds the central problem, its 2 to 3
     direct causes and their effects; at least 2 pillars each reach a
     hypothesis through its `pillars` field. Every statement and citation
     reason is in English; the central problem fits in 400
     characters, every other statement in 300. The central problem and the
     causes state a negative condition, never "Lack of", "No", "Need for",
     "Requires" or an infinitive. The problem, each cause, each pillar and
     each hypothesis cite Q1 or Q2 journal articles at most 4 years old,
     checked against `sota-pool/journal-ranks.json`, which `python
     skills/_core/results/citations_cli.py rank --root .` writes from the SJR
     table. A preprint also counts when an author belongs to an accepted lab,
     found in OpenAlex or confirmed by the operator with `citations_cli.py lab`.
     The fourth step stays open until both trees hold.
   - **SOTA citations**: every pillar, hypothesis, concept-map layer and
     numbered equation is justified by 2 to 5 references of
     `sota-pool/candidates.json`, each with its reason and a verbatim quote of its abstract that holds the idea, in
     `.papersmith/citations.json`, and shown beside the idea. This is the
     phase's fourth step, launched from its button in the stepper; `python
     skills/_core/results/citations_cli.py check --root .` says what is owed. The quote is 20 to 300 characters of the pool record's
     abstract, verbatim and starting and ending on word boundaries, so a
     reference without an abstract cannot be cited; `python
     skills/_core/results/citations_cli.py routes --root .` prints each
     reference with the ideas it is cited for and their quotes. Each reference the ideas cite must also be drawn in the SOTA constellation: `smith atlas coverage .` lists the ones it is not.
   - **Contribution type**: once the hypotheses are discussed and the
     mathematics and the novelty proposed, the `paper-reviewer` agent
     classifies the proposal's contribution type
     (`contribution_type` in `.papersmith/model_spec.json`), shown right after
     the hypotheses. This judge-reviewer is the phase's fifth step: the
     "Lanzar el juez-revisor" button, on that card and in the stepper, launches
     it, and Phase 5 stays locked until it records a type.
5. **Proof of concept and experiments**, in this order:
   `/experimental-deliberation` writes the protocol in `experiments/`; a toy
   set (`/datasets synth`); replication of the comparison methods;
   the proof of concept (`/proposal-implementation`), done when its
   `Results/discussion.json` is complete; the operator's verification of
   that proof of concept (G-EXP-POC: its results and contrasted hypotheses,
   in the Novedad & Hallazgos tab or with `smith novelty approve --gate
   poc`); a timing estimate; an optional hyperparameter search
   (`/hyperparameter-search`); the full experiments
   (`/experimental-implementation`), locked until G-EXP-POC passes; the code
   review (`experiments-reviewer`); the remote rehearsal; and the operator's
   launch. The Experimentos tab steps through SOTA citations → proof of
   concept → verify → full experiment with one button each.
   - **Experiment citations**: every experiment of the latest protocol carries
     its 2 to 5 SOTA citations in `.papersmith/citations.json`, launched from
     the Experimentos tab. Until then `/proposal-implementation` and
     `/experimental-implementation` stay locked and G-EXP-POC refuses its
     approval (`SOTA_CITATIONS_OWED`). Then `smith atlas coverage .` lists the
     cited references the SOTA constellation does not draw yet.
   - **Data**: `/datasets synth|search|license|qc|prepare|publish` gives both
     stages a seeded toy set always and one official dataset (agents
     `dataset-scout`, `dataset-curator`): license checked, quality measured,
     one subject-wise preparation, published privately only with the
     operator's consent.
   - **Replication of comparison methods**: `/proposal-implementation` hands
     each baseline paper to `paper-replicator`, which looks for the paper's
     published code first, adopts it pinned and audits it against the paper,
     and reimplements the method only when no code exists.
   - **Timing and placement**: a short timing probe in `Results/timing.json`
     before the pilot and again before the full run; the dashboard's
     Experimentos tab lists the local, Kaggle and Colab options, and
     `/remote-parallelism` (`estimate`, then `assess --owners <distinct
     owners>`) decides whether to split a campaign. A run whose local
     estimate exceeds 20 minutes runs on Colab or Kaggle, never locally, and
     a proof of concept is sized to at most 5 hours where it runs.
   - **Hyperparameter search** (only when the deliberation judged it
     worthwhile): `/hyperparameter-search plan|report|status` runs an
     Optuna search nested inside each outer fold, with the same trial
     budget for every arm and a declared importance evaluator; its contour
     and importance plots land in `Results/hpo/` and the Experimentos tab
     shows them. It runs remotely like the full runs.
   - **Experiment diagrams**: when the proof of concept is approved
     (`AGREED.md`) and again when the full experiments are
     (`Experimental_AGREED.md`), `/experiment-diagrams poc` and then
     `/experiment-diagrams experiments` (or the Experimentos tab's
     "Generar diagrama") draw each one as a TikZ figure. The operator
     validates each one in that tab ("Validar diagrama") or by approving it
     explicitly in the conversation, which the agent then records with
     `diagram_cli.py validate` (the operator's words verbatim and the hash
     of the PNG shown); `submit` refuses `DIAGRAM_NOT_VALIDATED` until then,
     and drawing it again asks again.
   - **Experiments tutor**: in the Experimentos tab, `/experiments-tutor`
     explains, questions and evaluates each design decision (architecture,
     hyperparameters, ablations, significance tests, the toy set, training,
     upper bounds, baselines and their implementation) from the protocol,
     the approvals, the code and the results; it never invents a number, and
     a change of decision goes back to `/experimental-deliberation`.
   - **Remote runs**: accounts associated with distinct emails
     (`smith team add … [--email <email>] --attest`), `/kaggle-accounts validate`, then
     `/remote-execution`: generate-job → submit --smoke → fetch --smoke /
     smoke record → readiness → gate → submit → status / poll → fetch.
   - **Findings and novelty**: once a stage's discussion is complete, the
     `paper-reviewer` agent classifies the contribution type of its
     findings (`contribution_type` in `Results/discussion.json`). The
     Novedad & Hallazgos tab launches that judge from a button on its
     contribution-type card, and G-EXP-POC and G-NOVELTY refuse their approval
     (`JUDGE_REVIEW_OWED`) while a complete discussion of that stage has no
     type. The tab contrasts the hypothesis verdicts with the SOTA
     pool and the operator records `G-NOVELTY` (`smith novelty approve` or
     `iterate`) before the paper is written.
   Only the operator authorizes a launch. The phase passes only with a
   published protocol with every experiment cited, a proof of concept
   discussed and verified, and a full
   experiment discussed.
6. **Scaffolding**: `/paper-writing` opens the `paper/` tree and its section
   contracts.
7. **Declarations**: `/paper-writing mark …` records each decision of the
   paper (authorship, funding, data and code, ethics, language, style).
8. **Writing**: `/paper-writing` writes one named block at a time. Every
   claim needs a source that holds it (`resolve`). The `redactor` drafts a
   block, `write --precheck` runs every deterministic check, and
   `contract-auditor` and `section-grounding-auditor` judge the same draft in
   parallel; the block is written only when both pass. One re-draft is shared
   by both judges; when it fails again, `write` refuses `AUDIT_EXHAUSTED` and
   the operator decides. The paper describes and
   discusses only the final, approved experiments, models and results, and
   only what its figures and tables show: never the rounds, pilot runs, proof
   of concept or superseded revisions behind them. A limitation names a
   restriction of what the paper reports; a future-work direction answers one
   and cites a reference that supports it (`verify` warns with
   `iteration-history` and `future-work-uncited`). The hypotheses and decision
   rules stay in the workspace: the paper never prints the word *hypothesis* for
   its own plan nor says that a criterion was not met; it gives what was
   obtained, with every number, the scope in the limitations and the improvement
   in the future work (`DRAFT_HYPOTHESIS_WORDING`, `DRAFT_UNMET_PLAN`, and
   `plan-language` in `verify`). Each source is cited once
   per section and in at most three sections, no paragraph of the introduction
   or the related work goes uncited, a table or figure note takes at most three
   lines, the related work is one body of prose with no subsections, a
   subsection of the methods, the setup or the results at least three
   paragraphs, the conclusions four, a table dash and an abbreviated unit are
   explained where they are printed, and a float with a statistical test labels
   its *p-value*, names the method each paired test runs against and gives the
   significance level
   (`verify` warns with `repeated-citation`, `uncited-paragraph`,
   `long-float-note`, `short-subsection`, `unexplained-dash`, `undefined-unit`,
   `conclusion-paragraphs`, `unexplained-p-value` and
   `related-work-headings`). `refs.bib` comes from `bib build`, never from hand
   edits. After the citations change, run
   `resolve --references`: it stores each cited paper's metadata and abstract
   in `paper/.paper-writing/references.json`, and `verify` fails while a cited
   key has no record there. A paper it cannot resolve, offline included, keeps
   a record and passes, listed under the report's `warnings` (`CITED_SOURCE_WITHOUT_TITLE`, `CITED_SOURCE_WITHOUT_ABSTRACT`). Then `smith atlas coverage .` lists the cited papers the SOTA constellation draws only as placeholders: their abstracts go to the pool (`sota-scout`) and their systems to the constellation (`sota-grapher`).
9. **Figures**: `/figure-review <figure id>` checks a compiled
   `paper/Figures/<id>.pdf`. Wherever a figure is audited, `figure-auditor`
   measures it and `figure-visual-reviewer` judges it by eye (gate G4).
10. **Paper**: compile `paper/main.tex` to `paper/main.pdf` (dashboard:
    the PDF preview tab, whose style and redundancy panel scores each
    section from 0 to 100).
    - **Final judge**: the `paper-reviewer` reviews the compiled paper round
      by round; `/paper-writing` records each round with `paper_cli.py review
      --input <round.json>` in `.papersmith/paper_review.json`, and the PDF
      tab shows the verdict per round. Its "Launch the final judge" button
      types the next round's request into the agent. Every round also compares
      the paper with the approved plan (problem, pillars, hypotheses, concept
      layers, proposal sections and experiments; `review --plan` lists them)
      and is refused without that comparison. The agent shows each gap to the
      operator, who decides whether to put it back or accept the change
      (`review --decide`); an agent never decides. The phase passes only when
      no gap is open.
    - **Journal and venue**: `/journal-finder` ranks international journals
      by SJR quartile (the bundled SCImago 2025 snapshot) or, with `--scope
      national`, Colombian Publindex IBN 2026 journals (A1, A2, B) by
      measured review time; the operator chooses one in the PDF tab and the
      `venue-adapter` agent measures the manuscript against its guidelines.
    - **Translation**: for a journal that only receives Spanish,
      `paper_cli.py translate plan|store|build|audit|status` translates the
      verified English paper block by block into `paper/translations/es/`
      (agents `translator` and `translation-style-reviewer`); every block
      passes a fidelity gate before it is stored.
11. **Audit** (transversal): `smith audit .` and `/skill-audit <subject>`.
    Audits report; they never repair.

The human gates are plausibility acceptance, proposal and experimental
acceptance, the proof-of-concept verification (G-EXP-POC), the novelty
decision (G-NOVELTY) and launch authorization. An agent never passes a gate
on the operator's behalf.

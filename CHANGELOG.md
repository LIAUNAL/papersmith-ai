# Changelog

Notable changes to papersmith-ai, newest first.

This file starts at 0.2.0. `0.1.0` was set in the commit that created the
package and never moved again across more than a thousand commits, so there
is no honest way to reconstruct a release history for it — its record is the
git log, and pretending otherwise would put a fabricated summary where a
reader expects a kept one.

Versions follow [semantic versioning](https://semver.org): while the first
number is `0`, breaking changes can still arrive without a major bump.

## 0.94.0

### Changed

- **The paper reports what was obtained, not the plan's verdicts.** The
  hypotheses, their codes and the decision rules stay in the workspace. No
  section prints the word *hypothesis* for the paper's own plan (`write` refuses
  `DRAFT_HYPOTHESIS_WORDING`), and the abstract, the results, the limitations
  and the conclusions never say that a rule or a criterion was not met, or that
  a result is not established (`DRAFT_UNMET_PLAN`). The text gives the measured
  result with its interval; the limitations state the scope, and the future work
  the improvement. `verify` reports the whole manuscript under `plan-language`.
- **The rule is about wording, never content.** Every unfavourable number stays
  in the text or a table, no claim is stronger than its interval, and a choice
  made with the results known is disclosed in the limitations. The contracts,
  the `redactor` and the final judge carry it, and the judge no longer asks a
  paper to print a hypothesis or a verdict.
- A hypothesis of the literature is free in a sentence that cites it. The lines
  whose reporting guidelines ask for prespecified hypotheses
  (`experiment-intervention`, `observational-measurement`, `lab-simulation`,
  `qualitative-participatory`) and the restructure line are exempt.

## 0.93.2

### Security

- The bundled LaTeX editor ships `hono` 4.13.28, which closes
  GHSA-fchq-xxfc-3c5m. The fault is in hono's AWS Lambda adapters, which the
  editor never included, so earlier releases were not exposed through it.
- The development dependencies `vite`, `parse5` and `semver` move to versions
  without known advisories. They only build and test the dashboard and the
  editor: the dashboard's bundle is byte-identical.

### Changed

- The interactive guide, <https://liaunal.github.io/papersmith-ai/>, opens in
  English and has the EN/ES selector of the dashboard.

## 0.93.1

### Fixed

- **`paper_cli.py` runs on Python 3.11 again.** In 0.93.0 the comparison with the
  approved plan used an f-string only Python 3.12 can parse, so on 3.11, the
  oldest version the package supports, every `paper_cli.py` subcommand stopped
  with a `SyntaxError`. A test now reads every shipped module for that syntax,
  whatever Python runs it.

### Changed

- The `Documentation` link of the package opens the interactive guide,
  <https://liaunal.github.io/papersmith-ai/>, from the terminal to the paper.
- `docs/github-token.md` explains how to connect GitHub: the browser login, the
  classic and the fine-grained token, and the permissions each one needs.

## 0.93.0

### Added

- **The final judge compares the paper with the approved plan.** A new round of
  the final judge answers every item of the plan the operator approved: the
  central problem, its causes and effects, the pillars, the hypotheses, the
  concept layers, the sections of the latest proposal and the experiments of the
  latest protocol. For the paper, an item is `kept`, `partly`, `changed`,
  `missing` or `internal`; for the experiments, `tested`, `partly`, `not tested`
  or `not needed`. An item the paper holds carries a quote that `main.tex`
  contains, and every gap carries its reason. `paper_cli.py review --plan` lists
  the items and where the comparison stands.
- **The operator decides every gap.** `paper_cli.py review --decide <item> ...
  --decision restore|accept --by <name> --words "<what they said>"` records
  whether the item returns to the paper or the experiments, or the change is
  accepted. A restored item stays owed until a later round finds no gap. The judge
  asks; it never decides.
- The paper phase of every line shows the comparison as its own sub-phase, and
  the PDF tab lists the gaps that wait for the operator.

### Changed

- **`review --input` refuses a round that skips the comparison**
  (`PLAN_COMPARISON_MISSING`, `PLAN_COMPARISON_INVALID`) and a round recorded
  while a gap has no decision (`PLAN_DECISIONS_OWED`). An incomplete decision is
  refused with `PLAN_DECISION_INVALID`.
- **`verify` and the board keep the paper phase open** until the latest round
  compares the current plan and no gap waits. A workspace without a proposal or
  a protocol has nothing to compare and is not held back.
- The `paper-reviewer` agent, the paper-writing skill, the harness flow text,
  the manual and the flow diagrams describe the step.

### Upgrade notes

- A workspace whose final judge ran before this release shows its paper phase
  open again until one more round is recorded with the comparison. Rounds
  already recorded stay as they are.

## 0.92.16

### Added

- **`verify` warns with `related-work-headings`** when the related work has a
  subsection, a lower heading, or a paragraph that opens with a label in bold or
  italics. The warning does not change `clean`.

### Changed

- **The related work is one body of connected prose, without subsections.** Each
  family of the introduction takes one to three consecutive paragraphs that cover
  its foundations, main methods and main challenges. The first sentence names the
  family and says what links it to the one before, and the connector comes from
  that relation. Before, the contract asked for one subsection per family.
- The Spanish copy of the contract, the introduction contract, the drafting
  standards, the redactor, the paper reviewer, the writing template, the harness
  flow text and caztor's guide carry the rule.

### Upgrade notes

- `smith upgrade` keeps a section contract edited in the workspace, so an edited
  `sections/05-related-work.md` still asks for subsections until the change is
  merged by hand or taken with `--force`.

## 0.92.15

### Added

- **A table or figure with a statistical test reads alone.** `verify` warns with
  `unexplained-p-value` when a float labels its test values with a bare *p*
  instead of *p-value*, does not say against which method a paired test runs, or
  does not give the level below which a difference is significant; `missing`
  names which of the three. The results contract asks for the three and for the
  correction for several comparisons. The warning does not change `clean`.

### Changed

- **`short-subsection` reads the methods and the experimental set-up too**, not
  only the results. Their contracts ask for at least three paragraphs in a
  subsection: two shorter contributions share one, titled with both names in
  their order, which opens on what joins them.
- The redactor, the paper reviewer, the harness flow text, the Spanish copies of
  the contracts and caztor's guides carry both rules.

### Upgrade notes

- `smith upgrade` keeps a section contract edited in the workspace, so an edited
  contract does not receive the new rules until they are merged by hand or taken
  with `--force`.

## 0.92.14

### Added

- **The citation cadence is a rule of every contract, and `verify` reads it.** A
  source is cited where its section first uses it, once per section and in at
  most three sections, tables and figures apart; a later sentence on the same
  work refers back in words or points to the section that introduced it. No
  paragraph of the introduction or the related work goes uncited, except the
  contribution list, the roadmap, the preamble, the closing and the lead-in of a
  table. Two warnings report the rest: `repeated-citation` and
  `uncited-paragraph`. `citation_policy.cite_once` stays the stricter opt-in.
- **Short notes and full subsections in the results.** `long-float-note` reports
  a table or figure note of more than 60 words, about three lines, and
  `short-subsection` a results subsection of one or two paragraphs.
- **Three more warnings from the same round.** `unexplained-dash` reports a table
  dash that neither the caption nor the note explains, `undefined-unit` an
  abbreviated unit (`pp`, `bps`) printed before it is spelled out or in a float
  that does not spell it out, and `conclusion-paragraphs` conclusions of more
  than five paragraphs. The results contract also asks that a rank or a count can
  be checked in the float it cites. None of the seven changes `clean`.

### Changed

- **The introduction's block 5 cites what it names.** A comparison method, a
  dataset or an instrument named there carries its reference unless an earlier
  paragraph already cites it, so the block now runs under the `resolution`
  regime and `write` asks for its evidence set.
- **Units are spelled out.** The results contract asks for an abbreviated unit to
  be written in full at its first use and in every float that prints it.
- **The conclusions take four paragraphs by default**: the proposal, the findings,
  the consequence and the future work. Findings of several contributions share a
  paragraph instead of taking one each.
- The redactor and the paper reviewer apply these rules, and the Spanish copies
  of the contracts and caztor's guides carry them.


### Fixed

- **`proposal-implementation` reads a repository that lives under a hidden
  folder.** Its notebooks and undeclared records were skipped when any folder
  above the clone started with a dot; only hidden folders inside it are skipped now.
- Four tests no longer fail on a loaded machine: the cost of the paper clusters is
  checked by its growth, and the Colab launch, the keyless deliberation session
  and Caztor's project switch wait longer for their processes.

## 0.92.13

### Added

- **Five editorial checks from a full style round.** `verify` reports, as
  warnings: `title-comma` (a comma in the title), `list-outside-contributions`
  (a list besides the introduction's contributions and one methods roster),
  `word-echo` (one content word five times or more within three consecutive
  sentences), `citation-only-cell` (a work of a related-work table shown by its
  citation alone) and `diagram-is-a-table` (a printed diagram that is a matrix
  of text with almost no arrows). None changes `clean`.
- **The published paper has a short address.** `smith ui --publish-pages` also
  serves the snapshot's paper PDF at `<site>/paper.pdf` and prints that address.

### Changed

- **Contracts of the experimental line.** The methods give each contribution its
  own subsection, up to four, with no list after the last equation. The synthesis
  table opens each work's cell with its name or key concept, then the citation.
  The closing diagram of the setup is drawn as a flow, never as a table. The main
  comparison reads one evaluation window and closes with its outcome; what limits
  it is said once, in the limitations, which also say when the final design was
  chosen with the evaluation results known. Competing methods are paragraphs
  grouped by family, not a list. Contribution items do not restate the
  paragraph that announces them, the title carries no comma, and the AI-use
  declaration names every model that worked on the paper. The guides and the
  Spanish copies carry the same rules.
- **Agents.** `redactor`, `ai-auditor`, `diagram-author` and
  `figure-visual-reviewer` follow those rules; a diagram is read again whenever
  the method, the data or the protocol it shows changes.

### Upgrade notes

- `smith upgrade` keeps a section contract edited in the workspace, so an edited
  contract does not receive the new rules until they are merged by hand or taken
  with `--force`.

## 0.92.12

### Added

- **The proposal keeps one name.** Once the introduction presents the proposal
  as `<full name> (<ACRONYM>)` and the methods define it explicitly, a draft of
  the methods, experimental setup, results and discussion, limitations or
  conclusions that calls it a generic noun (`the proposed forecaster`) or
  writes its full name out again is refused with
  `DRAFT_METHOD_NAME_INCONSISTENT`, at `write`, `write --precheck` and
  `humanize --apply`. The five section contracts carry the matching
  disqualifiers, and the methods contract asks for the name and acronym to be
  stated explicitly.
- **A `method-name` verify check.** Advisory: it reports a methods section that
  never defines the name, results or conclusions that never use the acronym, no
  results table or caption that labels the proposal with it, the full name
  repeated, and `the <head noun>` aliases.
- **Structural sentences may name the proposal.** The structural-sentence check
  no longer treats the proposal's own acronym, or the words of its full name, as
  a named external object.

## 0.92.11

### Added

- **A manuscript never names a workflow identifier.** A block draft whose prose carries an identifier of the workflow's own notation (a hypothesis `H11`, an experiment `E14`, a pillar or problem code) is refused with `DRAFT_WORKFLOW_IDENTIFIER` at `write --precheck`, `write` and `humanize --apply`, listing the hits and asking for what the identifier stands for in plain words; `verify` reports the whole manuscript through the advisory `workflow-identifiers` coherence check (`skills/paper-writing/scripts/paper_identifiers.py`). The redactor and the skill state the rule: a reader follows the paper without knowing the workflow.
- **Results and conclusions report results, not hypothesis verdicts.** A `results-and-discussion` or `conclusions` block that states a hypothesis verdict (supported, partially supported, not supported, inconclusive, rejected) is refused with `DRAFT_HYPOTHESIS_VERDICT` at the same three points (`skills/paper-writing/scripts/paper_verdicts.py`); the setup and the limitations still state what was tested and what it cannot assert. Both contracts gain the disqualifier, the results contract keeps every deficiency or restriction in the limitations section, and the conclusions ask for each contribution's measured result, its novelty and its contrast with the comparators.

## 0.92.10

### Fixed

- **The Novelty & Findings panel shows the findings of a run whose protocol was only documented after it ran.** A documentation-only protocol revision (it records definitions as the frozen code ran them and changes no experiment, threshold, test or result) superseded every `Results/discussion.json` recorded under the version it revised, so the panel's hypotheses, novelty claims and limitations, the Concept Map statuses and the manuscript graph's findings were empty. A revision now declares `**Results carried from:** vNN` (or that revision's file name) in its `## Changes` section; a discussion recorded under that version, or any later version of the same lineage up to the latest, counts as current. A line outside that section, another lineage or a version not older than the revision carries nothing (`carried_from` and `is_current(..., root=)` in `skills/_core/results/discussion.py`).

## 0.92.9

### Added

- `venue requirements` accepts an optional `level` on a section (`section` or `subsection`). `venue build` emits a `subsection` section's canonical heading as `\subsection`, label kept, right after the section listed before it, so a venue can join two canonical sections under one heading (Discussion inside "Results and discussion"). A section without `level` keeps its canonical heading level.

## 0.92.8

### Fixed

- `venue build` for the Springer Nature class (`sn-jnl`) opens the abstract argument with `\unboldmath`. The class sets the abstract under `\boldmath`, so every inline number in math mode (for example `$-1.34$` or `$\pm0.2$`) printed bold.

## 0.92.7

### Added

- **A bibliography entry carries its volume, issue and pages.** The
  OpenAlex, Crossref, Semantic Scholar and Asta connectors now read the
  volume, issue and page range off the response actually received (arXiv
  carries none, and nothing is guessed). `resolve --references` keeps them
  in the key's sidecar record; when the connector that resolved a work with
  a DOI answered none (Asta names the journal without them), Crossref is
  asked once more for those three only, when the role lists it, and the
  record says so with `locators_resolver: crossref`. `bib build` writes them
  as `volume`, `number` and `pages`, from the entry's own cached resolution
  or, when that one predates them, from the sidecar record of the same DOI,
  with a `% locators: <provenance>` comment above the entry. To fill an
  existing bibliography: `resolve --references --force`, then `bib build`.

## 0.92.6

### Fixed

- **A Springer Nature venue build keeps the abstract's first letter.**
  Springer Nature's `sn-jnl` class defines `\abstract` as a command that
  takes the abstract as its argument, so the `\begin{abstract}` that
  `venue build` emitted handed it only the abstract's first letter ("agnetic
  skyrmions" for "Magnetic skyrmions"). `sn-jnl` is now a mapped class
  family: the build sets `\title`, `\author*[n]{...}`, `\email`,
  `\affil[n]{...}`, `\abstract{...}` and `\keywords{...}` before
  `\maketitle`.

## 0.92.5

### Fixed

- **A venue built on a publisher's own class compiles without option
  clashes.** Under a class outside the mapped families (for example
  Springer Nature's `sn-jnl`), `venue build` kept every package the
  canonical preamble loads. The class may load natbib, geometry or hyperref
  itself, with options of its own, so the venue file stopped with "Option
  clash" errors. Each package the canonical preamble loads with options is
  now wrapped in `\@ifpackageloaded`, so it loads only when the class did not
  load it, and `build` reports it under `preamble.deferred`.

## 0.92.4

### Fixed

- **`venue build` accepts a section folded into another one.** When the
  operator retires a section for a venue that does not list it (its block
  bodies emptied through `substitute`, its heading line removed), the build
  dropped that section and then refused `BLOCK_HAND_EDITED`, because the
  venue file no longer carried the empty blocks. Such a section now prints no
  heading, and its empty block pairs travel byte for byte before the back
  matter.

## 0.92.3

### Fixed

- **The GitHub Pages snapshot shows the final judge and the findings.** The
  export did not answer `GET /api/paper/review` or `GET /api/model/findings`,
  so on every published site the PDF tab's final-judge panel showed no round
  and the concept map showed no verdict per hypothesis, although the live
  dashboard showed both. Both routes are now part of the snapshot on every
  line.

## 0.92.2

### Security

- **Caztor builds with a patched Vite.** Caztor's lockfile pinned vite 8.3.4,
  inside the range of GHSA-p4f5-76q4-ffq7 (critical: a network-exposed Vite
  dev server permits remote code execution, fixed in 8.3.7). Caztor now
  requires vite `^8.3.8`; the lockfile also moves rolldown to 1.2.19 and
  postcss to 8.5.35, which that release requires. The shipped Caztor bundle
  is rebuilt with it; `npm audit` reports no vulnerabilities.

## 0.92.1

### Fixed

- **The GitHub Pages snapshot answers every panel's reads.** The export only
  answered the experimental board's routes, so the Idea, Paper Type,
  Revisions and Spanish-translation panels, the Study tab of the empirical
  lines and the Review tab of the review line were empty on the published
  site. Each is now exported; a line's own tab is requested only for that
  line, and a refusal the live backend gives (no draft evaluated, no
  translation) is kept as the panel's answer.
- **The concept map, experiments and novelty views show under any line that
  holds their data.** A workspace moved to another line with `smith kind set`
  keeps its model specification, experiments protocol, novelty gate, SOTA
  atlas and novelty graph, but those tabs and graph buttons were hidden under
  every board but the experimental one. `/api/status` now lists the views
  whose data is on disk (`experimental_views`) and the page shows them, live
  and in the snapshot; a workspace without the data still shows none.
- **The public masking hides people, not the paper's words.** An empty
  `\author{}` made the author reader scan the abstract and take phrases such
  as "as a phase transition requires" for names, and the "No author assigned"
  default was declared too, so words like "phase" and "transition" became
  `[author-N]` across the snapshot. Every `\author` (and authblk's
  `\author[n]`) argument is now read only up to its closing brace, all of them
  are read, and placeholders declare nobody.

## 0.92.0

### Added

- **The board shows the current state without being asked.** The board
  refresh (`smith ui` at start, the dashboard's **Update board**) now also runs
  the deterministic steps an agent used to run by hand when the operator typed
  "update smith ui": the latest proposal revision drawn inside the SOTA sky
  (`proposal_sky.py`: the workspace's own `merge_proposal_sky.py`,
  `check_atlas.py` and `render_atlas.py` write `proposals/<revision>.graph.html`
  when it is missing or older than its overlay or the atlas, never over a good
  picture when the check fails); the idea nodes of
  `.papersmith/novelty_graph.json` (causes, effects, pillars, hypotheses) kept
  on the specification's current ideas, every other node an agent wrote kept
  (`novelty_sync.py`); and the SOTA citations check, whose owed citations the
  board reports as *needs attention*.
- **`smith ui --refresh-only`** runs that refresh without serving and prints
  each artifact's state, the current phase, its missing steps, the open gates
  and what needs attention. The proposal and experimental deliberation skills
  and the harness flow run it after publishing a revision.
- **The Concept Map's phase badge follows the evidence.** `/api/model` carries
  `phase_label`, the phase the board's status computes; the agent-written `trl`
  stays as the badge's tooltip.

### Changed

- **`--export-snapshot` and `--publish-pages` refresh the board first**, so the
  GitHub Pages copy shows the current state; `--no-refresh` exports what is on
  disk. The publish still never touches HEAD, the branch, the index or any
  existing file; only the refresh's derived artifacts may appear.

## 0.91.1

### Fixed

- **Proposal, experiments and study-protocol deliberation on documents with prototype-named
  words.** A document containing a word such as "constructor" made every
  `RESOLVE_TARGET` block with "terms[t].push is not a function", and
  `ADOPT_INITIAL_REVISION` wrote the revision without its state or receipt.
  The concept index now keeps its terms in null-prototype maps
  (`skills/_core/deliberation/engine/concept-index.ts`); pinned by
  `tests/deliberation-concept-index-prototype-keys.test.mjs`.

## 0.91.0

### Added

- **Consistency checks in `verify`** (`paper_consistency.py`, its own
  `consistency` key), from a coauthor's review of a manuscript every other check
  had passed:
  - `cited-source-overlap` fails, and makes the report unclean, when a sentence
    shares seven or more consecutive words with the ingested text of a source it
    cites; `write` and `write --precheck` refuse the same draft
    (`CITED_SOURCE_OVERLAP`);
  - `data-facts` warns when a count of samples, views, features or classes
    differs from the prepared data;
  - `entity-registry` warns about a forbidden or respelled name, and about a list,
    table or figure that orders the datasets differently, in the text, the
    supplement and the printed figures;
  - `symbol-clash` warns when one letter is an index and a quantity in the methods.
- **`couplings.json` `entities`**: the display name, forbidden aliases, dataset
  folder and order of every dataset, method and metric. Without it the two checks
  that need it read `unmeasured`.
- **Editorial checks in `verify`** (`paper_editorial.py`, its own `editorial` key),
  eighteen warnings that never change `clean`: `compared-not-reviewed`,
  `code-style-name`, `spelling-variant`, `missing-limitation`, `figure-load`,
  `definition-near-use`, `results-follow-contributions`, `author-names`,
  `pipeline-voice`, `citation-command-fits-style`, `contribution-caveat`,
  `abstract-names`, `constant-rationale`, `inputs-listed`,
  `simpler-variant-discussed`, `number-dense-paragraph`,
  `conclusion-repeats-results` and `pointer-holds-the-number`.
- **`recheck`**: after a revision written with `substitute` or `humanize`, lists
  the blocks no judge has read as they stand, and judges one over the text on disk.
- **Coauthor rounds**: `revision_cycle coauthor-import <pdf>` reads a coauthor's
  PDF annotations into a round, each with its page, the text it marks and the block
  it falls in; `coauthor-set` records whether each one is done, declined or a
  question, and the answer.
- **Twenty-eight disqualifiers in the applied-AI contracts** (methods, set-up,
  results, related work, introduction, conclusions, abstract), from the same
  review: units of added terms, ranges, masks and blind spots of a score; a
  reason for every constant; the variables of each view; what the full method
  adds over a simpler arm; no concession inside a contribution; a claim no wider
  than its source. A block already written reads as drifted under
  `contract-currency` until it is written again.
- **`validate --scope`**: what a source measured, kept in the evidence record.
  The contract and final judges compare each cited claim with it.
- **Reader-side findings**: `paper-reviewer` also reports over-hedged statements,
  a motivated task that is not the evaluated one and history claims the logs
  contradict; `experiments-reviewer`, `math-tutor` and `ai-auditor` probe blind
  spots, units and phrases an outsider cannot restate.
- **`couplings.json` `own`, `compromises` and `spelling`**: a method of this paper,
  which needs no citation; the compromises the Limitations must name; the English
  variant. All optional.
- **`venue build` refuses `CITATION_COMMAND_UNPRINTABLE`**: `\citet` and its kin
  under a reference style that prints no author names came out as `(author?)`.
- **`/datasets facts`** and `prepare --views`: `datasets/<slug>/data-facts.json`
  holds the counts a paper may quote, measured from the prepared file.

### Changed

- **The AI-use declaration always cites the papersmith paper**: every
  declaration, whatever the venue, carries one framework sentence, "the authors
  used AI agents orchestrated by the papersmith framework~\cite{perezrosero2026papersmith}
  (version <release>, \url{https://github.com/LIAUNAL/papersmith-ai}) and run in
  <harnesses> ...", ending "After using papersmith, the authors reviewed and
  edited the content as needed at its approval gates and take full responsibility
  ..." (Elsevier verbatim; the MDPI, IEEE and other-venue variants keep the same
  sentence). `sections/10-back-matter.md`, its Spanish copy and the new
  block-specific disqualifier say so.
- **One record of the paper (`paper_framework.REFERENCE`)**: Pérez-Rosero et al.
  (2026), arXiv:2612.04686, DOI `10.48550/arXiv.2612.04686`. The packet's
  `ai_usage.framework` now carries it as `reference`.
- **The citation works with no evidence and no ingested PDF**: `bib build`
  writes the `perezrosero2026papersmith` entry (`@misc` with `doi`, `eprint`,
  `archivePrefix`, `primaryClass`) whenever `main.tex` cites it;
  `resolve --references` records it as resolved offline; `verify` neither
  reports it missing nor asks it for an abstract; `validate --sentence` admits
  this one `\cite` under `none` in `bm-ai-use-declaration` only. Every other key
  behaves as before.

### Behaviour changes

- A workspace whose manuscript already copies seven words from a cited, ingested
  source reads `clean: false` until the sentence is restated or quoted.
- `venue build` now refuses a manuscript with `\citet` and its kin when the
  venue's reference style prints no author names.
- Blocks written under the earlier contracts read as drifted under
  `contract-currency`. No file of a workspace changes shape: the new keys of
  `couplings.json`, `scope` in the evidence records and
  `paper/.paper-writing/judgments.json` are optional.

### Fixed

- `contribution-list` no longer fails on a block that names a single contribution:
  a block enumerates the list when it names two of them, or the only one declared.

## 0.90.1

### Changed

- **Figure and table text prints between 0.70 and 1.00 x body**: the upper
  bound of the printed-text range widens from 0.90 to 1.00 x the manuscript
  body size; the 0.70 floor is unchanged. The single constant
  `print_scale.MAX_RATIO` (and the standalone copy in the experiment kit's
  `ps_figures.py`) now reads 1.00, so diagrams, plots, `place`,
  `figure-review measure`, the manuscript QA pass and the `write` table lint
  all follow. A table in `\normalsize` (or declaring no size) now sits at the
  cap and is clean, so `table-font-above-cap` no longer fires on it; it still
  fires for `\large` and larger. `\small` is allowed at every body size.
  `maxPrintedPt` in the `write` envelope is 1.00 x body. Contracts 02, 03 and
  05, their Spanish copies, the guides, the agent definitions and their
  projections state the new range.

## 0.90.0

- **Opt-in Codex skill discovery.** Use `smith init --tools codex` in a new
  workspace or add `codex` to the runtime list passed to `smith upgrade --tools`.
  Codex discovers the canonical Smith skills through the same `.agents/skills`
  link as Antigravity, with no copies and no change to the default runtime list.
  Prompt gating is manual in Codex, and Smith custom agents are not projected.

## 0.89.2

- **The pipeline view reads in the light theme.** The Overall Pipeline Flow card kept its dark
  gradient in the light theme, with white phase titles and pale badges on it, and the phase cards
  below kept a dark gradient under dark text. In the light theme the card now uses the light
  surface, the titles and badges use dark green and blue inks without glow, pending steps use a
  grey ink, and the passed and active phase cards keep their coloured top border on a light body.
  The dark theme is unchanged.
- **The dashboard no longer shows invented telemetry.** On the applied-AI (experimental) line the
  Telemetry and Costs tab and the header's token counter showed fixed example numbers written in
  the server (tokens, tool uses and durations per phase) as if they had been measured. Each started
  phase now gets a row with no number and the note "No telemetry is recorded for the experimental
  phases yet", as the other lines already did; the tab's totals and the header counter show a dash
  and "Measured phases" counts only rows that carry numbers. The note is translated in Spanish.

## 0.89.1

- **The shared paper flow names the restructure line.** The flow text that `smith init` writes into
  a workspace's harness entrypoints (`CLAUDE.md`, `OPENCODE.md`, `.pi/APPEND_SYSTEM.md`,
  `.agents/AGENTS.md`) now lists `restructure` among the lines with their own flow, and the
  README's link to the paper-type section points at its current heading.

## 0.89.0

- **A restructure line for a draft the operator already wrote.** `smith init --kind restructure`
  rebuilds a base draft around its problem tree, hypotheses and experiments, as the sections of
  `sections-restructure/`. Every element carries its quote from the draft or an `unclear` marker,
  and each rebuilt section is approved by the operator before it is archived. Its skill is
  `/restructure`; its rebuild step refuses an element without a quote or an unclear entry.
- **A revision cycle after submission.** The dashboard's Revisions tab ingests the journal
  reviewers' reviews per round (1, 2 or 3; PDF, MD or TXT; every upload a new version), judges each
  observation against the final judge's latest round through the `revision-analyst` agent (verdicts
  need a quote that appears word for word), and holds an improvement plan the operator approves.
  Approval creates a new iteration and keeps the earlier ones and the submission. The downstream
  phases from an approved iteration are not yet run.
- **A base draft judged before it is revised.** `draft-evaluation` scores a draft (PDF, TEX, MD or
  DOCX) on style, AI use and approval, with a verdict; its improvements join the revision plan.
- **Every paper line's skills reach the harness commands.** `scripts/sync-repo-harness.py` renders
  every paper line, so the slash commands of the eight line skills are projected to
  `.claude/commands`, `.opencode/commands` and `.pi/prompts` (it previously rendered only the
  default line).

## 0.88.0

- **smith says when a newer release is out.** `smith status`, `smith doctor` and `smith ui` check
  PyPI at most once a day (2 s timeout, cached in `$XDG_CACHE_HOME/papersmith/latest.json`), name
  the upgrade command for how smith was installed (pipx, uv tool, pip, git URL or clone) plus
  `smith upgrade` for each workspace, and stay silent offline. `smith status --json` gains an
  optional `update` field, `smith doctor` a `latest release` row and the dashboard a topbar badge.
  `PAPERSMITH_NO_UPDATE_CHECK=1` turns it off; it is also off when `CI` is set.
- **Search every ingested paper at once.** `python skills/paper-ingestion/scripts/guidance_index.py
  search "<terms>"` ranks sections of all papers under `guidance/` by BM25 (SQLite FTS5, with an
  any-word and a substring fallback) and returns each hit's paper folder, heading path, byte range,
  page and snippet; the index is `.papersmith/guidance.fts.sqlite`, rebuilt incrementally and
  ignored by git. The read-only MCP tool `papersmith.guidance_search` runs the same search without
  writing the index. `paper-reviewer`, `paper-replicator` and `section-grounding-auditor` use it
  to find candidate passages; the verbatim-quote verifiers still decide whether a quote holds.
- **Every skill file fits one read.** proposal-implementation (267 KB plus a 177 KB usage
  guide), remote-execution (186 KB), skill-audit, both deliberation skills and
  experimental-implementation are now cores under 50 KB with verbatim `references/` slices;
  their agents name only the slices they apply, and `tests/test_skill_read_budget.py` keeps every
  `SKILL.md` and Markdown reference inside the 50 KB single read of Pi and OpenCode.
- **One source per agent procedure.** The two walk agents read one shared procedure
  (`skills/_core/implementation/walk-procedure.md`) instead of two drifting copies, and each figure
  check has one owner: `figure-auditor` measures, `figure-visual-reviewer` judges by eye, and the
  orchestrator runs both wherever a figure is audited.
- **Agents read only what they apply.** `skills/paper-writing/SKILL.md` was 220 KB and 13
  agents were told to load it whole; Pi and OpenCode read 50 KB per call and Claude Code about
  25k tokens, so no agent reached the `write` pipeline in one read. The skill is now a 23 KB
  core with a delegation map and 22 reference slices under `references/`, each under 50 KB, and
  every agent names only the slices it applies. Nothing was reworded; a test pins that the
  slices are lossless, ordered and resolvable from every harness.
- **A strong-model judge always verifies the writing.** `contract-auditor`,
  `section-grounding-auditor`, `ai-auditor` and `paper-reviewer` pin `model: opus` (Claude Code;
  the other harnesses run them on their session's model).
- **See which model each agent runs on.** The office card and
  `python -m skills._core.command_center.agent_models . [--json]` show, for every agent and each
  harness (Claude Code, OpenCode, Pi, Antigravity), whether its model is pinned or inherited and
  which model that is. A judge not confirmed on a top-tier model gets a warning, and every alert
  says how to pin another model in that harness by a means that survives `smith upgrade`, or that
  none exists.
- **Fewer blind redrafts behind the same two-judge gate.**
  - `write --precheck` runs every deterministic check before a judge is spawned.
  - The contract and grounding judges run in parallel on one draft; a block is written only when
    both pass, and a refusal names every unsupported sentence.
  - The one bounded re-draft is shared by every judge. When it fails again, `write` records a
    terminal `escalated` state and refuses `AUDIT_EXHAUSTED`: stop and ask the operator. A block
    is never passed automatically.
  - The redactor self-checks its draft against the contract before returning and stays
    read-only; the skill names its spawn.
- **Disqualifiers can name their block.** A leading `[block: <id>[, <id>]]` marks a rule judged on
  those blocks only; unmarked rules stay section-wide, and a marker naming no declared block is
  ignored, so older or customized contracts behave as before. 88 rules of the shipped contracts
  carry one.
- **Every skill description fits a 250-unit listing budget.** All four harnesses load every
  description into every session; each now carries its trigger and verbs, and its former long
  text is the skill's **Scope** paragraph, read only when the skill runs.
- **The prompt gate scores first.** Slash commands (Claude Code, OpenCode, Pi) and the Antigravity
  rules run `prompt_gate check` themselves and read `skills/prompt-gate/SKILL.md` only when the
  prompt fails.
- **Fixed:** the dashboard tutors now run the model their agent file declares (`claude -p`
  received no `--model`); the walk agents no longer contradict the doctrine that a rehearsal is
  run, not offered; `paper-writing` no longer says OpenCode, Pi and Antigravity have no sub-agents.

## 0.87.0

- **The board follows the current iteration.** Pillars, hypotheses and the problem tree take
  their identity (ids, statements, pillar links, experiments) from the latest published proposal
  revision's sky overlay at every reader: `/api/model`, the phase steps, citations and the
  manuscript graph. `.papersmith/model_spec.json` only adds enrichment.
  - A new `idea_sync` (`python skills/_core/command_center/idea_sync.py --root . [--dry-run]`),
    also run by "Update board", rewrites the spec from that revision. Entries the revision
    dropped move to `novelty.retired` with the last revision that held them, and
    `novelty.source_revision` records the source.
  - `/api/model` flags a spec synced from an older revision as `stale`, and the refresh report
    lists what was added, retired or updated.
- **Findings follow the latest protocol and the proposal's hypothesis ids.**
  - The novelty overview, the manuscript-graph findings and the Concept Map statuses count only
    the discussions recorded on the latest published protocol. Older products show as
    superseded and never merge with the current ones.
  - Each finding appears under the proposal hypothesis that names its experiment. This reads
    `proposal_hypotheses` when the discussion carries it, or derives it from the revision's
    experiments without rewriting the discussion. `discussion_cli.py link` backfills the field.
  - The Concept Map's hypothesis badges read the current findings ("supported (current protocol
    v23)"), and the new `GET /api/model/findings` serves them.
- **A contribution type judged on an older revision or protocol is flagged stale.** The callers
  record `contribution_type_revision` (proposal mode) or `contribution_type_protocol` (findings
  mode) beside it, and the board shows a stale badge until the judge-reviewer runs again.

## 0.86.0

- **Applied-AI papers show illustrative results before performance.** The experimental line's
  results contract gains a required block, `rd-illustrative`, before the general task. Before any
  aggregate metric (error, R², accuracy and the like) it shows what the novelty does at its basic
  stages:
  - the improved representation: imshow maps or plots of internal quantities for a
    physics-informed network, a transformer or a new architecture;
  - for a new loss or regularizer, how it converges and how its terms interact;
  - for time series, regression and similar tasks, prediction examples on the toy set and the
    most relevant real or semi-synthetic dataset: the input window and the estimate against the
    target and the most relevant comparators, with a confidence or variability band (model-native,
    Monte Carlo or Monte Carlo dropout);
  - for classification and clustering, latent spaces at key points (UMAP, t-SNE or similar),
    confusion matrices and ROC curves.

  The experimental set-up declares the illustrative instruments (examples, comparators, band
  method, embedding points), and an item that does not apply is named with its reason. The general
  task's share of the section moves from 40-66 % to 35-55 %. The Spanish contract copies, the
  dashboard's writing template and its block guide follow.
- **The experiment flow plans and records them.** The experimental-deliberation protocol declares
  the illustrative artefacts in each experiment's expected report. Experimental-implementation
  records their raw material under `Results/illustrative/` and the loss-term histories. The
  experiments-reviewer reports a declared illustration with no record as a major finding.
- **Six more chart helpers in `ps_figures`:** `forecast_plot`, `loss_terms_plot`, `heatmap_plot`,
  `embedding_plot`, `confusion_matrix_plot` and `roc_plot`, drawn from given arrays in the house
  style.
- **The reviewer and the redactor follow.** The paper-reviewer reads Results that open on aggregate
  metrics without the illustrations as a Quality and Clarity weakness, and the redactor drafts
  `rd-illustrative` first.

## 0.85.1

- **Figures are measured against every built venue, not only the canonical layout.** A venue
  can set a larger body than the canonical paper (Energy and Buildings: 12 pt against 11 pt),
  so a figure that passes `place` could print below the 0.70 x body floor in the journal
  version. `venue build` now measures every figure the venue manuscript includes, placed data
  figures and rendered diagrams, at the width its `\includegraphics` sets and against that
  venue's body size and text width, and records each one below the floor or wider than the
  text under `figure_print` in its output and `build.json`, with the size to redraw at. `place`
  adds the same measurement per built venue as `venueWarnings`. Nothing new refuses; the
  canonical gate is unchanged.
- **A workspace can opt in to versioning its research content.** By default a workspace keeps
  research content local ("structure versioned, content local"), so a new figure or supplement
  source under `paper/` never reached the repository. `track_research_content: true` in
  `papersmith.yaml` makes the managed `.gitignore` block version `paper/`, `proposals/`,
  `experiments/`, `guidance/` and `protocol/`. LaTeX build products, `*.before-*` backups,
  `sota-pool/atlas.html`, `implementations/*` and engine state stay ignored. `smith upgrade`
  rewrites the block either way. The default block is byte-identical to 0.85.0, new
  workspaces declare the key as `false`, and a non-boolean value is refused.

## 0.85.0

- **Figures over tables in Methods and Results, for every paper line.** Each line's Methods and
  Results/Discussion contracts carry one rule: comparisons, distributions, trends, effects with
  their intervals and time series are drawn as data figures (line, bar, dot-and-whisker or forest,
  violin or box plots, heat maps) or diagrams. A table is kept only for values a reader looks up
  exactly (settings, hyperparameters, dataset, participant or hardware characteristics, metadata)
  or when the venue requires one. Among the floats of those sections the target is about 60 %
  figures. Extent lines now allow at least as many figures as tables, and per-line sentences that
  asked for a table per outcome or per theme ask for a figure. The Spanish contract copies, the
  review board and the review flow template follow.
- **New `verify` check `figure-table-balance`.** It counts figure and table environments
  (`longtable` included) in the Methods, experimental set-up, Results, Discussion, data records,
  technical validation, hardware description and validation sections, from the block markers. It
  fails when figures are under 60 % of those floats; a section set with no table passes.
- **Captions are at most four lines.** Every contract that governs figures or tables says so:
  notation and further definitions go in a table note or the text. The new `verify` check
  `caption-length` fails on a caption longer than 70 words (about four single-column lines); a
  paper with no caption passes.
- **Chart helpers for run scripts.** `ps_figures` adds `interval_plot`, `grouped_bars`,
  `distribution_plot` (violin or box) and `line_plot`, drawn in the house style, so a results table
  can become a figure without a new plotting stack.
- **Agents read the same rules.** The redactor drafts figures first and short captions; the
  paper-reviewer reads the figure-to-table ratio and long captions under Clarity; the venue
  adapter keeps 60/40 when the venue allows it; the figure-review `numeric-text` advisory and the
  manuscript QA advice offer a data figure first.

## 0.84.6

- **The accepted idea on the board is English.** `paper_type_cli.py accept` now takes the
  approved English idea brief draft (`.papersmith/idea_brief.json` `draft.text`) when
  `--idea-file` is omitted, and refuses an idea or a `--by` that reads as Spanish prose
  (`IDEA_NOT_ENGLISH`, `OPERATOR_NOT_ENGLISH`) with a message that names the English draft to
  use; nothing is written on a refusal. An English acceptance works as before. The `paper-type`
  skill tells the agent to record the approved draft and an operator name or role, never a quote.
- **A stored acceptance that is not English is flagged.** The Paper type panel
  (`/api/paper-type` `language_notice`) and the empirical board's plausibility step name the
  fields of `.papersmith/plausibility.json` that read as Spanish and the command that records the
  acceptance again in English. Re-recording changes the idea, so an agreed paper type turns
  `agreed_stale`, as for any new idea.
- **Board-shown agent text follows the board language.** The headless prompt reviewer and the
  paper-type advisor contract write what the dashboard shows in the board language the request
  names, English by default, instead of the operator's language. `/api/prompt/review`,
  `/api/plausibility/suggest` and the phase console now default to English, the board's default;
  a language the board passes still works.

## 0.84.5

- **`venue build` keeps the preamble hooks a journal requirement needs.** The build copies the
  canonical preamble statement by statement and dropped `\AtBeginDocument{\linenumbers}`, so the
  continuous line numbers Energy and Buildings asks for never reached the venue file although
  `\usepackage{lineno}` did. `\AtBeginDocument`, `\AtEndPreamble`, `\linenumbers` and
  `\modulolinenumbers` are now kept; anything else unrecognised is still dropped and reported.

## 0.84.4

- **`skeleton --frame` writes the canonical document frame of `paper/main.tex`.**
  `scaffold` wrote an empty `main.tex` and `skeleton` opened block markers
  only, so nothing wrote the preamble, `\begin{document}`, the section
  headings, the bibliography lines or `\end{document}`; a redactor then put the
  body `\section` lines inside the blocks and `venue build` printed every
  heading twice with no packages loaded. `--frame` writes that frame once:
  one `\section{<Title>}\label{sec:<id>}` line per body section outside the
  blocks, titles and order taken from the section contracts, the back matter
  before `\bibliography` and the appendices after it. An existing frameless
  paper gets it with `skeleton --frame` alone; blocks move whole and keep
  their bodies and digests. It refuses `FRAME_OUTSIDE_TEXT`,
  `FRAME_BLOCK_CARRIES_HEADING` (naming each body block that carries its own
  heading) and `FRAME_BLOCK_UNDECLARED`, writing nothing.
- **`write` refuses a body block draft that carries a section heading**
  (`DRAFT_SECTION_HEADING`). Back-matter declarations keep their own
  `\section*`; a `\subsection` stays free.
- **The `papersmith.yaml` reader keeps every key after a list of mappings.** An
  `authors:` list of `- name: ...` items with nested keys ended the parse silently, so
  `paper_writing.roles` was dropped and `resolve` refused `RESOLVER_ROLE_EMPTY`. A list of
  mappings now reads as a list of dicts, and any line the reader cannot place refuses
  `PAPERSMITH_CONFIG_UNREADABLE` naming that line instead of a partial read.
- **`venue build` maps the revealed author block into the class's own commands.** The
  minipage of the revealed-author template was split across `\author{\begin{minipage}...}` and
  `\address{...\end{minipage}}`, invalid LaTeX, and the e-mails, ORCID and corresponding-author
  lines landed in `\address`. The block is now parsed (with or without the minipage, wrapped
  affiliation lines joined) into elsarticle `\author[affN]`, `\ead`, `\cortext`, `\fntext` and
  `\address[affN]` (IEEEtran and llncs take their own equivalents); the article fallback keeps the
  block verbatim. A block it cannot place refuses `TITLE_BLOCK_UNPARSEABLE`.
- **elsarticle highlights go in the `highlights` environment.** The `bm-highlights` itemize is set
  inside the front matter as `\begin{highlights}...\end{highlights}`, no longer as a
  `\paragraph{Highlights}` among the declarations; a block without an itemize refuses
  `HIGHLIGHTS_UNPARSEABLE`.
- **`venue build` keeps the heading lines the canonical file writes between blocks.** A
  `\subsection{Limitations}\label{sec:limitations}` opening the limitations blocks was dropped and
  replaced by a numbered `\section{Limitations}`; every `\section`/`\subsection` line is now kept
  as written, and a section opening with a `\subsection` travels after the section before it.

## 0.84.3

- **The whole reference-sources section of an experimental protocol is
  skipped by the source-authority check.** 0.84.2 ended the skipped span at the
  next level-2 heading, but the data paper quoted there carries level-2
  headings of its own (`## Structure`, `## Provenance`, ...), so a source
  sentence such as "… obtained from a nearby weather station …" under its
  `## Structure` heading still raised `SOURCE_AUTHORITY_CONFLICT` on every
  accept. The span now ends at the `## Changes` header that successors render,
  or at the end of the document.

## 0.84.2

- **`experimental-implementation`'s `env` names a requirements file the skill
  ships.** The shared engine prints
  `pip install -r <skill>/assets/requirements-dev.txt`, and the experimental
  skill did not carry that file, so the printed command failed with "Could not
  open requirements file". It now ships the same development requirements as
  `proposal-implementation`, and a test checks that every requirements file
  `env` names exists.
- **The results discussion and the Experiments view read the canonical
  paragraph labels.** `experimental-deliberation` declares
  `**Success criterion:** …` at the start of a paragraph, optionally on a
  bullet, as the canonical form, but `discussion_cli.py scaffold` and the
  command center's Experiments view only read the bullet form, so a protocol
  written in the canonical form scaffolded with every criterion empty. Both
  now read either form, with the first label winning as before.
- **Quotes of the data paper no longer raise a source-authority conflict on
  every successor.** `detectConflicts` scanned the `## Reference Sources`
  section, which holds the data paper verbatim, so a source sentence such as
  "… obtained from a nearby weather station …" had to be acknowledged on the
  accept of every later revision. Lines under that heading are now skipped
  until the next level-2 heading; every other section is checked as before.
- **The experimental skill's docs say what it ships.** They said the domain
  ships no `assets/kit/`, while it ships the figure helper
  `assets/kit/ps_figures.py`; they now say it ships no scaffold kit.

## 0.84.1

- **The paper's phases and the systematic-review checklist work in a cloned
  or moved workspace.** A provenance record keeps the contract path that
  `substitute --contract` received, which is absolute on the machine that
  wrote the block. On any other machine that path is gone, so
  `paper_cli.py phases` crashed with `FileNotFoundError`, and
  `review_cli.py checklist`, which reads `phases`, reported every declaration
  as missing (PRISMA item 24 owed although `review-registration` was
  declared). `plan`, `phases` and `verify` now look the contract up by file
  name in the workspace's own `sections/` first, and fall back to the
  recorded path, so a copy on the same machine reads its own contracts. A
  contract found nowhere reads as `drifted` instead of crashing the report.
  The persisted record is unchanged, so no migration is needed.

## 0.84.0

- **Idea shaping: an optional guided phase before plausibility.** An operator
  with a vague idea can run `/idea-shaping`, `smith idea` in a terminal, or
  the dashboard's *Idea* tab (lane 2a of phase 2; no new phase, nothing
  locked). The operator first decides the sources: `banco-lia`, another bank
  MCP (searched like banco-lia when it exposes `search_bank`, otherwise used
  only through the agent's own tools), or none. Then it asks for the author
  profile (ORCID, OpenAlex, or a Google Scholar link used only to find the
  author in OpenAlex; Scholar is never scraped), the experience and the
  interests, one question at a time. The engine proposes three topics, each
  with its evidence named by source (in the CLI and the tab); in
  `/idea-shaping` the new read-only `idea-guide` agent also suggests topics
  and drafts in the conversation. The operator picks or combines the engine's
  topics, and a draft of at least two sentences is checked live against the
  plausibility prompt gate; once the operator approves it, `smith idea
  approve` (and later `smith idea handoff`) prints `/plausibility <draft>`,
  which only the operator launches. Every step is recorded in
  `.papersmith/idea_brief.json`; its file mode is kept when it is rewritten.
  The flow text of every harness, the plausibility skill, the README and
  `docs/skills.md` (section 32) and `docs/cli.md` (`smith idea`) describe it.
- **The Idea tab replaces Phase 2's inline thematic help.** Phase 2's console
  no longer carries the *Ayuda temática* keyword box: its **Shape the idea
  first** button (*Construir la idea primero*) opens the new *Idea* tab, whose
  step 4 holds the bank help (*Ask the bank*, still
  `POST /api/plausibility/suggest` for `banco-lia`, or the `search` action of
  `/api/idea/bank` for another compatible bank); its proposed idea becomes
  the step-6 draft, launched with **Launch plausibility**. The tab's routes are
  `GET /api/idea` and `POST /api/idea/{bank,profile,experience,interests,topics,choose,draft,approve}`,
  same-origin only; an engine refusal answers `{"ok": false, "code",
  "message"}` with `409` for a damaged file (`BRIEF_UNREADABLE`,
  `MCP_CONFIG_UNREADABLE`) and `422` otherwise, including `FIELD_TYPE` for a
  field that is not text.
- **`smith idea bank --add` writes `.mcp.json` safely.** It adds the server
  entry keeping every other server and the file's mode, refuses a symlinked
  `.mcp.json` (`MCP_CONFIG_SYMLINK`) and a non-text server field
  (`FIELD_TYPE`).

## 0.83.0

- **Paper types: plausibility now ends by agreeing which kind of paper the idea
  becomes (#198, closes #197).** `/paper-type` records the accepted idea in
  `.papersmith/plausibility.json`, scores it 0-100 against a catalogue of eight
  types (`skills/_core/paper_types/paper_types.json`, deterministic, no model
  call), has the new `paper-type-advisor` agent relate each type to the idea,
  and records the type and variant the operator agrees in
  `.papersmith/paper_type.json`. The dashboard gains a *Tipo de paper* tab
  (`/api/paper-type`, `/api/paper-type/score`, `/api/paper-type/agree`) and an
  advisory sub-step 2.5 that locks nothing. `smith kind set <type> --by <name>`
  moves a workspace to the agreed type's line: it applies the line's contracts
  and flow text through `smith upgrade`, removes the other line's files only
  when unedited, and refuses once a proposal revision or `paper/main.tex`
  exists (or, leaving an empirical line, a study protocol) unless `--force`. `smith upgrade` no longer overwrites
  a section contract the workspace edited (`--force` still does). The
  applied-AI (`experimental`) flow is unchanged, pinned by a characterization
  test.

- **Eight paper lines (#198-#205).** `smith init --kind` takes `experimental`,
  `review`, `observational-measurement`, `hardware`, `lab-simulation`,
  `data-resource`, `experiment-intervention` and `qualitative-participatory`.
  Each line has its section contracts, its flow in every harness entrypoint,
  its line skill, its own board in `smith ui` (steps, gates, a *Revisión* or
  *Estudio* tab) and a final-judge rubric (`systematic-review`,
  `empirical-study`, `measurement-science`, `data-descriptor`,
  `qualitative-study`; `ml-conference` stays the experimental one). The
  empirical lines share `/study-protocol-deliberation` and the operator's
  protocol lock, ethics and registration records, own-data dictionaries and
  quality checks, an append-only analysis log that labels runs confirmatory or
  exploratory, participant-flow diagrams, a measurement core (GUM uncertainty,
  Bland-Altman and ICC agreement) and a reporting-checklist engine (PRISMA
  2020, STROBE, STARD 2015, COSMIN, HardwareX, GUM, Datasheets, CONSORT 2025,
  ARRIVE 2.0, SRQR, COREQ, ACCORD). The assistant never generates data or
  records an operator's decision.

- **The experiment-intervention line records the allocation, never the
  list.** The operator's allocation record (method, row count, concealment)
  is bound to the list's hash, and a trial with people needs a prospective
  registration.

- **The qualitative-participatory line quotes participants verbatim.**
  Registered transcripts, codebook versions and theme sign-off, quotes
  checked by `verify`, and consensus rounds with MICMAC.

- **Caztor, a LaTeX editor in the PDF tab (#196, closes #195).** The PDF
  Preview tab can show Caztor (files, LaTeX editor, the PDF it compiles with
  Tectonic into `.caztor/build`, and an assistant chat) in place of the
  viewer. It comes prebuilt with the install, runs on Node.js 26 and
  `tectonic` (downloaded once and checked against pinned SHA-256 when
  missing), binds loopback, can be framed only by the dashboard and stops with
  `smith ui`. Its page token is handed only to a browser holding the terminal
  login, through a per-launch key passed in the environment; downloads run
  outside the editor's lock, so stopping never waits for one. Both bundles
  ship third-party notices, and `scripts/build-caztor.py --require` refuses a
  Node older than 26. The final judge's panel gains a "Run round N of the
  judge" button.

- **A new PDF tab layout (#196).** One toolbar serves the viewer and the
  editor (editor switch, Style & redundancy, open in a new tab, the Change
  Control toggle with its pending count); the Change Control panel folds to a
  narrow handle; the editor and the viewer fill the window height; the board
  banner shows one title line with a Details toggle. Opening the CLI
  assistant takes the keyboard from Caztor, and a reload asks for Caztor
  again instead of keeping an old message.

- **One locked dependency set (#207, closes #58).** `env/environment.yml` is
  the single dependency source, locked with conda-lock for linux-64, osx-64,
  osx-arm64 and win-64 (`env/cpu.conda-lock.yml`; CUDA and ROCm locks
  beside it). `scripts/setup_env.py install` and CI build the environment
  from the lock instead of solving hand-written lists, and the dashboard's
  own runtime takes its bounds from `env/environment.yml`; `install` skips
  the rebuild when the environment matches its lock (`--rebuild` forces it)
  and downloads everything before replacing it. `requirements.txt` is generated from the
  same source; `scripts/lock-env.py` refreshes the locks
  (`docs/releasing.md`).

- **WSL: the dashboard opens the login URL in the Windows browser again
  (#188).** Without `wslview`, `smith ui` and the **Activate** button handed
  the terminal login URL to `explorer.exe`, which opens the Documents folder
  for a URL with a query string while reporting a launch. They now use
  `rundll32.exe url.dll,FileProtocolHandler`, and never Explorer; with no
  launcher the page says to open the login URL `smith ui` printed.

- **`verify` screens citations (#182).** Three advisory `warnings`, never
  failures: `CITED_MORE_THAN_ONCE` when `couplings.json` opts into
  `"citation_policy": {"cite_once": true}`; `QUOTE_SHARES_NO_TERM_WITH_CLAIM`
  for an evidence record whose verbatim quote shares no content term with the
  claim it is recorded to hold; and `SOURCE_SHARES_NO_TERM_WITH_PAPER` for a
  cited source whose title and abstract share no term with the paper's title,
  abstract and declared contributions (a possible off-field source). The
  screen is lexical and offline; the final judge still reads every citation.

## 0.82.0

- **Prompt quality gate.** Every prompt a phase skill receives is scored
  before the skill runs: a deterministic per-skill score
  (`python -m skills._core.command_center.prompt_gate check`) and a rubric
  from published prompt-engineering guidance. Under the threshold (60) or on
  a critical failure, the agent alerts that the prompt is not clear and
  proposes an improved prompt for approval, or asks clarifying questions and
  launches the prompt built from the answers. It works in the agent terminal,
  the dashboard's embedded terminal and the dashboard's phase boxes, for
  Claude Code, OpenCode, Pi and Antigravity: the projected slash commands and
  the Antigravity rules apply the new `prompt-gate` skill, and the phase boxes
  use `POST /api/prompt/check` and `POST /api/prompt/review` (the headless
  `prompt-reviewer` agent). An approved prompt carries
  `[prompt-gate: approved]` and is not gated twice; the AI history strips the
  marker.

## 0.81.0

- **Suggested journals: a second stage reads each top journal's own
  articles.** After the first ranking, the first `--refine-top N` journals
  (5 by default, both scopes; `0` turns it off) each have up to 10 recent
  articles like the paper sampled from OpenAlex (filtered by the journal,
  the paper's key phrases as the search, else its latest articles). The
  paper and those articles get a lexical research profile: approach
  (quantitative, qualitative, mixed), AI use, contribution kind (general,
  theory, use-inspired, concept, review) and mathematical depth
  (mathematical, moderate, descriptive). The paper's kind follows its
  recorded `contribution_type`, its math level the density of LaTeX math in
  its body. Those top journals are re-ordered by `refined_score = 0.5 *
  fit_score / best fit_score of the top + 0.5 * style_match`; `fit_score` is
  unchanged, and a journal with no sample keeps its place. The candidates
  file adds `query.refinement` and, per refined journal, `refinement` and
  `refined_score`; the panel shows the paper's profile, each journal's style
  match per dimension and the sampled articles with their reading. The stage
  costs one or two OpenAlex calls per journal (cached) and is skipped with a
  note when OpenAlex already failed the search.

### Behaviour changes

- A search now re-orders its top 5 journals by default. Pass
  `--refine-top 0` (or set `PAPERSMITH_JOURNAL_REFINE_TOP=0`) for the
  first-stage order. Candidate files written by earlier releases have no
  `refinement` fields and read and sort as before, so no migration is needed.

## 0.80.0

- **Review introduction: one proposal paragraph before the agenda.** The
  review line's introduction no longer lists RQ1, RQ2 … or short
  contribution items. One proposal paragraph of 120–220 words tells the
  review's idea, its novelty against the closest existing reviews, and its
  key points (each protocol question as a clause, with what the review
  delivers for it), right before the agenda paragraph.
- **Open problems and challenges are linked paragraphs.** The background's
  open problems and the discussion's challenges are written as paragraphs of
  six to eight lines, each naming its problem in plain text, illustrated by
  two to four citations and linked to the one before, under the redactor's
  prose-flow rules and the patterns `ai-auditor` flags. Bold or italic
  lead-ins, bullets and one-line problems are disqualifiers.
- **The protocol is a flow diagram, not a table.** The review methods draw
  the PRISMA phases as `protocol-flow`, adapted to the review's topic (its
  sources, query concepts, criteria, data items and themes, no counts),
  through a `figure:` obligation: `diagram-author` writes it, `paper_cli.py
  render --figure-id protocol-flow --section methods --block
  m-protocol-registration` compiles and checks it, and `/figure-review`
  reviews it before the block is drafted.
- **Review results without RQ notation.** Themes are titled by their theme,
  no RQ label appears in the results, and subsections and sub-theme
  paragraphs pick up the claim the previous one closed.
- **A review cites 100 to 200 references: `review_cli.py prioritize`.** It
  ranks the included studies by topical relation to the protocol (its
  queries, questions and PICOC terms) weighted by the journal's best SJR
  quartile (journal-finder's bundled SCImago 2025 table), writes
  `review/prioritization.json`, and with `--apply --criterion E<n>
  --reviewer <name>` records the studies past the budget as final full-text
  exclusions under the protocol's budget criterion, so the PRISMA flow
  counts them. A review below the floor is reported in `notes`.
- **Both lines: no table of two columns or two rows.** The experimental
  contracts (02, 03, with their Spanish copies) and every review contract
  turn such a table into a bar chart (counts across categories), a pie chart
  (shares of one whole, at most six parts) or the sentence; `smith paper qa`
  reports each one as a `table-shape` finding.
- **Length budget: 45 single-column Elsevier pages, references included.**
  `smith paper qa` estimates the manuscript's length in elsarticle
  `preprint,12pt` pages from `main.tex` (1 front-matter page + prose words /
  450 + 0.5 per float + cited references / 14; `page_budget` in `qa.json`),
  or measures a compiled elsarticle against its own layout (25 pages for
  `5p`/`twocolumn`). Past the limit it adds a `page-budget` finding and a
  warning line in the PDF tab. The constants are declared so a calibration
  against the real class can replace them.
- **Suggested journals: switching between national and international no
  longer strands the search.** The panel kept one busy flag and the server
  one lock for both scopes, so a slow international search (tens of seconds,
  minutes with OpenAlex rate limits) left the national button disabled and
  then replaced the national table. Each scope now has its own lock and its
  own result file (`paper/journal-candidates-<scope>.json`, beside the
  latest `journal-candidates.json`), `GET /api/journals?scope=` returns the
  scope the panel is on, a result that ends while the form is on the other
  scope is shown on return, `venue select` also finds a journal in the scoped
  files, and the button counts the seconds of a running search.
- **National suggestions match the paper's topic.** One word in common used
  to be enough (a theology journal on *attention*, surgery on *disorder*).
  The paper's OpenAlex subfield profile (one `group_by` query per facet
  phrase, cached in `paper/.journal-subfields.json`) now gates the list: a
  journal is listed when the paper cites it or when its subfield affinity,
  weighted by how rare each subfield is in the Publindex list, reaches a
  quarter of the best journal's; without OpenAlex, it needs two distinct
  paper terms by stem. Off-topic journals are counted in
  `excluded_reasons.off_topic`, and the list may be shorter than `--limit`.
- **Review fixes.** The table-shape disqualifier is no longer duplicated in
  contracts 02 and 03, `prioritize` reads an unreadable SJR table as
  unranked with a note, and the Elsevier page estimate expands `\input` and
  `\include` files.

## 0.79.1

- **`smith ui` finds the desktop from a terminal outside the session.** A
  terminal multiplexer started outside the graphical session inherits no
  `DISPLAY` or `WAYLAND_DISPLAY`, so `smith ui` printed the dashboard URL
  instead of opening it, and the terminal banner's *Activate* button only
  reported that no browser could be opened. On Linux the server now also
  looks for this user's own display socket: the compositor's `wayland-N` in
  `XDG_RUNTIME_DIR` (never the `.lock` file), else `/tmp/.X11-unix/X<N>`.
  Found only that way, the URL goes to `xdg-open` with that display named in
  the child's environment (the server's own is left alone, and the login URL
  never reaches the child's output); when `xdg-open` is missing or fails, the
  URL is printed as before. Without any display, Linux still prints the URL
  and never starts a text browser; WSL and macOS are unchanged.

## 0.79.0

- **The board refreshes itself.** `smith ui` now regenerates, in the
  background at every start, the artifacts the board draws from local files:
  the SOTA atlas page (through the workspace's own checker and renderer,
  written only when the check passes), the atlas manuscript layer, the
  manuscript graph, the novelty graph's viewer copy and the wiring health.
  An artifact whose input is missing is skipped, and one generator that fails
  never stops the others. `--no-refresh` keeps the read-only start.
- **Update board.** The topbar's refresh button becomes *Update board*
  (`POST /api/board/refresh`, same origin only, one refresh at a time). It
  runs the same refresh, re-reads the status and reports, in English or
  Spanish, the current phase, the steps still missing in it, the phases
  locked behind it, the open and failed gates and which artifacts were
  regenerated, skipped or failed. `GET /api/board/summary` answers the same
  summary read-only with the last refresh, and the page shows the start-up
  refresh once per server run.
- **The paper reports only the final, approved experiments.** The
  experimental section contracts (methods, setup, results and discussion,
  limitations, conclusions) disqualify narrating the iteration behind the
  final experiments (rounds, attempts, pilot runs, a proof of concept,
  superseded revisions), discussing what no figure or table shows and
  limitations drawn from intermediate tests; a future-work direction answers
  a stated limitation with a reference. The `redactor` and the orchestrator's
  evidence rule keep a block's evidence to the approved full experiment and
  the latest protocol. `verify` adds two advisory checks,
  `iteration-history` and `future-work-uncited`. The review line is
  unchanged.
- **Docs and the flow diagram catch up with 0.68-0.78.** The Archify flow
  draws the board refresh, pixelrag, the review line, the experiments tutor,
  remote parallelism, ai-auditor, figure-visual-reviewer, the final judge
  panel and the Spanish translation row, the Publindex national scope and the
  bundled SCImago snapshot, with about 45 drifted source ranges fixed. README
  counts thirty-one agents and twenty-two skills, the harness flow adds the
  final judge, journal and translation steps of phase 10, and
  `paper-writing` counts thirty-four verbs.

## 0.78.0

- **Writes never overwrite newer prose (#185).** `substitute`, `write` and
  `humanize --apply` take `--expect-digest <sha256>` (the digest `status`
  lists) and refuse `BLOCK_CHANGED_SINCE_READ` when the block changed since
  it was read; delegated writers pass it by default. A new `reorder` verb
  moves back-matter blocks into the order `verify` expects, byte for byte.
- **paper-writing defects (#184).** `humanize --draft` outside the repository
  names `--replacement`; discussion scaffolding reads protocol labels in
  Spanish, Portuguese and French and names the fields it could not read;
  `\foreignlanguage` and `otherlanguage` spans are exempt from the Spanish
  check; `separate` binds a single-section source; a declared fact records
  its source digest and `readiness`/`phases` list `stale_facts` when it
  changed. Every skill CLI refuses Python below 3.11 by name
  (`PYTHON_VERSION_UNSUPPORTED`) instead of crashing.
- **Deterministic coherence warnings in `verify` (#180, #183).** Nine advisory
  checks under a `coherence` key: caption result values, interpretive verbs,
  sentences repeated from the body and identifier codes; overclaiming, claims
  without findings, not-performed work, symbol redefinition and naming
  consistency. They never change `clean`.
- **figure-review measures the compiled document (#181).** `measure` reads the
  body size from `main.log` and printed widths from `main.tex`, and adds
  advisories for floats under 90% of the text width, float-only pages and
  large gaps, and numbers inside figures. `figure provenance` records each
  figure's script and data inputs, and `render`/`figure audit` warn when they
  are missing, outside the repository, changed or unreadable.
- **Citations (#182).** `bib build` prefers the published record over arXiv
  when one is on disk (else warns), normalizes HTML entities and entry types;
  `verify` lists cited sources without a title or abstract under `warnings`.
- **Run records name their machine (#186).** `bootstrap.json`, `shard.json`,
  the kit benchmark and `timing.json` carry a `runtime` block (host label as a
  digest, hardware, libraries, threads); `parallelism estimate`/`plan` and
  `verify --shards` warn when they combine different hosts or thread settings.
- **pixelrag (#13).** A keyless, local skill that turns an extracted figure
  into evidence: `facts`, `record` (the session agent's description, validated
  and bound to the image's sha256) and `status`.
- The journal finder asks each identical request once per search (#166).

## 0.77.1

- Remote execution refuses a bare worker id (`--worker carlos`) everywhere
  with BARE_WORKER_ID and names the `colab:<owner>` id to pass, instead of
  accepting it in `launch-plan` and failing later. The Colab adapter no longer
  spawns a `keep-alive` command the pinned google-colab-cli 0.8.0 lacks. A
  smoke shard that ran zero units still passes but is marked `work: none` with
  an EMPTY_SMOKE_SHARD warning that `readiness` and preflight repeat.
- `generate-job --env KEY=VALUE` (repeatable) exports job-specific variables
  to the run.
- Colab maps sm_89 to L4 and sm_120 to G4, and counts a keyring-backed sign-in
  as signed in.
- `diagram_cli.py render` no longer dies on an interpreter without pypdfium2:
  the PDF measurements are reported as unmeasured (PDF_RASTERIZER_ABSENT).
- Experiment diagrams keep the page to the drawn width, so a context note near
  the right edge no longer widens the right margin.

## 0.77.0

- The journal match chooses its scope: international journals (as before) or
  Colombian national journals from the Publindex IBN 2026 list
  (`journal_cli.py search --scope national`, and an International / National
  selector in the PDF tab). The national match ranks only categories A1, A2
  and B, and each row shows the measured submission-to-publication time read
  from the journal's own site and whether it receives manuscripts in Spanish,
  English or both (declared on its pages, else inferred from what it
  publishes). The bundled data and the scripts that rebuild it live under
  `skills/journal-finder/data/publindex-ibn.json` and `scripts/fetch-publindex*.py`.
- International matches also report the median submission-to-publication time
  next to the time to acceptance.
- `paper_cli.py translate` (`plan`, `store`, `build`, `audit`, `status`)
  translates the finished English manuscript to neutral academic Spanish for
  journals that only receive Spanish. The English paper stays the source; the
  translation lives under `paper/translations/es/`, and every block passes a
  fidelity gate (citations, labels and references, math, numbers, paragraph
  count) before it is stored. Two agents, `translator` and
  `translation-style-reviewer`, write and review it, and `translate audit`
  scores style, flow and redundancy (adapted from Morfeo's `estilo_es.py`,
  Apache-2.0). The PDF tab compiles, previews and audits the Spanish version,
  and a Spanish-only national journal points to the step.

## 0.76.4

- `write` and `verify`'s `own-paragraph` check now cover every block whose
  section contract opens a paragraph with it: the introduction's paragraphs
  2–7, the related-work panorama, closing and synthesis pointer, the
  limitations' failure-mode paragraph and the conclusions' findings block, as
  well as the future-work block and the declarations as before. Before, those
  blocks were written right after the previous block's end marker, a comment,
  so LaTeX ran them into one paragraph (an introduction of seven paragraphs in
  the source printed as three). The abstract slots, the introduction's
  contribution list and the limitations' items still continue their paragraph.

## 0.76.3

- The SOTA atlas renderer no longer carries an invalid `\/` escape in its page
  template, which Python 3.15 warns about on every render and a later Python
  will reject; the rendered HTML is byte-identical.
- `bib build` braces an author's non-ASCII initial as `{\relax Ó}scar`, so
  BibTeX keeps it whole when it abbreviates a given name. Before, a name such
  as `Óscar`, `Jean-Éric` or one with an opening `“` was cut in the middle of a
  UTF-8 character and `pdflatex` stopped on "Invalid UTF-8 byte sequence".

## 0.76.2

- `paper_cli.py place` measures a plot at the width the manuscript prints:
  the `\geometry` text width when the preamble sets one, the class width
  otherwise. Before, it always used the class width (360 pt for an 11 pt
  article), so it refused every correctly sized figure in a manuscript with
  wider margins set by `geometry` (`FIGURE_TEXT_BELOW_PRINT_FLOOR`).
- `engine: marker` no longer runs on a CPU-only machine: without a GPU
  PyTorch can see (CUDA, ROCm or Apple Silicon) ingestion falls back to the
  page-routed `auto` engine, which keeps display equations as LaTeX with
  `formulas_on_cpu: true`. `marker_on_cpu: true` forces Marker anyway.
- `smith gpu [--json] [--python <interpreter>]` reports this machine's GPU and
  the exact command for each blocker: vendor (NVIDIA, AMD, Apple Silicon),
  the AMD gfx target from the KFD topology, VRAM/GTT, whether this process
  can open `/dev/kfd` and `/dev/dri/renderD*`, the `render` group state, the
  Vulkan devices `llama-server` lists and the PyTorch backend (`cuda`, `hip`,
  `mps`, `cpu`). It runs the new shared stdlib probe
  `skills/_core/gpu/gpu_probe.py`, which ingestion and `setup_env.py` use too.
- Marker now runs on AMD and Intel GPUs: a ROCm build of PyTorch counts as a
  GPU, and so does a Vulkan GPU `llama-server --list-devices` names
  (`Vulkan (llama.cpp)`), which carries Marker's recognition model on an
  integrated GPU without ROCm (Radeon 890M measured). On Vulkan only the run
  sets `TORCH_DEVICE=cpu`, `SURYA_INFERENCE_BACKEND=llamacpp` and
  `LLAMA_CPP_NGL=99`; on ROCm it sets `SURYA_INFERENCE_BACKEND=llamacpp` (Surya
  would otherwise start vllm) and `DOCLING_DEVICE=cuda`, never overriding a
  value already set, and the formula note says "CodeFormulaV2 on ROCm". The
  probed `llama-server` (`LLAMA_CPP_BINARY`, else beside the interpreter, else
  PATH) is exported as `LLAMA_CPP_BINARY` so the one probed is the one spawned.
- When a GPU node exists but this session cannot open it and the account is
  already listed in `render` (a session older than the `usermod`),
  `extract_pdf.py` re-runs itself once under `sg render -c` with the same
  arguments (`PAPERSMITH_GPU_SG_REEXEC` stops a second re-run). Not listed: the
  fallback note names the node and `sudo usermod -aG render,video $USER`.
- `setup_env.py install` (and `smith env install`) installs AMD's ROCm 10.1
  PyTorch wheels with the `device-<gfx>` extra from
  `https://stable.repo.amd.com/rocm/whl-next/` on an AMD GPU whose gfx target is
  in `ROCM_SUPPORTED_TARGETS` (gfx1100-1102, gfx1150-1151, gfx1200-1201,
  gfx942), instead of the CPU build; the runtime is bundled, so no system ROCm
  is needed. `--rocm` forces them for another detected target, `--cpu` forbids
  them, NVIDIA keeps conda-forge's CUDA build, and the run prints what it chose
  and why.
- A first revision no longer pastes a source document's own headings as
  headings. The v1 render escapes every source heading (`\# Title`,
  `\## Part`, setext underlines) so it prints as text, and `loadSourceWindow`
  reports `headingsNeutralized` per source. Before, a source whose title equalled
  the document's title produced several identical level-1 headings, which
  every successor copied forward.
- A repeated heading title can now be named by `<title>#<n>` (the n-th
  occurrence in document order). `paper_cli.py separate` and `bind` accept it,
  and `SECTION_TITLE_AMBIGUOUS` now lists each occurrence with its line. The
  deliberation engine's `RESOLVE_TARGET` and `CREATE_SUCCESSOR` accept the
  same form, and a heading's span no longer runs over the change header, so
  an already affected lineage can be repaired through an ordinary successor.
  A title that occurs once resolves exactly as before.
- New binding kind `declaration:<id>` (or `declaration:<id>,<id>`), licensed
  by the block's `requires_declarations`, plus `declaration:ai-usage` for the
  AI-use blocks. A sentence bound this way may print the recorded value's
  numerals and names; `write` refuses `DECLARATION_NOT_LICENSED`,
  `DECLARATION_UNDECLARED`, `DECLARATION_VALUE_ABSENT` or
  `DECLARATION_CARRIES_CLAIM`. Before, funding, code-availability and AI-use
  blocks could not be written at all. The packet carries a `declarations`
  map, and the redactor and ai-auditor definitions know the new kind. A
  `declaration:` sentence may not carry a comparative its values do not hold.
- A produced list fact (such as `contributions`) now resolves from the
  producer block's `\subsection` titles, in order, when the block has no
  `\item` roster. Before, `render --section/--block` and `figure audit
  --block` refused `COMPONENTS_FACT_NOT_A_LIST` for the subsection form the
  materials-and-methods contract allows.
- The experimental-deliberation docs now say what the engine does: the
  `## Changes` block is written from `changeSummary` on mixed
  `replace`/`delete` batches too (target it yourself and the batch is
  refused), and a pasted section is removed with `delete`, since an empty
  `replace` is refused `SUCCESSOR_OUTSIDE_TARGET_FORBIDDEN`.
- `paper_cli.py venue select --journal <name> --issn <issn>` takes
  `--publisher <name>`. Before, a manual selection always recorded no
  publisher, so an Elsevier journal chosen by hand read as the `neutral`
  back-matter family (funding as its own block, "Declaration of AI use").
- `write` records the contract digest it judged a block against in the
  `provenance` region, as `substitute --contract` does. Before, a block
  written through `write` kept whatever older record `substitute` had left,
  so `verify` reported it `contract-currency` stale after any later contract
  edit even when it had just been rewritten.
- A `separate` assignment may carry `"shares": true`: it names source
  sections the block is grounded against without claiming them, such as an
  abstract that compresses the sections the experimental set-up transposes.
  A share is left out of the orphan/overlap/gap scoring, need not be
  contiguous, and each section it names must be claimed by a non-sharing
  assignment of the same cut, or `separate` refuses
  `SEPARATION_SHARE_UNCLAIMED`. `bind` licenses it from the settled round and
  `packet`/`write` resolve its sections as for a claim. Before, every section
  belonged to exactly one block, so a compressing block could only be bound
  to sections that did not hold what it had to name. A cut without the key
  scores and records exactly as before.

## 0.76.1

- The final judge panel now has a writer. `paper_cli.py review --input
  <round.json>` (or `-` for stdin) records one round of the `paper-reviewer`'s
  review in `.papersmith/paper_review.json`: it checks overall 1-6, confidence
  1-5 and the Quality, Clarity, Significance and Originality ratings 1-4,
  numbers and dates the round, and from the second round on requires one
  verdict (`resolved`, `partly`, `not resolved`) on every revision the
  previous round raised. The agent returns the round and never writes;
  `/paper-writing` records it. A refused round, or an existing file that
  cannot be read, leaves the file unchanged.

## 0.76.0

- `smith init --kind review` starts a PRISMA 2020 systematic-review workspace:
  nine review section contracts (title and keywords, abstract, introduction,
  background, methods, results, discussion, limitations, conclusions) served
  at `sections/`, a `review/` folder, and the `/systematic-review` skill with
  `review_cli.py` (protocol, search log, screening, the 27-item PRISMA
  checklist). The results section asks for a comparative thematic synthesis:
  sub-themes that compare studies along one dimension, one comparison table
  per theme, and reconciled category counts. Experimental workspaces keep
  their ten section contracts unchanged.
- The dashboard refreshes itself: `/api/events` streams workspace changes over
  server-sent events and each open tab reloads only what changed (proposals,
  sections, preview, Kaggle inbox), with no manual reload.
- The PDF preview tab shows the final judge's verdict per round from
  `.papersmith/paper_review.json` (`GET /api/paper/review`, read-only, capped
  at 2 MB, in English and Spanish), refreshed live with the preview
  (PR #179 by Carlos Canamejoy).

## 0.75.0

- Every workspace now ships the SCImago Journal & Country Rank 2025 snapshot
  (`skills/journal-finder/data/scimagojr-2025.csv.gz`, 2.7 MB, copied by
  `smith init` and refreshed by `smith upgrade`), so `/journal-finder` and the
  dashboard's journals panel give SJR quartiles out of the box instead of the
  `openalex-proxy` approximation. A newer year imported with `sjr-import`
  still wins, and so does an import of the same year.
- `journal_cli.py` reads gzip-compressed SCImago CSVs, reports which file it
  used in `sjr.source` (`bundled`, `imported` or `explicit` for `--sjr`), and
  ignores a damaged snapshot with a note. `PAPERSMITH_SJR_BUNDLED_DIR` points
  at another snapshot folder; set empty, it disables the snapshot.

## 0.74.0

- `smith ui --lan` opens the dashboard to the other devices on your network
  in one switch: it binds `0.0.0.0`, accepts only this machine's own
  addresses and names in the `Host` check (`<hostname>`, `<hostname>.local`
  and, when `tailscaled` runs, its Tailscale MagicDNS name), and puts the
  support terminal behind a login secret kept in
  `~/.config/papersmith/terminal-token` (mode `600`, created and printed
  once, inside the login URLs to bookmark). `PAPERSMITH_UI_LAN=1` makes it
  the default; `--no-lan` turns it off for one run. When the machine has a
  public IPv4 address it warns that the port may be open to the Internet.
- The support terminal and the API-key panel can run on a network bind
  (`--network-terminal`, optionally with `--terminal-token-file <path>`),
  but only behind that secret: every terminal and key route answers 403
  without the session cookie, state-changing calls must carry this
  server's `Origin`, and without the opt-in a network bind keeps the
  terminal off as before. The login secret only buys the cookie, which is
  a second secret new at each start.
- A device that opens the plain dashboard (a phone, another laptop) logs
  in from the terminal window itself: on a network bind it shows a
  password box, and the secret it posts (in a JSON body, never a URL) sets
  the cookie. After 10 wrong secrets in a minute it answers 429. Before,
  the window stayed blank with "Could not open a browser here".
- uvicorn's access log no longer records the login secret
  (`token=[REDACTED]`, also in `--log-level trace` scopes), and a terminal
  cookie with non-ASCII bytes is a wrong secret (403) instead of a 500.
- A keyed Asta lookup silent for 5 s is asked again instead of waited out
  (Asta answers in about 0.5 s or only after 30 to 60 s), in key
  verification and in resolver lookups.
- `citations_cli.py rank` ranks an arXiv entry whose pool record names its
  published DOI by that journal, as a journal article, instead of as a
  preprint that needs an accepted lab.
- The math panel's novelty card fills its novelty, detail, problem and
  contributions from the concept map when the revision's overlay names
  none.

## 0.73.0

- The Agents Office is sharp and fluid without a GPU: every static piece
  (room, desks, the parts of each limb) is baked into one vertex-colored
  mesh, so the scene is a few hundred draws instead of thousands, and the
  measured frame rate picks a quality tier (pixel ratio and shadows) that
  only steps down. On a software-rendered 1440×900 window it went from
  16 to about 34 fps.
- Names, states, zone signs and bubbles are HTML tags over the 3D canvas,
  sized in rem, so they stay crisp and follow the dashboard's text-size
  control (13.8 px names at A ×1, about 7 px before).
- Desks are grouped into tramo zones in pipeline order, each with a colored
  floor and a sign; people have rounded bodies, faces that blink, several
  hair styles, the zone color on their shirt and a role object on the desk.
- Interactions read at a glance: lit arcs with data pulses from the
  orchestrator to each active agent, a document that travels to an agent
  when it starts a task ("Orchestrator → agent") and back with "✓ done"
  when it finishes, a brighter Engram core with a ripple and its own tag,
  and an Events strip with the last 8 events and their time (tasks given
  and done, the orchestrator session opening and closing, every Engram
  interaction the server measured).
- The office camera follows the activity until the operator drags to pan,
  wheels to zoom at the cursor or clicks an agent (the camera flies to it);
  "Follow activity" and "Fit all" reframe.
- The SOTA atlas stays in 3D on software WebGL (no GPU) whenever the page
  does not hang; only a measured hang (frames over a second, or under 5 fps)
  drops it to 2D, with a note saying it froze. A browser without WebGL still
  opens the 2D view.
- The clean-context gate leads its details with the failures only one home
  had, including failing subtests and multi-line messages printed whole on
  CI.

## 0.72.0

- The dashboard's CLI starts on a click without an agent already open: a
  page that lost the terminal cookie (an old tab, a bookmark, a restarted
  `smith ui`, `localhost` instead of `127.0.0.1`) asks the server to reopen
  its login link, waits for the cookie and then opens the agent. The FAB,
  a phase run and the banner's new "Activate" button all do it; loading the
  page never does. The link is built from the socket the server listens on,
  never from the `Host` header, so another local user cannot catch the token
  on `[::1]`.
- The Agents Office is now a 3D office in the style of weherd, on the same
  library (three.js 0.183.0, vendored and served through an import map, no
  network, no build step). It seats every agent defined in `.claude/agents`
  plus the orchestrator at a front desk, and its lounge is an Engram memory
  core. Each person animates a measured state: working (typing, flow line
  from the orchestrator), available (coffee), saving to Engram (cubes to the
  brain) or loading from it (cubes back).
- The office reads what a real Claude Code session shows: a bounded screen
  model rebuilds the cells Claude Code repaints with cursor moves, a call
  counts when a new call row appears, it belongs to the transcript entry it
  sits in, the typed prompt never counts, and a folded `Called engram` is a
  save when the Engram store's observation count grew (`engram stats`, asked
  only around a call and at most once a minute when it does not answer).
  Since every smith agent lists its own tools and none includes Engram, the
  orchestrator is the one that reads and saves memory.
- The office state is served at `/api/terminal/office`, under the terminal
  cookie's path: at `/api/office/state` a browser never sent the cookie, so
  the 0.70.0 office always read as unauthorized. Session activity is read
  only for a same-origin request.

## 0.71.1

- The dashboard's phase boxes explain the reference search where it runs: the
  plausibility and writing prompt cards (en/es) describe how discovery and
  resolution work — Asta first with its key, the keyless web otherwise, then
  `smith paper resolve` with OpenAlex as the keyless default — and name the
  Asta setup with links to Ai2's key request form and
  openalex.org/settings/api-key; the journals fallback banner carries the
  OpenAlex key link too.
- `requirements.txt` declares Pillow: the paper-ingestion fast path stores
  figures and page-cache entries as PIL images, and its tests silently
  extracted nothing without it.
- The anti-memory-provider guard requires call shape (`mem_save(...)`), so
  code that merely observes terminal output naming tools (the Agents Office)
  no longer trips it; a new inversion control pins the distinction.
- The accelerator-refusal probe accepts both honest SDK remedies (install the
  pin, or run under the workspace env interpreter) instead of asserting one
  machine-dependent text.

## 0.71.0

- BREAKING: the duplicate `papersmith` command is gone — `smith` is the only
  CLI (the alias existed since 0.19.0; nothing shipped ran the old binary).
  A new convergence migration (`mcp-legacy-papersmith-command`) makes
  `smith upgrade` repoint any server in `.mcp.json`, `.pi/mcp.json` and
  `.agents/mcp_config.json` whose command is the bare `papersmith`; user-level
  MCP configs naming it must be edited by hand.
- Per-user API keys for Ai2's Asta and OpenAlex, asked once in the dashboard's
  Doctor → API keys panel or with `smith keys set|status|clear` — stored
  outside every workspace, never printed, and handed to the sessions the
  dashboard starts as environment variables.
- Citation resolution and journal-finder gain Ai2's Asta as an alternative to
  OpenAlex (`--resolver auto` asks Asta first and keeps the first answer; the
  keyless connectors are unchanged).
- Literature discovery across every harness via Ai2's Asta MCP server
  (`docs/mcp.md` documents the per-harness wiring, its `sota-scout`-only tool
  grant, and the academic, non-commercial license terms).

## 0.70.0

- New Command Center panel **Agents Office** (`smith ui`): a measured
  `GET /api/office/state` snapshot (roster with each agent's availability,
  live session facts and phase-run activity, the orchestrator stretch, and
  Engram availability plus a bounded ring of observed `mem_*`/`engram`
  interactions), and a vanilla-JS 2.5D isometric canvas office — orchestrator
  desk at the center, one desk per smith agent, a grand-brain memory area for
  Engram, pulsing flow lines while agents work or memory is touched. Agent
  desks show role and model where measurable, and a click opens a read-only
  task card (phase-run instruction, session or last activity; unmeasured
  fields stay `unknown`). The panel stays read-only: no close, no input, no
  destructive action.
- New docs section in `docs/terminals.md` ("The Agents Office panel").

## 0.69.0

- Cross-platform terminal launch: `detect_tools`/`launch_external` probe GNOME
  Terminal, Konsole, `x-terminal-emulator`, Ghostty and WezTerm on Linux (the
  macOS `open(1)` path is unchanged and pinned); the launch button labels the
  probed emulator and the missing-tools hint is no longer brew-only.
- Command Center UI: the problem tree renders direct causes -> central problem
  -> effects (each effect's `caused_by` note now cites referents shown above
  it), and an unauthorized page shows a dismissible activation banner (en/es)
  instead of only a console line.
- New stdlib SVG figure audit (`skills/_core/figure/svg_audit.py`,
  `diagram_cli.py audit-svg`): typography hierarchy, text collisions, WCAG
  contrast and viewbox fit, with `diagram_audit.py`'s pass/fail/unmeasured
  contract; no VLMs, no paid APIs.
- Citation verification: a keyless Semantic Scholar connector joins OpenAlex,
  Crossref and arXiv in `paper resolve`; docs/mcp.md documents Allen AI ASTA as
  an optional agent-side citation-grounding helper.
- Adversarial review: `redactor.md` ships the Anti-Skim protocol (quote-verify
  before citing; `UNVERIFIED` flags) and `paper-reviewer.md` the
  `HALLUCINATION` checks, identical across the four harness projections.
- Venues: a machine-readable catalog (`paper_cli.py venue catalog`) covers NeurIPS,
  ICML, IEEE conferences/Transactions, Elsevier, Springer LNCS, Frontiers and
  MDPI as data — the forge still ships no document class.
- New docs page `docs/terminals.md` (platforms, agents, activation).

## 0.68.1

- Fix static dashboard snapshot export by provisioning `httpx2` in the forge
  environment, including when upgrading an existing micromamba environment.
- Clarify Pi/Gentle Shell integration and the difference between supported
  runtime minimums, CI-tested versions and locally verified Node 26/npm 12.
  Keep credentials in the user's harness configuration, not project manifests.

## 0.68.0

- **A read-only snapshot of the dashboard** (`smith ui --export-snapshot <dir>`). It writes the workspace's dashboard
  as static files any host serves, GitHub Pages included and under a sub-path: every read-only answer as a file, a
  shim that answers the page's requests from them, refuses every write and hides every control that runs
  something, and a "Read-only snapshot" banner. It copies an allow-list only (no doctor, terminal, accounts, team,
  credential status, PDF annotations, `guidance/` or absolute paths), and masks every text with the AI archive's
  redaction plus the workspace's people: credentials become `[secret]`, addresses `[email]`, and declared
  authors, team members and the operator `[author-N]`, `[member-N]` and `[user]`. The AI History tab and its
  conversations are included, masked, unless `--no-ai-history`; `--snapshot-lang` picks the languages. Exporting
  writes nothing into the workspace.
- **Publish that snapshot to GitHub Pages** (`smith ui --publish-pages`, the `/ui-github` skill). It exports a fresh
  snapshot outside the workspace, says what it publishes (a PUBLIC site, AI history included or not, file count
  and size) and asks, or needs `--yes`; then it commits the snapshot alone as one orphan commit with a temporary
  index, force-pushes it to `gh-pages` (`--pages-branch`) of `origin` (`--pages-remote`) without touching the
  workspace's tree, index or branch, and enables Pages for that branch with `gh api` (created on 404, repointed
  when it serves another branch), printing the site URL. Without `gh` or its login, the branch is published and
  the `gh api` command is printed. It refuses a workspace without that remote, a remote off github.com, and a
  failed export. Reading the workspace's `scripts/setup_env.py` no longer leaves a `scripts/__pycache__/` in it.

## 0.67.0

- **A proposal revision without a slug counts** (#155). `research-concept-r44.md` is a managed revision for the
  Concept stepper and the SOTA citation contract, as it already was for Phase 4, so its tagged equations reach the
  mathematics step and are owed citations. The cap of 40 equations now counts tagged equations only, so untagged
  display blocks no longer hide later numbered ones, and an experiment declared as `[exp:<id>]` in a heading of any
  level (as the shared convention says) is an idea owing citations and an experiment of the Experiments tab and
  of the results discussion.
- **The run selector names each revision by its run id** (#156). The header shows `r07` instead of a long
  `research-concept-…-r07.md` file name, which stays the option's value and its tooltip, so the title no longer wraps.
- **Every SOTA citation quotes the abstract that holds its idea** (#160). Each entry of
  `.papersmith/citations.json` now carries a `quote`: 20 to 300 characters of the pool reference's `abstract`,
  verbatim (whitespace aside), that hold the idea it justifies. `citations_cli.py check` refuses a citation without
  a quote, a quote the abstract does not contain, and a reference whose pool record has no abstract, so Phase 4's
  SOTA citations step, the experiment citations and G-EXP-POC reopen in a workspace until its citations are grounded.
  `citations_cli.py routes --root .` prints the reverse map, each pool reference with the ideas it is cited for and
  their quotes, plus the references no idea cites; the panels show each citation's quote under its reason.
- **The reviewing judge is the judge-reviewer.** The dashboard, the skills, the agents, the docs and the messages no
  longer name a venue: the Concept stepper's fifth step is `judge_review` ("Step 5: judge-reviewer", Spanish
  "juez-revisor"), the approval refusal is `JUDGE_REVIEW_OWED` (was `NEURIPS_JUDGE_OWED`), and the contribution
  type is simply the contribution type. The `paper-reviewer` agent keeps its name and its review form.

- **`smith doctor` is read-only again.** It read the dashboard status through the `/api/status` route, which since
  0.62.0 also syncs the AI archive and writes `.papersmith/cache/ai-archive-state.json`; it now reads the status
  without that sync, so the MCP `workspace_doctor` tool leaves a workspace byte-identical.
- **The documentation follows the flow again.** README, `docs/`, the flow diagram (both HTML copies and the PNG),
  the CLAUDE.md flow section and its mirrors, the plausibility and results docs and the `redactor`, `sota-grapher`
  and `sota-scout` agents now describe the citation quotes, the coverage runs, the judge-reviewer, the 3D-first
  atlas, the header controls and 3 to 7 families; `sota-scout` gains its instructions for extending the pool.
- **CI tells why a test failed under the clean-context gate**, by repeating the failing assertions, and the
  re-captured introduction contract digests and the `prune-caches` seam row bring `main` back to green.

## 0.66.0

- **The SOTA constellation keeps its 3D sky and opens a paper's summary beside it.** The atlas page now drops to
  the 2D constellation only when WebGL is missing or software-only, or when the operator asks; a machine with little
  memory or few cores, or a slow first second inside the dashboard, keeps the 3D sky with its glow, orbits and
  rotation, as Banco LIA does. Clicking a planet or a paper's name opens a side panel with the paper's summary as its
  constellation states it (application and AI topics, problem, application, main novelty, contributions, results,
  conclusions, family) and the papers it links to, and lights that paper and its links. A citation opened from a
  dashboard panel lands on the 3D sky with that paper selected and its panel open; the dashboard's own card now
  appears only for a reference the constellation does not draw or an atlas drawn by an older release.
- **A 3D sky too slow to start falls back to 2D again**, so the page never hangs; the fallback is not remembered,
  and the next visit tries the 3D sky first.
- **No cited reference stays out of the SOTA constellation.** `smith atlas coverage` (and `GET /api/atlas/coverage`)
  lists the references the proposal and the protocol cite that no system draws, and the manuscript's `refs.bib`
  entries the constellation draws only as placeholders, with whether the pool holds them. The Graph Atlas tab shows
  the counts with a "Complete the constellation" button, and Phases 4, 5 and 8 now end by running it: the
  `sota-scout` adds a manuscript reference to the pool with its resolved abstract, and the `sota-grapher` appends its
  system and rebuilds with `smith atlas build`, which keeps the manuscript's citations drawn (rendering the page
  alone dropped them). A citation drawn only as a placeholder now opens on the sky too.
- **A SOTA pool may hold up to 7 families** (it was 5): `check_atlas.py` now refuses fewer than 3 or more than 7
  (`POOL_FAMILIES_OUTSIDE_3_7`), so a manuscript's background references (statistics, evaluation, optimizers) can
  have their own family instead of joining an unrelated one. The scout, the plausibility skill and the writing guides
  say the same.

## 0.65.0

- **A pillars and hypotheses tree that explains itself.** Each box now says what it is ("Pillar · C1",
  "Hypothesis · E1") with its name, its statement, and the pillars it rests on or the hypotheses it supports. A
  legend says what a pillar and a hypothesis are and where their ids come from. Curved arrows in each pillar's
  colour run from the pillar's edge to every hypothesis it supports, drawn from the boxes' real positions so they
  hold at any text size, and pointing at a box brings its arrows forward. On one column, as on a phone, the arrows
  give way to the written links.
- **The Concept Map & Model and Novelty & Findings tabs fold like Experiments.** Each block sits behind a bar with
  its title: the problem tree, the pillars and hypotheses tree, the pillar and hypothesis cards, the NeurIPS
  contribution type, the concept map and the mathematics; and the manuscript summary, the proof-of-concept check,
  the decision gate, the hypotheses matrix, the contribution type, the SOTA sobriety and the rigor audit. Blocks that
  ask for an action start open, the rest folded, and each choice is remembered per browser.
- **A cited reference opens on the SOTA constellation.** Every SOTA citation the Concept Map, mathematics and
  Experiments panels show is now a link. A click opens the Graph Atlas, centres and lights that reference's system
  while the rest dims, and shows a card with what the constellation knows about it: application and AI topics,
  problem, application, family, branch, novelty, contributions, results and conclusions
  (`GET /api/atlas/reference?id=`). A reference the constellation does not draw shows its pool record and says so;
  an atlas drawn by an older release asks to regenerate the graph.
- **The dashboard's theme rules the framed views too.** The Archify flow followed the operating system's
  preference, so it was white on a light Ubuntu under a dark dashboard and black on a dark Mac under a light one;
  the manuscript summary was always dark. Both now take the dashboard's theme on load and whenever it changes
  (Archify through `archify-theme`, the summary through a new light palette), checked by
  `ui/e2e/shipped/theme.spec.ts` for a light and a dark system under either theme.
- **System tools are reported where they can be fixed.** `smith status` no longer says "OCR Engine Missing" when
  `llama-server` is in the workspace environment, where `setup_env.py install` puts it. `smith doctor` now names
  the command that installs a missing TeX engine or PDF rasterizer on the platform it runs on (`apt` packages on
  Linux, MacTeX or poppler through Homebrew on macOS); `smith init` does not install them, since they are system
  packages.

## 0.64.0

- **A text-size control and a dashboard that fits every screen.** The top bar's `A ×1` selector scales the
  dashboard's text to ×1.25, ×1.5 or ×2, remembered per browser. The header wraps instead of squeezing, and the
  panels' headers, grids, long paths and the PDF toolbar now fit a desktop, a tablet or a phone at every size;
  on a phone the header drops its subtitle and stops sticking to the top, and the totals scroll sideways.
- **The Experiments tab follows the flow.** It opens on the proof of concept → verification → full experiment
  stepper, which names the next action, and on any launch warning; then come the protocol, the datasets, the
  proof of concept, the full experiments and their comparison, each behind a bar that folds and remembers its
  state, and the execution infrastructure (Kaggle, Colab, local environment, run options, team and help) folded
  at the end. Each product shows its discussion first and its figures, convergence, tables and significance on
  demand, and the experiments tutor closes the tab. On a QMLEEG workspace the tab drops from about 39,000 px to
  about 3,600.
- **Remote results come back without the clone's dataset caches.** Fetch now skips every file under a `.cache`,
  `__pycache__`, `.venv` or `.git` directory of the job's `clone/`, on Kaggle and on Colab. Bringing them back
  kept one copy of the dataset per run: one workspace held 23 copies of a 306 MB cache, about 13 GB. Results,
  models, logs, notebooks and rehearsal evidence still arrive. `remote_cli.py prune-caches --product <dir>` lists
  what older fetches left, and `--apply` removes it, reporting what it could not. A carry path inside one of those
  directories is refused when the job is generated or submitted. `setup_env.py install` also drops micromamba's
  downloaded tarballs and index once the environment is built, and a failed cleanup no longer fails the install.

## 0.63.0

- **Concept-tree statements are short.** `citations_cli.py check` now refuses a central problem longer than four
  lines of 100 characters (400) and a cause, effect, pillar name or summary, or hypothesis title or statement
  longer than three (300). The English, wording and citation rules are unchanged.
- **The manuscript summary diagram moved to Novelty & Findings.** The boxes-and-flow view from topic to
  conclusions now opens at the top of that tab, with its own rebuild button, and the Graph Atlas no longer shows
  it. The cited-papers explorer's locate button opens it there.
- **The NeurIPS judge scores every contribution type.** `contribution_type` gains an optional `affinity`: a 0-100
  score and a short reason for each of General, Theory, Use-Inspired, Concept & Feasibility and Negative Results,
  the chosen type on top. Both judge cards (Concept Map & Model, Novelty & Findings) show a green bar per type;
  clicking one opens the reviewer guide's definition of the type and the reason for its score. A verdict without
  affinity stays valid and its card asks to run the judge again.

## 0.62.0

- **Persistent AI history.** Every operator prompt and agent answer of every harness now lands in full in
  `.papersmith/ai-history/`, tracked by git, one file per session, with common secrets and personal data
  (emails, private IPs, user names in paths, phones) masked before saving. The dashboard brings it up to date
  and commits that folder alone at most every ten minutes, masking every record again first, unsigned and
  never pushing (`PAPERSMITH_AI_HISTORY_COMMIT=0` turns it off), and `python -m skills._core.command_center.ai_archive sync
  --root .` does it by hand. It also keeps prompts sent while the agent works, tutor threads, subagent
  answers and sessions of subdirectories, and a session survives its harness deleting it.
- **A more honest AI History graph.** Turns before the first phase command are reported as unassigned instead
  of dropped; harness-written turns no longer count as the operator's; a tool error the agent recovers from
  and two different remote runs are no longer rework; an approval alone no longer paints friction. Each phase
  reports prompts, replies, corrections, approvals, tool errors, sessions and its share of rounds with no
  rework, and a button opens each conversation in full.
- **Which agent and model wrote each reply.** The history shows it per reply, per round and per phase, as in
  `Claude Code · opus 5.5 - medium`. Antigravity's is inferred from its logs and marked as such; what a harness
  does not record stays empty.
- **Concept trees are always English.** `citations_cli.py check` now refuses a tree statement or a tree citation
  reason it reads as Spanish. It is a heuristic built for short phrases, so an unusual Spanish phrase can pass.
- **Preprints of accepted labs support the concept trees.** A preprint at most 4 years old now counts
  when an author belongs to Google, Google DeepMind, OpenAI, Anthropic, Microsoft, Meta, NVIDIA, Apple,
  IBM, Amazon, the Allen Institute for AI, Xanadu, Quantinuum or IonQ. `citations_cli.py rank` finds the
  lab in OpenAlex, and `citations_cli.py lab` records the operator's confirmation, with a link, where
  OpenAlex lacks the affiliation.
- **Concept trees in the Concept Map & Model panel.** The problem now reads as a tree (effects,
  central problem, 2 to 3 direct causes) and a second tree links at least 2 novelty pillars to the
  hypotheses. The central problem, causes, pillars and hypotheses cite Q1 or Q2 journal articles at
  most 4 years old, and `citations_cli.py rank` records each reference's SJR quartile in
  `sota-pool/journal-ranks.json`. **Existing workspaces now owe both trees:** the fourth Phase 4 step
  and G-SOTA-CITATIONS stay open until `novelty.problem_tree`, `hypotheses[].pillars` and the
  references exist. Nothing is migrated, because no tree can be derived without inventing content.
- **Cited papers view in the Graph Atlas.** Search everything the manuscript cites by title,
  author, year, journal, section or abstract, ignoring accents, and filter by section or by
  SOTA pool membership. Each paper offers its link, a Scholar search, a `\cite` copy and a jump
  to its node in the summary graph. `GET /api/atlas/cited-papers` reads any workspace: every
  input is optional, and its BibTeX parser accepts what exporters really write.
- **Every cited paper carries its abstract.** `paper_cli.py resolve --references` stores the
  metadata and abstract of each cited key in `paper/.paper-writing/references.json`, through the
  same connectors and role as `resolve`; a title search is accepted only on an exact normalized
  title. The cited-papers view reads it last, and `verify` gains a `references` check: a cited key
  with no record fails, one that could not be resolved passes with a note, so offline work is
  never blocked.
- **One BibTeX parser.** `paper_bib.parse_bib` now serves the atlas layer too, so an entry on one
  line, or with `@string` macros, reaches the citation join instead of being lost. An accent no
  longer eats the space after its letter (`Jos\'e Garc\'ia`).
- **`bib build` no longer destroys a bibliography.** A cited `refs.bib` entry with no evidence
  record now refuses `ENTRY_UNSOURCED` before writing, and the file stays byte for byte.
- **The cited-papers view keeps its promise never to fail.** A malformed evidence record or bib
  value becomes a warning, and a citation only inside a `%` comment is no longer listed.

## 0.61.3

- **Every idea requires 2 to 5 SOTA pool citations.** Pillars, hypotheses, concept-map
  layers, numbered equations and experiments are justified in `.papersmith/citations.json`
  against the SOTA pool. A new Phase 4 step precedes the NeurIPS judge, uncited experiments
  lock implementation actions and Phase 5, and `G-EXP-POC` approval refuses
  `SOTA_CITATIONS_OWED`. Panels show citation counts, justifications and owe-status, and offer
  buttons to trigger agent deliberation. A CLI check (`citations_cli.py check`) reports missing
  citations.
- **NeurIPS judge is a required step with stage-specific buttons.** `neurips_review` is
  required before Phase 5 unlocks, and contribution type is validated. The Concept Map,
  Mathematics and Novelty panels offer dedicated buttons aimed at what each stage owes.
- **Multiple remote accounts with distinct emails.** `smith team add` now accepts
  `--email <address>` and allows multiple Kaggle or Colab accounts to join the project flow,
  provided each account for the same service is associated with a distinct registered email.
- **Novelty deep links and dashboard E2E coverage.** Deep links to the Novelty tab open
  reliably, and Playwright covers the shipped dashboard end-to-end.

## 0.61.2

- **OpenCode v2 loads the push guard.** The generated `refuse-offpath-push` plugin now
  exports the default definition OpenCode v2 requires, and keeps working on v1.
- **A malformed position witness refuses.** `position --sequence` with a `witness` that
  is not a mapping now refuses `POSITION_SEQUENCE_UNREADABLE`. It used to crash and record
  a forge defect that blocked `step`, `gate`, `offer`, `close`, `settle`, `apply` and
  `admit`. Upgrading to this release clears such a defect, because the engine file it
  names changes.
- **Artifact sizes.** The Artifacts explorer shows each file's size instead of "NaN KB".

## 0.61.1

- **The experiment protocol stays in view.** In the Experiments tab the protocol and
  its hypotheses now come right after any launch-blocking warnings, before service and
  environment setup. Open and closed protocol, run, worker and HPO disclosures survive
  panel refreshes, tab returns and language changes within the page.

## 0.61.0

- **`smith ui` works right after `smith init`.** A fresh workspace defers its
  environment and the package declares no runtime dependency, so `smith ui` used to
  refuse. It now installs the dashboard's four packages once into
  `$XDG_CACHE_HOME/papersmith/ui-env-py<version>`, outside every workspace, and serves
  from there; a failed install refuses with pip's own output.
- **Phase 4 is built in order.** The Concept Map tab steps through the central problem
  and its pillars, the hypotheses and the mathematics (`GET /api/model/steps`). Each
  step has a "Generate & deliberate" button that types its command into the agent, and
  stays locked until the one before it exists on disk. Phase 4 passes only with all
  three, and its sub-phases read their own evidence.
- **Phase 5 verifies the proof of concept before the full run.** `G-EXP-POC` now means
  the operator verified the PoC's results and contrasted hypotheses, in the Novelty tab
  or with `smith novelty approve --gate poc`, which refuses without a complete PoC
  discussion; an iteration keeps the stage it returns to. The new sub-phase 5.9 records
  it (timing, search, full experiments, review and launch move to 5.10-5.14), the full
  experiments and `/experimental-implementation` stay locked until it passes, and
  Phase 5 passes only with it. The Experiments tab steps through PoC, verify and full.
- **`G-NOVELTY` locks writing.** Phase 6 stays locked until the novelty decision is
  approved, and the phase drawer names the gate.
- **The flow agrees with itself.** Phase order, gate labels, phase-card commands and
  the board's stages now match across the dashboard, `CLAUDE.md`, the workspace flow
  template, the README and the docs, and the Archify flow diagram is regenerated with
  lanes numbered by the eleven phases.

## 0.60.1

- **`verify` reads the manuscript's real blocks.** `paper_cli` writes each block
  marker section-qualified (`abstract.slot-2`) while the checks looked bodies up by
  the raw id (`slot-2`), so `contribution-list`, `chain` and `future-work` read empty
  bytes and failed on every paper. Bodies are now keyed under both ids.
- **`contribution-list` holds only the blocks that enumerate.** A block naming at
  least one declared contribution must name them all, in order; a block that only
  reads the fact (a title, an abstract's background) is listed under
  `reading_blocks`. No enumerating block at all still fails.
- **`chain` without role labels is `unmeasured`.** A manuscript in plain prose, with
  no `Problem:` ... `Evidence:` lines, reports `CHAIN_ROLES_ABSENT` instead of failing
  every link.

## 0.60.0

- **Style and redundancy panel.** The PDF viewer's audit button now scores the
  manuscript's writing style and redundancy from 0 to 100, breaks the score down by
  section, and lists the passages that raise it most, each naming its block and
  section.
- **NeurIPS contribution type per phase.** After the hypotheses are checked, the
  `paper-reviewer` agent classifies the phase's ideas as one of the five NeurIPS
  2026 contribution types (`General`, `Theory`, `Use-Inspired`,
  `Concept & Feasibility`, `Negative Results`) with a short reason. The proposal's
  type (from its hypotheses, mathematics and claimed novelty) is written to
  `.papersmith/model_spec.json` and shown in the Concept Map & Model tab right after
  the hypotheses. The findings' type, from the new findings mode, is written to
  each product's `Results/discussion.json`, checked by `discussion_cli.py check`,
  and shown in the Novelty & Findings tab right after the hypotheses matrix.

## 0.59.1

### Fixed

- `figure optimize` no longer prunes `arrows.meta` from a diagram whose arrow
  tips carry options (`-{Stealth[length=2mm]}`) or are written unbraced
  (`-Stealth`, `Latex-Latex`); the optimized source compiles again.
- `render`'s diagram audit derives the text width from `paper/main.tex`'s
  `geometry` options (`textwidth`/`width`, else the paper width minus the
  margins) when the manifest carries no `textWidthPt`, instead of assuming
  the A4 article width; `print_width` reports `text_width_source`
  (`manifest`, `geometry` or `default`).

## 0.59.0

### Added

- **Acquisition-protocol diagram.** When a paper describes a real dataset
  (`mm-dataset` or `es-dataset`), its explanation closes on a figure the
  `diagram-author` agent draws following
  `skills/paper-writing/references/data-acquisition-diagram.md`: the capture
  in the order it happened, illustrated with domain pictograms (a patient
  wearing an EEG cap, a generator, a machine), never boxes alone. The new
  `references/pictograms.tex` library ships eleven text-free TikZ `pic`s;
  the guide's example passes the diagram audit.
- **Cited protocol decisions.** The experimental set-up cites a paper or
  reference book that uses or justifies each comparison criterion,
  preprocessing step, partition protocol and statistical test.
  `es-training-details` now runs under the `resolution` citation regime.
- **Cited discussion.** Results and discussion cite interpretive
  mechanisms, baseline analyses and qualitative-interpretability arguments;
  the paper's own numbers are still never cited.
- **General template panel.** The command center's Sections tab has a
  "General template" button that opens a summary of every section's
  structure and basic rules, in English and Spanish.

### Changed

- Contracts 01, 02 and 03 changed, so blocks already written under them
  read as out of date until they are re-checked against the new rules.

### Fixed

- The Spanish copies of the 09 and 10 contracts were stale since 0.58.2,
  so the dashboard fell back to English for them; their source hashes are
  re-captured.
- Two checks that already failed on 0.58.3 pass again: the paper-writing
  skill's inline-fallback list now names the `ai-auditor` agent, and the
  skill-audit roster for paper-writing counts its 31 verbs (with `ai_audit`
  and `humanize`).

## 0.58.3

### Added

- **The AI-use declaration cites papersmith.** The AI-usage record that
  `packet` attaches to `back-matter.bm-ai-use-declaration` now carries a
  `framework` field (name, repository URL and the release recorded in
  `.papersmith/version`), and the back-matter contract asks the declaration
  to name the papersmith framework with its release and cite
  https://github.com/LIAUNAL/papersmith-ai beside the harnesses.

### Fixed

- **Contract digests re-captured.** The 0.58.2 title-contract change left
  the shipped-contract digest check stale; the `09` and `10` digests are
  re-captured.

## 0.58.2

### Fixed

- **The revealed author header wraps.** When blinding is lifted, the title
  contract (`sections/09-title-and-keywords.md`, mirrored in the
  `paper-writing` skill and its Spanish translation) now prescribes one
  author-header template: a `minipage` of the text width inside `\author`,
  lines separated by `\\`, never `\par`. `article` sets `\author` in a
  non-wrapping column, so long affiliation or e-mail lines written as bare
  `\\` lines overflowed the margin. A test compiles the template against
  long affiliations and requires no `Overfull \hbox`.

## 0.58.1

### Fixed

- **`figure-semantics` reads the manuscript.** `verify`'s figure-semantics
  check and `figure audit --section` compared a figure's components against
  the section contract's text only, so a component named the way the paper
  names it (a contribution's roster name, as the contribution-diagram guide
  asks) always reported unmatched. Both now add the prose of that section's
  blocks in `paper/main.tex`; without a readable `main.tex` they keep the
  contract text alone, as before.

## 0.58.0

### Changed

- **Future work and every declaration open a paragraph of their own.** Blocks
  sit back to back in `main.tex` and their markers are comments, so the
  future-work block ran into the paragraph above it and the declarations
  (author contributions, funding, data and code availability, ethics,
  consent, conflicts of interest, acknowledgments) printed as one run-on
  paragraph. `write` and `humanize --apply` now open those bodies on a blank
  line, and contracts 07 and 10 state the rule.
- **An appendix of one page or less belongs in the body.** Contract 10 moves
  its content to Materials and Methods (a derivation or formal detail) or the
  experimental set-up (a table of settings); only material longer than a
  page stays after the references.
- `humanize --apply` refuses `DRAFT_BOLD_LEAD_IN` like `write` does.

### Added

- `verify` reports two more structure checks, which `clean` requires:
  `own-paragraph` (an own-paragraph block that runs into the one before it)
  and `appendix-length` (an appendix whose estimated printed extent is one
  page or less, naming where its content belongs).

### Fixed

- A `% node:` marker in a figure source takes the rest of its line, so a
  diagram marks a contribution by its multi-word roster name; the manifest
  cross-check no longer refuses `MANIFEST_SOURCE_MISMATCH` for it.

## 0.57.0

### Changed

- **No bold lead-ins in the introduction and the experimental set-up.**
  Drafts copied the contracts' block names into the manuscript as run-in
  labels (`\textbf{Scenarios.}`, `\textbf{Partition.}`,
  `\item \textbf{Name:}`), which reads as a generated outline. Contract 06
  now names each contribution item in plain text, never in bold or as a
  description label. Contract 02 turns each block into paragraphs that open
  on a sentence carrying the transition from the previous one, with
  domain-neutral examples, and names a stock connector at every paragraph
  head as the same outline in other words. Both gain a disqualifier.

### Added

- `paper_language.bold_lead_ins` finds a paragraph or list item that opens on
  `\textbf`, a `{\bf …}` group, `\paragraph`/`\subparagraph` or `\item[…]`,
  outside tables; only a blank line or a sectioning command starts a
  paragraph. `write` refuses `DRAFT_BOLD_LEAD_IN` for the introduction and
  the experimental set-up before any attempt is spent, leaving `main.tex`
  untouched.

## 0.56.1

### Fixed

- **Novelty graph language notice**: the 3D novelty view draws the workspace's
  `.papersmith/novelty_graph.json` as written, so a graph an agent wrote in
  Spanish showed Spanish under English. `build_novelty_graph` now attaches the
  same `language_notice` as the model specification, and the viewer states it
  under its heading in the dashboard's language. `proposal-deliberation` owns
  the file in English, with its shape and the rule that `metrics` only quote
  sources and a novelty node never claims more than the accepted revision.

## 0.56.0

### Added

- **Constellation synced with the manuscript's citations**:
  `atlas_manuscript.sync_constellation_citations` updates `sota-pool/atlas.json`
  and `atlas.html` with every reference the manuscript cites. Systems already in
  the pool are marked cited with their citing blocks; cited works outside the
  pool join as full solar systems in a "Manuscript Citations" family. The sync
  runs when blocks of the introduction, related work or Materials and Methods
  are validated or written, from `smith atlas build` and `smith atlas cited`,
  and from the dashboard's atlas build.
- **Novelty graph as solar systems**: each novelty node becomes a solar system
  (the contribution as the star; question, claim, gap and domain; family and
  blocks; metrics and references on outer orbits), drawn by the offline
  Three.js renderer the SOTA constellation uses.

### Fixed

- The dashboard's script and stylesheet cache tokens still named 0.54.0 in
  0.55.0; they name the release again, and `docs/releasing.md` lists them as a
  step of the release commit.

## 0.55.0

### Added

- **Detailed contribution diagram**: the figure that closes Materials and
  Methods now summarizes the contribution in detail. A new guide,
  `skills/paper-writing/references/contribution-diagram.md`, fixes its parts
  in reading order (the inputs as mathematical objects, the representation,
  the core stages as a network architecture or a flowchart, one numbered panel
  per contribution with its key equation, the losses meeting in the total
  objective, the outputs, the auxiliary flows and the legend), its visual
  grammar, the configured size and overlap rules, a size budget and what never
  enters the figure. `diagram-author` loads it first. Only the contribution
  panels carry `% node:` markers, so the Components, excluded-class and
  caption checks still read the roster alone.
- **Candidate matrix from the phase**: the Plausibility phase gains "View the
  candidate matrix", which opens the graph panel on that view.
- **Model specification language notice**: `/api/model` flags a
  `.papersmith/model_spec.json` whose prose is not English with a
  `language_notice` naming the fields, and the Concept Map & Model panel shows
  it in the dashboard's language.

### Changed

- The Language rule of every entrypoint names the dashboard's data files under
  `.papersmith/` and `sota-pool/` as English artifacts; only the conversation
  with an agent follows the human's language.
- `proposal-deliberation` owns `.papersmith/model_spec.json`: its schema, its
  refresh after each accepted revision, and English as its language.
- Contract 01 states the richer summary diagram and points to the guide.

### Fixed

- **Empty Candidate Matrix**: `/api/candidates` answered 500 on the pool
  `/plausibility` writes (an object, not a bare list). One normalizer now reads
  both shapes for the matrix, the candidates view and the phase counter.
- The matrix no longer invents values: a fixed retrieval date, "OpenAlex",
  2022, "Q1 Journal", "Q1/Q2" and "Methodological plausibility validated" are
  replaced by what the pool records (retrieval date, resolver, anchor, family
  provenance, publication years, anchor count, the pool's note, owed items and
  excluded count).
- The 3D atlas's group-layout button read "Disposición de grupos" under
  English; it reads "Group layout".
- The Concept Map & Model panel did not repaint on a language switch.

## 0.54.0

### Added

- **Related-work synthesis table of 7 to 12 works**: contract 05 Block 5 fixes
  the table — 7 to 12 works chosen by relevance to the pillars and
  contributions, every family with a row, the proposal as the last row,
  columns tied to declared pillars, contributions or properties, and concise
  symbol cells the caption decodes. The redactor chooses the layout
  (checkmark matrix, attribute table or rows grouped by family) and states
  why. Four new disqualifiers; `paper_audit` cross-checks the row count.
- **English-only manuscript**: `paper_language.py` detects Spanish text and
  placeholder markers (`por definir`, `TODO`, `TBD`, `FIXME`, `\todo`).
  `write` refuses `DRAFT_NOT_ENGLISH` and `DRAFT_PLACEHOLDER_TEXT`, `verify`
  gains a `language` check, and manuscript QA reports both. A paper that
  declares another main language is exempt from the Spanish check only.
- **Flow and redundancy measures**: `paper_ai_metrics.analyze_flow` reports
  stock-connector density and repetition, repeated sentence openings,
  *because*/*where*/*, which* density (the symbol-defining *where* after an
  equation is exempt), repeated phrases across paragraphs, near-duplicate
  sentences and template phrasing, each located by sentence and paragraph.
  `write` shows it under `styleQuality.flow`, `ai_audit` per block and
  manuscript-wide, and `humanize` returns rewrite guidance and refuses
  `--apply` while the flow verdict needs revision.
- **`back-matter-order` structural check**: `verify` reports it under its own
  `structure` key and `clean` requires it to pass.

### Changed

- **Figure and table text prints between 0.70 and 0.90 x body**: the printed
  size is a range, not a floor. `figure-review measure` reports
  `printed-font-range` (`min-printed-font` kept as a deprecated alias) with
  the violated `bound`; `place` refuses `FIGURE_TEXT_ABOVE_PRINT_CAP`; the
  diagram audit checks `font_range`; `ps_figures` sizes labels at 0.80 and
  ticks and legends at 0.75 x body; the table lint warns on a table left at
  the body size; contracts 02, 03 and 05, the figure and diagram agents and
  the skills state the range. The manuscript QA panel shows an above-cap
  finding against the cap and its summary shows the whole range.
- **Back matter before the references**: declarations (the AI-use
  declaration last) render after the conclusions and before the
  bibliography for every venue, and appendices after it; `venue build` emits
  that order whatever the venue lists or the canonical file holds
  (contract 10).
- **Writing rules for transitions**: contracts 01-08 replace the fixed
  connective list with transitions taken from the relation between claims,
  and keep *because* for established causes and *where* for the clause after
  an equation; contract 03 varies its explanation forms. The ai-auditor and
  redactor agents carry before/after examples and a redundancy pass.
- **English author placeholder**: contract 09, the paper-writing skill and
  the redactor and paper-reviewer agents blind the authors with an English
  placeholder.
- **Spanish contract copies** in the command center mirror every contract
  change of this release.

### Fixed

- Contract 03 allowed a synthesis opener once per section while closing each
  subsection on a *Taken together* synthesis; it now allows one per
  subsection.
- Contract 05 sent its synthesis table to the table rules with floor-only
  wording; it now names the 0.70-0.90 x body range.
- `proposal-implementation`, `docs/cli.md` and the `visual-finding-boundary`
  spec still stated the 0.70 floor or the `min-printed-font` name.

## 0.53.0

### Added

- **Diagrams audited at print size**: `skills/_core/figure/diagram_audit.py`
  checks every rendered diagram for overfull boxes in the kept TeX log,
  relative size switches (every size is an explicit `\fontsize`), vector
  text overlap, text below 0.70 x the manuscript body at the declared
  inclusion width, a background canvas and margins over 4 pt.
  `experiment-diagrams` draws each role at its print size and gains an
  `audit` verb writing `diagrams/<kind>.audit.json`; `paper-writing render`
  treats a failing audit as a repairable failure. The new read-only
  `figure-visual-reviewer` agent gives one PASS/FAIL pass on a preview of
  at most 1400 px after the mechanical audit passed.
- **`ps_figures` plotting helper for experiment repositories**: a shipped
  matplotlib style sizes text roles at >= 0.70 x body and saves a tight,
  transparent PDF with embedded text, refusing in-figure titles (the caption
  carries them) and non-PDF copies.
- **Table rules**: contracts 02 and 03 (and their Spanish copies) require
  `booktabs`/`tabularx` tables inside `\textwidth`, no scaling below 0.85
  and no text below 0.70 x body; `paper-writing` lints `\resizebox`,
  `adjustbox` and small size switches inside tables and reports them as
  `tableLint` when a block is written.
- **Manuscript visual QA**: after a compile, `manuscript_qa` measures
  `paper/main.pdf` (pypdfium2) for text past the text block, figure and
  table text below 0.70 x body and overfull boxes, renders the pages and
  writes `paper/.qa/qa.json`. `smith paper qa` runs it, `GET /api/paper/qa`
  serves it, the dashboard's PDF tab shows it in a panel, and `smith audit`
  reports it in its own line.

### Changed

- **`place` gates figure print quality**: a measured figure is refused when
  a plot has no text layer, a filled rectangle covers the page, a margin
  exceeds 4 pt, it carries an in-figure title, or a text span prints below
  0.70 x body at the provenance's `printedWidthFraction` (1.0 by default).
  Eight new stable refusal codes, no override.
- **`figure-review` measures the PDF**: the `legibility` silence is replaced
  by a measured `min-printed-font` verdict, and `background`, `whitespace`
  and `in-figure-title` join the verdict dimensions; the rules live once in
  `figure_dimensions` so `place` and `measure` cannot disagree.
- **Diagram validation requires a passing audit**: `diagram_cli.py validate`
  and the dashboard's "Validar diagrama" refuse `AUDIT_NOT_PASSED` unless
  the mechanical audit of the PNG drawn now reads `pass` or the operator's
  own words are recorded as the override; the panel lists the findings.

### Fixed

- **Print-scale measurements of included PDFs**: `print_scale.content_bbox`
  walks top-level page objects only, so a form XObject (an included PDF)
  counts by its page bounds instead of its children's form-space bounds;
  `drawn_path_boxes` and `path_is_drawn` are now public.
- **Atlas citation join without evidence records**: `smith atlas cited` now
  joins cite keys to atlas systems through `paper/refs.bib` when a block has
  no evidence record (its `doi`, `eprint`, an `arXiv:<id>` in `journal`/`note`,
  or its `url`), and by normalized title when the entry names no identifier
  and exactly one system carries that title. Evidence identifiers still win;
  each system lists `matches` with `via: evidence|bib|title`.

## 0.52.0

### Added

- **AI-use declaration built from the pipeline record**: the back matter gains
  a required `bm-ai-use-declaration` block whose placement and wording follow
  the venue (Elsevier: its own section before the references, with the Elsevier
  template; MDPI and IEEE: inside the Acknowledgments; a neutral template
  otherwise). `paper_cli packet` adds an `ai_usage` key for that block and for
  the set-up's training details, drawn from the AI History record (agents per
  phase, harnesses, approvals, revisions, blocks the redactor drafted, whether
  agents ran code). A declaration that contradicts the record is disqualified.
- **More back-matter blocks**: code availability (required), ethics statement
  and informed consent (with the new `ethics-approval` declaration),
  supplementary materials, abbreviations, highlights and graphical abstract;
  funding placement follows the publisher family (`paper_venue.py`).
- **Cited layer of the SOTA atlas** (`sota-pool/atlas.manuscript.json`): which
  pool papers the manuscript cites, in which blocks and for which claims, plus
  cited papers outside the pool. It refreshes after a clean `bib build`, a
  passing `verify` citation check and a dashboard compile, never failing the
  command; `smith atlas cited`, `GET /api/atlas/manuscript` and a "Cited in
  manuscript" panel expose it. `atlas.json` is never modified.
- **Manuscript summary graph** (`.papersmith/manuscript_graph.json`): topic,
  problem, pillars, hypotheses, cited SOTA, base and novelty mathematics,
  experiments, findings with their verdicts, and conclusions, each linked to
  its source and paper blocks, with missing nodes naming the phase that fills
  them. `smith atlas summary`, `/api/atlas/manuscript-graph` and a new view in
  the Atlas tab. Proposal revisions may now carry `pillars` and `hypotheses`
  in their `.sky.json`.

### Changed

- **Conclusions contract** re-measured on the group's papers: 350-950 words in
  3-6 paragraphs, one finding paragraph per contribution, at most one headline
  number each and identical to the results.
- **Style metrics** (`paper_ai_metrics`, `ai_audit`, `humanize`): reoriented
  from an AI-signature score to a writing-quality style score
  (`analyze_style`, `style_score`, `style_verdict`, `--style-target`); the
  report reminds that a passing score does not change the obligation to
  declare AI use. Old names stay as deprecated aliases for one release.
- `paper_cli verify` now writes the derived atlas layer outside `paper/` when
  its citation check passes.
- Methods extent reads 2 to 9 subsections, and the set-up extent 800-3500
  words, matching their own tables.

## 0.51.0

### Changed

- **Methods, set-up and results contracts re-measured on the group's papers**
  (`sections/01-materials-and-methods.md`, `02-experimental-setup.md`,
  `03-results-and-discussion.md`): the three contracts follow the pattern of ten
  Q1 method papers of 2025-2026 from the lab's bank, Elsevier first and MDPI
  after, and stay general for any domain or kind of method.
  - Methods: the preamble is optional; the formal part opens on the problem
    setup; each pillar gets one borrowed subsection, and the machinery closes on
    the gap of the piece the proposal modifies; the proposal is the last block,
    one to three subsections, and defines an interpretability mechanism when
    the paper claims one. The evaluation is never described there.
  - Set-up: declares the whole evaluation, adding the statistical test with
    the unit it runs over, one ablation variant per contribution, the
    sensitivity sweeps, and a faithfulness measure for an interpretability
    contribution; the preamble is optional and every block applies only when
    the paper has what it covers.
  - Results: reads only what the set-up declared, in a fixed order (controlled
    scenario, general task closed by its test, one block per contribution,
    ablation and sensitivity, cost, limitations); interpretability is read
    qualitatively and by its faithfulness measure; blocks may close on a
    synthesis paragraph, the section never does.

### Fixed

- **Spanish copies of the section contracts** for 01, 02, 03, 05, 06 and 09
  were brought back in sync with their English originals.

## 0.50.1

### Fixed

- **Introduction canon contradictions** (`sections/06-introduction.md`): the
  seven-paragraph canon now fixes the paragraph count, and the block extents fit
  it (paragraph 2 is one paragraph, the state of the art is always paragraphs 3
  and 4, and blocks 4a and 4b share paragraph 5). The canon is numbered 1-7, the
  3-to-4 contribution range is enforced where the methods section defines the
  contributions, and the 4a hinge follows the paper's one voice. Mirrored in
  `skills/paper-writing/SKILL.md` and the `redactor` agent.

### Changed

- **Keywords: 3 to 5** (`sections/09-title-and-keywords.md`), down from 4 to 8.

## 0.50.0

### Added

- **Canonical 7-Paragraph Introduction Specification**:
  - *Paragraph 1:* General application context and motivating phenomenon.
  - *Paragraph 2:* Context of AI techniques in said application, concluding with 2 to 3 sentences declaring the technical problem and its causes (drawn from the conceptual map, model panel, and foundational pillars; strictly running text, no bullet items, no bold text highlights, no numbered questions).
  - *Paragraphs 3 & 4:* State of the art across 3 to 5 methodological families or alternatives, detailing their primary methods, key strengths, and key issues/limitations.
  - *Paragraph 5:* Proposal presentation with primary contributions described in 3 to 4 short items.
  - *Paragraph 6:* Summary of experiments performed, comparison methods and criteria, most significant empirical results obtained, and potential impact.
  - *Paragraph 7:* Paper agenda and roadmap (`The remainder of this paper is organized as follows: ...`).
- **Subsection-Structured Related Work Specification**:
  - Opening context paragraph on problems and methods studied framing the families introduced in the Introduction.
  - Dedicated subsections per methodological family (`\subsection{...}`) across 3 to 5 families.
  - Internal subsection triad (2 to 3 paragraphs each: foundations, main methods, main challenges).
  - 5 to 10 alternatives cited per family.
  - 30 to 40 references combined between Introduction and Related Work.
- **Single-Column Review Mode**:
  - Canonical initial presentation format set to single-column review mode (`onecolumn`, e.g. `\documentclass[11pt,onecolumn,a4paper]{article}` with review margins and line spacing); multi-column layouts reserved for post-acceptance venue adaptation.
- **Blinded Author Metadata on Initial Drafts**:
  - Author names, affiliations, and contact emails suppressed as placeholders ("Por definir") in initial drafts until the complete manuscript passes all verification gates with the user.

## 0.49.0

### Added

- **AI Stylometry & Claude Fingerprint Quantification Engine** (`paper_ai_metrics.py`):
  - Local, zero-dependency deterministic engine analyzing sentence burstiness coefficient of variation ($CV$), closed catalogue of 40+ high-frequency Claude clichés and formulaic patterns (e.g. *delve*, *testament*, *foster*, *interplay*, repetitive triadic parallelisms, "not only ... but also", empty nominalizations), Type-Token Ratio (TTR), and hapax diversity.
  - Composite AI signature risk grading (`human_like`, `mixed`, `ai_flagged`).
- **F5 Invariant Preservation Gate**:
  - Inviolable verification of citations (`\cite{...}`), numeric/statistical values, percentages, units, displayed equations, and evidence bindings before any humanized draft can be accepted or substituted into `paper/main.tex`.
- **New CLI Verbs & Manuscript-Wide Auditing** (`paper_cli.py`):
  - `ai_audit`: quantifies AI markers for individual files (`--file`), drafts (`--draft`), single blocks (`--block`), or the entire manuscript across all written blocks (`--all`).
  - `humanize`: verifies F5 invariants and stylometric threshold (`--target-score`), and substitutes into `paper/main.tex` via `--apply` / `--inplace` or inline `--replacement`.
- **`ai-auditor` Agent**:
  - Shipped and mapped to the `writing` phase across `.claude`, `.opencode`, `.pi`, and `.agents` harnesses (`AGENT_STAGES`).
- **Command Center & PDF Preview Integration**:
  - Endpoint `POST /api/pdf/ai-audit` supporting text snippet, block, and full-manuscript audit.
  - PDF viewer toolbar button (`btnAuditAi`) and active selection panel AI risk indicator with cliché hints and bilingual i18n support (`en` and `es`).
- **Full Archify Flow Regeneration**:
  - Updated to 31 verbs in `papersmith-pi-flow.build.mjs` and re-finalized with Archify 3.0.1 (showcase quality pass).

## 0.48.0

### Added

- **Journal finder free fallback chain**: when OpenAlex is unavailable (unauthenticated
  demo budget exhausted, 429 rate limit, 401/403 missing key, or network error), the
  journal finder automatically falls back to free academic APIs rather than refusing:
  - **Crossref**: `/works?query=...` aggregates similar articles by normalized ISSN and
    container title in the polite pool (`mailto` from `PAPERSMITH_CONTACT_EMAIL`), and
    resolves cited venues from DOIs in `paper/refs.bib`.
  - **Europe PMC**: biomedical query merge without authentication (`/search?query=...`).
  - **DOAJ**: queries journal open access status, APC (`has_apc`, `max`), review process,
    and subjects.
  - **Semantic Scholar**: queried only when `SEMANTIC_SCHOLAR_API_KEY` is provided
    (`/graph/v1/paper/search`).
  - **Quartile without OpenAlex**: uses SJR when imported via `sjr-import`; otherwise
    marks `quartile: null` (`quartile_source: "unknown"`).
- **Journal panel fallback controls & transparency**:
  - Source selector (`Auto`, `OpenAlex`, `Crossref`).
  - Fallback banner with reason and one-time OpenAlex key guidance.
  - Unknown-quartile toggle and counter (`--include-unknown-quartile`).
  - DOAJ details and source provenance badges per candidate.

## 0.47.0

### Added

- **Journal finder (`/journal-finder`)**: from the dashboard's PDF Preview tab
  (or the slash command), the operator picks a contiguous quartile range (`Q1`,
  `Q1-Q2`, `Q2-Q4`...) and gets the journals that publish work like the paper,
  ranked by `fit_score = 0.45 * similar_works + 0.3 * cited_in_paper + 0.25 *
  topic_overlap`: OpenAlex works found by the paper's key phrases joined with
  `OR` (split into method and application facets, with a 0.5 gate for journals
  showing no application evidence), the journals the paper's own references
  appeared in, and topic overlap. Each journal carries its quartile (SJR from a
  SCImago CSV the operator downloads once and imports -- scimagojr.com blocks
  automated downloads -- or an OpenAlex citedness proxy that is always labelled
  as such), open access, DOAJ, APC, h-index and an **estimated review time**:
  the median and IQR of days from submission to acceptance of its recent
  articles, from Crossref (Springer and others) or PubMed, with the sample size
  and source, or "no public data". Filters: open access only, maximum APC,
  maximum review days. Responses are cached on disk; `api_calls` reports calls
  made, served from cache and the OpenAlex budget, and an exhausted keyless
  budget fails fast naming `OPENALEX_API_KEY`. `skills/journal-finder/scripts/
  journal_cli.py search|sjr-import|status` writes `paper/journal-candidates.json`;
  nothing is ever submitted.
- **Venue adaptation (`paper-writing venue ...` and the `venue-adapter` agent)**:
  choosing a journal in the panel records it under `paper/venues/<slug>/`; the
  agent reads the author guidelines and records every requirement with its quote
  and URL; `venue diff` audits the manuscript against them (missing, extra or
  out-of-order sections, word and keyword limits, missing declarations, class and
  reference-style mismatches), the agent proposes an adjustment plan, the
  operator approves it in the panel (bound to the plan's hash) or asks for
  changes, text changes go only through the existing `write` loop, and `venue
  build` assembles the journal's version (its class, front matter and section
  order, the canonical blocks verbatim) which the dashboard compiles beside the
  canonical PDF. The canonical `paper/main.tex` and `sections/` are never
  written by a venue verb.
- **Archify flow**: sub-lane 11a draws journal choice and venue adaptation.

### Fixed

- **CI is green again**: stale test expectations after the dashboard's i18n
  (English server messages, attribute order), `smith novelty` registered in the
  MCP CLI roster, write-gate tests expecting `DRAFT_UNREADABLE`, and
  remote-execution adapter tests made independent of file order.
- **Math tutor meter**: `renderMeter(level)` shadowed the `level()` label
  helper, so the meter threw on every render in the browser.
- **PDF preview**: the text layer sets the `--scale-factor` PDF.js expects.
- **Domain-neutral journal-finder doctrine**: phrase examples no longer use one
  project's method terms.

## 0.46.0

### Added

- **Plausibility thematic help**: the phase-2 box of the dashboard offers an
  optional "Ayuda temática" for an operator without a clear idea yet. The
  operator types 3 to 5 keywords; the dashboard queries the banco-lia MCP over
  stdio (the same server `.mcp.json` registers for agents: `search_bank` and
  `taxonomy`), shows the best-matching LIA articles and projects with their
  topics, and proposes an editable idea of at least two sentences. Only when the
  operator approves it is `/plausibility <draft>` launched, through the same
  agent selector, sentence check and run tracking as a typed idea. The route
  `POST /api/plausibility/suggest` is same-origin only and never writes; an
  absent `uvx`, a timeout or a protocol error reads as `available: false` with
  its reason. `PAPERSMITH_BANCO_LIA_COMMAND` and `PAPERSMITH_BANCO_LIA_TIMEOUT`
  override the command and the 90-second deadline. The bank items are LIA
  continuity context, never state-of-the-art evidence (`skills/plausibility`).
- **Archify flow**: the drawing gains the thematic help (sub-lane 1a), the
  novelty assessment with Novedad & Hallazgos, G-NOVELTY and `smith novelty`
  (sub-lane 8a), and `Results/discussion.json` with the reviewer report in the
  implementation lanes; stale sources are re-pointed and the README figure is
  recaptured.

### Changed

- **README and docs**: the use flow, the twelve dashboard tabs, the plausibility
  section, phase 5 gating, `smith novelty`, the discussion CLI and the banco-lia
  thematic help are documented in `README.md`, `docs/cli.md`, `docs/skills.md`,
  `docs/mcp.md` and the docs index; stale counts are fixed.

### Fixed

- **Novedad & Hallazgos carries no project findings**: its sobriety box listed
  one project's results (entanglement, barren plateaus, a fixed depth and
  p-value) for every workspace. It now lists each discussion's limitations, its
  unsupported or inconclusive hypotheses and a partially or not justified
  novelty, and the rigor audit names a leakage-free split at the unit of
  replication instead of an EEG-specific partition.
- **`paper-reviewer` carries no project findings**: 0.45.1's adjusted novelty
  concordance check illustrated itself with one project's results (quantum
  supremacy, entanglement advantage, parameter-shift saliency, harmonic
  expressivity, "quantum hype") in the doctrine every workspace receives. The
  check stays; its examples are now domain-neutral and read the verdicts and
  the novelty verdict of `Results/discussion.json`, and
  `tests/test_doctrine_carries_no_project.py` keeps those phrases out of every
  skill and agent definition.
- **Release hygiene**: `package.json` and `package-lock.json` were left at 0.45.0
  by 0.45.1; every version source and the dashboard's cache-busting query move
  to 0.46.0 together.

## 0.45.1

### Added

- **Adjusted Novelty Concordance in `paper-reviewer`**: Mandated check in the
  NeurIPS 2026 reviewer protocol ensuring that problem statement, title, abstract,
  and introduction strictly mirror the calibrated/adjusted empirical findings
  (dispelling ungrounded quantum hype, ensuring exact parameter-shift saliency,
  rigorous leakage-free benchmarking, and harmonic expressivity under compact depth
  are prominently highlighted throughout the manuscript).

## 0.45.0

### Added

- **Novelty assessment and findings gate**: A dedicated panel in the command center
  (`pane-novelty`, positioned directly after `pane-experiments` and before `pane-sections`)
  and formal gate (`G-NOVELTY`) to evaluate whether empirical results firmly support the
  novelty claims of the proposal before manuscript drafting.
  - **Subsection 1 (Hypotheses vs. Empirical Evidence)**: Tabular matrix of hypotheses across
    PoC and full experiment stages from `Results/discussion.json` with metrics, criteria,
    observed results, cited statistical tests, rationale, and verdict badges.
  - **Subsection 2 (Novelty Assessment & SOTA Grounding)**: Contrast against `sota-pool/candidates.json`
    and baseline methods, formalizing where novelty holds and scientific sobriety dispelling hype.
  - **Subsection 3 (Scientific Rigor & Reviewer Defense Audit)**: Automated checklist auditing
    subject-level partitioning (leakage-free), paired statistical significance tests,
    and empirical support for core claims.
  - **Subsection 4 (Novelty Decision Gate)**: Interactive decision gate operable via UI buttons
    or CLI/chat (`smith novelty {status,approve,iterate,reset}`), recording append-only history
    in `.papersmith/novelty_gate.json`.
- **Command center and CLI**:
  - `smith novelty status|approve|iterate|reset` command in `src/papersmith/core/novelty.py`.
  - API endpoints `GET /api/novelty/status` and `POST /api/novelty/decision`.
  - Registered gate `G-NOVELTY` ("Novelty & Findings Gate") in the command center server.

## 0.44.0

### Added

- **Results discussion contract**: `Results/discussion.json` (schema 1) closes each
  proof of concept and each full experiment with a summarized discussion, the
  performance measures and why each was chosen, a verdict per hypothesis
  (`supported`, `partially_supported`, `not_supported`, `inconclusive`, `pending`)
  backed by evidence on disk, the novelty verdict, the qualitative,
  interpretability or explainability analysis (figures under
  `Results/qualitative/**`, or the reason it does not apply), limitations and next
  steps. `python skills/_core/results/discussion_cli.py scaffold|check|status
  --product implementations/<repo>/<Name>` scaffolds it from the latest protocol
  (hypotheses and success criteria copied verbatim, nothing measured invented),
  never overwrites it, and checks it: an evidence path must exist inside the
  product, a `significance:<comparison>` must match a row of
  `Results/**/significance*.json`, and at the full stage every decided hypothesis
  must cite its hypothesis test.
- **Experiments tab**: every proof-of-concept and full-experiment card opens with
  its summary and discussion (status, hypothesis verdicts with evidence links and
  tests, novelty, measures, qualitative gallery with its reading, limitations,
  next steps), a "PoC vs full experiments" section compares each hypothesis's
  verdict across stages, and the significance table names the hypothesis and
  experiment of each test.
- **Protocol deliberation**: `experimental-deliberation` now deliberates each
  performance measure, a hypothesis matrix (metric, test, success criterion and
  the verdict each outcome yields), the novelty claim and the comparison that
  justifies it, whether a qualitative or interpretability analysis applies, and
  the type of discussion each experiment will produce. The build agents produce
  and check the discussion; `experiments-reviewer` checks that each verdict
  follows from its test and that no number is invented.

### Changed

- **Phase 5 gating (breaking)**: sub-phases 5.8 (proof of concept) and 5.11 (full
  experiments) pass only when a product of that stage holds a complete
  `Results/discussion.json`; a bare `Results/` folder now reads as active, and
  Phase 5's progress follows them. Sub-phase 5.12 reads
  `Results/reviewer_report.json` instead of staying pending, and the
  `G-EXP-POC` criteria name hypothesis verdicts, hypothesis tests, novelty and
  the qualitative analysis.

### Fixed

- **Release hygiene**: 0.43.0 (the execution monitor card in the Experiments tab)
  was tagged with `package.json` and `package-lock.json` still at 0.42.0, no
  changelog section and no GitHub release; 0.44.0 realigns every version source
  and the dashboard's cache-busting query.
- **Experiments tab**: the execution monitor no longer carries Spanish fallback
  strings outside the Spanish catalogue.

## 0.42.0

### Fixed

- **Executor & Transport**: preserve argument boundaries in SSH and Slurm execution via single `shlex.join` remote quotation and pre-launch host validation, preventing option-like flags and argument word-splitting (PR #98, closes #82).
- **Paper Ingestion**: automatic CPU fallback on Intel Macs (`darwin` + `x86_64`) when MPS is unsupported due to non-unified discrete AMD GPU memory, avoiding silent timeout crashes (closes #103).
- **Paper Writing**: validate model-generated JSON envelopes (`DRAFT_UNREADABLE`, `AUDIT_UNREADABLE`) and strip markdown code fences before indexing draft and audit fields, preventing tracebacks from malformed LLM responses (closes #71).
- **Backlog Roots**: marked `argv-boundaries`, `ingestion-device`, and `model-output-validation` closed in `maintainer/backlog/roots.json` and re-rendered tracker #110.

## 0.41.0

### Added

- Dashboard i18n runtime: EN/ES language selector in the dashboard header (`index.html`)
  persisting the operator's choice across reloads, with English default and Spanish
  catalogues served from `skills/_core/command_center/static/i18n/`.
- Repository-wide language guard (`tests/test_language_guard.py`) enforcing English
  for documentation, code comments, tests, and framework artifacts.
- Reply-language doctrine across all agent entrypoints (`.agents/AGENTS.md`,
  `CLAUDE.md`, `.pi/APPEND_SYSTEM.md`), mandating that agents reply in the language the
  user writes in, while code, artifacts, skills, and internal interactions remain in English.
- Google Antigravity (`agy`) compatibility:
  - Dashboard web terminal (`terminal.py`, `cli-console.js`) supports `antigravity` alongside `herdr`, `claude`, `opencode`, and `pi`.
  - Headless Socratic tutors (`tutor.py`) run `agy --output-format json --json-schema` to enforce structured responses.
  - Command Center AI history (`ai_transcripts.py`) natively parses Antigravity SQLite transcripts (`conversation_summaries.db`) and JSONL logs (`transcript.jsonl`).

### Changed

- All shipped repository documentation, README files, maintenance guides, generators,
  and implementation/deliberation engines translated to English.

### Fixed

- Deliberation CLI URL resolution: use `fileURLToPath` in `cli.mjs` for portable module paths (#76).
- Command Center smoke test runtime selection: prioritize dependency-ready Python interpreters (#143).
- Paper writing bibliography refresh: refresh citation metadata without recreating evidence (#144).
- Test vocabulary guards: distinguish protected identities from ordinary English prose (#145).
- Paper writing multi-evidence aggregation: combine distinct papers across citation folders (#146).
- Paper writing bibliography cleanup: build `.bib` from cited evidence only, excluding uncited keys (#147).
- Paper section contracts: allow introduction paragraph 4a to cite extended prior work (#148).

## 0.40.0

### Changed

- Slot queues: `distribute` and campaign `submit` place every unit. Units
  beyond the granted slots join per-slot queues (unit `i` takes place
  `i mod places`, balanced by count, never on two slots), and each slot's
  one job carries its whole queue in `FORGE_RUN_UNITS`. A continuation
  whose worker has no free slot joins that worker's queue. Only a campaign
  no worker grants a slot leaves units `unplaced`; before, everything past
  the slots waited for a later campaign.
- A queued campaign's report and `submit` result add `queues` (`{worker,
  slot, units, sessions, minutes, chained}` per slot) and `sessionFit`.
  With a timing record (`--timing`, default `<product>/Results/timing.json`,
  at `--stage`) and a declared session limit, each queue is cut into the
  chained sessions that run it on the same account, each fitting 80% of the
  limit with the setup paid once, and `sessionFit.makespanMinutes` is the
  longest queue; without one, `sessionFit` says `measured: false` and why.
- `schedule` and `plan` report the queues `distribute` launches: each step
  (and each remote `plan` option) adds `queues` (`{account, slot, units,
  sessions, minutes}`, units by index) and `queueMakespanMinutes`, from the
  same place order and session cut. To agree with it, both now continue a
  session only inside 80% of its limit (they filled the whole limit before)
  and try slots in the launch's order, slot 1 of every account before any
  slot 2. The schema 1 `schedule` golden gains only the two keys.
- The consent token of a queued campaign binds its placement, and `submit`
  refuses `PLACEMENT_NOT_CONSENTED` when the slots granted at launch differ
  from the ones `distribute` showed, before anything is sent. A campaign
  with no more units than slots reports, mints and records exactly what
  0.39.0 did.

### Fixed

- `distribute` and campaign `submit` no longer place again a unit whose
  share already returned complete (the units `remaining` calls `complete`):
  they report it under `done` and place the rest, so passing a campaign's
  full unit list again launches only what is left instead of re-running
  finished units and leaving others unplaced. A unit whose share was
  submitted and has not returned (the units `remaining` calls `inFlight`)
  is never placed again either and is reported under `inFlight`, so no
  running unit is sent twice. A unit whose result is no longer on disk
  stays placeable. The token binds `done`, `inFlight` and the placement of
  the rest; a launch or a return after `distribute` refuses the stale token
  `PLACEMENT_NOT_CONSENTED`, naming the units left out.
- A forged campaign token is refused before the digest and before any
  backend call again, as in 0.39.0, whatever shape the campaign takes; the
  launch authorization (`gate`) also runs before any backend call. A
  queued campaign's token is now `<campaign>.<placement>`: the campaign
  part is the 0.39.0 token and is checked first, and only the placement
  part is checked after the read-only distribution. A failing backend no
  longer turns a consent refusal into a backend error.
- A campaign share takes the lowest slot no in-flight submission of the
  same entrypoint holds on its worker. A worker running one share in slot 1
  used to get the next share in slot 1 too, in the same ledger lane (and,
  on Kaggle, the `-carry` kernel), so the running share's genuine result
  was folded `fromStaleSubmission` and quarantined when it returned. The
  skill documents how to recover a result 0.39.0 quarantined this way.
- A unit over the session margin is reported as the chained sessions it
  runs (`sessions` lists it once per session, `chained: true`), in
  `distribute`, `submit`, `schedule` and `plan`, instead of as one session.

## 0.39.0

### Added

- `preflight` rehearses a session chain before any remote hour is spent. For a
  job that declares carry paths, or whose unit or whole-session estimate
  exceeds the usable session, a new `deadline-rehearsal` row runs the job's
  smoke (or `--deadline-block run`) twice through the runner's own `invoke()`
  in a scratch directory outside the target: session 1 under a
  `FORGE_SESSION_DEADLINE` that has already arrived, which must exit 0 and
  leave a `partial.json` whose ids are among the `--unit` ids, outside every
  carry path, plus at least one declared carry path; session 2, handed only
  the remaining ids with those paths restored, must finish them. Each
  session is bounded by `--local-timeout`. New flags: `--unit <id>`
  (repeatable) and `--deadline-block smoke|run`.
- A Colab continuation resumes from its earlier session's checkpoints
  instead of starting fresh (`carry: uploaded`). A backend that cannot mount
  an earlier output but uploads files into a session declares the optional
  `Adapter.CARRY_UPLOAD`; `submit` hands it the local directory `fetch` left,
  and the Colab adapter uploads the job's declared carry paths (both
  layouts, nothing else) to `<root>/<session>.carry/<k>/` before the launch,
  then gives the runner that `mount`. The ledger records only
  `submissionId` and `ref`.
- `submit` of a job that declares carry paths without `--unit` is still sent,
  but reports `carry: no-share` and a `carryWarning`: no share is recorded,
  so `remaining` would never list the units of a run cut at its limit.
- `remote-parallelism plan --resumable --checkpoint-minutes <minutes>` costs a
  unit over the session margin as a chain of sessions on one account, each
  paying the setup again, instead of dropping the candidate as `split-first`;
  the option reports `resumable`, `checkpointMinutes` and `sessionsPerUnit`.

- `remote_cli generate-jobs` now expresses what a real campaign's jobs
  need, so none has to be regenerated one by one with `generate-job`. A
  remote `__steps__` entry may declare its own `smoke` (`module`,
  `function`, `kwargs`, `requiredEvidence`) and the `carry` paths it needs
  beyond its `produces`. On the command line, `--smoke-kwargs-for <step>
  '<json>'` wins over the step's kwargs and over `--smoke-kwargs`,
  `--carry-path-for <step> <path>` adds a carry path, `--input-dataset
  <owner/slug>` declares a public input on every job whose service attaches
  inputs and `--input-dataset-for <step> <owner/slug>` on one job (no
  `datasetChecks` unless `--dataset` is also given). `--only <step>` and
  `--skip <step>` choose the steps, so a finished job is left alone; what
  they leave out is listed under `skipped` with its reason. A step name that
  is not a remote step refuses `STEP_UNKNOWN`, and `--only`/`--skip` naming
  the same step, a per-step value for a step left out, or a selection that
  leaves nothing refuses `STEP_SELECTION_CONFLICT`, both before anything is
  written; a malformed `smoke` or `carry` declaration refuses its own job
  `STEP_DECLARATION_MALFORMED`. Every job is byte-identical to what
  `generate-job` writes with the equivalent flags, and a call without the
  new options writes what 0.38.0 wrote.

### Changed

- `schedule` and `plan` spend each account's weekly quota (`quotaHours`) as
  they place units: a session that would overrun it waits for the next
  reset, another account with quota left takes the unit when that is
  sooner, and a chained unit waits on its own account. The wait is in the
  makespan; `quotaWeeks` and the per-account `quotaWeeks` and
  `quotaWaitMinutes` (`quotaWaitSeconds` in `plan`) report it. A `plan`
  option over its quota is now eligible with the wait included (it was
  `over-quota`). The schema 1 `schedule` golden gains only these keys.
- `session-fit` no longer passes a unit that spans sessions merely because
  the job declares carry paths: it fails when the deadline rehearsal failed
  (no `partial.json`, among others) and warns when it was skipped.
- The session-chain rule is stated once, naming no service, in
  `remote-execution` ("The session-chain rule"), `remote-parallelism`, both
  implementation skills and the four walk/build agents: estimate against the
  80% session margin, checkpoint every epoch or trial into a declared carry
  path, stop at `FORGE_SESSION_DEADLINE` with `partial.json`
  (`{"remaining": [<unit ids>]}`, strings equal to the `FORGE_RUN_UNITS` it
  was sent, written whatever `FORGE_RUN_MODE` says, since that is set only for
  a smoke), send a chain with `submit --unit`, rehearse the deadline before the
  first remote rehearsal, and count quota weeks. The agents' old line saying
  one service carries nothing automatically is gone.

### Fixed

- A continuation now resumes from the checkpoints its earlier session
  wrote under the runner's clone. Targets bind their root to
  `FORGE_CLONE_ROOT` and write `clone/<product>/<path>`, but the runner's
  carry restore copied only `<path>` from the mounted earlier output into
  the working directory, a tree the target never reads, so a continuation
  started from scratch even with a `partial.json`. `restore_carry()` now
  restores each declared carry path in both layouts it can sit in, each to
  where it was written: `clone/<product>/<path>` under the clone root and
  `<path>` in the working directory, the layout older jobs use and still
  get. Nothing is moved between layouts, the mount is only read, and a job
  without carry paths generates the same `run-config.json` bytes as before.
- `restore_carry()` never follows a symbolic link in the mount: a declared
  path that is one (or sits under one) is skipped with a `[carry]` line, and
  a link inside a carried tree is not copied, so a mount can no longer pull
  a file from outside it into the session. Every file is written only where
  its resolved destination stays inside the working directory, so a link
  already in the clone can no longer carry a write out of it.
- The Colab carry upload skips a declared path with no parts (`.`, `./`),
  as the runner does, so a hand-edited `run-config.json` can no longer
  upload the whole fetched output.
- `session-fit` no longer reports a deadline rehearsal that ran without
  ever stopping early (every unit finished before the deadline) as
  skipped; it quotes that row's evidence.
- `remaining` no longer counts the units of a returned result as complete
  when its recorded `artifactPath` is gone from disk: they are `unknown`,
  stay in `remaining`, and `refetch` names the exact `fetch` command per
  submission; such a result is never continuation evidence. A present
  result is read exactly as before.

## 0.38.0

### Added

- An experiments tutor in the dashboard's *Experimentos* tab, the new
  read-only `experiments-tutor` skill and agent (`Read`, `Glob`, `Grep` only,
  projected to every harness). Pick a decision area — network architecture,
  hyperparameters and their search, ablation studies, statistical
  significance tests, the toy set's purpose, training strategies, upper
  bounds (*techos*: oracle and reference results), the methods compared and
  their implementation, validation and leakage, compute budget,
  reproducibility — and a mode; each turn reads the
  protocol, the approvals, the target's `src/` and the results, asks one
  question, rates the design 0–4 with quoted evidence, lists the paths read
  and the risks, and says "nothing measured yet" rather than supply a number.
  A change of decision comes back as a draft that **Deliberar este cambio**
  types into the CLI assistant as `/experimental-deliberation …`, without
  pressing Enter. Routes `GET|DELETE /api/terminal/tutor/experiments/thread`
  and `POST /api/terminal/tutor/experiments/turn`, behind the terminal's
  cookie and same-origin guards; the thread lives in
  `.papersmith/experiments-tutor/`. The turn's digest of the experiments is
  size-capped and never carries a credential store, `.papersmith/team.json`,
  a `.remote-execution/` file or a token, nor a path that is a link or leaves
  the workspace; the headless `claude -p` run also carries those places, the
  workspace's declared credential store and inbox, and `~/.ssh`, `~/.kaggle`
  and `~/.config` as `Read(...)` deny rules (`--disallowedTools`), so the CLI
  refuses the read even if the model attempts it. A drafted change typed into
  the CLI assistant is one line with every control character removed.
- New workspaces ignore `.papersmith/math-tutor/` and
  `.papersmith/experiments-tutor/` (the tutors' threads and the reader's
  hand-written pages), and so does this repository.

- Compute placement by measurement. `remote-parallelism plan --timing
  <Name>/Results/timing.json [--account ...] [--candidate ...] [--record
  <Name>]` compares every measured way to run a proof of concept or a full
  experiment: local CPU with N processes, a local accelerator, each account's
  machine (a CPU-only session included), and a split over several paid owners
  that clears `assess`'s thresholds. It packs the stage's fold x seed units onto
  each option's slots with its own setup, session limits and quota and
  recommends the smallest makespan upper bound, then the fewest accelerator
  hours, then the CPU, then local, so a GPU wins only when it was measured
  faster. An accelerator is recommended only when it beat a measured CPU
  option on makespan, and `reason` names that CPU; with no CPU measured, or
  every measured CPU faster (one over the local limit included), the stage
  reads `status: needs-measurement`, recommends nothing, shows the leader as
  `provisional` and lists the CPU candidates to measure first under
  `measureFirst` with the probe command for each. Every other option is listed with why it lost; every candidate the
  record lacks is listed as `unmeasured` with the probe or rehearsal that would
  measure it, never extrapolated from another host. When waiting on data takes
  more than 40% of an epoch, `representationAdvice` recommends a cached form
  (float32 tensors, a `.npy` memmap, precomputed windows) and rewrites
  nothing. Read-only; it never submits.
- `skills/remote-parallelism/scripts/timing_probe.py`, a bounded sweep run by
  the target's own interpreter against its epoch function: one epoch per
  candidate and setting (batch size, loader workers, pin memory, prefetch,
  threads, dtype, raw or cached data), `local-cpu-<N>` timed as N concurrent
  processes, each epoch split into load and compute time, each candidate
  capped in time (300 s by default). A candidate of another host than
  `--host` is refused before anything runs or is written, and an epoch below
  the record's resolution is written as 0.0001 s, never 0. It writes only
  `Results/timing.json` and never picks a device: `device_from_plan` reads the plan's measured
  recommendation and refuses without one.
- Timing records schema 2: a `candidate` per measurement, its settings,
  `loadSeconds`/`computeSeconds`, and per-host `cpuCount`, `ramGB`, `mps`,
  `cuda`. `estimate` adds `candidateEstimates`, and `mixed-devices` is keyed
  by candidate, so one host may hold CPU and accelerator rows. Schema 1
  records load as before, with unchanged `estimate`, `assess` and
  `schedule` outputs. `hyperparameter-search plan --timing` reads schema 2 too
  (the probe upgrades a schema 1 record in place), estimating per candidate
  at its fastest setting with `mixed-devices` keyed by candidate; its schema 1
  output is unchanged.
- `remote_cli generate-job --accelerator-kind cpu` writes a CPU-only job
  (`{"kind": "cpu", "architectures": []}`): Colab's `new` gets no `--gpu`,
  Kaggle's metadata carries `enable_gpu: false` and no `machine_shape`. A
  service that declares no CPU-only session refuses it by name. Without the
  flag the generated files are byte-identical.
- The Experimentos tab's run options list one row per candidate, measured or
  not, and the latest recorded `plan`'s pick with its reason.

### Changed

- The math tutor's backend (`tutor.py`) is generalized into tutor profiles
  (thread folder, doctrine, context, turn schema, modes, tools, deny rules,
  lock); the math tutor's routes, prompt, command and thread are unchanged.

- `proposal-implementation`'s twelve `### nextStep: "…"` sections moved,
  verbatim, into `skills/proposal-implementation/references/next-step-<nextStep>.md`,
  and each one left a `Stage reference:` line in `SKILL.md` where it stood.
  `SKILL.md` drops from 308,488 to 258,251 bytes; the largest load for one
  stage, `SKILL.md` plus `next-step-validate.md`, is 268,098 bytes. No rule
  was reworded: put back in place, the references give the old `SKILL.md`
  plus one new `## References` bullet. `implementation-build`,
  `implementation-walk` and `paper-replicator` now read `SKILL.md`, then only
  the reference for the `nextStep` that `probe` reports.
- `math-tutor`, `insumos-observer` and `style-sampler`, the three agents that
  only read and hold no gate, now carry `model: sonnet` and run on it in
  Claude Code. Every other agent still runs on the session's model. The Pi
  agent projection now drops a source's `model:` line. The OpenCode and
  Antigravity projections already wrote no model, so those three harnesses
  run every agent on the session's model.

- `preflight`'s `accelerator` row calls the service's default GPU what it is,
  a default and not a measured choice, and points to `plan`; `session-fit`
  reads the job's own candidate rows of a schema 2 record (`--candidate`, or
  the slowest candidate on the job's kind of machine).
- `proposal-implementation`, `experimental-implementation`, their walk and
  build agents and `remote-parallelism` require the timing probe and `plan`
  before a proof of concept or a full experiment is placed.

## 0.37.0

### Added

- `remote_cli preflight --target <repo> --entrypoint <job>/runner.ipynb
  [--worker <id>]...` checks a generated job locally before its first remote
  rehearsal and never submits. It prints one `{check, status, evidence, fix}`
  row per check (`pin`, `diagrams`, `interpreter`, `code-reachability`,
  `inputs`, `local-rehearsal`, `account` per worker, `accelerator`,
  `session-fit`) and exits non-zero on any `fail`. The local rehearsal
  materializes the job's code with the runner's own functions (from the code
  bundle when there is one, so only `.git/HEAD`) in a scratch directory outside
  the target, runs the smoke through the runner's `invoke()` under the
  target's `.venv` interpreter with the runner's environment and a time budget
  (`--local-timeout`, `--local-smoke-kwargs` for a cheaper local scale), and
  judges the `shard.json` it leaves with the same predicate `smoke record`
  uses. Each check comes from a remote round the QMLEEG full experiments spent:
  a diagram validated too late, a driver missing from the interpreter, a
  private repository, an unattached dataset, a smoke that never stamped, a
  stamp that read the commit with git on a bundled worker, an account without
  its own rehearsal, the default accelerator instead of the planned one.
  Options: `--expect-accelerator` (the machine the plan expects),
  `--timing`/`--stage`/`--units` (the session-fit inputs), `--skip-rehearsal`,
  `--keep-rehearsal <new dir outside the target>` (otherwise the scratch is
  removed, passing or failing), `--interpreter` (the rehearsal's interpreter),
  `--repo-credential` (read only through the generator's single read site, as
  `generate-job` does) and `--workspace`, which decides the env interpreter,
  dataset registry, team registry and account store the checks read, so a CLI
  run from another checkout checks the accounts that workspace holds.
- The adapters answer three optional preflight hooks (the ABC keeps six
  operations): `interpreter_check` (Kaggle: the SDK driver's `selftest`;
  Colab: the CLI on `PATH`), `account_check` (Kaggle: the accounts CLI's
  `validate --account <username> --json`, new, which re-checks one stored
  account and writes nothing; Colab: the owner's CLI token file exists) and
  `accelerator_request` (the machine each push requests). `validate --json`
  without `--account` refuses `JSON_NEEDS_ACCOUNT`.
- The scaffold's `remote_stamp.py` reads the commit from `FORGE_CLONE_COMMIT`
  when `git rev-parse HEAD` fails, and ships `@stamped`, a smoke template that
  writes `shard.json` from whatever the smoke returns.
- The remote-execution skill gains **Before the first rehearsal**, the
  preflight and each lesson as a rule; the walk and build agents and both
  implementation skills run `preflight` before a rehearsal is run or offered.
- `generate-job --dataset <slug>` (repeatable) declares a workspace dataset as
  the job's input from `datasets/registry.json`: the published remote when it
  is public, else the public dataset page its source names, recorded beside
  the official preparation's sha256 values as `datasetChecks`, which the
  runner exports as `FORGE_DATASET_CHECKS`. It uploads nothing: an
  unpublished, private, unprepared or unlicensed dataset refuses
  (`DATASET_NOT_PUBLISHED`, `DATASET_NOT_PUBLIC`, `DATASET_NOT_PREPARED`,
  `DATASET_LICENSE_NOT_ALLOWED`) naming the `/datasets` verb that fixes it,
  and one served by a host the service does not attach from refuses
  `DATASET_HOST_NOT_ATTACHABLE` (the adapter's optional `INPUT_DATASETS_HOST`);
  an unknown slug refuses `DATASET_UNKNOWN`, a workspace without the datasets
  skill `DATASETS_SKILL_MISSING`. `generate-job --workspace` chooses whose
  registry `--dataset` reads, and alone refuses `WORKSPACE_WITHOUT_DATASET`.
- `remote_cli generate-jobs --target <repo> --product <Name>
  [--from-schedule <schedule output>] [--dataset <slug>]...` generates every
  remote step's job folder in one call from the product's `__steps__`: the
  step's service (or the one a `schedule` output chose), its notebook or
  callable, the clone paths the generator's own walk computes, a code bundle
  when the pin is not anonymously reachable and the service carries bundles,
  the target's pinned requirements minus the adapter's optional
  `PROVIDED_REQUIREMENTS`, carry paths from the step's non-notebook
  `produces`, and the `--dataset` inputs. It prints one row per job and the
  single `preflight` command over all of them; `preflight --entrypoint` is now
  repeatable (one entrypoint: the report is unchanged). It also takes
  `--smoke-module`/`--smoke-function`/`--smoke-kwargs`/`--smoke-required-evidence`
  and `--accept-unresolved`/`--accept-unresolved-reads`/`--accept-produced-reads`
  (applied to every job), `--regenerate`, `--repo-url`/`--repo-ref`/
  `--repo-credential` and `--workspace`, and refuses `STEPS_UNREADABLE`,
  `SCHEDULE_UNREADABLE` and `SCHEDULE_IS_A_PLAN`.

### Fixed

- The dashboard UI build moves to Vite 6.4.5 (and undici 8.12.3) in
  `ui/package-lock.json`, closing two high-severity `npm audit` advisories in
  Vite's dev server (GHSA-9jrq-w75r-8gcw, GHSA-rq7h-c2jc-7f22) and its
  `launch-editor` dependency.
- A callable job's runner now exports `FORGE_CLONE_ROOT` and
  `FORGE_CLONE_COMMIT` as a notebook job's does, so a callable smoke on a
  code-bundle worker reads its commit.
- The Kaggle driver's "kagglesdk is not importable" refusal names the
  workspace env interpreter instead of suggesting `pip install --user` into
  whichever interpreter ran it.

## 0.36.0

### Added

- Historia con IA shows a decision graph. Each phase is split into rounds: an
  operator turn (the phase command or a follow-up) and what answered it, or a
  persisted decision (a deliberation edit, a transition, a fact, a remote
  submission) when no chat round holds it. Every round is classified as
  success (the operator approved it, or it closed a passed phase), rework (an
  error or declined fact, a relaunched command or submission, or a next turn
  asking to correct it), iteration or pending (the open end of a phase that
  has not passed). A strip above the diagram totals them and links the rounds
  still to be decided; each phase box shows its counts; the selected phase
  draws its rounds as a chain with a loop over every rework, and clicking a
  round shows the operator turn against the reply and highlights its events.
  The timeline shows only the main interactions (operator turns, the replies
  that answer them, errors) unless asked for everything. `/api/ai-history`
  adds `rounds`, `total_rounds` and `decision_summary` per phase and
  `decision_summary` and `pending` to the view.
- The `paper-reviewer` agent reviews the compiled paper (`paper-writing`,
  stretch verify) and, in an advisory proposal mode, a proposal revision
  before acceptance: it fills the NeurIPS 2026 main-track review form and
  grounds pertinence, novelty and coherence in quoted evidence from the paper,
  proposal, results and SOTA pool.

### Fixed

- Historia con IA no longer counts harness-injected user turns (background
  task notifications, command caveats, persisted output) as operator
  iterations.

## 0.35.0

### Added

- A remote job can declare the public datasets it reads:
  `generate-job --input-dataset <owner>/<slug>` (repeatable) records
  `inputDatasets` in `run-config.json`; a malformed or repeated ref refuses at
  generation and on every read, so a hand-edited one refuses at `submit`
  before anything is sent. A pushed Kaggle kernel is non-interactive and
  cannot attach a dataset at run time (`New Datasets cannot be attached in
  non-interactive sessions`), so the Kaggle adapter now names the declared
  datasets in the pushed `kernel-metadata.json`'s `dataset_sources`, which the
  driver maps onto the save-kernel request's `dataset_data_sources`. The
  capability is the optional `Adapter.INPUT_DATASETS_ROOT` (the ABC keeps six
  operations): `submit` hands that root to the job as `inputRoot` and reports
  `inputs: attached`; a service without it (Colab) reports `inputs:
  unsupported`. Before the entrypoint, the runner searches the input root for
  each ref's slug and exports `FORGE_INPUT_DATASETS`, a JSON object mapping
  each ref to its mounted directory, or to `null` when it was not attached, so
  the target downloads it instead. A job declaring no inputs is byte-identical
  to before.

## 0.34.0

### Added

- An experiment diagram can be validated from the conversation with an agent,
  not only with the dashboard's "Validar diagrama":
  `diagram_cli.py validate --target <repo> --name <Name> --kind poc|experiments
  --png-sha256 <hex> --operator-statement "<the operator's words>"` writes the
  same `<Name>/diagrams/<kind>.validated.json` the button writes, plus
  `"via": "chat"` and the operator's statement verbatim, so `submit`'s
  `DIAGRAM_NOT_VALIDATED` check reads it unchanged. The hash (full, or a prefix
  of at least 12 hex characters) must match the current PNG; a mismatch, an
  invalid hash, an empty statement, a missing PNG or spec, an absent approval
  marker or a `diagrams/` folder leaving the product refuses
  (`PNG_HASH_MISMATCH`, `PNG_HASH_INVALID`, `STATEMENT_EMPTY`, `DIAGRAM_ABSENT`,
  `SPEC_ABSENT`, `APPROVAL_ABSENT`, `DIAGRAMS_OUTSIDE_PRODUCT`) and writes
  nothing. An agent runs it only after the operator explicitly approves that
  diagram in the current conversation, never on its own initiative. `render`
  still drops the record, whichever way it was validated.
- `diagram_cli.py status` reports each validated diagram's `provenance`
  (`via` `chat` or `dashboard`, the time, the statement), and the Experimentos
  panel says "validado por chat" or "validado en el tablero" beside it. The
  dashboard's record keeps its shape.

## 0.33.0

### Added

- A job can carry a private repository's pinned code instead of cloning it:
  `generate-job --code-bundle` archives the declared clone paths (and the
  run/smoke notebook) at the pinned commit with `git archive`, never the
  working tree, writes `code-bundle.tar.gz` beside `run-config.json` and
  records `codeBundle {file, format, sha256, bytes}`. Only a service whose
  adapter declares the optional capability `CODE_BUNDLE_MAX_BYTES` accepts
  it; the Kaggle adapter does (786,432 compressed bytes, a conservative bound
  because the service documents no notebook source limit) and pushes the
  bytes inside the private notebook. The remote is never probed and no
  credential is read; every local pin condition still applies. `submit` and
  the runner both verify the sha256, and the runner unpacks instead of
  cloning, refusing absolute, `..`, `.git`, link and out-of-clone-path
  entries, then writes `.git/HEAD` with the pinned commit so a notebook's
  repository-root cell resolves the bundled clone as it does a cloned one.
  `submit` also rebuilds the bundle from the pin and compares its files. New
  refusal codes: `CODE_BUNDLE_NOT_CARRIED`, `CODE_BUNDLE_TOO_LARGE`,
  `CODE_BUNDLE_UNSAFE_ENTRY`, `CODE_BUNDLE_MISMATCH`,
  `CODE_BUNDLE_WITH_REPO_CREDENTIAL` (`--code-bundle` with `--repo-credential`). Without the flag a job
  is generated, pushed and run exactly as before.

## 0.32.0

### Added

- A continuation now carries the previous session's output automatically. A
  job declares the paths a continuation needs with `generate-job
  --carry-path <path>` (repeatable, relative to the product folder, e.g.
  `Results/checkpoints`, `hpo/studies`), recorded as `carryPaths`. When a
  campaign `submit` sends units an earlier submission left remaining (its
  `partial.json` lists them, or `fetch` kept its partial output), the
  continuation goes to the account that produced them and, on Kaggle, the
  earlier kernel is added to the pushed metadata's `kernel_sources`, with no
  hand-written entry. The runner copies the declared paths from the mounted
  output into its working directory before the entrypoint runs and exports
  `FORGE_CARRY_IN`; a missing mount or path is logged and the unit starts
  fresh. The `submitted` event records `carriedFrom`, and each submission in
  `submit`'s output reports `carry` (`attached`, `unsupported`, `fresh`). A
  job that declares no carry paths behaves exactly as before.
- No push replaces an output a continuation still reads. Every job of a job
  declaring carry paths (each campaign share, a single send, a rehearsal)
  is handed the refs pending continuations read from, and Kaggle pushes to
  the first alternate kernel not among them (`<slug>-carry`,
  `<slug>-carry-2`, ...) instead: a fresh share never overwrites the kernel
  another share of its campaign mounts, two continuations never push each
  other's source, a later campaign of fresh units leaves pending sources
  intact, and a kernel never names itself as its own source. `--carry-path
  .` is refused.
- No push replaces a kernel that is still running. The refs of submissions
  of the same entrypoint that are submitted but not yet settled are
  protected too, for every job folder, including one that declares no carry
  paths: a second campaign started while the first runs pushes to
  `<slug>-carry` (or the next free alternate) instead of a new version of
  the running kernel. This changes such a job only when something is in
  flight, and then only by the `carryProtected` key in its run config; with
  nothing in flight it is byte-identical to before.
- `distribute` and `submit` place a continuation unit on the worker that
  produced its checkpoint when that worker is in the pool (it waits
  `unplaced` when that worker is full). One whose worker is not in the pool
  refuses `CARRY_WORKER_MISMATCH`, naming the worker; `submit --no-carry`
  starts such units fresh instead.
- On Colab, which has no kernel inputs, nothing is carried automatically and
  `submit` reports `carry: unsupported` for the continuation.

## 0.31.0

### Added

- Parallel campaigns over several accounts. A campaign `submit` now sends one
  job per concurrent slot a worker was granted (a Kaggle account runs two at
  once), each with its round-robin share of the units, its own submission id
  and its own ledger lane; on Kaggle, slot 2 and later get their own kernel
  (`-slot-<n>`). A worker granted one slot submits exactly as before. If the
  backend answers two slots of one campaign with the same submission id,
  `submit` refuses `DUPLICATE_SUBMISSION_ID` before recording the repeat.
- A campaign `submit` refuses `CAMPAIGN_WORKERS_NOT_READY`, and `gate --unit`
  refuses `NOT_READY`, unless every worker the campaign will use has its own
  passing rehearsal at the current pin. The refusal names the workers that
  still need one: rehearse on each of them first.
- `walk` and `launch-plan` report `concurrentLaunches`: every remote step whose
  inputs are already produced is `launchable`, so steps placed on different
  services (for example one arm on Colab, another on Kaggle) can be launched
  at the same time, each through its own `propose`/`offer`/`gate`. Steps that
  read another step's product are listed as `waiting`, with what they wait on.
  With a single launchable step the output is unchanged.
- `remote-parallelism assess` takes each account's own limits with `--account
  <owner>:<service>:<sessions>:<session_hours>:<quota_hours>[:<tier>]`
  (repeatable) or `--accounts-file <json>`, instead of one set of values for all
  accounts. An account with an `unknown` quota is reported, not checked. The
  uniform flags print exactly what they printed before.
- New read-only `remote-parallelism schedule` verb: given the project's remote
  steps (`--plan plan.json`), it puts each step on one service and its units on
  that service's accounts so the project ends as early as possible, respects
  step dependencies and the doctrine (one service per campaign, split along
  seeds/folds/subjects, never by arm), and reports the makespan against the
  serial one and the quota used per account. It never launches anything.
- The Experimentos panel shows remote runs per worker for each product: worker,
  service (from the worker id: `colab` or `colab:<owner>` is Colab, a bare
  username is Kaggle), each lane (entrypoint and slot) with its state, units
  when the ledger records them (otherwise the granted capacity), submission id
  and last update. Slots of one worker are grouped under it; at most 24 workers
  and 20 lanes per worker are listed. The existing "Últimas ejecuciones" list is
  unchanged.
- Each remote backend now declares how long one of its sessions may run
  continuously (Kaggle GPU: 12 hours; Colab Pro: 24 hours), so you no longer
  have to type the limit yourself. `submit` writes it into the job folder.
- The runner passes `FORGE_SESSION_DEADLINE` (epoch seconds: session start plus
  the limit, minus a safety margin) to your code. Read it, save a checkpoint,
  and stop starting new folds, seeds or trials before it, so the session ends
  as a normal completion and its output is kept.
- Colab keeps its list of written files up to date while the run is going, so
  you can `fetch` in the middle of a long run. If the session is later killed
  or reclaimed, what survives is what an earlier fetch already brought back.
- `submit` records which units each campaign submission carries
  (`submitted.units`). The new read-only `remaining` verb lists which declared
  units have no complete result yet, so the next campaign sends only those.
- A campaign `submit` refuses `LEDGER_EVENT_TOO_LARGE`, before sending
  anything, when a slot's units would not fit in one ledger line.
- `remote-parallelism schedule` and `assess` check that each unit fits one
  session with a margin: a unit whose duration plus setup is over 80% of the
  account's session limit is refused (`unit-over-session-margin`, or
  `split-first` in `assess`). Split it along seeds, folds or subjects, or
  declare the step `resumable` with a `checkpointMinutes` interval; a resumable
  unit is then planned over chained sessions on the same account, paying the
  setup in each one.
- The walk and build agents, and the `proposal-implementation` and
  `experimental-implementation` skills, now state the rule: every remote unit
  fits one session or checkpoints and resumes; after a cut session, `fetch`,
  then `remaining`, and resend only what is left. On Kaggle a checkpoint can be
  carried to the next session as the previous kernel's output
  (`kernel_sources`, read at `/kaggle/input/notebooks/<owner>/<slug>/`);
  papersmith does not attach it automatically yet. On Colab, upload it.

### Changed

- A job is identified by its service and its name. Two job folders with the
  same name under different services no longer shadow each other in the job
  lookup, the readiness map or the flow. When a name is ambiguous, `gate` and
  `launch-plan` refuse `JOB_SERVICE_AMBIGUOUS`: pass `--service <service>`,
  the service the step declares.

### Fixed

- `fetch` no longer records a failed, timed-out or reclaimed run as
  `returned`. It records it as `errored`, with `runState` (`failed` or
  `unknown`) and `artifactPath`, and keeps whatever came back under
  `.remote-execution/partial/` instead of a results tree, so the partial
  result can still be read and later fetches are not blocked. On Kaggle, only a
  `COMPLETE` kernel counts as a complete result.
- Readiness is per worker. `readiness` used to read only the latest rehearsal
  of a job, whatever account ran it, so rehearsing a second account made the
  first one not ready: two accounts could never be ready at the same time.
  Each worker is now judged by its own latest rehearsal.
- The implementation `probe` now reads each job folder's own readiness, so a
  job whose rehearsal passed is reported as `launch`. Before, it was never
  reported as `launch` and kept asking for a rehearsal that was already done.

- The experiments panel now shows figures and tables kept in one folder per
  experiment: a file in a `figures` or `tables` folder at any depth under
  `Results/` (for example `Results/e1/figures/`), and `Results/<experiment>/summary.json`.
  Only `Results/figures/`, `Results/tables/` and `Results/summary.json` were read
  before, so a product with `Results/e1/`, `Results/e2/` ... showed none of them.
- Run records the panel never shows (for example `Results/<experiment>/runs/*.json`)
  no longer use up the 200-file limit per product, which used to stop the scan
  before a campaign's figures were reached. The walk itself is bounded separately
  and warns when it stops.

## 0.30.3

### Changed

- The Smith Doctor tab no longer waits on serial probes. The wiring check
  runs the skills' front-door `--help` probes concurrently, keeping their
  order; an expired report is served while one background rebuild replaces
  it (re-measuring still rebuilds in line); and `smith ui` prepares the
  report at startup, so the first visit is immediate.

## 0.30.2

### Changed

- The Historia con IA and Experimentos tabs no longer block on load.
  Historia con IA reads each chat session incrementally: a visit parses only
  the lines appended since the last one and skips lines that hold no turn
  before parsing them (0.37 s to 0.01 s per visit on a workspace with a
  39 MB session). Experimentos serves its interpreter and CLI probes from
  cache past their 5-minute TTL while one background run refreshes them,
  instead of waiting ~3.5 s for four serial probes, and `smith ui` fills both
  caches in the background at start.

## 0.30.1

### Changed

- The Historia con IA phase detail lists the phase's artifacts (its evidence
  files, newest first, with type, size and date) and every interaction that
  names a workspace file shows its path. Each path is a link that opens the
  file in a window over the dashboard, in the dashboard's own style: Markdown,
  JSON and LaTeX rendered as in the Artefactos viewer (with a source toggle),
  PDFs and images embedded, HTML and code as their source. The window can
  hand the file to the Artefactos tab or a new tab and closes with Esc. Paths
  outside the workspace are never linked.

## 0.30.0

### Added

- The command center has a **Historia con IA** tab, before Telemetría y
  Costos. Its diagram draws every phase followed by its gate: red when the
  phase has not run, orange when it shows errors, rework (more than one
  proposal revision or deliberation edit) or iterations with the operator,
  green when it passed directly. Clicking a phase shows its summarised
  history: decisions, revisions and the chat turns of the workspace's
  Claude Code, Pi and OpenCode sessions, attributed to the phase whose
  command opened them. Antigravity keeps no readable chat history and is
  reported as such. `GET /api/ai-history` serves it read-only; an agent
  running outside WSL is pointed to with `PAPERSMITH_CLAUDE_CODE_SESSIONS`,
  `PAPERSMITH_PI_SESSIONS` or `PAPERSMITH_OPENCODE_SESSIONS`.

## 0.29.0

### Added

- `datasets prepare --seeds <n> <n> ...` writes one subject-wise split per
  seed under `repetitions` in `splits.json`, for repeated cross-validation,
  and lists every repetition's folds in `PREPARATION.md`. Each repetition
  takes the subjects largest first in size strata of `--folds` subjects that
  its seed shuffles, so folds stay balanced and every seed gives its own split.
  The first repetition is also the top-level `assignment`, so readers of a
  single split keep working. Two seeds that give the same split are refused
  `identical-repetitions`; `--seed` and `--seeds` together, or a repeated
  seed, are refused `bad-argument`.

### Fixed

- `datasets prepare --seed` now warns `inert-seed` when every subject has a
  different size. Its split sorts subjects by size after the seeded shuffle,
  so the seed only breaks ties between equal-sized subjects: on such a
  dataset every seed gives the same split, and a protocol that repeats its
  cross-validation over several seeds would have repeated one split. The
  split itself is unchanged, so existing preparations reproduce.

## 0.28.1

### Fixed

- A ladder item `@step <step>` whose step runs remotely (declared
  `placement: "remote"` with a `job`, or named after a job folder) is now
  measured from the main remote-execution ledger: `position` ticks it once a
  `fetch` has returned a current result for that job, at the job's current pin
  as recorded by the runner's own `bootstrap.json`. A pending or errored
  submission, a smoke-only record or a result from an older pin leaves it
  unmeasured, with the reason. Local `@step` items are unchanged.

## 0.28.0

### Added

- `launch-plan`, a read-only implementation command that lists what a job
  still needs before launch (`propose`, `offer`, `gate`, `submit`), the
  refusal each act would raise now, and the exact next command. It reuses the
  acts' own checks and writes nothing.
- `verify` reports `launchLadder` when the AGREED ladder is missing a
  `@rehearsal <job>` item for a remote step or has ticked items no
  measurement backs, so both surface before `generate-job` instead of at the
  gate.
- New targets are scaffolded with `src/<Package>/remote_stamp.py`, which
  writes the `shard.json` evidence stamp under the remote runner (commit,
  source digest, device), and `tests/test_remote_readiness.py`, which checks
  the stamp and guards the forward against mixing devices. Existing targets
  get both with one more `materialize --stage scaffold`.

### Changed

- `generate-job` clones the run notebook on its own when no declared clone
  path covers it, so a change to an unrelated notebook no longer stales the
  pin. Declaring the whole notebooks folder still works and still pins every
  notebook in it.
- `position --reconcile` inserts a missing `@rehearsal <job>` item right
  before the step that runs that job remotely, instead of appending it.

### Fixed

- The `generate-job` import and read scanner recognizes the kit's own
  notebook bootstrap cell and its `ROOT / "src"` path insert, which no longer
  require `--accept-unresolved` or `--accept-unresolved-reads`.
- The walk agents and the remote-execution doctrine say to fetch a Colab run
  as soon as `poll` reports it complete, because the service reclaims the
  idle session and its results with it.

## 0.27.0

### Fixed

- `fetch` asked while a remote run is still going no longer leaves an empty
  `.partial/` folder that refused every later fetch of the same submission. A
  partial that holds any bytes keeps the existing refusal.
- Notebooks fetched from Colab come back as JSON. google-colab-cli 0.6.0
  writes a downloaded notebook as a Python dict repr; the adapter now restores
  it, through `ast.literal_eval`, so the remote bytes are never executed.
- `smoke record --from-artifact` accepts the fetched rehearsal folder and reads
  the `shard.json` inside it. When the stamp is missing, the refusal says the
  smoke must write it into its working directory.

### Added

- `generate-job` reports a `warnings` entry when a smoke block declares no
  `--smoke-required-evidence`, since such a rehearsal passes on any stamp.

## 0.26.1

### Fixed

- The Experimentos tab opens with an "Antes de lanzar" notice listing every
  experiment diagram still awaiting validation, each linked to its product, so
  the diagrams no longer sit below eight setup sections.
- A dashboard server started before `smith upgrade` keeps the old release's
  code in memory while serving the new panel, so diagram buttons went missing
  and "Validar diagrama" reached no route. `/api/experiments` now reports the
  release the server started with and the workspace's current one, and the
  panel asks for a restart when they differ.
- The dashboard's page and scripts are served with `Cache-Control: no-cache`,
  so a reload after an upgrade revalidates them instead of running a cached
  panel.

## 0.26.0

### Added

- **`smith doctor` and the Smith Doctor tab.** `smith doctor [<dir>] [--json]`
  prints one table of project health rows (`ok`, `absent`, `warn`, `fail`):
  framework versions and drift, the workspace interpreter's packages, external
  tools (TeX, rasterizers, git, node, micromamba; found on `PATH` or in the
  known TeX directories, so macOS, Linux and WSL behave alike), skills,
  agents and the dashboard's phases. It exits `4` when a row fails. The
  dashboard shows the same rows in a new **Smith Doctor** tab after
  Telemetría y Costos (`GET /api/doctor`, cached 30 s; "Volver a revisar"
  re-measures).
- **`experiment-diagrams`, a skill that draws the proof of concept and the
  full experiments.** `derive --target <repo> --name <Name> --kind
  poc|experiments` drafts a diagram spec from the product's approval
  (`AGREED.md` or `Experimental_AGREED.md`, refused `APPROVAL_ABSENT` without
  it) and the revision it names; `render --spec <path>` validates it
  (`SPEC_INVALID` naming the field), writes `diagrams/<kind>.tex` from
  papersmith's own TikZ library, compiles it with shell escape disabled and
  rasterizes it to PNG (`TEX_TOOLCHAIN_ABSENT` / `RASTER_TOOLCHAIN_ABSENT`
  when the tools are missing, the `.tex` kept); `status` reports what exists.
  The design discipline (one claim, one spine, one focal zone, a shape per
  role, two connector prominences, grayscale-safe palette) restates the ideas
  of Sivia (github.com/exsinger-hub/Sivia) in the skill's own words. The two
  implementation skills call it once each approval is settled.

- **Colab jobs ask for a GPU by default.** The Colab adapter now registers
  a default accelerator (`cuda`, `sm_75`), as the Kaggle adapter already did,
  so `generate-job --service colab` with no `--accelerator-*` flags writes the
  `accelerator` block and `submit` requests `--gpu T4`. A runtime that arrives
  without CUDA is refused at the worker's bootstrap gate, so a CPU smoke no
  longer passes as ready. Before, such a job ran on CPU silently. Ask for an
  A100 or H100 with `--accelerator-kind cuda --accelerator-architecture sm_80`
  (or `sm_90`).

### Fixed

- **`generate-job` no longer hangs on a system credential helper.** The
  pin-published probe dropped `HOME` (so `~/.gitconfig`) but still read the
  system git config, and Homebrew's git names `osxkeychain` there. With no
  `HOME`, that helper waited on the macOS keychain until the 240 s budget
  expired, so a published commit was refused as unconfirmable whenever
  `--repo-credential` was given. Every `_run_git` call now resets
  `credential.helper` to empty through `GIT_CONFIG_COUNT`, so only the probe's
  own askpass answers.

- **One TeX and rasterizer search on every platform.** `smith doctor`,
  `experiment-diagrams`, the dashboard's paper compile and its health panel
  now look on `PATH` first and then in the same directories (MacTeX's
  `/Library/TeX/texbin`, Homebrew, `/usr/local/bin` and TeX Live's
  `/usr/local/texlive`, `/opt/texlive` and `~/texlive` trees, newest year
  first). The dashboard no longer compiles only when TeX sits in a macOS
  directory or on `PATH`, and its health panel reports `pdflatex`, `xelatex`,
  `lualatex` and `latexmk`.

- **`smith ui` opens the browser on WSL and headless Linux.** Under WSL the
  dashboard is handed to the Windows browser with `wslview`, then
  `explorer.exe`, before Python's `webbrowser`; on Linux without `DISPLAY` or
  `WAYLAND_DISPLAY` the URL is printed instead of starting a text browser on
  the server's terminal. macOS is unchanged.

- **LF line endings everywhere.** A root `.gitattributes` keeps text files,
  and shell scripts explicitly, at LF in every checkout, so a clone made by
  Windows git into `/mnt/c` still runs `setup-harnesses.sh` under WSL; images,
  fonts, PDF and cmap assets are marked binary. No tracked file changes bytes.

- **Dashboard live updates on a Windows drive under WSL.** When the workspace
  resolves under `/mnt/<letter>/`, the watcher polls (`force_polling`), since
  inotify sees no change made from Windows there. `docs/wsl-dashboard.md` now
  recommends the Linux filesystem, names the Developer Mode requirement for
  symlinks on `/mnt/c` and `localhostForwarding=true`, and lists how
  `smith ui` opens the browser.

## 0.25.0

### Added

- **A `capacity` toy profile in the datasets skill.** `synth --kind eeg
  --profile capacity --rule {monotone,interaction,frequency-two}
  [--d-prime D] --seed K` writes one replicate of fresh training, validation
  and test subjects (60, 10 and 100 by default, 12 epochs each, the
  19-channel montage) as a float32 `.npy` with a JSON sidecar: narrowband
  Theta, Beta and Alpha over an AR(1) background, neighbour mixing, frontal
  blinks and a class effect on the frontal and central channels, under a
  monotone rule graded by d′ (Bayes limit Phi(d′/2)), an interaction rule
  and a frequency-two rule. The generator (`scripts/capacity_toy.py`) is
  stdlib and seeded, so a remote notebook regenerates a replicate instead of
  downloading it. Options the profile cannot honour are refused; a replicate
  already written needs `--force` (`member-exists`).

## 0.24.0

### Changed

- **A run past 20 minutes locally goes to the cloud.** `remote-parallelism
  estimate` now reports `placement` per stage and `placementRules`: a stage
  whose local upper bound exceeds 1200 s is placed on the fastest measured
  cloud host, or on none with a request to time one first. The dashboard's
  run options apply the same limit to both stages (it was 30 minutes, proof of
  concept only) and state the rules above the table; `local_poc_limit_seconds`
  is replaced by `local_limit_seconds` and `poc_budget_seconds`.
- **A proof of concept is sized to 5 hours.** `placement.pocBudget` reads
  `within`, `exceeds` or `unmeasured` on the host the proof of concept is
  placed on, and the dashboard flags `excede 5 h`; the implementation skills,
  the experimental deliberation, the walk and build agents and the paper flow
  say to reduce the design before the pilot instead.

## 0.23.1

### Fixed

- **A successor no longer drops decisions silently.** `CREATE_SUCCESSOR` with
  a single `selectedEntryId` and `resolvedDecisions` for other sections too
  applied only the selected section's decision and published the rest away;
  it now refuses with `DECISIONS_OUTSIDE_SELECTION`, naming the other loci in
  `outsideSelection`, before any preview. Batches that name only other loci
  keep their existing refusals.
- **The forge interpreter no longer needs optuna or matplotlib.**
  `hyperparameter-search`'s `optuna_report.py` runs under the target's venv;
  its imports are now guarded, so the forge gate stops counting them as forge
  requirements (0.23.0 failed `test_the_named_interpreter_carries_every_import_the_forge_requires`).

### Security

- **Command center binds to loopback unless a network bind is asked for**, and
  keeps the Host header check on (#96).
- **Command center escapes scouted candidates and refuses cross-origin
  actions** (#99).
- **remote-execution sends the Kaggle credential only to Kaggle origins.**
- **Setup pins micromamba and verifies its SHA-256 before running it.**
- **Deliberation rejects path traversal** in managed revision names and
  sidecar writes.

## 0.23.0

### Added

- **Hyperparameter search with Optuna, when the deliberation judges it
  worthwhile.** A new `hyperparameter-search` skill validates a plan
  (`<Name>/hpo/plan.json`: one trial budget for every arm, baselines
  included; a seeded sampler; a search nested inside each outer fold's
  training subjects; nothing the experiments test tuned; the importance
  evaluator always named, because Optuna 5 defaults to PED-ANOVA), estimates
  its cost from `Results/timing.json` as an upper bound, and after the search
  ran writes one `Results/hpo/<arm>-fold<k>/summary.json` per study with
  hyperparameter importance, contour and optimization-history figures. It
  never launches a search: remote runs still go through `remote-execution`
  and the operator's launch.
- **The Experimentos tab shows the search.** Best parameters per arm and
  fold, importance bars labelled with their evaluator, and the contour,
  importance and history figures; Phase 5 lists the optional search as
  sub-phase 5.10 (the later sub-phases move to 5.11–5.13).
- The experimental-deliberation and experimental-implementation skills say
  when a search is worth declaring and where its step sits.

## 0.22.1

### Fixed

- **Toy sets for subject-level protocols.** `datasets synth --label-per
  subject` gives every subject one class, balanced across subjects; the
  default `trial` (classes alternating within each subject) is unchanged byte
  for byte. A protocol that decides per subject could not be piloted on the
  old shape, because a subject carrying both classes has no label to score.

## 0.22.0

### Added

- **Processing-time estimates for the proof of concept and the full run.** A
  short timing probe (one epoch of one fold per arm, on the target's own
  interpreter) writes `Results/timing.json` with the device and the scales
  copied from the approved protocol; `remote-parallelism estimate` turns it
  into a range per stage and per host (mean of per-arm means × epochs × folds
  × seeds × arms, plus measured setup, ±20%), and a remote host is estimated
  only from its own measurements, never from local timings. The
  implementation skills and the walk and build agents report the estimate
  before asking for a pilot or a launch.
- **Local environment and run options in the Experimentos tab.** "Entorno
  local" shows the workspace micromamba environment, each implementation
  venv with its Python version, the libraries it declares and which are
  installed or missing, and the device torch sees (one isolated probe per
  interpreter, cached). "Opciones de corrida" lists, for the proof of concept
  and the full experiments, local, Kaggle and Colab with availability, the
  estimate or "sin medir", the reason and a recommendation. Fase 5 gains
  "Estimar tiempo y elegir dónde correr".
- **Google Colab beside Kaggle, under a team model.** Several accounts per
  service, one per person: `smith team add|list|remove` keeps
  `.papersmith/team.json` (owners, their Kaggle username and Colab tier; no
  secrets, git-ignored) and refuses a member without `--attest` or an
  account already owned by someone else. `smith colab login|status` signs
  each owner in with the official `google-colab-cli` (pinned 0.6.0) under a
  private per-owner `HOME`, the only thing that isolates its token; papersmith
  never opens a file inside it. The remote-execution Colab backend exposes one
  worker per owner and refuses a free-tier account as a worker of a split
  campaign, quoting the Colab FAQ, which disallows "using multiple accounts to
  work around access or resource usage restrictions" and distributed workers
  on free runtimes. Kaggle's own terms could not be read, so the same
  one-account-per-person rule applies. `smith init` and `smith upgrade`
  register Google's official Colab MCP server (pinned commit) for every
  harness; it drives a notebook open in the browser, for interactive work.
  `remote-parallelism` now counts distinct owners, excludes free Colab tiers
  from splits and refuses mixing services in one campaign unless the shard
  stamps are declared identical. The Experimentos tab adds Colab rows to the
  services table, a team table and a Colab activation box with
  environment-specific steps.
- **Remote services table in the Experimentos tab.** A short table states, for
  the official MCP server, the official CLI, the token, the worker accounts,
  the remote rehearsals and the weekly GPU quota, whether each is active,
  inactive, not installed or unverified, with the one command that activates
  it run through the CLI assistant. Offline on every poll; the CLI version is
  cached and the quota is read only on `smith mcp kaggle status --verify`.
- **`remote-parallelism` skill.** `assess` decides from measured inputs (unit
  duration, units, accounts, sessions per account, session limit, weekly
  quota, setup cost) whether a proof of concept or a campaign is worth
  spreading over several remote GPU accounts: serial, single-account and
  parallel makespans, speed-up, quota per account and a verdict
  (`parallelize`, `single-account`, `split-first`). `checklist` and
  `stamp-fields` state the reproducibility rules: split only along the
  declared axis and never by arm, seed from the unit id, identical commit,
  environment and accelerator on every account, a per-shard environment
  stamp declared identical across shards, deterministic flags, one rehearsal
  per account. The walk, build, reviewer and replicator agents run it before
  generating jobs for more than one unit; the verdict never authorizes a
  launch.

### Fixed

- **A stopped or expired phase run no longer stays stuck.** The tracker reads
  the server's verdict before its quiet expiry, and a run that was stopped or
  stopped being followed reads verified once its phase passes, instead of
  showing "detenida" for a phase that is already PASS.

## 0.21.1

### Added

- **`datasets synth --profile theta-beta`.** An EEG toy set whose Theta (6 Hz)
  to Beta (20 Hz) power ratio depends on the class, for proofs of concept of
  methods that rest on that biomarker. The default `alpha` profile is
  unchanged byte for byte.

## 0.21.0

### Added

- **Data and comparison-method replication in the paper flow.** Phase 5 gains
  two explicit steps, "Datos: toy set siempre y dataset oficial" (`/datasets`)
  and "Réplica de métodos de comparación" (`paper-replicator`), in the phase
  actions, the dashboard sub-phases (5.6 and 5.7) and the entrypoints' paper
  flow. The Flujo Archify diagram draws a datasets lane (`dataset-scout`,
  `dataset-curator`, the upload-consent gate), the replication row and
  `experiments-reviewer`, and the same pane lists every agent of the project
  (`GET /api/agents`): role, skill, stage, tools, the phase or phases it acts
  in, and the harnesses it is projected to.
- **`paper-replicator` adopts published code first.** It searches for the
  paper's own code and records the search; when code exists it is pinned to a
  commit with its license and audited against the paper (`match`,
  `deviation`, `unspecified`) and run through its own tests plus the
  invariant tests and toy-set smoke run; reimplementation from the paper is
  the fallback.
- **`paper-replicator` agent.** A `proposal-implementation` stretch
  (`fidelity`) that reimplements a referenced method with no public code from
  its ingested Markdown and the cited papers it depends on: plan, analyze,
  code, then invariant tests and a toy-set smoke run before any GPU run, with a
  `REPLICATION.md` table tying every hyperparameter to a section or equation or
  marking it `unspecified`. It runs as a subagent of the active Claude Code,
  OpenCode or Pi session on that session's model: no API key and no external
  LLM service.
- **`datasets` skill with `dataset-scout` and `dataset-curator`.** A stdlib
  CLI (`synth`, `search`, `license`, `qc`, `prepare`, `publish`, `status`)
  over a `datasets/registry.json`: a seeded toy set for every proof of
  concept, search across the remote dataset host's MCP, Hugging Face,
  OpenNeuro and Zenodo (Google Dataset Search only as a manual link), license
  decisions that refuse NC, ND and credentialed sources unless overridden,
  quality reports, one stratified group split shared by the proof of concept
  and the full experiments, and private publishing through the official
  client with an explicit consent per dataset and a separate one before it
  becomes public. The Experimentos tab lists the registered datasets.
- **Kaggle MCP instructions follow the environment.** The activation box and
  `smith mcp kaggle status` detect macOS, Linux, WSL or Windows, the login
  shell (zsh, bash, fish, PowerShell) and the user, and print the export
  command and profile file for that combination instead of fixed text; WSL and
  Windows get a note on where the token lives. The token now lives where
  Kaggle's own client keeps it, `~/.kaggle/access_token`, so one token serves
  the MCP server, the `kaggle` CLI and `kagglesdk`; a token already there is
  reused, a different one is never overwritten without `--replace`, and the
  0.20 location still reads. `smith init` and `smith upgrade` print an offline
  activation line and warn when `npx` is missing for Pi or Antigravity.
- **`smith mcp kaggle activate|status|deactivate`.** Activates the official
  Kaggle MCP server for this user: a hidden prompt (or `--token-stdin`) takes
  a `KGAT_` token, a read-only `get_accelerator_quota` call verifies it
  (`--no-verify` skips the call), and it is stored outside every workspace in
  `$XDG_CONFIG_HOME/papersmith/kaggle-mcp-token` (`0600`). The dashboard's CLI
  assistant passes it as `KAGGLE_API_TOKEN` to the sessions it starts unless
  that variable is already exported; a symlinked or group-readable file is
  never used. The Experimentos tab shows the activation state and has buttons
  that run `smith mcp kaggle activate` and `status --verify` in the CLI
  assistant, which also offers both as quick commands.
- **Kaggle's official MCP server in every workspace.** `smith init` and
  `smith upgrade` register `kaggle` (https://www.kaggle.com/mcp) beside
  `banco-lia`: streamable HTTP in `.mcp.json` and `opencode.json`, the pinned
  `mcp-remote@0.14.3` stdio bridge in `.pi/mcp.json` and
  `.agents/mcp_config.json`. Public tools answer without a token; account
  tools (`save_notebook` with `enableGpu`/`machineShape`, session status,
  outputs, accelerator quota) read a `KGAT_` token from `KAGGLE_API_TOKEN`,
  which no file holds. Other servers in those files are kept.
- **Significance tests chosen by experiment type.** `experimental-deliberation`
  gains a "Choosing the significance test by experiment type" section: a table
  mapping each design (two models on shared folds, three or more variants, one
  fixed test set, an ordered factor, an exponential decay, repeated measures
  per subject) to its recommended test, plus multiple-comparison corrections,
  effect sizes and the optional Bayesian signed-rank with ROPE. Every
  experiment now names its test, correction, effect size and confidence
  interval, and declares convergence curves and a significance table among its
  expected outputs. It also states that a paired Wilcoxon over n = 5 folds
  cannot reach p < 0.05 (smallest two-sided exact p is 0.0625). The
  `experimental-validation` agent suggests a test per experiment type, backed
  by a source it actually searched.
- **`experiments-reviewer` agent.** A read-only review stretch of
  `experimental-implementation`, between instrumentation and the rehearsal:
  code quality, optimisation (batched simulation, exact-gradient simulators,
  data caching, mixed precision), remote GPU use (whether a job that requests
  a GPU actually runs on CUDA, and when CPU is faster), and whether the
  protocol's statistical tests are implemented and fit the design. It returns
  findings and never repairs.
- **Results layout documented.** `experimental-implementation` states where
  measurements land so the dashboard can show them: `Results/history*`,
  `Results/figures/`, `Results/tables/`, `Results/summary.json` and
  `Results/significance*.json`, with the significance record's keys.
- **Experiments tab in the command center.** A new "Experimentos" tab, placed
  before "Secciones del Paper", reads `GET /api/experiments`: proof-of-concept
  products (`AGREED.md`) and full-experiment products
  (`Experimental_AGREED.md`) with convergence charts that are always shown
  (empty state when no history exists), figures, tables, the significance
  table, artifacts pinned in `Results/panel.json`, run status folded from each
  product's remote ledger, and the expected reports the latest experiments
  revision declares. A help box explains how to launch and monitor proof of
  concept and full experiments remotely (papersmith CLI, the service's own CLI
  and its MCP server), GPU use, optimisation, and which significance test to
  report. `/api/artifact` now serves `.svg` as `image/svg+xml` under a
  sandboxing Content-Security-Policy.

## 0.20.0

### Added

- **banco-lia MCP registered for every harness.** `smith init` and
  `smith upgrade` now register the lab's article and project bank as the
  `banco-lia` MCP server for every declared harness (Claude Code, OpenCode, Pi,
  Antigravity), keeping any other server already in those files. `uv` must be
  on `PATH` to start it (see `docs/mcp.md`).
- **TeX / compiled toggle for the dashboard's mathematics.** The "Mapa
  Conceptual & Modelo" tab keeps each formula's LaTeX source beside its KaTeX
  rendering; a button in the concept-map and math panel headers switches the
  whole tab between both views and the browser remembers the choice.
  Concept-map layers, pillars, hypotheses and proof-of-concept text now compile
  `$…$` math, still escaped before insertion.

### Fixed

- **Model-tab contrast in the light theme.** The header banner follows the
  theme, workspace spec colours are lightened or darkened to keep WCAG AA
  contrast, and badges, hypothesis cards and secondary text no longer fall
  below 4.5:1.

## 0.19.5

### Fixed

- **Pi package cache is ignored by Git.** Added `.pi/npm/` to `.gitignore` and
  to `src/papersmith/templates/gitignore.tpl` so dynamic package resolution by
  Pi (such as `npm:pi-web-access` declared in `.pi/settings.json`) does not
  leave untracked files in the repository or in generated workspaces.

## 0.19.4

### Changed

- **The section contracts carry the lab's house style.** Each contract that
  governs prose (`01`–`09`) gains a `## LIA house style` section measured on the
  group's ten Q1 method papers of 2025–2026 (SJR 2025): the paragraph, word and
  line ranges of the section, its citation density, its rhetorical moves and
  the wording the group uses. The methods contract adds the notation rules —
  bold lowercase vectors, bold uppercase matrices and tensors, declared spaces,
  calligraphic sets and losses, upright operators, `^{\top}`, punctuated
  equations followed by a *where* clause — and now numbers every displayed
  equation. The title range moves to 10–13 words, and the methods and results
  contracts add disqualifiers for notation and for unreported significance or
  bold. The Spanish copies shown in the dashboard follow.

## 0.19.3

### Changed

- **The gates moved into "Pipeline y Avance".** The "Compuertas (Gates)" tab
  is gone; its panel now closes the pipeline tab, below the phases it guards,
  and an old `#gates` link opens it there. "Telemetría y Costos" moved to the
  last tab, after "Artefactos".
- **The section drawer reads in Spanish.** "Inspeccionar Reglas & Artefacto"
  in the paper-sections tab shows each section contract translated, plus the
  section title, its status and the contract's terms. The contracts under
  `sections/` stay in English, because the writing engine checks their quotes
  against their own text. A translation is shown only while the workspace's
  contract is byte-identical to the one it was made from; an edited contract
  shows as itself.

### Fixed

- `smith upgrade` again rewrites the `.gitignore` managed block of workspaces
  created before 0.19.0. That release renamed the command in the block's
  opening marker, so upgrade read the old marker as malformed and left the
  file alone, reporting it as drift.

## 0.19.2

### Added

- **Opt-in initialization in an existing directory.** `smith init --import-existing`
  stages the framework before merging it into a nonempty directory and does not
  overwrite existing files: it keeps the directory's `README.md`, merges its
  managed block into an existing `.gitignore`, and refuses any other collision.
  The default still requires an empty destination. See the init section of the
  README for rollback limits.
- **`smith init` defaults to the current directory.** `<dir>` is optional on
  every operating system; `smith init` alone sets up the folder it runs in, and
  a path still installs there.
- **Pi workspaces declare `pi-web-access`.** `init` writes `.pi/settings.json`
  with that package, and `upgrade` adds the file to a workspace that lacks it,
  so Pi installs the web tools its agents use once the project is trusted. An
  existing `.pi/settings.json` is never changed.

### Fixed

- **The dashboard opens a Windows browser from WSL** if Linux has no browser
  handler. `--no-browser` and ordinary Linux/macOS launches are unchanged.
- Pi agent projections map Claude's `WebSearch` and `WebFetch` to the
  `pi-web-access` tools `web_search` and `fetch_content`. Generated agents no
  longer report misleading missing-tool warnings.
- The paper-ingestion audit recognizes all eight current CLI flags.
- WSL environment provisioning includes `python-build`, and packaging checks
  distinguish a runnable build tool from the checkout's `build/` directory.

## 0.19.1

### Changed

- **Phases run in the herdr session by default.** "Ejecutar" on a phase card
  now types its slash command into the command center's herdr session when
  herdr is installed, as RedaccionPropuestas does, instead of closing herdr and
  opening claude/opencode/pi. Without herdr, the phase opens a new claude
  session (or the first installed agent). The operator can still pick another
  agent per phase.

## 0.19.0

### Changed

- **`smith` is the canonical command.** Help, usage and error messages, the
  MCP client snippet (`smith mcp serve`), the command center's phase actions,
  generated workspace docs and the README now use `smith init`,
  `smith upgrade`, `smith status` and the rest. The `papersmith` entry point
  stays installed as a compatibility alias and reports itself as `smith`.

### Added

- **Page-routed, license-unrestricted paper ingestion.** The default engine is
  now `auto`: each page is probed without a model and digital prose is read by
  pypdfium2 in milliseconds; only display-equation, table and scanned pages go
  to Docling through its page range (formulas as LaTeX with Granite-Docling on
  MLX on Apple Silicon or CodeFormulaV2 on CUDA, TableFormer only on table pages,
  RapidOCR only on scans). Every page is cached by the PDF's SHA-256 and
  verified before reuse (`--verify-cache`). Each paper gains a `<stem>.json`
  page map with references kept by page, and `pdf_fragment.py` / the MCP tool
  `papersmith.ingest_fragment` return one page, section, equation or search hit
  without the whole document. New flags `--engine` and `--no-cache`; new keys
  `cache` and `formulas_on_cpu`.

- **2D constellation and a lighter SOTA sky.** `atlas.html` opens a canvas
  2D view of the same scene when the 3D sky cannot or should not run (no
  WebGL, a software renderer, under 4 GB of memory or 4 cores, or under 20 fps
  in its first seconds) and says why; a view button and `?view=2d|3d` switch
  by hand. System names replace the overlapping title sprites and appear only
  where they fit. The home view fits every planet in the frame, the canvas
  keeps one pixel per CSS pixel on zoomed-out displays, orbit rings and family
  ties are one draw call each, an idle sky is not redrawn, and either view
  stops drawing while the page is hidden. New toolbar controls turn, tilt and
  pause rotation. Playwright checks in `ui/e2e/atlas.spec.ts`.

- **Live run tracker for pipeline phases.** "Ejecutar" opens a tracker in the
  phase drawer and marks the card as running. It follows the run through five
  steps: command sent, agent working (the terminal's output), the phase's
  evidence files appearing or changing, the server's verdict, and the phases the
  verdict unlocked. It polls every 3 s while a run is open and shows a notice
  when a phase is verified.
- **Evidence and prerequisites per phase.** `/api/status` lists, for each phase,
  the files it is judged by (count and last change), whether it is unlocked, and
  which phase blocks it. A phase is locked until the one before it passes (Fase
  1 and the transversal Fase 11 are never locked). A locked phase can still be
  run with an explicit override, since each skill still refuses missing input.
- **The operator picks the agent, and one session follows the pipeline.**
  - Each guided prompt has an agent selector (claude, opencode or pi).
  - It proposes the agent of the session already open, else the last one chosen.
  - It says whether the phase continues in that session or opens one.
  - Later phases reuse the same session. A new one opens only when the operator
    picks another agent or ticks "Nueva sesión", always after a confirmation.
  - A phase's `papersmith` command runs inside the open agent session as
    `!command` instead of replacing it with a shell.
  - The chosen agent is remembered across reloads.
- `POST /api/phase/run` answers with the phase's verdict (`status`, `verified`,
  `evidence`).
- **Follow a running phase from any tab.**
  - A click on the run dock (bottom left) opens the run's tracking panel in
    place, with the same checkpoints as the drawer. The operator stays on the tab
    they were on.
  - The panel opens the agent's terminal and says when the phase's session is no
    longer open. "Abrir en Pipeline" still leads to the drawer.
  - **"Detener proceso"** interrupts the agent's turn (Esc, or Ctrl-C in the
    shell) after a confirmation. It keeps the session and marks the run as
    stopped.
- `GET /api/terminal/sessions/{id}` reports a session's agent and whether it is
  alive, so a reloaded page can reattach to it.

### Changed

- **Marker is no longer the default ingestion engine nor installed by default.**
  Its model weights are free only below USD 5M in funding or revenue; every
  default engine now carries no copyleft and no revenue or user threshold.
  `engine: marker` still works as an explicit opt-in after
  `pip install marker-pdf==2.0.0`, and says why. The installer drops PyMuPDF
  (AGPL, unused) for pypdfium2, and `--no-ingestion` keeps the fast path.

- **A lighter dashboard, with the same views.**
  - `/api/status` reuses the module constants, YAML and PDF page count it
    parsed, until the file changes. On a real workspace a call went from
    about 31 ms to about 10 ms, and phase evidence is still read on every call.
  - A terminal output stream waits for the agent's output instead of waking
    every 12 ms. Its keep-alive ping is unchanged.
  - Closing the terminal window drops its stream only when no phase is
    running. During a run, the tracker keeps reading the agent's activity.
    Opening the window again reattaches the session.
  - The 3D atlas loads the first time its tab opens, and stops drawing while
    another tab is shown (new `atlas-command` `pause` / `resume`). Atlases
    regenerated with "Regenerar grafo" pick this up.
  - The browser's own PDF viewer fetches the PDF only when it is shown.
  - The run dock updates its clock in place instead of rebuilding itself
    every second.

### Fixed

- **A reload no longer kills the agent of a running phase.** While a phase run is
  live, the page keeps the CLI session on unload and reattaches to it on load.
- **A terminal reconnect no longer draws its output twice.** The stream replays
  the session from its start, so the screen is cleared before the replay.
- **Fase 11 can pass.** Verifying the audit phase runs `papersmith audit
  --check-drift` and records the verdict in `.papersmith/audit.json`. The phase
  passes only on a clean audit; nothing wrote that file before.
- The artifacts list refreshes when files change, and lists `experiments/*.md`.
- **"Ejecutar" in a phase drawer did nothing.** The drawer stops click
  propagation, so the phase console's document listener never received the
  click. The phase console and the run tracker now listen in the capture phase.
- When the agent opens with a startup question, the phase drawer now says
  which one. For Claude's folder-trust prompt it tells the operator to choose
  "Yes, I trust this folder" in the terminal and run again. The dashboard never
  answers that prompt itself.
- **A refused or stalled phase run is visible.** A long idea written as one
  run-on sentence (commas, no full stops) counted as one sentence and was refused
  with only a small grey hint, so nothing ran and no tracker appeared. Now a long
  text counts one sentence per 12 words, a refusal shows a red error box, and the
  drawer scrolls to the tracker when a run starts.
  - A floating dock (bottom-left, every tab) shows each followed run's progress
    and opens its phase.
  - When the agent stops writing for 20 s, the tracker and a notice say it
    finished its turn or is waiting for an answer in the terminal.

## 0.18.0

### Added

- **Runnable pipeline phases.** Each card of *Fases del Pipeline Metodológico
  de Redacción* opens a console. A guided text box shows the stage's rules and
  sends its slash command to an agent of the support terminal: for example
  `/plausibility <idea>`, which needs at least two sentences. The console also
  offers the phase's real `papersmith` command (run in the shell) and links to
  the panel that owns the work (concept map, math tutor, PoC board, sections,
  PDF preview, gates).
  - A slash command switches the terminal from herdr or shell to claude,
    opencode or pi.
  - The console never answers an agent's startup question (folder trust) with
    the command's Enter.
- **Paper construction flow in every harness.** The eleven phases, including the
  concept-map and mathematics discussion with `/math-tutor` and the
  proof-of-concept and experiment stages, are written into `CLAUDE.md`,
  `OPENCODE.md`, `.pi/APPEND_SYSTEM.md` and `.agents/AGENTS.md` from one
  template.
- **The archify flow draws the dashboard.** A new lane covers `/math-tutor`,
  `papersmith ui`'s phase console, `/api/model/math` and the tutor's thread.

### Changed

- The dashboard opens on *Flujo Archify*; *Pipeline y Avance* follows.
- Phase commands shown in the dashboard are commands that exist. `papersmith
  run --stage …`, `papersmith audit --figures` and `papersmith init
  --harness-only` never did.

### Fixed

- `POST /api/phase/run` routes by stage. It used to send *Fase 8* (writing) to the
  figures check, and *Fase 10* to the audit message. *Fase 10* now compiles the
  PDF only when `paper/main.tex` exists, and an unknown phase gets a 422.

## 0.17.1

### Fixed

- **A new workspace inherits nothing from older projects.** The dashboard no
  longer ships another project's specification, novelty graph, hypotheses,
  concept map, proof-of-concept results, candidate counts, phase messages,
  titles or an absolute flow-diagram path. The *Mapa Conceptual & Modelo* tab is
  drawn from the workspace's own `.papersmith/model_spec.json` (and, new,
  `.papersmith/novelty_graph.json`) or shows neutral pending states; phase
  actions report what is on disk; the framework's flow diagram ships with the
  dashboard. A guard test scans every shipped kit file and a fresh workspace's
  dashboard for traces of earlier projects.
- **Math tutor uploads and sources.** A polyglot image (a valid header followed
  by HTML or script) is refused; a proposal revision resolving outside the
  workspace is ignored; an invalid `model_spec.json` is not named as the math
  panel's source.

## 0.17.0

### Added

- **Math panel in LaTeX.** *Mapa Conceptual & Modelo → Matemática & Tutor* shows
  the paper's own equations rendered by KaTeX 0.16.22 (vendored, offline) as
  minimalist cards — heading, display equation, one-line *Conexión*, variables —
  under a lema, built by `GET /api/model/math` from the latest
  `proposals/research-concept-<slug>-rNN.md` (`$$`-fenced blocks with
  `\tag{N}`, outside code fences) and its `.sky.json`, else
  `.papersmith/model_spec.json`. Every equation the panel can show is compiled
  by KaTeX in strict mode in the test suite. The old hand-typed Unicode
  pseudo-math is gone.
- **Idea y novedad card**: central idea, novelty, problem, contributions and the
  key equation, beside the equations.
- **`math-tutor` skill and agent (Socratic tutor).** Drop, paste or pick photos
  of hand-written pages in the panel; each turn runs the agent headless with the
  user's own `claude -p` (only `Read`, JSON schema, no MCP, local settings only,
  stdin closed) or `pi -p`, reads the page back as LaTeX, asks one question,
  rates understanding 0–4 with quoted evidence and ties every step to the
  paper's novelty. Uploads and the thread live in `.papersmith/math-tutor/`;
  routes under `/api/terminal/tutor/` behind the terminal secret. Also
  available as `/math-tutor` in every harness.

## 0.16.1

### Changed

- **Smith CLI assistant.** The dashboard console becomes a round button at the
  bottom right with Smith's face (status badge, pulse) that opens a 780×520
  floating terminal, maximizable and hidden rather than closed. **herdr** is the
  default agent: the session focuses or creates the herdr workspace labelled
  after the project, so the console mirrors your herdr panes; `claude`,
  `opencode`, `pi` and a login shell remain, found also in `~/.local/bin`,
  `~/.npm-global/bin`, Homebrew and `~/.cargo/bin`, and the choice is remembered.
  **🖥️ Ghostty/WezTerm** opens herdr on the project in a native terminal
  (`GET /api/terminal/tools`, `POST /api/terminal/launch-external`). The server
  answers the capability queries full-screen TUIs send on the PTY itself,
  keystrokes are coalesced, and the console repaints when the tab regains focus.
  Only the herdr agent drops inherited `HERDR*` variables.
- **LabIA UNAL branding.** The laboratory logo now ships with the dashboard and
  appears only in the bottom-centre footer; the header keeps Smith's avatar and
  the laboratory line. The footer shows the workspace's framework version
  (`/api/status` → `framework_version`).

## 0.16.0

### Added

- **Graph toolbar: "⚡ Regenerar grafo" and "🧩 Disposición de grupos".**
  The dashboard's *Atlas* tab regenerates the SOTA atlas from
  `sota-pool/atlas.json` through `POST /api/atlas/build` (the workspace's own
  `check_atlas.py`, then `render_atlas.py`; a failing atlas never replaces a good
  page), and asks the atlas frame to regroup its systems by family cluster and
  back. The atlas page carries the same toggle; its default sky is unchanged.
- **`smith atlas build [<dir>] [--json]`.** The same rebuild from a terminal.
- **Cross-panel links.** Clicking a planet reports it to the dashboard, which
  offers *Ver en PDF* (finds the node in the compiled PDF and jumps to the page)
  and *Ver artefacto* (opens `sota-pool/atlas.json`).
- **Live PDF preview.** pdf.js 3.11.174 now ships with the dashboard;
  `/api/pdf` revalidates with an `ETag`, `/api/status` reports
  `run_details.pdf_mtime`, and an open preview reloads on recompile keeping the
  page being read (a reload that catches `main.pdf` mid-write keeps the current
  document and retries).
- **Support terminal ("CLI de apoyo").** A floating xterm.js console on a PTY in
  the workspace root (shell, `claude`, `opencode`, `pi`), with quick commands and
  *Enviar a CLI* on every phase card. Loopback only, a per-server secret set by
  the printed login URL as an HttpOnly SameSite=Strict cookie, same-origin
  guards, at most four live sessions; `smith ui --no-terminal` turns it off.
- **`smith` alias and dynamic dashboard state.** `smith` is installed next to
  `papersmith`, and the command center reads the project's model and novelty
  data from the workspace instead of hardcoded values.

## 0.15.0

### Added

- **PDF preview annotation unmarking suite with selective category controls and layer toggles.**
  The continuous PDF preview tab incorporates fine-grained unmarking controls:
  individual item unmarking checkboxes, selective category buttons for comments,
  strikethroughs, and humanization remarks, as well as a master toggle to clear
  all annotations. In addition, an annotation layer visibility control allows toggling
  annotations without permanently discarding them, and a topbar quick unmark dropdown
  makes annotation filtering accessible from anywhere in the document view.
- **3D Semantic Novelty Graph structured in 8 narrative pillars.**
  The 3D novelty knowledge graph models the scientific paper's narrative core across
  eight explicit thematic clusters:
  1. *Applications of interest* (`aplicaciones`)
  2. *Central problem* (`problema_central`)
  3. *Top 5 nearest State-of-the-Art benchmarks* (`sota_cercano`)
  4. *Core novelty and 2–3 key claims* (`novedad_central`)
  5. *Evaluated benchmark datasets* (`datasets`)
  6. *Performance metrics and comparative baselines* (`metricas_metodos`)
  7. *Top 3 empirical conclusions* (`conclusiones`)
  8. *Top 2–3 future research directions* (`trabajo_futuro`)
  Node sizes and distances are calibrated with constellation visual styling, smooth
  OrbitControls damping, auto-rotation yield on user interaction, and isolated mouse-wheel
  scroll delegation so the dashboard page remains smoothly scrollable without 3D canvas trapping.
- **Friendly web artifact and writing rules viewer.**
  Inspection drawers for paper section canonical blocks, operational writing rules, and
  intermediate phase artifacts now render cleanly formatted Markdown via `marked.min.js`,
  including structured tables, alert callouts, and code blocks, with a seamless toggle
  between formatted Web View and raw JSON/Markdown source.
- **Continuous multi-page PDF manuscript preview.**
  The manuscript preview tab renders documents in a continuous vertical scroll flow
  with page jump indicators, zoom controls, fit-to-width mode, and automatic resolution
  of partially drafted manuscript versions as research phases advance.
- **Interactive research lifecycle phase execution.**
  Workflow tracking in both CLI and dashboard enables step-by-step phase advancement
  (plausibility, SOTA matrix, experimental formulation, proof of concept, and section-by-section
  manuscript drafting) with illuminated phase badges and live status indicators.
- **Tabular candidate matrix for State-of-the-Art exploration.**
  The SOTA candidate matrix presents paper discovery candidates in a modern, user-friendly
  table layout with instant multi-field searching, metric score filters, and expandable abstract drawers.
- **High-tech Agent Smith anime companion branding.**
  Canonical character artwork and matching high-resolution favicons are integrated across
  the dashboard topbar, browser tabs, and documentation.

### Fixed

- **Deliberation engine turn preview flag stripping.**
  `call_engine_with_acceptance` strips premature `acceptSuccessor` flags during preview
  turns, ensuring safe dry-run candidate generation before explicit user acceptance.

## 0.14.0

### Fixed

- **MCP workspace resolution handles symlinked roots on macOS and Linux.**
  `resolve_under` resolves the workspace root before evaluating `relative_to`,
  preventing false `WORKSPACE_ESCAPE` refusals when the root path traverses
  standard operating system symlinks (such as `/var` pointing to `/private/var`
  on macOS).
- **An adopted finding reaches a terminal state instead of blocking the
  audit forever.** Once `proposal-deliberation` published a remedy and the
  target was re-bound to the successor revision, four readers disagreed about
  the finding: `verify`'s `remediesWithoutValidation` still demanded the
  `test_remedy_<id>` that `audit.migration` demands be retired, `admit
  --revision <successor>` ruled the finding inadmissible because the text the
  remedy replaces is gone (which is what adoption means), and the
  compatibility audit kept reporting `needs-deliberation` for the notation the
  remedy had introduced. The audit could only reach `ok` by deleting the
  finding. All of them now read one shared adoption state
  (`finding_adoption`): an adopted finding keeps its evidence
  (`test_finding_<id>` and its entry in `tests/findings.py`), owes no remedy
  validation, introduces no notation, and owes only the move `migration`
  checks. `admit` rules it admissible with an `adopted` verdict naming the
  revision and the expected form that confirmed it. `changed-unrecognized`
  (the replaced text gone, nothing expected in its place) is not adoption and
  stays inadmissible. Shared by `experimental-implementation`, which runs the
  same engine. The sealed CLI corpora already carried an adopted finding and
  had characterized the defect (ruled inadmissible, listed as unvalidated);
  their `verify` and `admit` goldens move accordingly.
- **Sibling implementation skills no longer collide on each other's
  checklist holder.** Once `proposal-implementation` had settled items into
  its declared `<Name>/AGREED.md`, `experimental-implementation` (declared
  holder `Experimental_AGREED.md`) refused every `position`/`settle` write on
  the same target with `HOLDER_UNDECLARED`, and both exits it offered —
  rename the sibling's file, or adopt its name — were destructive to the
  sibling. The same held in the other direction. `holder_resolution` now sets
  aside every holder filename a profile sharing the engine declares, derived
  from each `impl_profile.py` next to the loaded one (reading only
  `PROFILE["holder"]["filename"]`; a profile that cannot be read contributes
  nothing, so its file still refuses). A target holding only the sibling's
  holder resolves create-on-absent and the skill writes its own holder beside
  it. A checklist no skill declares still refuses, and the refusal and its
  question never name a sibling's holder as a file to rename. The read side
  follows the same rule: the agreements reader (`verify`, `close`)
  and the position reader (`verify`, `probe`, `gate`, `close`, `discuss`, `settle`, `offer`, `step`) no
  longer read the sibling's holder as this skill's, so its open items stop
  appearing as this skill's open agreements and its position block stops
  standing in for this skill's position.
- **`probe` no longer hides the pilot ladder when nothing is comparable.** A
  target whose comparison arms live inside its own package has no prior-work
  package under `src/`, so `probe` answered `nothing-to-compare` before any
  other rung, even with declared steps still short at pilot and, later, with
  every step finished at pilot and none placed. `pilot-first` and
  `pilot-decisions` never fired, so neither the rung question nor one
  per-step placement question was ever published. Comparability now answers
  the comparison only: with no baseline, `probe` returns `pilot-first` while a
  declared step is short and `pilot-decisions` (with its per-step questions)
  once the pilot is complete and a step is undecided, and
  `nothing-to-compare` only after both are settled. Shared by
  `experimental-implementation`.
- **A freshly scaffolded target no longer fails its own `verify`.**
  `materialize --stage scaffold` writes the kit's seal,
  `src/<Package>/report_digest.py`, which implements no claim and so declares
  no `__provenance__`; `verify` listed it under `missingProvenance` and read
  `fidelity: drift` on a target nobody had touched, under both implementation
  skills. The seal is now exempt only while it is still the kit's file: its
  path is a scaffold destination with a kit source (derived from the scaffold
  table, not a hand list), and its bytes equal today's kit source or the
  `writtenSha256` the scaffold receipt's `materialized` entry recorded (so a
  seal written by an earlier release still counts). An `adopted` or
  `authored` entry does not count, and a modified copy is reported as before.
- **`close` is reachable for a proposal-only target, and witness-less
  agreements have a recorded closing act.** `close` refused
  `POSITION_ABSENT` on every target without a position, and a position can
  only name execution witnesses (a step, notebook, record, rehearsed job or
  shard), so a target with no flow could pass only by installing an item
  pointing at a witness that does not exist. A position is now owed only
  when the target declares part of a flow (`__levels__`, `__steps__`,
  `__records__`, a shard root or a job folder); otherwise `close` checks the
  agreement and discussion axes, skips the refresh, and records the close
  over an empty sequence. Separately, an agreement no test could ever
  witness (a scoping decision, a premise, a deferral) could be ticked only
  by hand, so `agreements` stayed `open` unless someone edited the holder
  outside every command. `settle --done --unwitnessed --reason <text>` now
  ticks such a line and writes the operator's reason and the session to the
  ledger. It is never counted as witnessed: `agreements.witness` names it
  under `decided`. `--done` on a line that names a witness is unchanged, and
  `--unwitnessed` on such a line refuses `SETTLE_WITNESS_PRESENT`. Shared by
  `experimental-implementation`.
- **Deliberation gives one candidate the same verdict at v1 creation,
  preview and accept, and a code span is no longer a heading.** The three
  points ran three validation sets: `CREATE_INITIAL_REVISION` ran only the
  canonical-form rules, the `CREATE_SUCCESSOR` preview ran only the
  orchestrator's candidate validator, and only the accept turn ran the
  workspace's pre-publish set. The shared standalone-ATX check also read a
  backtick span such as `` `## Results` `` as a heading fused with prose. So
  a v1 carrying an inline-code `## ` published, every successor preview
  answered `awaiting_acceptance`, and every accept refused
  `atx-heading-standalone`: no successor could be published until unrelated
  text was reworded. The check now masks CommonMark code spans (a backtick
  run closed by a run of exactly the same length, on one line) before it
  looks for a fused marker; a marker outside code still refuses, and a span
  that crosses a line ending stays unmasked. The preview now runs the accept
  turn's own pre-publish validation (`successorCandidateRefusal`, the same
  function `derive_successor` runs before writing) and v1 runs the guarded
  first write's (`initialCandidateRefusal`). Both deliberation skills share
  the engine.
- **The two experimental skills agree on what an experiment heading is.**
  `experimental-deliberation` writes and validates an experiment as a heading
  carrying its `[exp:<id>]` declaration (cited as `[tests:<id>]` or `(Exp.
  <id>)`), while `experimental-implementation` located experiments only by a
  bare `## N` heading and counted only digit prose citations (`Exp. 3`). A
  document written the deliberation's way declared no experiment to the
  implementation skill, so every finding locus read as unknown and `compose`
  refused every replacement; documents had to carry both forms (`## N` wrapping a `###
  Experiment [exp:EN]` heading). The convention now lives in one file,
  `skills/_core/conventions/experiments.json` (identifier class, declaration
  and citation markers, prose form), read by both skills: the deliberation's
  `reference-experimental.ts`/`profile.ts` through `experiment-convention.ts`,
  and the implementation's `impl_profile.py`. The implementation skill now
  locates an experiment by a heading of any level carrying `[exp:<id>]`, its
  block running to the next heading of the same or a higher level, and counts
  `(Exp. <id>)` citations. `[claims:N]` crossings into the proposal are
  unchanged.
- **Each implementation skill binds its own document lineage.** On a target
  both `proposal-implementation` and `experimental-implementation` work on, the
  two read the same `src/<Package>/__init__.py`, and `__implementation__`'s
  `revision` held one name that each skill read as a revision of its own
  document. Bound to the proposal, the experimental skill's `verify` searched
  `experiments/` for a proposal family, discovered nothing and reported
  `fidelity: unknown` (and the reverse for the proposal skill); keeping one
  skill current meant re-binding away from the other. `revision` may now name
  one revision per document label, `{"proposal": "r03.md", "experiments":
  "experiments-<slug>-v02.md"}`; each skill reads only its own document 0's
  label. The scaffold template's comment named `proposals/` under both skills;
  it now names the loading skill's own document directory and label.

- **`init` and `upgrade` no longer copy unreleased framework code silently.**
  From an editable install the kit is the live checkout, and both commands
  copied it uncommitted edits included, with nothing recording which commit a
  workspace came from. Every `init` and every `upgrade` now writes
  `.papersmith/kit-source.json` (`version`, `commit`, `dirty`, `source`:
  `checkout`, `bundled` or `override`, `recordedAt`), and `papersmith status`
  reports it on a `Kit source:` line and under `framework.kit_source` in
  `--json`. A kit source tree with uncommitted or untracked changes under its
  shipped paths (`skills/`, `sections/`, `.claude/agents/`, the provisioning
  scripts, `requirements.txt`, `src/papersmith/`) refuses before anything is
  written, and so does one whose git state cannot be determined (unknown is
  treated as dirty). `--allow-dirty-kit` proceeds and records
  `allowedDirty: true`; the MCP `workspace_init` and `workspace_upgrade` tools
  forward it as `allow_dirty_kit`. `scripts/build-kit.py` now embeds the
  commit and dirty flag of the tree it copied into `kit-manifest.json`, so a
  wheel install records the commit it was built from; a bundled kit built
  dirty refuses too, and one built without provenance is admitted with the
  commit unknown. `upgrade --plan-migrations` writes nothing and does not
  refuse.

- **Scripts the CLI launches no longer write bytecode into the workspace.**
  `run_script` (every bridged skill script, from `audit` to `target check`)
  and `papersmith run`'s local job and Kaggle submission children inherited
  the parent environment unchanged, so a skill script importing a sibling
  module left `__pycache__/` inside the workspace's `skills/` kit copy. They
  now run with `PYTHONDONTWRITEBYTECODE=1` (one helper,
  `bridges.python.script_environment`; an explicit caller value still wins),
  the rule the MCP bridge and the dashboard child already followed.

- **One `upgrade` across a release now ends with `audit --check-drift`
  clean.** The routing docs (`CLAUDE.md`, `OPENCODE.md`,
  `.pi/APPEND_SYSTEM.md`, `.agents/AGENTS.md`) state the version the workspace
  records, and `upgrade` rendered them before it moved `.papersmith/version`.
  So every upgrade from an older release left them naming the old version,
  `audit --check-drift` reported them as generator drift, and only a second
  `upgrade` cleared it. They are now rendered again once the marker moves.
  Found by upgrading the populated 0.13.0 fixture below.

- **Deliberation engine state is ignored like the content it describes.**
  The workspace `.gitignore` keeps research content local (`proposals/*`,
  `experiments/*` and the rest), but `.proposal-deliberation/` and
  `.experimental-deliberation/`, where the two deliberation engines keep each
  revision's state, receipts and permanent locks, were neither tracked nor
  ignored. That state embeds and hashes the revisions the file already keeps
  local, so committing it published them, and it grows to megabytes. Both are
  now ignored, together with `backup/proposals/` and `backup/experiments/`,
  where the deliberation skills move revisions and their sidecars when
  reconciling a base. The set is checked against every `skills/*/profile.ts`
  the kit ships (its `artifact.sidecarRoot`, read through the engine) and by
  running the engine and asking git what it would track. The other skills'
  engine state already lives inside ignored folders (`paper/.paper-writing/`,
  `implementations/<target>/...`, `sota-pool/`).
- **`upgrade` no longer overwrites lines a workspace added to its
  `.gitignore`.** The file was re-rendered whole on every upgrade, so a user's
  own ignore lines were lost, and until then `status` and `audit
  --check-drift` reported the edit as drift. The framework's lines now sit in
  a delimited managed block: `upgrade` rewrites the block and keeps every line
  outside it, and drift is measured on the block alone. A file with no block
  yet (every workspace made before 0.14.0) is converted on its next upgrade:
  replaced whole when it is byte-identical to what the framework last wrote
  (the manifest's digest), and otherwise given the block with every line the
  block does not already carry kept below it, in order. Malformed markers
  are never guessed at: the file is left as it is, the run reports it as not
  written, and it stays drift until repaired.
- **The plausibility flow no longer starts a `paper/` tree.** `sota-scout`
  and `novelty-screener` confirm candidates through paper-writing's
  `resolve`, which cached every answer under `paper/.paper-writing/metadata/`
  by default, so exploring an idea wrote paper content before any paper
  existed. `resolve` gains `--cache-dir <dir>` (caches as
  `<dir>/<metadata_digest>.json`, refused outside the repository with
  `PAPER_OUTSIDE_REPOSITORY`, mutually exclusive with `--paper`), and both
  agents now pass `--cache-dir sota-pool/metadata`, keeping their caches in
  the pool. paper-writing's own calls pass nothing and keep caching under
  `paper/`, where `bib` and `full_text` read. The test reads the invocation out
  of each agent's definition and runs it against a workspace's shipped
  `paper_cli.py`.
- **`verify` reports per-section drift for the section labels revisions
  actually carry.** The implementation engine counted a heading as a section
  only when its first token was a bare number followed by a space
  (`## 3. Title`). Headings with an identifier label (`### O1. Objective`), a
  dotted label (`### 3.1`) or a label alone on the line (`## 3`, the legacy
  experiments form) produced no sections. `changedSections` stayed empty and
  `__provenance__["sections"]` was never compared with what moved, so only
  the file-level revision drift worked. The label grammar now lives once, in
  `skills/_core/conventions/sections.json`, and both implementation profiles
  pass it to the engine as `documents[0].section_heading`.
  `experimental-implementation` adds the experiment heading's `[exp:<id>]` as
  a marker, so its drift is reported per experiment id. A labelled heading
  nested under another is its own section and still part of its parent, and
  the parent covers the same lines it did before. `proposal-deliberation`
  documents the labels to use for sections that should be tracked.
- **`settle` places items in the order they were settled, never inside the
  position block, and `--reverse` opens its own heading.** The create path
  inserted each new item at the section's first checklist line, so a
  section read newest first. On the holder `position` creates, that first
  line is the position block's own item, so the documented
  `settle --under "## Ladder"` wrote into the block and `verify` then refused
  `POSITION_ITEM_MALFORMED`. A new item is now appended after the section's
  last checklist item, skipping the block's lines. If the section's only
  items are the block's, the new item goes right after `<!-- /position -->`.
  `settle --reverse` refused `SETTLE_HEADING_ABSENT` until someone added
  `## Reversed` by hand; now the first reversal adds that heading at the end
  of the file, in the same write as the deletion. A tick still cannot be
  undone. The correction path, now documented, is `settle --reverse` on the
  ticked line (the explanation and the ledger event stay) followed by a new
  `settle --under`.
- **`position.attainedLevel` no longer claims a rung nothing ran.** A
  sequence with no leveled (`:level`) witness reported the ladder's top
  rung, so an all-two-state position aimed at `pilot` read `attainedLevel:
  full` with no full-scale run behind it. With nothing leveled, attainment is
  now the rung the position aims at (`targetLevel`), and `null` when the aim
  is not on the ladder. Sequences with leveled witnesses read as before.
- **`verify`'s `prose` check no longer reports the engine's own writes.**
  After re-binding to a successor revision, `prose.staleRevisions` named the
  position block header in `<Name>/AGREED.md`, which records the revision it
  was derived from, and `prose.unresolvedSymbols` named the
  `` `test_<id>` `` witness token that `settle --attach` had written. In a
  checklist holder (this skill's declared filename or a sibling skill's), the
  check now skips the position block's opener and closer lines, the witness
  token at the end of an agreement line, and the append-only `## Reversed`
  section. The rest of the holder is still checked, including an
  agreement's own text, and the same lines in any other document are still
  reported.
- **An implementation skill no longer runs under the other skill's profile
  inherited from the environment.** Each launcher `setdefault`s its own
  `IMPLEMENTATION_DOMAIN_PROFILE`, so an explicit value wins. A shell, or an
  earlier process that ran the other skill, could leave the other skill's
  `impl_profile.py` exported, and this skill then read the other skill's
  documents and holder (for example `AGREED.md` from
  `experimental-implementation`) without saying so. Both launchers now refuse
  `IMPLEMENTATION_DOMAIN_PROFILE_SIBLING` (exit `2`, before the engine loads)
  when the inherited value resolves to another skill's own profile, naming
  both profiles. Any other explicit value, such as a test fixture profile,
  still wins. The test that leaked this skill's profile into later tests of
  the same process now restores the environment.
- **The engine's ambiguous-family mutation test no longer rewrites the
  shipped engine.** `tests/test_implementation_pair.py` wrote its mutation
  into `skills/_core/implementation/engine/implementation_engine.py` and
  restored it on cleanup, so a parallel worker could run the mutated engine
  and a crash could leave `MUTATED` in the tree. It now mutates a scratch
  copy of the engine tree and runs a copy of the launcher against it; the
  shipped file is asserted unchanged. Test-only: nothing a workspace runs
  changes.
- **Executing a kit-placed notebook is no longer structure drift.** Running
  `verification.ipynb` or `probe.ipynb` in place rewrites its outputs,
  execution counts and kernel metadata, and `verify` reported the notebook in
  `structure.scaffoldDrift`/`harnessDrift` until `materialize --authored`
  re-sealed it. A notebook destination's seal now also reads its source
  content (each cell's type and source, in order): the materialize stages,
  `--authored` and `--adopt` record it as `writtenSourceSha256`, and a match
  on either the full bytes or the source content is sealed. A changed cell
  source or cell type still drifts, and a notebook that is not readable JSON
  is compared on its full bytes only. Receipts written by 0.13.0 keep
  reading: an engine-written entry's source content is rebuilt from the kit
  and trusted only when it hashes to the entry's `writtenSha256`.
- **An unmeasured `@step` mark now says why, and what the step digest
  covers.** A step's verdict counts only while `suite_digest` (every `.py`
  under `src/` and `tests/`, plus the environment manifests) still matches,
  so a test-only edit turned every earlier step mark unmeasured with nothing
  saying so. The scope is kept: a step's callable may run the suite, read a
  file under `tests/` or spawn a subprocess, and the engine cannot see which,
  so a narrower digest could leave a mark satisfied over code the step runs.
  Each unmeasured `@step` item in a position state's `unmeasured` list now
  carries `reason` (no verdict yet, or the last run no longer counts, with
  the exact `step` command that clears it) and `digestScope`. Documented in
  `SKILL.md` and `references/usage.md`, with the advice to commit code and
  tests before the first pilot step.
- **A cost forecast says what parallelism its duration was taken at.**
  `probe`'s `search.costForecast` and the benchmark's `projectedCost` scale
  one recorded duration, and read it as if runs never competed: a pilot on
  eight workers took 2.42 times the projection, one arm about five times.
  Both now carry `parallelism`, `contention` and `basis`. A record whose
  `reduction` names `parallelism` (a positive integer) is projected from
  that run's own duration, `contention: "included"`, holding at that
  parallelism only. Otherwise the forecast is labelled single-process with
  `contention: "unmeasured"`, and no contention factor is supplied. A
  malformed `parallelism` is echoed as `parallelismMalformed` and never read.

- **A successor locus is matched by its heading's own words, and an outer
  section can be named.** `RESOLVE_TARGET` (and `CREATE_SUCCESSOR`'s
  `selectedEntryId`/`selectedEntryIds`, which share its resolver) tested each
  query word as a substring of the heading line, so `O1` also matched
  `O10` and blocked; two headings carrying the same words tied even when
  one of them was exactly the query; and nested matches collapsed to the
  innermost one, so once `### Synthetic data` existed `## Data` could not be
  targeted at all and a label line directly under it could not be edited.
  A query word now matches a whole heading token (a dotted identifier such
  as `3.1` stays one token; the parts of a hyphenated word still count); a
  heading whose words are exactly the query's, ignoring its section label
  (read from `_core/conventions/sections.json`) and stopwords, outranks one
  that merely contains them; and a query opening with level marks (`## Data`)
  considers only headings of that level. Nested matches are no longer
  collapsed: the gate decides on the scores. A blocked result lists every
  candidate with its level marks and its real heading path
  (`### Methods › Setup`), and `RESOLVE_TARGET` returns them as
  `candidates`.

- **A successor that inherits a link to the previous revision's companion
  artifacts says so.** Nothing in the engine writes the companion-picture
  line: the deliberation links `proposals/<revision>.graph.html` (rendered
  from `<revision>.sky.json`) from the revision's own text. A successor copies
  every byte outside its locus, so r02 kept pointing at r01's picture and
  nothing flagged it. `CREATE_SUCCESSOR` now reports every reference in the
  successor to a file named after another managed revision with a suffix
  other than `.md`, as `staleCompanionReferences` (`reference`, `revision`,
  `inherited`), on the preview, on the published result and in the receipt.
  The engine never rewrites the line or renders the picture; a replacement of
  the line inside the successor, deliberated and validated like any other
  edit, clears the flag.

- **A successor can delete the document's first section.** A managed
  revision opens with the artifact marker line and one newline, so removing
  the first section left the marker and the next heading one line break
  apart, and `derive_successor`'s removal-join check refused it as
  `successor-markdown-block-safety` (since A6 already at the preview, as
  `CANDIDATE_VALIDATION_FAILED`). The marker is an HTML comment line no block
  can fuse into, so a removal whose left side is exactly the marker is now a
  clean join; every other single-newline join is still refused.

- **`experimental-deliberation`'s usage guide names the heading v1 really
  writes.** It said source fragments are pasted under `## Paper Guide
  Reference`; the renderer writes this profile's `sourceReferenceHeading`,
  `## Reference Sources`, as `SKILL.md` already said. The usage-doc drift test
  now holds every heading the guide and `SKILL.md` say the engine writes
  ("under a `## X` heading", "the `## X` block") against the v1 the worked
  example actually renders and the profile's change header.

- **`verify` reports a notebook that is not a notebook instead of crashing.**
  A file under `<Name>/Notebooks/` whose bytes were not UTF-8, were not JSON,
  or were JSON whose top level is not an object made `verify` (and `probe`)
  exit with a traceback: the seal check and the prose check read it without
  the guard the execution check already had, and the execution check itself
  crashed on a JSON array or string. Every notebook reader now shares one
  read (`read_notebook_document`). The file is reported as `unreadable`,
  `sealed: false`, `sourcesMatch: null`, listed under `unsealed`, and the
  notebooks verdict reads `drift`, so it never passes for a sealed report.

- **`papersmith status` reads a proposal's stage from the engine's own
  state.** It probed only the legacy `proposals/deliberated/` and
  `proposals/accepted/` folders, which nothing writes any more, so every
  current proposal printed as `(draft)`. The latest managed revision's stage
  now comes from its publication receipt
  (`.proposal-deliberation/receipts/<file>.json`): `published` when the
  receipt is committed and its `documentShaAfter` is the document's current
  digest, `edited-after-publication` when the bytes changed since, `draft`
  when no committed receipt exists. The legacy folders are still read first,
  so an old workspace keeps its stage.

- **A fresh target walks `env` -> `plan` -> `apply` -> `materialize` without
  a hand commit in between.** `env` built `.venv/` before anything ignored
  it, so the `plan` that follows refused `DIRTY_WORKTREE` on a `git init`
  target, and the `pip install -e .` that `env` prints left an untracked
  `src/<dist>.egg-info/` that refused the next clean-requiring step again.
  `env` now appends `.venv/` and `*.egg-info/` to the clone's own
  `.git/info/exclude` before it builds anything (reported as `excluded`), so
  no tracked file changes and anything else untracked still refuses. The
  `.gitignore` block `apply` and `materialize --stage scaffold` author also
  carries `*.egg-info/` (not a scaffold gap on its own). The plan approved
  before `apply` stays `PLAN_STALE` for `materialize` (apply carried out its
  `createDirs`); the refusal now says so and the lifecycle (re-plan once
  `apply` has run) is documented in `proposal-implementation`'s usage guide.
  Shared by `experimental-implementation`.

- **The array backend is declared, not inferred from a helper's imports.**
  The kit's `tests/conftest.py` and `tests/sweep.py` imported numpy for a
  seeded generator, so a target whose modules compute in torch read as
  `mixed` and `probe` routed it to `convert` with no way out. Both kit files
  are now backend-neutral (`random.Random`, `SEED`, `configuration_seed`),
  the scaffold `pyproject.toml` (template and default) lists no array
  backend, and a target may state `__backend__ = "torch"` (or `"numpy"`,
  `"jax"`, `"tensorflow"`) in `src/<Package>/__init__.py`: `probe`'s
  `backend` then follows it (`declared-unmet` when no package file imports
  it; any other value is `unrecognized-backend`, never trainable). With
  nothing stated, import inference is unchanged. `env --torch cpu|gpu
  [--torch-version X]` adds the torch build to `nextCommand`: CPU uses the
  PyTorch CPU index and an exact `torch==X+cpu` pin (refusing
  `TORCH_VERSION_REQUIRED` without an exact release), GPU the default
  index's build. Shared by `experimental-implementation`.

- **The default `smoke_and_invariants` profile runs the target's own
  interpreter against the target.** It substituted the workspace folder name
  for `{paper_slug}` (`implementations/<workspace>/tests/...`, a directory
  no target is named after) and ran `pytest` from PATH. `papersmith run`
  now resolves two new placeholders, `{target}` (`implementations/<name>`,
  the only directory there or the one `--implementation <name>` picks) and
  `{target_python}` (that target's `.venv` interpreter), and the
  `papersmith init` template uses them (`{target_python} -m pytest
  {target}/tests/test_invariants.py`; the remote profiles name `{target}`).
  An unresolvable target (none, several without `--implementation`, an
  unknown name, or no `.venv` when `{target_python}` is named) refuses before
  anything is dispatched or recorded; `--dry-run` reports it under
  `target_resolution` instead. Profiles naming neither placeholder run as
  written.

- **A sibling's profile from another skills tree no longer passes the
  launcher.** The `IMPLEMENTATION_DOMAIN_PROFILE_SIBLING` guard compared
  skills roots only, so an inherited `impl_profile.py` of the other
  implementation skill from a second checkout or workspace was accepted and,
  for example, `experimental-implementation` read `AGREED.md`. Both
  launchers now read the skill a profile declares (the skill directory of
  its `PROFILE["cli"]["path"]`) and refuse any other skill's profile
  wherever it lives; this skill's own profile, and a fixture profile naming
  this launcher, still run. A sibling in the same tree is still refused by
  path even when it cannot be loaded.
- **A first revision's title and section heading no longer end in a full
  stop.** `CREATE_INITIAL_REVISION` takes the title from the idea's first
  sentence and the section heading from its second, and kept each sentence's
  terminal punctuation, so v1 opened with `# My idea.`. Both headings now drop
  their terminal `.`, `!` or `?` run (punctuation inside the sentence is kept);
  the slug is unchanged. Taking the heading from the second sentence and
  repeating the idea verbatim as the section body stay as they were and are now
  documented as intended: the headings are labels capped at 200 characters, the
  body is the only place the whole idea survives. Both deliberation skills'
  `SKILL.md` and `references/usage.md` state the derivation; the proposal
  usage example, a single sentence that `INITIAL_IDEA_SINGLE_SENTENCE` refused,
  now has two.
- **The 65,536-character instruction cap is enforced on the CLI, documented,
  and reported.** `proposal_deliberation_execute` declared `instruction` as
  `maxLength: 65536`, but the CLI host calls the tool directly and nothing on
  that path read the schema, so the cap a Pi session met did not exist for
  `cli.mjs` and no document stated it. One exported constant
  (`MAX_INSTRUCTION_CHARACTERS`) now feeds the schema and a check at the top of
  the tool's `execute`: a longer instruction is refused on every operation and
  host with `INSTRUCTION_TOO_LONG` (`nextAction: "shorten_instruction"`),
  nothing written. The `CREATE_SUCCESSOR` preview and the
  `CREATE_INITIAL_REVISION` result carry
  `instructionBudget: { limit, used, remaining }`. Both deliberation skills'
  `SKILL.md` and `references/usage.md` state the cap.
- **The first revision's source window is reported, warns when it cuts, and
  can be widened.** `CREATE_INITIAL_REVISION` reads at most 4000 bytes across
  every declared source, in declaration order (for the experiments domain the
  data paper first), and cut the crossing document mid-text and skipped every
  later one in silence: a data paper over 4000 bytes left the managed proposal
  out of v1 with nothing saying so. Every result that composed a document now
  carries `sourceWindow` (`limitBytes`, `loadedBytes`, one
  `{path, bytes, loadedBytes, status}` per document) and a
  `SOURCE_WINDOW_TRUNCATED` warning naming what was cut or left out;
  `sourceWindowBytes` (1 to 262144) widens the window for one creation
  (`SOURCE_WINDOW_INVALID` outside that range, `SOURCE_WINDOW_UNSUPPORTED` on
  another operation). The experimental `SKILL.md` no longer claims that only
  `<source>/<folder>/<folder>.md` is loaded and that `proposals/` contributes
  presence only (flat files have been read since the flat pass); both rules,
  the order and the window are documented in both skills.
- **An experiments plan can state its fixed settings in a table.**
  `report-table-fabricated-value` refused any digit in a body cell past column
  one of every table but a baselines table, so `| learning rate | 3e-4 |`
  blocked `CREATE_INITIAL_REVISION` and every successor as a "fabricated
  result". A table whose first header cell is, whole and case-insensitively,
  `Parameter`, `Parameters`, `Hyperparameter` or `Hyperparameters` is now a
  parameters table: a declaration of settings the plan fixes, exempt from the
  rule and from the baseline rules. Every other table keeps the rule, including
  one whose first header cell merely contains the word (`Parameter count`) or
  carries it in another column. Documented in `experimental-deliberation`'s
  `SKILL.md` and its usage example.
- **A remedy test's control is recognized however it calls the
  implementation.** `audit.remediesWithoutControl` accepted a
  `test_remedy_<id>` only when it called a name imported with `from <Package>
  import <name>` directly by that bare name, so `kernel.f(...)`,
  `import <Package>.kernel as k; k.f(...)`, `<Package>.kernel.f(...)` and a
  same-file helper doing any of those were reported as having no control,
  holding the audit at `incomplete`. The detection now follows attribute calls
  to the name they start from and same-file helpers to a fixed point. It still
  requires a call into the target's own package: importing without calling,
  passing a function along uncalled, and calling an unrelated import remain no
  control. Shared by `experimental-implementation`. Documented in
  `proposal-implementation`'s `references/usage.md`.
- **The objects stage follows the approved object map instead of a fixed
  file name.** `materialize --stage objects` always wrote
  `src/<Package>/module.py`, and `verify`'s `structure.objectGaps` reported it
  missing on any target without it, even one whose map had been written as
  modules of their own names, so the structure could not read `ok` without a
  file nobody asked for. `--module <name>` now names the module the stage
  writes (`src/<Package>/<name>.py`, from the same template, sealed and
  releasable with `--authored` like `module.py`), refusing
  `MODULE_NAME_INVALID` and `MODULE_STAGE_MISMATCH` for a name that cannot be
  a module file or a mode other than `--stage objects`. Without the flag the
  module destination is owed, and written, only while the package holds no
  module of its own. Targets that already carry `module.py` verify unchanged.
  Documented in `proposal-implementation`'s `SKILL.md` step 9 and
  `references/usage.md`.
- **Kit placeholders are filled when their value is known, and fail clearly
  when not.** `materialize` substituted only `{{PKG}}` and `{{SEED}}`, leaving
  values the engine already held to be filled by hand: the product name, the
  bound revision (`tests/test_smoke.py`, `tests/admissibility.py`, the
  verification notebook) and the module name. Unfilled, they failed as
  `'r01.md' != '{{REVISION}}'`, a remedy refused "against revision
  '{{REVISION}}'", or a collection `SyntaxError` for `def {{FUNCTION_NAME}}`.
  The scaffold stage now fills `{{NAME}}`, and `{{REVISION}}` when the target
  declares one or the approved plan was taken with `plan --revision`. The
  objects stage fills `{{REVISION}}`, `{{NAME}}` and `{{MODULE}}` in what it
  writes, and fills the same tokens into every scaffold file still
  byte-identical to its receipt, re-sealing each entry (listed under an
  additive `filled` key); a file somebody edited is never touched. Whatever is
  still unanswered fails naming the step that answers it: `admissibility.py`
  and `test_smoke.py` say the revision or the module is not known yet, and the
  kit's `conftest.py` collects a test file whose placeholders keep it from
  parsing as one failing item naming them. Receipts record each entry's
  substitutions. Documented in `proposal-implementation`'s `SKILL.md` steps 5
  and 9 and `references/usage.md`.

- **`status` and `audit --check-drift` no longer print projection warnings
  on every call.** Both re-render the runtime projections to compare them,
  and rendering the Pi agents emitted a multi-line `UserWarning` (`agent
  '<name>': tool 'WebSearch' has no Pi tool; not granted`) each time, so a
  healthy workspace read as faulty in a read-only command. The two commands
  now collect those notes: `status --json` carries them under
  `framework.generator_notes`, and `status --verbose` / `audit --check-drift
  --verbose` print them to stderr as `note: ...`. `init` and `upgrade`, which
  write the projections, still emit them as before. Documented in the
  manual's `status` and `audit` reference.

- **`proposal-implementation`'s docs name the checklist holder it declares.**
  `SKILL.md` (the checklist doctrine, the `agreements` status row and the
  `close` refusal row) and `references/usage.md` still called the holder
  `AGREEMENTS.md`, a name from one early commit; the profile declares
  `AGREED.md`, which is the file `settle` writes. A new drift test checks that
  every `*AGREE*.md` a skill's docs spell is a holder some implementation
  profile declares.

- **`materialize --authored`/`--adopt` say which paths they accept.** Naming
  any other path refused `NOT_A_KIT_DESTINATION` with "is not one of this
  stage's kit destinations" and nothing else, and no doc listed the set. The
  refusal detail now lists every accepted path (for `--authored`, including a
  file the objects stage recorded under a `--module` name), and
  `proposal-implementation`'s `references/usage.md` lists the set under "The
  sealed set", kept equal to the engine's `all_kit_destinations` by a test.

- **`papersmith implement` says what it bridges and what it does not.** The
  bridge runs nine of the engine's commands (`env`, `name`, `plan`, `apply`,
  `admit`, `handoff`, `compose`, `probe`, `verify`), and its `--action
  materialize` was an undocumented alias of `apply` — the layout migration —
  while the engine's own `materialize --stage/--authored/--adopt` was
  unreachable through it. The alias keeps working and now prints a note on
  stderr saying which command it runs and how to reach the engine's
  `materialize`; an unsupported action is refused naming the bridged commands
  and the direct `implementation_cli.py` route; `--action`'s help lists both.
  The manual's `papersmith implement` section lists the direct-only commands
  (a test keeps it equal to the engine's `COMMANDS` minus the bridge).
- **Direct engine use documents its two inputs.** `proposal-implementation`'s
  `SKILL.md` and `references/usage.md`, `experimental-implementation`'s
  `SKILL.md` and the manual now state that a hand-set
  `IMPLEMENTATION_DOMAIN_PROFILE` must be absolute
  (`IMPLEMENTATION_DOMAIN_PROFILE_NOT_ABSOLUTE`), and define the `--session`
  id the ledger-writing commands require: chosen by the caller, one per
  working session, one shell-safe token, stamped verbatim as attribution and
  never validated.

- **The `sota-grapher` agent runs the atlas checker with the pool.** Its
  repair loop ran `check_atlas.py sota-pool/atlas.json` without `--pool`, so
  the quote-fidelity guard added to the checker never ran inside the stretch
  that draws the quotes. The agent now runs
  `check_atlas.py sota-pool/atlas.json --pool sota-pool/candidates.json`; the
  OpenCode, Pi and `.agents` projections are regenerated from it, and a test
  reads every agent definition that runs the checker on the atlas.

- **`resolve` reads the year arXiv and Crossref send.** `paper_resolve.py`
  hard-coded `year: None` for both, although an arXiv entry carries
  `<published>` and a Crossref record carries `issued`/`published`
  date-parts, so every `refs.bib` entry resolved through them lacked a year
  and the plausibility pool had to derive one by hand. arXiv now reports the
  year of `<published>`; Crossref reports `issued`'s year, else
  `published`'s. A missing, `null` or non-integer date still reports `null`.
  Documented in `plausibility`'s `SKILL.md`.

- **Every skill that delegates to a generated agent says what to do when the
  agent cannot be spawned.** Only `proposal-implementation` and
  `paper-writing` covered a harness without sub-agents, and none said to
  follow the agent's own definition. Each of the eight skills an agent binds
  to now carries "When a delegated agent cannot be spawned": perform the
  stretch inline by following `.claude/agents/<name>.md` as written, within
  its `tools:` line, and say so in the reply (`paper-writing` adds that an
  inline audit is not independent of the draft). A test derives the
  agent-to-skill binding from each agent's `Skill:` line.

- **`papersmith ingest` says it takes PDFs only, and where other material
  goes.** A non-PDF path or URL was refused with "must be a PDF path" and no
  way forward. Both refusals now name the two `proposal-deliberation` routes
  for material that is already text: `guidance/paper-guide/` to seed a new
  proposal (`CREATE_INITIAL_REVISION`), and `proposals/` +
  `ADOPT_INITIAL_REVISION` for a draft that should become v1 as written.
  Documented in `paper-ingestion`'s `SKILL.md` and the manual's `ingest`
  reference.

- **The manual no longer gives line counts for the implementation launcher.**
  The `experimental-implementation` section said the launcher was 24 lines
  and the profile 278; they are 65 and 352. The counts are dropped rather
  than updated, so they cannot go stale again, and the launcher's row now
  says it also refuses a sibling skill's profile
  (`IMPLEMENTATION_DOMAIN_PROFILE_SIBLING`, exit 2).

- **`upgrade-project` describes the `.gitignore` managed block.** Its
  `SKILL.md` said only that hand-edited files outside the protected patterns
  are replaced, which since the managed block was added is no longer true of
  `.gitignore`. It now says that `upgrade` re-renders only the block between
  the two marker lines and keeps every line outside it, how a pre-0.14.0 file
  is converted, and that malformed markers leave the file untouched and
  reported as unsynchronized.

- **`INITIAL_IDEA_SINGLE_SENTENCE` says what is missing.** The refusal of a
  one-sentence idea came with the message for an empty one ("Provide a
  non-empty idea in instruction."). It now says the idea needs at least two
  sentences (title and section heading), what ends a sentence, and that
  nothing was written. Both deliberation skills share it.

- **`papersmith deliberate --action adopt` runs `ADOPT_INITIAL_REVISION`.**
  The bridge listed every engine operation except adoption, so `--action
  adopt` and `--action ADOPT_INITIAL_REVISION` were refused as unsupported and
  the operation was reachable only through a raw `--request`. The alias passes
  `--revision` as `sourceFilename` and, like every operation but `status` and
  `resolve`, needs `--instruction`; a missing `--revision` is refused before
  the engine starts. The bridge still has no `--dry-run` flag; the preview is
  a raw `--request` carrying `"dryRun": true`, which the bridge passes through
  unchanged (README). A test now reads the engine's operation list and fails
  if any operation has no bridge route.

- **An experiments v1 no longer pastes the proposal's reserved marker.**
  Every published proposal revision opens with the engine's reserved artifact
  marker line, and the experiments domain reads `proposals/` as a source. v1
  pasted that line verbatim. Since v1 runs the successor's pre-publish
  validation, `CREATE_INITIAL_REVISION` was refused
  (`INITIAL_REVISION_CANDIDATE_VALIDATION_FAILED`, `initial-candidate-limit`)
  whenever a proposal fitted in the source window, which is the normal flow,
  and the message asked for a repair of a source that cannot be repaired. In
  0.13.0 the v1 was written, and no successor could ever be accepted from it.
  The source window now neutralises every reserved marker it loads, in both
  deliberation skills and in a chat's first turn: a marker comment line is
  removed, any other occurrence of a reserved marker name becomes plain text,
  and NUL bytes are dropped. The `sourceWindow` entry for that document
  reports `reservedMarkersRemoved`. The validation itself is unchanged and
  still refuses a v1 or successor carrying a reserved marker.
  A v1 written by 0.13.0 keeps its bytes. A successor that keeps its copied
  markers is refused at preview with `successor-copied-artifact-marker`, which
  names the sections that hold them and the repair. A successor that replaces
  those sections without the marker lines is accepted: a field that only reads
  the source (`oldText`, `anchor`) may span a copied marker line, and the
  accept turn's source read accepts exact copied marker lines, never any other
  reserved byte. Every preview refused by that pre-publish validation now
  carries `nextAction: "repair_candidate"` and one blocker with the rule's
  code, message and repair step, where it used to answer only
  `CANDIDATE_VALIDATION_FAILED` with `nextAction: "inspect_error"`.

- **A shared target's headline fidelity judges only its own lineage.** On a
  target both implementation skills share, `__implementation__.revision` maps
  one revision per document label, and each skill's modules carry their own
  lineage's revision. The whole-tree `fidelity.staleModules` compared every
  module against this skill's revision, so the other skill's module read
  "bound to an older revision, but none of its sections moved" and
  `fidelity.status` was `drift` for both skills, while `fidelityByDocument`
  read `ok` for both documents. main's engine shows the same with a
  single-string binding (the only form it reads; it crashes on the mapping).
  A module whose revision is in another label's filename family is now
  listed in `fidelity.otherLineageModules` (`module`, `label`, `revision`)
  and kept out of `staleModules`, `drift` and the headline. A module of the
  skill's own lineage goes stale as before, and a bare-string binding is
  unchanged.

- **A refused `position` or `settle` writes no holder.** On a product folder
  with no declared holder yet, both commands wrote the holder's scaffold
  (`# Agreed` / `## Ladder`) first and checked their arguments after, so a
  call refused `POSITION_TARGET_LEVEL_REQUIRED` (exit 2) left an empty holder
  behind, and so did `POSITION_TARGET_LEVEL_UNKNOWN`,
  `POSITION_LEVELS_UNDECLARED`, the record checks, and every `settle` refusal
  past holder resolution (`SETTLE_HEADING_ABSENT`, `SETTLE_TEXT_ABSENT`, ...).
  Pre-existing on 0.13.0. The scaffold is now the base the write is spliced
  into and reaches the disk with it, under the same compare-and-swap; a
  refused call leaves the tree byte-identical.

- **A witness-less agreement can be placed by `settle`.** Placing a line
  needed `--about` and an answered discussion, and `settle --done
  --unwitnessed` closes only a line that exists, so a scoping decision with
  no position sequence had to be written into the holder by hand.
  `settle --under <heading> --unwitnessed --reason <why> --text <line>` now
  places it, unticked and bound to no discussion, and logs the reason
  (`about: null`, `unwitnessed: true`, `done: false`). `--about`, `--witness`
  and `--supersedes` are refused with it (`SETTLE_UNWITNESSED_CONFLICT`),
  `--reason` stays required, and closing the line is still the separate
  `--done --unwitnessed` act. Only that closing act is named under
  `agreements.witness.decided`.

- **The board now lists the agents that work in each tramo, and it was missing
  three.** `AGENT_STAGES` carried 16 of the 19 shipped agent definitions, and the
  ones it lacked were exactly the plausibility ones — `sota-scout`,
  `sota-grapher` and `novelty-screener` — so the board's Plausibility tramo
  showed no agents while the flow drawing beside it showed three. Nothing failed,
  because an unmapped agent is dropped in silence. A test now holds the mapped
  set equal to the shipped set, so the next agent that nobody maps fails the
  build instead of disappearing from the board.

### Added

- **Antigravity CLI (`agy`) harness portability and tooling alias.** `papersmith init`
  and `papersmith upgrade` now accept `--tools agy` as an alias for `antigravity`,
  enabling direct projection of Google Antigravity configuration files (`.agents/AGENTS.md`
  and `.agents/skills/`) without duplicate tool registration errors when combining flags.
  Added `scripts/gen-agy.py` as an alias entrypoint for `scripts/gen-antigravity.py`.
  Remote execution guard hooks (`refuse_offpath_push.py`) support Antigravity's `PreToolUse`
  event payload and JSON allow/deny output format, and Antigravity setup instructions
  are documented in `docs/guard-hooks.md` and `docs/mcp.md`.
- **A populated 0.13.0 workspace fixture, and a test that upgrades it.**
  `tests/fixtures/workspace_v0_13_0/` holds a workspace produced by the
  0.13.0 release itself (`scripts/build-v0_13_0-fixture.py` drives that
  tree's own CLI and engines): two managed proposal revisions and one
  experiments revision with their receipts, state and locks, and an
  implementation target with its scaffold receipt and seal file, both
  implementation skills' holders with settled items, and their position
  ledger. `tests/test_upgrade_v0_13_0_workspace.py` upgrades it with the
  current CLI and asserts that nothing it holds changes except the listed
  `.papersmith/` records, that every registered migration applies or is
  already satisfied, that `audit --check-drift` is clean, and that the
  deliberation consistency audit and both implementation `verify` runs still
  read what 0.13.0 wrote. `tests/fixtures/README.md` documents how it is built
  and stored.
- **`CREATE_INITIAL_REVISION --dry-run`: see the first revision before it
  exists.** A successful creation leaves
  `<sidecarRoot>/locks/initial-revision.lock` in place for good (the
  slug-independent single-winner guard), so the only way to see v1's filename,
  derived headings and canonical-form verdict was to create it, after which
  every further attempt is refused. `cli.mjs --dry-run` (or `"dryRun": true`
  in the request) runs every check and the composition and returns
  `status: "preview"` with the would-be `targetFilename`, `canonicalMetadata`
  and composed `markdown`, without taking the lock or writing anything. A
  present lock is reported as the `MANAGED_PROPOSAL_ALREADY_EXISTS` the real
  call would meet and is never touched. `dryRun` on any other operation is
  refused `DRY_RUN_UNSUPPORTED` rather than ignored. Existing locks are neither
  removed nor reinterpreted. Documented in both deliberation skills' `SKILL.md`
  and `references/usage.md`.
- **A successor receipt can record why the change was made and who decided
  it.** Receipts kept only an `instructionHash`, so a published revision could
  not say why it existed or whether a person or an agent took the call.
  `CREATE_SUCCESSOR` accepts two optional fields, `rationale` (at most 2000
  characters) and `decider` (`agent` or `human`), and the successor's receipt
  records them verbatim beside the hash. Malformed values are refused
  `DECISION_RECORD_INVALID` at the preview, and either field on another
  operation `DECISION_RECORD_UNSUPPORTED`. Documented in both deliberation
  skills' `SKILL.md` and `references/usage.md`.
- **`ADOPT_INITIAL_REVISION`: adopting an existing document as v1 gets the
  same state, receipt and validation as creating one.** Both deliberation
  skills offered "adopt it as v1" and the only way was by hand (prepend the
  marker, rename the file), which left no committed state and no receipt
  (`runConsistencyAudit` reported `MISSING_MANIFEST`) and skipped the
  canonical-form gate and pre-publish validation, so a document breaking the
  domain's rules entered the lineage unexamined. The new operation, with
  `sourceFilename` naming an unmanaged `.md` in the managed directory, runs
  that gate and publishes the file's bytes through the creation path itself
  (lock, exclusive write, state, receipt with `operation:
  "CREATE_INITIAL_REVISION"` and an additive `adoptedFrom`), named after its
  first `# ` title; the source is left in place for the agent to back up. With
  `sourceFilename` naming an old hand-adopted v1 it is the explicit repair
  path: after the same gate it writes that revision's state and receipt,
  bytes untouched, and refuses one that already has a receipt
  (`ADOPTION_ALREADY_RECORDED`). Accepts `--dry-run`. Documented in both
  deliberation skills' decision trees, operation tables and usage.
- **An audit that found nothing can be ruled on.** `admit` refused
  `NO_FINDINGS` whenever `tests/findings.py` declared an empty list, so a
  target whose audit found no defect could never record it and `verify` stayed
  at `audit: none`, the answer a never-audited target gets. `admit
  --no-findings` now records an empty ruling (`"findings": {}`,
  `"noFindings": true`) bound to the revision's bytes; `verify` reads it as
  `audit: ok` with an additive `noFindings` key, and as `incomplete` once the
  revision moves. Plain `admit` on an empty list still refuses `NO_FINDINGS`
  (its detail now names the flag), and the flag with findings declared refuses
  `FINDINGS_DECLARED`. Shared by `experimental-implementation`, which runs the
  same engine. Documented in `proposal-implementation`'s `SKILL.md` step 11
  and `references/usage.md`.
- **A defect that lives in the prose can be declared as a finding.** A
  finding's correction was only expressible as one numbered equation rewritten
  in place: the kit's `test_audit.py` required a non-empty `remedy_equations`,
  `compose` substitutes at the equation's own `\tag{n}`, and `verify` kept
  asking for a `remedy_block` that nobody can write for a sentence with no tag.
  A finding may now declare `"remedy_in_prose": True` with its remedy locus
  list empty and no `remedy_block`: it is admitted on the same notation and
  adoption checks, never listed under `localRemediesNotWritten` (so no
  `toDiscuss` entry), and `handoff` defers it as `prose-remedy` to a
  deliberation session of its own. Declaring it beside remedy loci, or with a
  value other than `True`, is ruled inadmissible; without the flag an empty
  locus list reads exactly as before. The kit's `findings.py` documents the
  field and `test_audit.py` accepts it. Shared by `experimental-implementation`.
  Documented in both implementation skills' `SKILL.md` and
  `proposal-implementation`'s `references/usage.md`.
- **An experiments document can declare a proposal claim out of scope.**
  `agree` reported every declared claim no experiment cites as
  `untested:<id>`, and the only way past one was `--acknowledge
  untested:<id>`, request-scoped by design and so retyped on every call, with
  nothing in either document recording the decision. The shared experiment
  convention (`skills/_core/conventions/experiments.json`) now registers an
  `outOfScope` marker, `[out-of-scope:<id>]`; the experimental profile's
  crossing reads it (an optional `cross_citation.out_of_scope` pattern, held to
  the one-group rule), and `agree` subtracts a declared, uncited claim marked
  that way from `untested` and echoes it under `outOfScope`. The marker clears
  nothing else: a citation to an undeclared claim stays `absent`, a marker
  naming an undeclared claim subtracts nothing, and a document without one
  reads exactly as before. Documented in `experimental-deliberation`'s
  `SKILL.md` (where the document is written) and `experimental-implementation`'s
  `SKILL.md` and `references/usage.md`.

- **`paper-ingestion` can OCR every page instead of trusting a poor text
  layer.** Marker rebuilds digital tables from the PDF's own text layer
  (`tables_pdftext`) in both `fast` and `balanced` mode, so a text layer that
  is present but poor produced confidently garbled tables and switching
  `--mode` could not avoid it. `extract_pdf.py --force-ocr` (or
  `force_ocr: true` under `paper_ingestion:` in `papersmith.yaml`) hands
  Marker its `force_ocr` option: no text layer is extracted and every page,
  tables included, is rebuilt by OCR. Off by default; a non-boolean
  `force_ocr` is a configuration error reported before any model loads.
  Documented in the skill's `SKILL.md` ("Tables from a poor text layer") and
  the manual.

- **`walk` commits under a subject the target's convention accepts.** The
  walker commits what each step produced (`step` refuses on a dirty tree), and
  the subject was fixed at `walk: <step>`, so a target enforcing Conventional
  Commits through a hook or a lint refused the walk's commits or carried
  history its own policy rejects. `walk --commit-template '<subject>'` now
  shapes it, with `{step}` as the one placeholder (`chore(walk): {step}`).
  The default stays `walk: {step}`. A template with no `{step}`, any other
  brace, or more than one line is refused `WALK_COMMIT_TEMPLATE_MALFORMED`
  before anything runs. Shared by both implementation skills; documented in
  `proposal-implementation`'s `SKILL.md` and `references/usage.md`, and in
  `experimental-implementation`'s `SKILL.md`.

- **The plausibility checker can hold every quote to its abstract.**
  `check_atlas.py` certified shape only, so a paraphrase or an invented
  sentence dressed as a quote ran green. `check_atlas.py <atlas> --pool
  sota-pool/candidates.json` now requires each planet's `evidence.origin` to
  name a pool candidate (`identifier`, `source_url` or `url`;
  `EVIDENCE_ORIGIN_NOT_IN_POOL`), that candidate to hold an abstract
  (`EVIDENCE_ABSTRACT_MISSING`), and the quote to be a verbatim substring of
  it (`EVIDENCE_QUOTE_NOT_IN_ABSTRACT`); whitespace runs compare collapsed,
  nothing else is normalized. An unreadable or malformed pool exits 2. The
  plausibility `SKILL.md` documents the invocation and, measured from
  `paper_resolve.py`, what each resolver cannot give the pool: Crossref never
  returns an abstract (and reports no year), arXiv reports `year: null` and
  `venue: "arXiv"`.
- **`paper-writing` says which language its blocks are written in, and it is
  English.** Nothing in that skill stated it, so the answer was whatever language
  the session happened to be speaking. `proposal-implementation` has declared the
  split for its own artifacts for releases — *"Every artifact stays English ...
  The conversation does not."* — and the skill that writes the manuscript was the
  exception. A manuscript written in a language nobody chose is a defect that
  stays invisible until someone who was not part of the conversation reads it.
- **A prose pass, with a list it may not touch.** A written block can be edited
  for prose --- vocabulary, phrasing, sentence rhythm, the connective between two
  sentences. It may not change a citation or its identifier, a number or
  statistic, the methodology as stated, or the technical terms that block's
  contract names; changing one of those is a **failure rather than a warning**,
  the same class `UNBOUND_SENTENCE` and `SPAN_NOT_IN_SOURCE` already catch.
  It is opt-in, it never writes to `main.tex` itself --- its output goes through
  `open` and `substitute`, so the engine's proof that not one byte outside the
  target block moved still holds for it --- and it runs as a checklist with
  nothing installed, so an operator-wired humanizer is an accelerator inside the
  contract rather than a prerequisite for it.
  **What it is not:** a way to lower an AI-detection score. It adds no digressions
  to read as humanly edited and changes no claim. A rewrite shaped so that a
  classifier reads the text differently is shaped by something other than the
  evidence, and this forge's invariant is that every claim is tied to its own.
- **`plausibility` gains its acceptance gate.** The third stretch ends at the
  plausibility report, and the ranked top 5 it hands to the ingestion stage is a
  list of PDFs somebody is about to be sent looking for. Nothing approved that
  list before the next stage acted on it. The gate is deliberately narrow: it
  approves the reading and not the idea, and this skill publishes and files
  nothing by design. Every re-screen is a new reading and carries its own gate,
  because an earlier acceptance of an earlier report is not an acceptance of this
  one — and presenting the report while proceeding anyway is the failure the
  section exists to prevent.

### Changed

- **Workspace support policy: a live workspace is upgraded, never
  re-initialized.** This supersedes the 0.8.0 note "existing workspaces are
  not migrated; re-run `papersmith init` in a fresh workspace", which would
  discard a paper's ledgers, receipts, seals and managed revisions. From
  0.14.0 on, every release that changes the shape of something a workspace
  already holds ships, in the same release, a migration in `upgrade`'s
  registry or a compatibility read that keeps the old shape reading, and says
  which under Behaviour changes. Workspaces recorded at 0.12.0 or later (the
  first release with artifact migrations) are supported; older ones still
  upgrade, but pre-0.12.0 shape changes have no migration (0.8.0's
  `.antigravity/` files are not removed). Documented in `docs/releasing.md`
  ("Workspace support policy"), the `upgrade-project` skill and the manual.

### Behaviour changes

- `admit` returns a new `adopted` map (present only when some finding is
  adopted), and `tests/admissibility.json` carries
  an optional `adopted` key on each adopted finding's verdict. Both are
  additive: rulings written by 0.13.0 carry no such key and keep reading
  unchanged, so no migration is needed.
- `verify`'s `audit` gains an `adopted` map, present only when some finding is
  adopted. A target whose only blocker was
  an adopted finding now reads `audit: ok` instead of `incomplete` or
  `needs-deliberation`.
- Under a profile declaring more than one document, adoption is read from the
  document(s) a finding names, the same text `admit` already checked the
  marker against, instead of always from document 0.
- A target holding the other implementation skill's declared holder (and no
  holder of this skill's own) no longer refuses `HOLDER_UNDECLARED` on
  `position --sequence`, `position --reconcile` or `settle`: the write creates
  this skill's declared holder with its scaffold and leaves the sibling's file
  byte-identical. Workspaces that already created their own holder by hand
  keep resolving it as declared; no migration is needed.
- `verify`'s `agreements` (and the same reader in `close`) no
  longer counts the other implementation skill's declared holder: a target
  whose only checklist is the sibling's now reads `agreements: absent` instead
  of the sibling's items, and a new `siblingHolders` list names the skipped
  file. The key is present only when such a file exists, so other targets read
  byte-identically. The position section likewise reads `absent` until this
  skill installs its own block, instead of the sibling's.
- `probe` on a target with no prior-work package under `src/` and a declared
  `__steps__` flow now answers `pilot-first` or `pilot-decisions` where it
  used to answer `nothing-to-compare`, and publishes those rungs' questions
  in `resolve` and `toDiscuss`. Targets that declare no flow, or whose pilot
  is complete and every step decided, still read `nothing-to-compare`. No
  stored artefact changes shape; no migration is needed.
- `verify`'s `fidelity.missingProvenance` no longer names
  `src/<Package>/report_digest.py` while it is unmodified, so a target whose
  only provenance gap was the seal now reads a non-`drift` fidelity status.
  Existing 0.13.0 targets benefit without any action: the exemption also
  accepts the bytes their own scaffold receipt recorded. The receipt shape is
  unchanged; no migration is needed.
- `close` on a target declaring no flow now records the close (status
  `closed`, `positionOwed: false`) where it used to refuse `POSITION_ABSENT`.
  A target declaring any part of a flow still refuses, and the detail now
  names what it declares. `positionOwed` is absent whenever a position was
  owed.
- `verify`'s `agreements.witness` gains `decided` (lines closed by `settle
  --done --unwitnessed`, with reason, session and time) and `handTicked`
  (ticked witness-less lines with no such record), each present only when
  non-empty. Lines ticked by hand in a 0.13.0 holder keep counting as
  settled and stay under `unwitnessed`; they are now also named under
  `handTicked`. The `settle` ledger event and response carry `unwitnessed`
  and `reason` only on the new act. Additive; no migration is needed.
- `SETTLE_NOT_WITNESSED`'s detail and question now name `--unwitnessed` for a
  line no test could witness. Three new refusals: `SETTLE_UNWITNESSED_CONFLICT`,
  `SETTLE_REASON_REQUIRED` (a work state whose question asks the operator
  why) and `SETTLE_WITNESS_PRESENT`.
- `proposal-deliberation` and `experimental-deliberation`: a successor
  preview whose candidate the accept turn would refuse now answers `blocked`
  / `CANDIDATE_VALIDATION_FAILED` instead of `awaiting_acceptance`; the
  validation carries the accept turn's refusal under `candidateValidation`,
  `results.prePublish` and `prePublishApplicable`. Such a token could never
  be spent, so no publishable flow changes.
- `CREATE_INITIAL_REVISION` refuses a composed v1 that fails the structural
  pre-publish validation (oversized or reserved bytes, malformed display
  blocks, a heading fused into prose outside code) with
  `INITIAL_REVISION_CANDIDATE_VALIDATION_FAILED` and `nextAction:
  repair_candidate_markdown`, where it used to publish a v1 that blocked
  every successor. A heading marker inside a code span now passes at all
  three points. Existing managed revisions, receipts and ledgers are not
  re-validated and keep reading; a 0.13.0 v1 that carries an inline-code
  `## ` becomes able to publish successors. No migration is needed.
- `experimental-implementation` reads experiments documents in three forms:
  the canonical heading carrying `[exp:<id>]`, and both legacy forms (a bare
  `## N`, and `## N` wrapping an `[exp:<id>]` heading). Managed revisions are
  never rewritten: a 0.13.0 experiments document keeps every id it declared
  (`N`), and a legacy dual block also declares its nested `<id>`, so findings,
  `__provenance__` claims and `admissibility.json` rulings that cite `N` keep
  reading, and new ones may cite `<id>`. Inside one legacy block both ids name
  the same experiment: `compose` accepts a replacement carrying both (a new,
  optional `block_locator.block_aliases` profile leaf, off unless declared;
  `proposal-implementation` does not declare it and is unchanged). The
  migration is a compatibility read; no workspace artefact changes shape and
  no `upgrade` migration is needed.
- `__implementation__["revision"]` accepts a mapping keyed by document label.
  A bare string keeps its meaning (the reading skill's own document) and reads
  exactly as before under both skills; nothing rewrites existing declarations,
  and the engine still writes `"revision": ""` into new scaffolds (only the
  comment above it changed). A mapping without the reading skill's label
  leaves that skill's revision unanswered (never another lineage's name): with
  empty `premises` the declaration reads `undeclared` with a detail naming the
  label, otherwise `materialize --stage objects` refuses
  `OBJECT_MAP_NOT_APPROVED` naming `revision`. A non-string value under the
  label reads `undeclared`. The reader's contract carries the full mapping as
  `revisionByDocument`. Declarations live in target repositories under
  `implementations/`, not in the workspace kit, so no `upgrade` migration
  applies.
- `papersmith init` and `papersmith upgrade` refuse (exit 1) when the kit
  they resolve is a checkout or `PAPERSMITH_KIT_ROOT` tree with uncommitted
  changes under its shipped paths, or whose git state cannot be read. Users of
  an editable install with local edits will meet this; commit the edits, or
  pass `--allow-dirty-kit` (`PAPERSMITH_ALLOW_DIRTY_KIT=1` is the same
  override, used by the test suite). Wheel installs are unaffected unless the
  wheel was built from a dirty tree.
- A workspace created by 0.13.0 or earlier has no kit-source record:
  `status` reports `Kit source: unknown (recorded before 0.14.0)` until the
  next `upgrade`, which writes it. Nothing else changes shape and no migration
  is needed; the record is not a framework-managed file, so `audit
  --check-drift` and `status`'s drift list do not report it.
- `papersmith run` on a `local` target now runs the profile's command with
  `PYTHONDONTWRITEBYTECODE=1`, so the job writes no `.pyc` files (into the
  workspace or the target it imports); imports are recompiled on each run.
  No stored artefact changes; no migration is needed.
- After an `upgrade` that moves the version marker, the routing docs name the
  new version in the same run. No stored artefact changes; no migration is
  needed.
- The workspace `.gitignore` changes shape on the next `upgrade`: the
  framework's lines move into a block between two marker lines, and lines the
  workspace added stay below it. It now ignores `.proposal-deliberation/`,
  `.experimental-deliberation/`, `backup/proposals/` and
  `backup/experiments/`. No registry migration is needed: `upgrade` re-renders
  `.gitignore` on every run, and that render now merges into the existing file
  (converting a 0.13.0 file as described under Fixed) instead of replacing it,
  which `tests/test_workspace_gitignore.py` checks against the 0.13.0
  fixture. Ignoring a path does not untrack it: a workspace that already
  committed engine state keeps it in git until `git rm -r --cached
  .proposal-deliberation .experimental-deliberation` is run, which is the
  user's call.
- The plausibility agents' `resolve` calls cache under `sota-pool/metadata/`
  instead of `paper/.paper-writing/metadata/`. Caches an earlier run already
  left under `paper/` are valid paper-writing caches (same record, same key)
  and keep reading; nothing moves them and no migration is needed. A
  workspace that wants them gone can delete
  `paper/.paper-writing/metadata/` while no paper has been started.
- `verify`'s `fidelity.drift[].changedSections`/`touchedSections` and
  `fidelity.benchmark.changedSections`/`armsReached` now list identifier,
  dotted and label-only sections. A change inside `3.1` reports both `3` and
  `3.1`. A drift entry whose sections now resolve reads
  `sections it declares have changed` where it used to read `bound to an older
  revision, but none of its sections moved`. A numbered parent's digest covers
  the same lines as before, so existing numbered `__provenance__` references
  keep matching what they matched. Under `experimental-implementation`,
  sections are experiment ids (`E1`) and legacy `## N` numbers. The
  implementation profile gains an optional `documents[N].section_heading`
  leaf (refused as `IMPLEMENTATION_DOMAIN_PROFILE_INVALID_SECTION_HEADING`
  when malformed; a profile that does not declare it reads no sections). This
  is reader-side only: no stored artefact changes and no migration is needed.
- `settle --under` appends after the section's last item instead of placing
  the item first. In a holder that 0.13.0 wrote newest first, the existing
  lines stay where they are and new items follow them, so the section reads
  as the old newest-first run followed by an oldest-first run. Nothing is
  reordered or rewritten. A section whose only items are the position
  block's receives the item right after the block. `settle --reverse` with no
  `## Reversed` heading now adds one at the end of the file instead of
  refusing `SETTLE_HEADING_ABSENT`, a code that path no longer raises. More
  than one heading still refuses `SETTLE_HEADING_AMBIGUOUS`. Holders and
  ledgers keep their shape, so no migration is needed.
- `verify`'s `position.attainedLevel` for a sequence with no leveled witness
  is the header's `targetLevel` instead of the ladder's top rung. `gate` and
  the launch menu read the same value. On a ladder of three or more rungs, a
  launch from such a position now needs the position to aim at the launch
  rung (`levels[-2]` or above). One aimed at a lower rung refuses
  `RUNG_NOT_ATTAINED` where it used to pass, and re-sealing with
  `position --target-level <rung>` is the exit, which the rung-skip rule
  allows for such a sequence. Sealing is otherwise unchanged. Nothing stored
  changes shape and no migration is needed.
- `verify`'s `prose.staleRevisions` and `prose.unresolvedSymbols` list fewer
  entries for targets whose holders carry a position block, witness tokens or
  a `## Reversed` section. Both keys were report-only and never moved a
  status. This changes the reading only: no migration is needed.
- Running either implementation launcher with `IMPLEMENTATION_DOMAIN_PROFILE`
  set to the other implementation skill's `impl_profile.py` now refuses
  `IMPLEMENTATION_DOMAIN_PROFILE_SIBLING` instead of running under that
  profile. Unset the variable. Nothing stored changes and no migration is
  needed.
- `verify` no longer lists an executed kit notebook under
  `structure.scaffoldDrift` or `structure.harnessDrift`, and new receipt
  entries for notebook destinations carry an extra `writtenSourceSha256` key.
  The key is additive: receipts without it keep reading (full bytes, or the
  source content rebuilt from the kit for an engine-written entry), so no
  migration is needed. A legacy `authored` or `adopted` notebook entry still
  drifts on execution until its next `materialize --authored`.
- Unmeasured `@step` entries in a position state's `unmeasured` list carry
  two new keys, `reason` and `digestScope`; the `sequence` entries and every
  verdict are unchanged. Step events keep their digest, so marks recorded by
  0.13.0 read exactly as before. No migration is needed.
- `search.costForecast` and `projectedCost` gain `parallelism`,
  `contention` and `basis` (and `parallelismMalformed` when that key is
  unreadable) wherever they carry a projection; `projectedSeconds` is
  unchanged. Search records are read, never rewritten, so no migration is
  needed.

- Locus queries resolve differently only where they were wrong: a word that
  matched part of a heading word no longer matches (`O1` vs `O10`); a query
  naming an outer heading exactly (`Data`) now resolves to it instead of a
  nested heading sharing the word; a query whose candidates nest within the
  gate's margin blocks and lists both instead of silently picking the
  innermost; and a query opening with `#` level marks only considers headings
  of that level. Entry ids, labels and tags (the non-successor resolver) are
  untouched. A blocked `RESOLVE_TARGET` result gains a `candidates` array;
  managed revisions, receipts and locks are not read differently, so no
  migration is needed.

- A `CREATE_SUCCESSOR` preview, its published result and the successor's
  receipt gain an optional `staleCompanionReferences` array, present only
  when the successor names another revision's companion artifact. Receipts
  written by 0.13.0 carry no such key and keep validating on read; no
  existing revision is rewritten and no migration is needed.

- A file under `<Name>/Notebooks/` that is not a JSON notebook object now
  yields a `verify`/`probe` payload (the notebook `unreadable`, listed under
  `unsealed`, notebooks verdict `drift`) where 0.13.0 exited 1 with a
  traceback. Nothing on disk is read differently; no migration is needed.

- `papersmith status` prints `published` (or `edited-after-publication`)
  where it printed `draft` for a revision the engine published, and its JSON
  `proposal` object gains a `receipt` key (`null`, or `operation` and
  `document_matches`). Nothing on disk is read differently or rewritten; no
  migration is needed.

- `env` appends `.venv/` and `*.egg-info/` to the target clone's
  `.git/info/exclude` (once; its JSON gains `excluded`), and a `.gitignore`
  block authored by `apply` or `materialize --stage scaffold` gains
  `*.egg-info/`. Existing `.gitignore` files are not rewritten, the scaffold
  gap list is unchanged (so `verify` reads an existing target exactly as
  before), and no receipt or ledger changes; no migration is needed.

- `probe`'s `backend` gains `declared` and `source`, and two states
  (`declared-unmet`, `unrecognized-backend`) that only a target stating
  `__backend__` can reach; an existing target states nothing and reads
  exactly as before. `env` gains `--torch`/`--torch-version` and a `torch`
  key (`{"variant": null, "args": []}` without the flag). A newly
  scaffolded target gets the backend-neutral `conftest.py`/`sweep.py` and a
  `pyproject.toml` with `dependencies = []`; files already in a target are
  never rewritten and their receipts are untouched, so no migration is
  needed.

- `papersmith.yaml` is the user's and `upgrade` never rewrites it, so a
  workspace initialized before 0.14.0 keeps its `smoke_and_invariants`
  profile. Where that profile's `implementations/{paper_slug}` names a
  directory that does not exist, `papersmith run` now refuses before
  dispatch and names the edit (`{target}`, `{target_python} -m pytest`);
  where it exists, the profile runs exactly as before. A `--dry-run` of such
  a profile, and every run of a profile naming the new placeholders, records
  a `target_resolution` key in its ledger row. No migration (user-owned file).

- An `IMPLEMENTATION_DOMAIN_PROFILE` naming the other implementation skill's
  profile from a different skills tree now exits `2` with
  `IMPLEMENTATION_DOMAIN_PROFILE_SIBLING` where 0.13.0 ran against it.
  Nothing on disk is read differently; no migration is needed.

- A v1 created by `CREATE_INITIAL_REVISION` from now on carries headings
  without terminal punctuation (`# Title`, not `# Title.`). Existing managed
  revisions are never rewritten and keep their headings; an idea whose two
  sentences differ only in their terminal punctuation is now refused with
  `INITIAL_IDEA_SINGLE_SENTENCE`. No migration is needed.

- Through `cli.mjs`, an `instruction` longer than 65,536 characters (an idea,
  for `CREATE_INITIAL_REVISION`) is now refused with `INSTRUCTION_TOO_LONG`
  where 0.13.0 accepted it. The successor preview and the first revision's
  result gain an additive `instructionBudget` key. Nothing on disk changes; no
  migration is needed.

- A deliberation request carrying `dryRun` on an operation other than
  `CREATE_INITIAL_REVISION` is now refused with `DRY_RUN_UNSUPPORTED` (nothing
  runs); 0.13.0 ignored the unknown field and executed the operation. Existing
  creation locks are untouched; no migration is needed.

- `CREATE_INITIAL_REVISION` results gain additive `sourceWindow` and, when a
  source was cut or left out, `warnings` keys; the default window (4000 bytes)
  and what v1 contains for a given set of sources are unchanged. A request
  carrying `sourceWindowBytes` outside 1..262144, or on another operation, is
  refused. No migration is needed.

- `experimental-deliberation` now accepts digits in the body of a table whose
  first header cell is `Parameter(s)` or `Hyperparameter(s)`; such a document
  was refused by 0.13.0. Every other table is judged exactly as before, and
  published revisions are unaffected. No migration is needed.

- Successor receipts may carry two new optional keys, `rationale` and
  `decider`, only when the request supplied them. The change is additive:
  receipts written by 0.13.0 carry neither and keep validating and reading
  unchanged, so no migration is needed.

- A first revision adopted by hand in 0.13.0 (no state, no receipt) keeps
  reading unchanged and is never rewritten by `upgrade`; the consistency audit
  still reports `MISSING_MANIFEST` for it until `ADOPT_INITIAL_REVISION` is run
  on it explicitly, which writes the state and a receipt carrying
  `adoptedFrom`. `ADOPT_INITIAL_REVISION` joins the CLI's accepted operations.
  No migration is needed.

- `admit` accepts `--no-findings`, and `tests/admissibility.json` may carry an
  additive `noFindings` key; `verify`'s `audit` reports `ok` (with
  `"noFindings": true`) for an empty audit ruled that way. Without the flag an
  empty findings list still refuses `NO_FINDINGS` and still reads
  `audit: none`; existing rulings carry no such key and read unchanged, so no
  migration is needed.

- `handoff` can return a new `deferredBecause` value, `prose-remedy`, only for
  a finding that declares `"remedy_in_prose": True`; findings without the key
  are sized, admitted and reported exactly as before. A target scaffolded
  before 0.14.0 keeps its own `tests/test_audit.py`, which still requires a
  non-empty `remedy_equations`; to declare a prose finding there, apply the
  kit's two-line change to that file and re-seal it with `materialize
  --authored tests/test_audit.py`. No migration is needed.

- `verify`'s `audit.remediesWithoutControl` may list fewer tests than 0.13.0
  did: a remedy test that calls the package through a module attribute or a
  same-file helper is no longer listed, so such a target can move from
  `audit: incomplete` to its next state. Nothing on disk changes; no migration
  is needed.

- An experiments document carrying `[out-of-scope:<id>]` markers now gets
  those claims subtracted from `agree`'s `untested` list, and an agreed `agree`
  payload gains an `outOfScope` key when any is marked. Published experiments
  revisions without the marker read and agree exactly as before, and
  `--acknowledge` is unchanged. The convention file gains one additive key; no
  migration is needed.

- `verify`'s `structure.objectGaps` no longer names `src/<Package>/module.py`
  on a target whose package already holds modules of its own, so such a target
  can now read `structure: ok`; `materialize --stage objects` then writes only
  the two test files. `materialize` accepts `--module`. Targets carrying
  `module.py` and every existing receipt read exactly as before; no migration
  is needed.

- `materialize --stage scaffold` now writes `{{NAME}}` (and `{{REVISION}}`
  when known) already filled, and `materialize --stage objects` now rewrites
  scaffold destinations that still carry `{{REVISION}}`/`{{NAME}}`/`{{MODULE}}`
  and are byte-identical to their receipt, updating those receipt entries'
  `writtenSha256` and `substitutions`; its result gains an additive `filled`
  key. Scaffold files of an existing target that were edited, adopted or
  declared authored are left untouched, and receipts written by 0.13.0 keep
  verifying unchanged (an executed notebook sealed before 0.14.0 is still read
  through the same legacy reconstruction). Kit files already on disk are not
  replaced; the clearer failure messages reach a target scaffolded from this
  release on. No migration is needed.

- `paper-ingestion`'s `extract_pdf.py` accepts a fifth flag, `--force-ocr`,
  and `papersmith.yaml` an optional `paper_ingestion.force_ocr` boolean.
  Existing configurations carry no such key and convert exactly as before;
  the skill-audit roster for `paper-ingestion` moves from 4 to 5 accepted
  flags. No migration is needed.

- `walk` accepts `--commit-template`; without it the walked commits keep the
  exact `walk: <step>` subject and body as before. No receipt or ledger
  records the message, so nothing on disk changes. No migration is needed.

- `papersmith status` and `papersmith audit --check-drift` are quiet about
  projection notes by default; pass `--verbose` to see them. `status --json`
  gains an additive `framework.generator_notes` list. Nothing on disk changes;
  no migration is needed.

- `check_atlas.py` without `--pool` behaves exactly as before; an existing
  `atlas.json` checked with `--pool` may now fail where a quote was
  paraphrased or cites an origin outside the pool. `_failures(atlas)` keeps
  its one-argument form for the command center. No migration is needed.

- `papersmith implement --action materialize` still runs `apply`, and now
  prints a one-line note on stderr pointing at `--action apply`. Its stdout
  and exit code are unchanged.

- `papersmith upgrade` rewrites `.claude/agents/sota-grapher.md` and its
  OpenCode/Pi/`.agents` projections, so the grapher's checker run now
  refuses an atlas whose quotes are not verbatim in the pool's abstracts
  (verified on a scratch workspace initialized from the previous commit).

- Metadata caches written before this release keep their `year: null` and
  keep reading: the cache key is the digest of the raw response, which
  reading one more field does not change, and `bib` checks only that key.
  Re-resolving the same identifier rewrites the same cache file with the
  year filled, and the next `refs.bib` rebuild gains a `year` field.

- `papersmith ingest` refuses exactly the sources it refused before; only the
  refusal text is longer (it keeps its old prefix, then names
  `guidance/paper-guide/` and `ADOPT_INITIAL_REVISION`). Exit code unchanged.

- `CREATE_INITIAL_REVISION` refusing a one-sentence idea keeps its code
  (`INITIAL_IDEA_SINGLE_SENTENCE`) and `nextAction` (`supply_initial_idea`);
  only the blocker's `message` text changes. An empty idea keeps its old
  message.

- `papersmith deliberate --action adopt` (or `--action ADOPT_INITIAL_REVISION`)
  now runs adoption instead of refusing it as an unsupported action. Every
  other action builds the same request as before.

- `CREATE_INITIAL_REVISION` reads declared sources with reserved markers
  neutralised, so an experiments v1 whose window holds a published proposal is
  created instead of refused, and its `## Reference Sources` no longer carries
  the proposal's marker line. A source entry in `sourceWindow` gains
  `reservedMarkersRemoved` when something was neutralised (absent otherwise).
- A `CREATE_SUCCESSOR` preview refused by the accept turn's pre-publish
  validation keeps `message: "CANDIDATE_VALIDATION_FAILED"`, but `nextAction`
  becomes `repair_candidate` (was `inspect_error`) and a `blockers` entry
  names the rule. Canonical-form refusals are unchanged.
- An experiments v1 written by 0.13.0 with copied proposal markers (the
  fixture's `experiments-*-v01.md` has two) now takes a successor that replaces
  the sections holding them; its own bytes, receipt and state are untouched.
- `verify` output gains `fidelity.otherLineageModules` (`[]` unless the
  target binds a per-label `revision` mapping). On a shared target, the
  other skill's modules leave `staleModules` and `drift`, so the headline
  `fidelity.status` can turn from `drift` to `ok`.
- A refused `position` or `settle` on a product folder without its holder
  no longer creates `<Name>/AGREED.md` (or `Experimental_AGREED.md`); the
  next accepted write creates it, with the same scaffold.
- `settle --unwitnessed --reason` without `--done` used to be refused
  `SETTLE_UNWITNESSED_CONFLICT`; with `--under` it now places a line, and
  without `--under` it is refused `SETTLE_UNDER_REQUIRED`.
## 0.13.0

### Added

- **`/upgrade-project` brings the upgrade inside the workspace.**
  `papersmith upgrade` has existed since 0.12.0 and was reachable only from a
  terminal, so an agent working inside a workspace could see that the workspace
  was running an older release and could do nothing about it. The twelfth skill
  closes that: `skills/upgrade-project/SKILL.md`, projected as a slash command
  to `.claude/commands/`, `.opencode/commands/` and `.pi/prompts/`.
  It delegates every write to `papersmith upgrade` and reimplements nothing ---
  the upgrade is a kit copy, a symlink repair, a re-derivation of every
  projection, an orphan sweep and an ordered migration run, with the version
  marker written last, and a second implementation of that is a second answer
  that can disagree with the first. What the skill adds is the two preflight
  refusals that fail better before a write than during one (this is not a
  workspace; the CLI is unreachable), the flag semantics including why
  `--plan-migrations` must not be described as a dry run, and how to read a
  non-zero exit instead of summarizing it as done.

- **The package is publishable to an index, and is not published yet.**
  `pyproject.toml` gained what a published version needs — an SPDX licence
  expression, project URLs, classifiers, and the manual as the long description —
  and `.github/workflows/publish.yml` runs the Node suite, builds the kit,
  inspects both archives and installs the built wheel into a clean virtualenv
  before it uploads anything, because everything above that can pass on an
  artifact that still cannot do its job. It authenticates through Trusted
  Publishing: PyPI verifies a short-lived OIDC token naming this repository, this
  workflow and the `pypi` environment, so no durable credential sits in the
  repository to leak or rotate. It runs on a published release rather than on a
  push, because a version number is spent forever, and it can be rehearsed with
  `gh workflow run publish.yml -f dry_run=true`. The matching publisher on
  pypi.org is configured outside the repository and does not exist yet, which is
  why this release is a draft: the first publication stays a human step.

### Changed

- **The Paper Command Center speaks the architecture diagram's visual
  language, in two themes.** A reader moving from
  `docs/diagrams/papersmith-pi-flow.html` to `papersmith ui` crossed a visual
  seam that carried no information: different type, different elevation,
  different palette, for the same stages and the same gates. Light stays
  `:root`, dark arrives as `[data-theme='dark']`, and the choice persists ---
  the system preference decides the first visit, an explicit choice wins after
  that, and `light` is the floor when storage cannot be read at all.
  Archify publishes no stylesheet, so the signature is transcribed rather than
  imported: elevation as glow instead of drop shadow, radius by opposition
  (pills at 999px against structure at 1px), and tracking by opposition (tight
  on headings, wide on uppercase micro-labels). Archify's infrastructure-role
  hues are deliberately not adopted --- its frontend/backend/database taxonomy
  says nothing about a paper pipeline, so stage, gate and section keep their
  meaning and only their hues move. On the canvas a node's role is now a full
  stroke over a translucent fill of the same hue, the way the diagram states
  it, instead of an accent bar on one edge.

- **The repository lives in the LIAUNAL organization.** The install URLs and the
  badge in the manual, the package metadata, the MCP catalogue and the release
  guide moved from `Daprosero/papersmith-ai` in one commit. GitHub redirects the
  old address, so existing checkouts and pinned URLs keep resolving. The flow
  diagram's recorded source evidence still cites `Daprosero/papersmith-ai` at the
  revision it was read from, which is provenance rather than an address.

### Added

- **The style contract understands two themes, and still refuses literal
  colour.** `ui/src/styles.test.ts` was generalized from a single `:root` to a
  theme map: it reads both blocks, excises both from the text its
  literal-colour rule inspects, resolves dark tokens through a light fallback
  the way the cascade does, and runs every WCAG AA contrast assertion once per
  theme. The contract was extended, never weakened; both themes pass on every
  surface, badge fill, node, edge label and terminal.
- **Browser checks for behaviour and layout.** 255 jsdom tests could not see a
  clipped label or an overlapping control, because jsdom computes no layout.
  Playwright now runs `ui`-local as `npm run test:e2e` against the real FastAPI
  server serving the committed bundle --- not `vite preview`, which resolves
  assets differently and skips the `Host` validation that has broken the
  dashboard before. It waits on `body[data-ready]`, the signal `App.tsx`
  already published. Functional: tab activation and singularity, deep links
  surviving a reload, node selection opening an addressable detail panel, and
  the theme switch actually repainting --- asserted through computed
  `backgroundColor`, because an attribute that changes while the paint does not
  is the failure worth catching. Layout: text clipped by its own box,
  horizontal spill past the viewport, pairwise control overlap, a 24px minimum
  hit target, and the element panel's geometry on both sides of the 900px
  breakpoint.
  It earned its place on the first run: the new uppercase tabs spilled past an
  820px viewport. Bisecting against the pre-restyle stylesheet proved it was a
  regression introduced by this work rather than a pre-existing defect, and the
  tab strip now wraps. Horizontal scroll was rejected for hiding the last tabs
  behind a gesture nobody announces.
  It is deliberately not in `npm run test:all`, which does not run the vitest
  suite either; wiring a browser suite into a gate that skips the unit suite
  would be backwards.

## 0.12.0

### Added

- **`upgrade` migrates workspace artifacts, not only framework files.** The
  recorded `.papersmith/version` is now a claim about a workspace's artifacts
  rather than about which skills tree it holds, and a release that changes an
  artifact's shape can carry an older workspace to it. Migrations run in one
  place — after the kit is copied, because a migration may need the scripts and
  assets of the release that just arrived, and before the version marker is
  written. The mechanism is `src/papersmith/core/migrations.py`.
- **Two classes of migration, and only one of them is recorded.** A
  version-bound migration runs once, when the workspace sits below its gate and
  the installed kit at or above it, and lands in `.papersmith/migrations.json`
  so it cannot run twice. A convergence migration has no gate: it asks the
  filesystem through a read-only probe and is evaluated on every run, because
  the next release can change what it converges toward.
- **`sota-pool/` is a declared directory instead of a survivor.** It holds
  `candidates.json` and `atlas.json` from the scouting agents plus the derived
  `atlas.html`, and it survived upgrades only because `upgrade` deletes nothing
  it did not baseline first. This release ships two convergence migrations:
  `sota-pool-scaffold` creates the pool's `.gitkeep` in older workspaces, and
  `atlas-render-refresh` re-renders `sota-pool/atlas.html` when its atlas, its
  renderer or the vendored viewer bundle it inlines has changed — decided by
  hashes stored in `sota-pool/.atlas-render.json` and never by modification
  times, because `upgrade` rewrites files for reasons that have nothing to do
  with the page.
- **`status` reports pending migrations**, and `upgrade` gained
  `--plan-migrations`, which reports the pending set and writes nothing. It is
  deliberately not named `--dry-run`: that name would imply the kit copy, the
  harness projections and the orphan sweep were previewed as well, and they are
  not.

### Changed

- **The version marker advances only when that version's migrations are done.**
  A failed migration leaves `.papersmith/version` where it was, exits non-zero,
  and the next run retries. `--no-migrate` does not advance it either — doing so
  would record a release the workspace never reached and let `status`'s
  `version_match` report that as agreement. The manifest is the opposite case
  and is always written: it describes files, and the files did move.
- **A version that cannot be ordered refuses rather than guesses.** With the
  marker missing or unreadable, a version-bound migration is reported
  `undetermined` and never applied: migrating artifacts under a relation nobody
  established is the silence the downgrade guard already removed on the file
  side. Convergence migrations are unaffected, because they ask the disk.
- **The downgrade guard and the migration gate share one ordering
  implementation** (`migrations.version_order`), replacing `upgrade`'s own
  `_version_order`.

### Fixed

- **Four `test_papersmith_upgrade` fixtures derive a version newer than the
  kit's instead of pinning `0.9.0`.** A fresh workspace records the
  *distribution* version, so once the package moved past `0.9.0` those fixtures
  turned their own setup upgrade into a downgrade that the guard correctly
  refused: the guard doing its job while the tests asserted the opposite. They
  had been failing the CI gate since `0.10.0`.

## 0.11.0

### Changed

- **The proposal tramo reports its two artifacts separately.** It was lit only
  by `proposals/*.md`, so a published revision and a published revision with
  its graph read the same to the board. It now counts the revisions and the sky
  graphs (`proposals/*.graph.html`), names both in its detail, and reports
  their ratio as its progress -- a revision without its graph is exactly the
  half-done state worth showing.
- **The Pi flow diagram names both artifacts** on `proposals/` and draws a
  dashed `atlas.json` edge from `sota-grapher` to `deliberation-publish`. A
  sixth node in that carril did not survive the diagram's own gates. With a cell
  narrow enough to leave the figure readable, validation reports
  `layout/constraint`: `/experimental-implementation` is ~185px of label in a
  176px cell, and connections shortened with it fall under their 24px floor.
  With cells and gaps wide enough for both, the six-column viewBox reaches
  1370px, where `composition/desktop-readability` projects 8px source text at
  5.43px against its 6px floor. The graph therefore travels as the second
  artifact of the tramo's existing node, which is how the extractor counts it.

### Added

- **The proposal's sky graph is a step of the flow.** Stage 3's graph -- the
  SOTA constellation with the proposal inside it -- was documented, tested and
  run by nobody: the architecture diagram had no node for it, the *Pipeline*
  tab could not see it, and no agent produced it. Three surfaces now carry it.
  `deliberation-publish` now requires the overlay — reporting it as `owed`
  rather than inventing a relation to have something to draw — runs the skill's
  three commands in order (merge, check, render), and reports the rendered path,
  `proposals/<revision>.graph.html`, with the checker's verdict and whether the
  published revision names it. The deliberation's own skill now pins *when* the
  overlay is authored -- before the change is accepted, because the successor's
  text is what names the picture -- and the publish stretch has no `Write`, so
  an overlay it cannot find is reported rather than manufactured.

## 0.10.0

### Changed

- **The dashboard's flow is the architecture diagram's flow.** The Paper Command
  Center's *Pipeline* tab drew six stages invented inside the extractor --
  `ingestion`, `deliberation`, `experiments`, `drafting`, `auditing`,
  `publishing` -- while `docs/diagrams/papersmith-pi-flow.html` drew the same
  project as twelve numbered tramos plus a transversal audit lane, and nothing
  compared the two. The board now draws those twelve tramos in the diagram's
  order, with the diagram's main chain as the edges, and each tramo lights up
  from its own artifact on disk: `sota-pool/`, `guidance/`, `proposals/`,
  `implementations/`, `.experimental-deliberation/`, `experiments/`, the
  accounts store, the inbox, `paper/Figures/`, `sections/`. A tramo with no
  artifact reports what is missing instead of an invented progress. The chain
  travels in the payload (`pipeline_chain`, `gate_links`), so the drawing cannot
  disagree with the stage list it is drawn from -- which is how it disagreed
  before.

### Added

- **The writing flow, section by section.** A new *Writing* tab draws the
  paper's ten sections in rendering order, each with its live status, its word
  count and its blocks, as a flow of its own.
- **`npm run build:ui` and `npm run dev:ui`.** Rebuilding or serving the
  dashboard meant knowing to run `npm install` and `vite build` inside `ui/`,
  and the repository offered no script for either half.

## 0.9.0

### Added

- **`papersmith init` reports its own progress.** A bar with an estimate of the
  time left, plus the streamed log of the two child processes it runs —
  `npm install` and the workspace's environment provisioning — which until now
  ran with their output captured: minutes of silence, and on a cold cache up to
  the whole provisioning timeout. The estimate starts from declared priors and
  is recalibrated with the pace the run measures, so a step that overruns its
  share moves the number instead of contradicting it. `--progress` forces a
  plain log for CI, `--no-progress` silences the bar, and a pipe stays silent by
  default — which is what keeps the MCP server's child invocation readable.

## 0.8.0

### Changed

- **The Pi entrypoint is the file Pi reads.** The `pi` runtime's generated
  entrypoint moves from `PI.md` at the workspace root to
  `.pi/APPEND_SYSTEM.md`. Pi never read `PI.md`: its project context candidates
  are `AGENTS.override.md`, `AGENTS.md`, `AGENTS.MD`, `CLAUDE.md` and
  `CLAUDE.MD`, while a trusted project `.pi/APPEND_SYSTEM.md` is appended to the
  system prompt and takes precedence over the operator's own agent-level append
  instead of combining with it. `upgrade` retires a baselined `PI.md` — nothing
  else could, since a static entrypoint is deliberately outside the orphan rule
  — and `audit` names a leftover one, in any workspace, as surplus. A `PI.md`
  this tool never wrote is the operator's file and is never removed.
- **The SOTA atlas is a 3D sky.** `/plausibility`'s `sota-pool/atlas.html`
  now draws the constellation with three.js instead of an inline SVG plane:
  family neighborhoods at their own heights, one tilted orbital plane per
  system, arcs between systems, orbit/zoom/fly-to controls. It is still one
  self-contained file that opens offline and renders byte-identically from the
  same atlas: `render_atlas.py` (stdlib-only) precomputes the scene and inlines
  the vendored viewer `skills/plausibility/assets/atlas3d.bundle.js`, rebuilt
  with `npm run build:atlas-viewer` (pinned `three` and `esbuild`
  devDependencies). The planet popup now builds its text with `textContent`.

### Fixed

- **Skill descriptions fit the ceiling the harness enforces.** Pi caps a
  skill's `description` at 1024 UTF-16 code units
  (`MAX_DESCRIPTION_LENGTH`), and `paper-writing` sat at 1680 while
  `remote-execution` sat at 1814; Pi warned and loaded both anyway, so nothing
  ever failed. They now measure 1015 and 923, and
  `tests/test_skill_descriptions.py` holds the budget — in UTF-16 code units,
  because that is the unit JS `length` counts and therefore the unit the
  ceiling is written in. No claim was dropped on the way: `remote-execution`'s
  provenance date for the pinned `kagglesdk` (`since 2025-07-11`) moved into
  the body beside the pin, where it had never been written down.
- **Pi agents no longer list unsourced `mcp`/`mcpScript` tools.** The
  `.pi/agents` projection skips `WebSearch`/`WebFetch` with a note instead of
  mapping them to names Pi does not document. The Antigravity
  `commandExecutionPolicy` values are documented as having undocumented
  semantics; its output is unchanged.
- **Workspace `.gitignore` covers the skills links.** A new workspace now
  ignores `.claude/skills`, `.opencode/skills`, `.pi/skills` and
  `.agents/skills` (the generated symlinks to `skills/`), so `git add .` no
  longer commits them.

### Added

Interactive Paper Command Center: a light theme, a clickable diagram and a
session history.

- **The proposal travels with its own sky.** Stage 3 ships a 3D graph beside the
  published revision — the SOTA constellation with the proposal inside it, drawn
  by the same vendored viewer. `merge_proposal_sky.py` merges the pool
  (`sota-pool/atlas.json`) with the proposal's overlay
  (`proposals/<revision>.sky.json`) into one atlas, and the existing
  `render_atlas.py` draws it, so the proposal's main idea, the topics it takes
  from the SOTA papers, its one novelty claim, the issue it could resolve and
  its three to five contribution concepts are nodes with real edges into the
  papers they touch — the relationship is drawn rather than asserted. The atlas
  gains one optional slot, `contribution` (orbit 1, zero to five planets), which
  a paper leaves empty; the three-to-five range belongs to the merger, because
  it is the overlay's contract and not the constellation's, and the pool's own
  checker stays the single authority on families, orbits and evidence.
  `render_atlas.py` also gains `--title`, so one viewer can name another
  domain's sky instead of borrowing a title that would be false for it.
- **Read-only paper preview routes in the command center.**
  `GET /api/paper/preview` returns sections (extractor order and ids) with
  plain-text block bodies from `paper/main.tex`, citation keys, `written`,
  truncation/duplicate flags, PDF/figure info (with an `mtime` in ms used as
  a `?v=` cache-buster) and `sections_dir` (`ok`/`absent`/`unsafe`, `truncated`
  past 100 non-canonical sections); `GET /api/paper/file?name=`
  serves only `main.pdf` and `figures/<id>.pdf|png` (real directory
  `paper/Figures/`; id is one `[A-Za-z0-9._-]` segment, no leading dot, at most
  100 characters). Reads are size-capped before reading (`main.tex` 2 MiB,
  sections 256 KiB, 200 KiB of text per response, 25 MiB per file with 413),
  resolved and contained in the workspace, regular files only. Responses carry
  `nosniff`, `X-Frame-Options: SAMEORIGIN` and `no-store`; there is no CSP
  sandbox and no `Range` support. The `Host` allow-list (421) covers them only on
  loopback binds; non-loopback binds do no `Host` filtering.
- **Preview tab.** `#preview` shows the written block text (escaped plain text,
  citation keys as chips, placeholders for unwritten blocks, truncation and
  `main.tex` status notices) beside the compiled `paper/main.pdf` in an
  `<iframe>` (with a stale badge) and a list of `paper/Figures` files. It is
  fetched when the tab opens and refetched when the workspace revision changes,
  with an inline error and Retry. The visual checker covers the tab.
- **Atlas tab.** `#atlas` shows a native summary of `sota-pool/atlas.json`
  (systems, planets, families, link and relation counts, a capped evidence list,
  a validation chip) beside `atlas.html` in an
  `<iframe sandbox="allow-scripts">` without `allow-same-origin`. Every text is
  escaped; absent, too-large, unsafe, unreadable, invalid, missing-HTML,
  missing-JSON and STALE states are explained. The atlas is not watched, so it is
  fetched when the tab opens and on a Refresh button, with an inline error and
  Retry. The visual checker covers the tab and waits for the frame fetch.
- **Decisions tab.** `#decisions` renders `/api/decisions` as a read-only
  timeline: dated events newest first, then an "Undated" group for edit receipts; each
  row shows a UTC timestamp, a source chip, the kind, the summary and the `ref`
  as plain text, an "unverified" label for lifecycle records read without hash
  checks, and muted notes. Per-source status chips (ok, absent, unreadable,
  too_large, counts, detail, truncated), a client-side source filter and a
  "Showing N of total" notice. Fetched when the tab opens and on Refresh, with an
  inline error and Retry; all text is escaped. No Sections link (not cleanly
  derivable). The visual checker covers the tab.
- **Read-only decisions timeline route in the command center.**
  `GET /api/decisions` merges, on request, normalized events
  `{ts, source, kind, summary, ref}` from the declarations region of
  `paper/main.tex` (only the current state is stored, so earlier values are not
  recoverable), the `.proposal-deliberation/` and `.experimental-deliberation/`
  receipts and lifecycle transitions, and the remote-execution ledgers at
  `implementations/<repo>/<Name>/.remote-execution/ledger.jsonl` (exactly two
  levels, no recursion; `kaggle-inbox/` is never read). Edit receipts have no
  timestamp, so their events carry `ts: null` and sort after dated events (file
  mtime is never used); the initial-revision receipt carries `createdAt`, which is
  its `ts` ("Created initial revision r01"); deliberation events are plain-JSON reads without the
  lifecycle hash checks and carry `verified: false` (to be shown as
  "unverified"). Newest first with a stable tie-break; each source reports
  `status` (`ok`, `absent`, `unreadable`, `too_large`) so one broken source never
  fails the response. Caps: 500 events per source, 1000 total (`truncated`),
  `main.tex` 2 MiB, 256 KiB per receipt or transition, 500 files per sidecar
  directory, 20 ledgers of 2 MiB and 2000 lines each (the newest 2000 lines are kept; `detail`
  counts the oldest ones ignored). Optional `source=` (422 on
  an unknown name) and `limit=` (1 to 1000). Nothing is written. The `Host`
  allow-list (421) covers it only on loopback binds.
- **Read-only SOTA atlas routes in the command center.** `GET /api/atlas`
  reports the state of `sota-pool/atlas.json` and `atlas.html` (ok, absent,
  too_large, unsafe, unreadable, invalid), staleness (json newer than html),
  the workspace checker's verdict (`ok`, `failed` with up to 50 errors,
  `unavailable`) and a summary (systems, families, links, relations, evidence).
  Each file entry carries an `mtime` (ms) the UI uses as `?v=` on the iframe;
  `GET /api/atlas/view` serves `atlas.html` (404 absent/unsafe, 413 over 2 MiB)
  under `Content-Security-Policy: sandbox allow-scripts; default-src 'none';
  script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:`,
  `nosniff`, `no-store`, `X-Frame-Options: SAMEORIGIN` and
  `Referrer-Policy: no-referrer`. Reads are size-capped (2 MiB), resolved and
  contained in the workspace, regular files only; nothing is written or
  regenerated. Validation loads the workspace's own
  `skills/plausibility/scripts/check_atlas.py` from that one fixed path and runs
  it inside the server process (workspace Python execution: only serve trusted
  workspaces); a missing or failing script yields `unavailable`. The `Host`
  allow-list (421) covers both routes only on loopback binds.
- **Light theme.** The dashboard uses one light theme built on colour tokens;
  Vitest guards reject colour literals outside `:root` and check WCAG AA
  contrast for the token pairs. The state and health payloads now load
  independently, so a slow health measurement no longer keeps the page on
  "Loading".
- **Clickable pipeline diagram with deep links.** Every stage, gate, section
  and edge can be selected with the mouse or the keyboard and opens a detail
  panel (fields, connections, history). The selection lives in the URL hash
  (`#pipeline?el=<id>`), so links open the element directly.
- **In-memory history.** A History tab and `GET /api/history` (cursor paging
  with `boot_id`, `after_seq`, `has_more`, `reset` and `gap`) record section,
  gate, stage, health and smoke changes since the server started, and
  `history_append` streams new entries over SSE. Nothing is written to disk.
- **Host allow-list.** On loopback binds the server answers 421 to a `Host`
  header it does not recognise; `papersmith ui --allowed-host HOST:PORT`
  (repeatable) adds one, for example `--allowed-host localhost:5173` when
  running `npm run dev`. Stage history entries now say what changed.
- **Visual checker and UI tests.** `scripts/command-center-visual-check.mjs`
  screenshots every tab in Chromium (`--full-page`, `--click-check`,
  `--drag-check`); the Node CI job now also runs `npm ci --prefix ui` and the
  Vitest suite (`npm test --prefix ui`).

Harness parity: skills, commands, agents and guards in each harness, wired by
`init` and `upgrade`, with an honest report of what is not.

- **Per-harness wiring summary.** `init` and `upgrade` print one line per active
  harness (`skills`, `commands`, `agents`, `plugins` as `wired`, `unsupported`,
  `failed` or `blocked`) and add a `wiring` key to their results. The support
  matrix lives in `generators.HARNESS_CAPABILITIES`, derived from the constants
  `render_files` writes through; exit codes and existing keys are unchanged.
  The health inspector's structural fallback also checks agents and the
  plugin/extension. The README table of what each harness wires is tested
  against that matrix.
- **README support matrix and Antigravity note.** The README now carries the
  sourced per-harness support matrix (with source URLs and the 2026-10-02 date)
  and states why Antigravity gets no command files (workflows are deprecated in
  favour of skills); its commands cell reads "unsupported — vía skills". Nothing
  generated changes.
- **Link-failure warnings.** Skill-link failures (an `OSError`, or a real
  directory at a link path) are reported by `init` and `upgrade` instead of
  being skipped silently.
- **OpenCode agents.** `init` and `upgrade` project each `.claude/agents/*.md`
  definition into `.opencode/agents/<name>.md` with `mode: subagent` and a
  least-privilege `permission` block mapped from the Claude `tools:` list
  (unknown tools are never granted and are reported). `upgrade` removes agents
  whose source disappeared.
- **Antigravity agents.** `init` and `upgrade` generate `.agents/agents/<name>.md`
  from the `.claude/agents/` sources (explicit `tools` allow-list mapped to
  Antigravity tool names, `commandExecutionPolicy` `off` unless the agent has a
  shell tool). Stale ones are removed on upgrade. Sourced from
  https://antigravity.google/docs/subagents and /docs/hooks.
- **Pi prompt templates.** `init` and `upgrade` project one prompt template per
  skill under `.pi/prompts/<name>.md` (the same body as the Claude Code and
  OpenCode commands, with `$ARGUMENTS`), and `upgrade` removes the ones whose
  skill disappeared.
- **Pi off-path push guard.** `init` and `upgrade` generate
  `.pi/extensions/refuse-offpath-push.js` for workspaces that declare `pi`: a
  `tool_call` extension that shells out to the same Python guard as the OpenCode
  plugin (a tripwire, not a gate) and fails open when the guard, python, or the
  event is unusable. `docs/guard-hooks.md` documents an opt-in Claude Code hook
  snippet (never written to `.claude/settings.json`) and records that an
  Antigravity guard is unsupported until its hook input schema is verified.
- **Antigravity `.agents/skills` link.** `init`, `upgrade` and
  `scripts/setup-harnesses.sh` link `.agents/skills` to `skills/`, so skills can
  be invoked as `/name`. Antigravity still gets no command files.
- **Docs.** `docs/harness-support-matrix.md` (sourced per-harness support) and
  `docs/guard-hooks.md`; the README now states per harness what is wired,
  unsupported or opt-in.

### Changed

- **The health check is per enabled tool.** It requires each harness link and
  commands directory only for the tools the workspace enables, instead of
  reporting drift for every known harness.
- **Antigravity uses only documented locations.** Skills at `.agents/skills`,
  agents at `.agents/agents/` and the rules entrypoint at `.agents/AGENTS.md`.
  `.antigravity/rules.md` and `.antigravity/skills` are no longer generated.
  Pre-1.0 breaking change: existing workspaces are not migrated; re-run
  `papersmith init` in a fresh workspace.
- `upgrade` also removes stale `.pi/agents` files whose source disappeared.
- Pi agents need the third-party `pi-subagents` package; Pi core has no
  sub-agents.
- Unverified before release: that real Antigravity lists `.agents/skills/<name>`
  as `/name`, and whether Pi shows a trust prompt for project `.pi/prompts`. If
  the Antigravity premise fails, ship the Pi part alone.

## 0.7.1

### Fixed

- **The clean-context gate fails when the gate itself fails.** `scripts/clean_context_gate.py`
  only compared the empty-HOME run with the decoy-HOME run, so a suite that
  failed the same way under both exited 0. The empty home is the machine with
  no personal context, so its own failure now fails the step. Its temporary
  homes are also removed on SIGTERM (a cancelled CI job) and when a read-only
  file is left under HOME, and a leftover is reported instead of ignored.

### Changed

- **CI runs the suite once per job, not twice.** The plain `pytest` step is
  gone: the gate already runs the declared suite under an empty HOME, and
  with the fix above it fails on that run's own failure. About eleven minutes
  less per Python job.
- **The README installs the latest `main`**, never a pinned tag, and its
  counts (CLI commands, skills, agents, MCP tools), flag tables, badges and CI
  description now match the code.

## 0.7.0

### Added

- **Pi receives the agent roster.** The nineteen agent definitions existed
  only under `.claude/agents/`, while Pi discovers agents at
  `<cwd>/.pi/agents/*.md` -- so in that harness a delegated stretch had no agent
  to land on, and a flow could stall asking the operator about routing that did
  not exist. The kit renderer now projects each definition onto Pi's shape:
  front matter travels verbatim except `tools:`, mapped onto Pi's tool names
  (`WebSearch`/`WebFetch` onto the MCP gateway the agent bodies already
  prefer), and the body's `.claude/skills/` references become the
  harness-neutral `skills/` link every workspace already carries. It is a
  rendered path, so `init`, `upgrade`, `status` and the drift check pick it up
  from the one path authority -- and nothing is forked: the projection derives
  from `.claude/agents/` on every run. A malformed definition, an absent or
  unsafe name, or an unreadable file is skipped with a warning, never raised
  on.
- **A fresh workspace ships the `paper_writing` connector roles.** Without
  them, `paper_cli.py resolve` refused `RESOLVER_ROLE_EMPTY` before any
  literature work could start -- and that front door is what the scout and the
  screener both depend on. The seeded block mirrors this repository's own:
  OpenAlex/Crossref/arXiv for resolution, and full-text only for the two
  connectors whose own resolved metadata names a fetchable PDF. `contact` is
  seeded empty on purpose; it is the operator's courtesy address for OpenAlex's
  polite pool, never a shared credential.

### Fixed

- **`init` no longer aborts a workspace's provisioning on the editable
  install.** The provisioner ran `pip install -e <root>` unconditionally and
  with `check=True`, and a workspace is not a Python project -- no
  `pyproject.toml`, no `setup.py`, only `requirements.txt`. Pip refused with
  "does not appear to be a Python project", the step aborted before
  `marker-pdf`, and the workspace reported `OCR Engine Missing` while its conda
  environment was otherwise fine: `fastapi` imported and `papersmith ui` ran.
  The editable install now runs only where there is a Python project to
  install, which is the framework checkout, and says so when it skips.
- **`resolve` accepts the identifier a user actually pastes.**
  `arXiv:1512.03385` was sent to the arXiv API with its prefix, and that feed
  answers entry-less -- measured: 706 bytes with no `<entry>`, against 2814 for
  the bare id -- so the command died on a traceback instead of returning
  metadata. One case-insensitive `arXiv:` prefix and surrounding whitespace are
  stripped before the query, and a feed that names no work now refuses as
  `IDENTIFIER_UNRESOLVED`, the code the contract already documented.
- **Both offline smoke wrappers are hermetic again.** They called `init` with
  `--no-npm` and no `--no-env`, so the wrapper provisioned a real
  multi-gigabyte environment: the wiring smoke built one inside its own 180s
  test timeout and failed there, while its header promises "no npm, no
  network". Neither line had changed since it was written -- `init` gained the
  provisioning step two days later -- and the guard written to catch exactly
  this swept `tests/` only, so it stayed green over both callers. The wrappers
  pass `--no-env` now, and the guard sweeps `scripts/` and `.github/` too.

### Internal

- `.gitignore` covers the `.venv` symlink CI creates. The directory form
  (`.venv/`) does not match a symlink, so `git status` reported the workflow's
  own artifact as untracked.

## 0.6.0

### Added

- **`papersmith ui`: the Paper Command Center.** A local dashboard and
  health/wiring control plane for an initialized workspace, reachable through
  one command. It serves the workspace's own state -- paper metadata, the ten
  section contracts, the four quality gates, the pipeline stages, and the
  evidence ledgers -- over `/api/state`, reports harness, skill, agent and
  environment wiring over `/api/health/wiring`, and streams changes over SSE
  within about a second of a section edit. The backend ships in the kit
  (`skills/_core/command_center/`), so a workspace can run
  `python -m skills._core.command_center.server` standalone with no Node/npm
  dependency in the paper directory; the React/Vite dashboard is committed as a
  built bundle beside it, and `--export-static` writes a copy anywhere. The
  server is read-only: it observes a paper and never edits one.

### Changed

- **`init` reports a wired harness `skills` link like every other kit file,
  and `upgrade` repairs one.** Each harness (`claude`, `opencode`, `pi`,
  `antigravity`) reaches the kit through a relative `skills` symlink. A
  filesystem that could not create one used to read as a silent success; it now
  surfaces as a gap. The link never overwrites real, non-symlinked content at the
  same path, and `upgrade` re-links a stale one. A hermetic smoke script,
  `scripts/cli-paper-wiring-smoke.sh`, asserts the four links, agent and
  slash-command parity across the harnesses, and live repair.
- **`init` provisions the workspace environment, and `papersmith ui` resolves
  the interpreter that provisioning creates.** `init` runs the workspace's own
  `scripts/setup_env.py install` (fail-soft, skipped with `--no-env`), so the
  dashboard works straight after `init` instead of exiting on a raw
  `ModuleNotFoundError`. `ui` looks for `.micromamba/envs/papersmith` first, then
  a `.venv`, and refuses with the one command that provisions the environment
  when neither can import the backend.

### Fixed

- **`scripts/setup_env.py` installs the command center's dependencies.**
  `fastapi`, `uvicorn`, `watchfiles` and `pydantic` were declared in the kit's
  `requirements.txt` but never installed, so the environment the gate names could
  not load the server's tests. They are installed from the same list now.

## 0.5.1

### Added

- **`settle --attach --replace`: re-pointing a proof is not retracting a
  claim.** A checklist line's `` `test_<id>` `` witness could be attached
  once and never moved -- `--attach` refused `SETTLE_ALREADY_WITNESSED` on a
  line that already carried one, and the only path that reached a re-point
  was `--reverse` followed by a fresh placement, which de-ticks and
  un-witnesses a line that was already measured and closed. `--replace`
  closes that gap as a modifier on `--attach`'s own write, not a sixth mode:
  the mark is never touched (mark-blind between a ticked and an open line),
  and every other byte of the holder file is identical before and after the
  call. Three new refusals guard it, all `INVOCATION_DEFECT`:
  `SETTLE_REPLACE_CONFLICT` (`--replace` without `--attach`),
  `SETTLE_NOTHING_TO_REPLACE` (the located line carries no witness at all --
  plain `--attach` is the create path), and `SETTLE_WITNESS_UNCHANGED` (the
  incoming token equals the one already there). Performs no read of
  `tests/`: gating on whether a witness names a real test stays exactly
  where it already was, at `verify`/`close`. The previous token is recorded
  as `replacedWitness` in both the `settle` ledger event and the command's
  response, beside an always-present `replace` boolean that mirrors the
  other four mode flags on every `settle` call.

### Changed

- The one sealed `settle` case's declared golden delta did not materialize:
  that case already refuses `SETTLE_NOT_DISCUSSED` before reaching the
  success path where `replace`/`replacedWitness` would appear, a
  pre-existing condition unrelated to this change. `tests/seal/digests.json`
  is therefore unchanged -- recaptured and confirmed byte-identical, not
  regenerated.

## 0.5.0

### Added

- **`figure-review`, the tenth skill: the eye that looks at the rendered
  diagram.** `render` compiled a figure to PDF and `figure audit` judged it
  against the prose, and nothing ever looked at the picture. Overlapping boxes,
  text running off the canvas and bad connections were all reported
  `unmeasured` -- honestly, but unmeasured, and the socket for the skill that
  would measure them had been written and left empty.

  The skill rasterizes the already-compiled `Figures/<id>.pdf` through the
  first of `pdftoppm`, `pdftocairo`, `gs`, `sips` that resolves, decodes the
  PNG with a stdlib `zlib` reader, and computes what a raster can actually
  support. It calls `latexmk` never, so it spends nothing against `render`'s
  repair budget, and it imports nothing into `paper-writing` -- the join is
  `--visual-report <path>`, a report already on disk read as plain data. A
  test now holds that import edge absent rather than leaving it true by
  accident.

  What it reports is graded by what can be known, and the grading is the
  point:

  - **A verdict** for `out-of-bounds` and `overlap` -- computed, numeric,
    with intersecting boxes in pixel and point coordinates, and reported as
    unnamed regions. The raster found the collision; the source names the
    nodes, and nothing here joins them.
  - **A number with no verdict** for `canvas-occupancy`. "Too much whitespace"
    is a judgement about composition, so the fraction is reported and nothing
    fails on it.
  - **An announced silence** for legibility, style, connection correctness and
    which component an overlap belongs to, each with a named reason.
  - **An assisted reading** for what the agent itself sees. It is labelled,
    never appears in a verdict field, and may never upgrade an `unmeasured`
    dimension to `pass`.

  `out-of-bounds` is itself `unmeasured` when the source declares no border: a
  standalone TikZ canvas is fitted to its own ink, so without one there is no
  way to tell ink that ran off from a canvas that was drawn to fit.

- **`figure audit`'s report carries a `visual` key**, always present, never
  null, supplied by the caller and unable to change the semantic verdict. A
  visual `fail` beside a semantic `pass` leaves the top-level verdict at
  `pass`, and a test holds that in both places it could regress.

### Fixed

- **`figure-auditor`'s precondition is a command instead of a belief.** It read
  "when that skill is available in this session" with nothing measuring it; it
  now runs the skill's front door and quotes the exit.
- **`legibility`'s reason for being unmeasured was false.** It named a missing
  image tool. Glyph metrics come from the PDF's text layer, not an image, so
  the tool was never the obstacle -- legibility is a threshold judgement, and
  the reason code now says so. Deferring behind an honest reason is a note;
  deferring behind a false one is the defect this release exists to remove.

### Internal

- Five sequential work units, each mutation-proved: every lock was broken on
  purpose with the mutation a weaker lock would have survived, and watched to
  go red. One lock did survive its mutation and was rewritten -- it had been
  comparing literals rather than calling the function it claimed to guard.
- A file this repository tracked inside the target's own repository, under a
  path its own `.gitignore` declares it does not carry, is tracked no longer.

## 0.4.0

### Added

- **A step now reports the product the repository was told to ignore.** A
  `__steps__` step declares what it writes, `step` already compares those
  declared roots against what the run actually wrote, and nothing asked whether
  those written files were ones `.gitignore` excludes. So a step could declare a
  product, produce it, and have git skip it silently: the declaration read
  satisfied, the run read clean, and the artifact never entered history. Nobody
  finds out until someone looks for a file that was never committed.

  `wrote` now carries `ignored` -- always present, `[]` when clean -- the subset
  of the run's own written paths the repository's ignore rules exclude, plus an
  `ignoredNote` when it is non-empty. Both readings reach the terminal ledger
  event, so the finding is durable rather than printed once.

  It reports and never refuses, for the reason `undeclaredProduces` already
  gives: it grades an act already taken. The step has run and the files are on
  disk; refusing now undoes nothing and hides the finding behind an error.

  The check runs over the paths actually written, never over the bare declared
  roots. A declared root checked against a content-only rule (`Results/*`)
  answers "not ignored" truthfully and uselessly, because every file under it
  is. That distinction is what the test fixture proves: its rule is anchored to
  the product folder, because an unanchored rule matches the product-relative
  path at the repository root just as well and would pass with the path join
  deleted.

### Internal

- This repository's own `.gitignore` already stated the insight behind the above
  by hand, in the one file whose whole job is declaring what does not ship: *"una
  regla escrita nombrando lo que existia ese dia no alcanza a lo que nace
  despues"*. It was applied to two subtrees one at a time and derived nowhere.

## 0.3.1

### Fixed

- **The `pin-published` refusal no longer prescribes a push nobody measured.**
  It appended the same remedy -- push it and re-pin -- to every failure it
  caught, so a remote answering `not our ref`, a DNS failure, a proxy refusal
  and a scratch `git init` that could not write all arrived at one sentence
  telling the operator to push. Nothing in the skill had ever asked how much
  that push would carry. The refusal now takes one of two shapes, chosen only
  by whether the weight could be read and never by how large it is: measured
  states the count and keeps the remedy; unmeasurable states what is known and
  prescribes nothing. That second shape is not new to this codebase -- the
  `GitTimeoutError` branch one block above has always named no remedy, because
  a question that could not be finished being asked is not the remote saying
  no. That branch is untouched here; it was the model, not the patient.

  The reader is local and transfers nothing. It matches a configured remote to
  `--repo-url` by exact string comparison, resolves the cached
  `refs/remotes/<name>/<branch>`, and counts commits. Two remotes sharing one
  URL resolve to unmeasurable rather than picking one: they are independent
  caches fetched at different moments, so a choice between them is an answer
  the operator cannot audit. The measurement is therefore often unavailable,
  and that is the intended trade -- a weight anchored on the wrong remote is a
  number that looks measured and is not.

  The clause states an exact distance from the cache and claims nothing about
  the remote now. An earlier draft called that number a floor. It is a ceiling
  on the real push: a remote that moved forward since the last fetch needs
  fewer objects, not more. Both framings over-claim, and over-claiming from a
  true measurement is the defect this change exists to close.

## 0.3.0

### Fixed

- **A campaign submitted with `--unit` now distributes the work.** Both
  per-submission facts already reached the worker — the packer splits the unit
  list across workers and writes each worker's own slice, `--smoke` sets the
  mode the same way, and the adapter merges both into the job folder's
  `run-config.json`. Nothing read them. Every worker received its slice in a
  file nobody opened and ran the identical whole job, so a distributed
  campaign distributed the ledger and not the work. `submission_environment()`
  is now the one place either name is decided, applied by both the notebook
  and callable branches and kept separate from `kernel_environment()`, which
  the callable branch has no clone or `PYTHONPATH` to compose for. An absent
  mode or absent units leave the environment as it was rather than
  substituting an empty string for a value nobody declared; a DECLARED empty
  list still sets the variable, because only a present key can say that zero
  units was the answer.
- **`lfs` names the large files that are real content.** It reported the
  pointers by path and the materialized side by tally, so a reader needing one
  specific checkpoint could not tell whether it had arrived — while the
  skill's own table promises to report which files are which.

### Internal

- The D2 grounding tripwire counts recorded runs before judging, instead of
  failing permanently. Below ten it announces the silence; at or above it, it
  applies the falsifier and either names what fired or asks for the discharge.
  A permanently red test is not a signal, and this repository has already paid
  for that lesson once.
- `init`'s tests derive the recorded version from the kit instead of restating
  `0.1.0`, a literal that passed for a thousand commits and broke on the first
  real bump.

## 0.2.0

The first release where the version means anything: `0.1.0` had been frozen
since the package skeleton, so nothing downstream could tell two builds
apart.

### Fixed

- **The provisioned environment can now run the suites.** `setup_env.py`
  built an environment missing `nbformat`, `nbclient`, an editable install of
  this project, and `ipykernel`. Running the configured gate under it failed
  31 tests. `nbclient` pulls in `jupyter_client`, which knows how to talk to
  a kernel, and never `ipykernel`, which runs the cells — so that last gap
  surfaced as a child process exiting non-zero rather than as a missing
  module.
- **`npm run setup` runs.** It invoked bare `python`, which does not exist on
  a machine that has only `python3`, while the script it calls documented
  `python3` in its own usage. Same for `setup:env`, `clean:env` and two
  README instructions.
- **The test gate names the environment this project provisions.** It named
  bare `pytest`, resolved by the caller's `PATH` — measured resolving to a
  Python 3.9 install that cannot import this project at all.
- **`upgrade` refuses to move a workspace backwards.** It read the kit's
  version and wrote it in three places while comparing only for equality, so
  installing an older kit rolled a workspace back in silence and reported the
  older version as the new truth. A deliberate rollback now needs
  `--allow-downgrade`, which is its own flag: `--force` already means "write
  even when the bytes match" and must not double as permission to change
  version.
- **Ingesting a paper no longer deletes its appendix.** `strip_references`
  cut from the references heading to the end of the document. Measured on a
  116-document corpus: five papers place supplementary material after their
  references, and the cut removed 52% to 74% of each file — a generalization
  bound, a derivation, dataset details, an algorithm's specification. Every
  references section is now cut, and only up to the next heading, which also
  makes the operation idempotent.
- **A failed remote run reports why.** The Colab executor records its reason
  in `status.json`, bounded on purpose; `poll` reported the exit code alone
  and dropped it. Separately, the "session not found" test matched that
  phrase anywhere in a helper's output, including the run's own recorded
  error — so a run whose error contained those words was reported as a
  vanished session, which means *evidence missing* rather than *this failed*.

### Added

- **Each `write` run records its grounding counts** to
  `paper/.paper-writing/grounding-runs.jsonl`, one line per completed run.
  A ruling that shipped without a numeric threshold named ten recorded runs
  as its falsifier, and nothing recorded them.
- **A `--allow-downgrade` flag** on `papersmith upgrade`.

### Changed

- **`upgrade` now refuses where it used to proceed.** Installing an older kit
  over a newer workspace was accepted silently; it now raises unless
  `--allow-downgrade` is given. For anyone driving `upgrade` from a script
  this is a breaking change, and under strict conventional commits its commit
  deserved a `!` it did not carry. Recording it here because a reader looking
  for what broke looks in this file, not in a commit subject.

  Worth naming the reason it was missed: across the 817 commits between
  `0.1.0` and this release, not one carried `!` or `BREAKING CHANGE`. The
  marker has never been used in this repository, so a version derived from
  commit types cannot answer whether a major bump is owed -- the input for
  that question was never written down.
- **Pin conditions are named by id, never by position.** Two conditions had
  been inserted into the middle of the list; the doctrine table renumbered
  itself and 55 prose references across four files did not, leaving two
  different functions documented under the same ordinal.

### Internal

Guards added for defects that were previously invisible: the two version
sources are held to each other, the gate's interpreter is probed against
every import the suites and their assets actually require plus a notebook
kernel, scratch fixtures are held to resolving their paths (a macOS symlink
had four tests failing over correct code), and the end-to-end suite's line
budget now counts code rather than taxing the explanations beside it.

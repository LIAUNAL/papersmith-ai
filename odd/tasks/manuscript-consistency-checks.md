# Manuscript consistency checks
Objective: catch the defects a coauthor found in a manuscript that `verify` and the judges had passed: counts that disagree with the data, near-verbatim citing sentences, several names or orders for one dataset, one letter with two meanings. Branch `feat/manuscript-consistency-checks` (worktree papersmith-ai-worktrees/manuscript-consistency, from `main` b5de50d2). Delivery: ask-on-risk; no push without the operator. Runner: `.venv/bin/python -m pytest`.

## Specs
- S1 operator, 2026-12-12, verbatim: «sí, implementa el grupo 1 en smith». Group 1 as approved: counts against data; near-verbatim copy of the cited source (7 words or more); one name and order per dataset, method and metric; one symbol with two meanings inside the methods. The rule "figure labels come from the data, never typed by hand" goes with names and order.
- S2 `cited-source-overlap` blocks from the first release (`clean` false; `write` and `write --precheck` refuse `CITED_SOURCE_OVERLAP`). The other three are warnings.
- S3 a sentence is compared only with the ingested Markdown of the sources it cites. Quoted text, the source's own title, declared entity names and the back matter do not count.
- S4 counts come from `datasets/<slug>/data-facts.json`, measured by `/datasets prepare` or `/datasets facts`, never typed by hand. An undeclared feature count stays `null`.
- S5 names, forbidden variants and dataset order are declared in `couplings.json` `entities`; text, captions, tables, the supplement and the figures' own text are read.
- S6 a paper without declarations keeps its verdict: warnings read `unmeasured`.
- S7 operator, 2026-12-12, verbatim: «dale, corre el experimento C18f e implementa el grupo 2». Group 2 as proposed: R4 `compared-not-reviewed`, R6 `code-style-name`, R10 `spelling-variant`, R12 `missing-limitation`, R16 `figure-load`, R20 one contribution name does not enumerate, R23 `definition-near-use`, R27 `results-follow-contributions`, R29 `author-names`, R32 `citation-command-fits-style`, R34 `pipeline-voice`.
- S8 only R32 blocks, and only `venue build` (`CITATION_COMMAND_UNPRINTABLE`). The rest are warnings under `verify`'s `editorial` key and never change `clean`.
- S9 each rule warns on the version the coauthor read where that version had the defect, and is quiet on the corrected one.

## Tasks
| ID | Specs | Route | Status |
| --- | --- | --- | --- |
| T1 | S4 | inline | done (3969b783): `datasets facts` |
| T2 | S2, S3, S5, S6 | inline | done (446caf71, 4488bd30): `paper_consistency.py`, `verify`, `write`, `couplings` |
| T3 | S1 | inline | done: docs, CHANGELOG, full suite, check on the manuscript that motivated the rules |
| T4 | S7, S8, S9 | inline | in progress: `paper_editorial.py`, `venue build`, `contribution-list`, `couplings` |

## Log
- L1 (2026-12-12): operator request as in S1. The main checkout held uncommitted work of another branch, so this runs in its own worktree.
- L2 (2026-12-12): on the manuscript that motivated the rules, the version the coauthor read gives 15 copied sentences, 59 features in the data against 69 in the text, 27 name or order findings and the `q`/`Q` clash; the corrected version gives none.
- L3 (2026-12-12): Risk: item 3 (a new check makes `verify` unclean and `write` refuse in existing workspaces). An independent verifier reproduced ten defects; fixed in 4488bd30 with a test each: quotation forms, `write` and `verify` exemptions, hand-edited `entities`, a run of bare numbers, the title without a sidecar, the index set `\mathcal{K}`, measured views lost by a second `prepare`. Kept on purpose: a stock phrase of seven words counts as copied; the count warnings also fire on subsets (`1,000 samples for tuning`); `$\mathcal{K}$ denotes the classes` beside `k=1,\dots,K` still warns, because `Q` and `\mathcal{Q}` is the clash the coauthor reported; extreme synthetic inputs are slow. The recheck confirmed the fixes and found one evasion (a copy between two inch marks), also fixed.
- L4 (2026-12-12): native review off for this clone, so none was started. Two definitions of one idea under two symbols stay undetected.
- L5 (2026-12-12): full suite on 4488bd30: 12567 passed, 3 failed. The version hygiene test asks for a version bump, which the release makes. `test_mcp_tools` audits the workspace with the papersmith installed from the main checkout, which lacks the new file; with this branch's source the audit is clean. `test_the_toy_targets_left_nothing_behind` was run again alone.
- L6 (2026-12-12): operator request as in S7.
- L7 (2026-12-12): on the version the coauthor read, nine of the ten checks warn: 43 arrows and 32 boxes in the overview diagram, seven British words in an American text, a transductive step absent from the limitations, four loss terms used two subsections later, results that open on the second contribution, underscore names, an author without ORCID iD, the AI-pipeline sentence, and six `\citet` the KBS style cannot print. On the corrected version only `code-style-name` still warns, on condition names the authors kept. `compared-not-reviewed` found nothing in either version, so only its tests prove it.
- L8 (2026-12-12): Risk: item 3 (`venue build` refuses papers it accepted, `contribution-list` changes its verdict rule). An independent verifier found S6 and S8 hold, and eleven groups of false warnings or silent defects. Fixed with a test each: `\citet` the paper defines with `\def`, `\let` or `\DeclareRobustCommand`, or never typesets; a `Baselines` section before the results; `\subsection{Limitations}`; sentences that only point to the limitations; papers about language models; the AI-use declaration without block markers; `\foreach` ranges and `edge` arrows; a commented babel line; name suffixes and unreadable title blocks. Kept on purpose: closed style and word lists, no expansion of macros or global TikZ styles, and an opening paragraph that names one contribution counts as taking it up. Not confirmed against an installed file: `IEEEtran`, `splncs03`, `splncs04`, `spmpsci`, `spphys`, `vancouver`.

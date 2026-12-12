# Manuscript consistency checks
Objective: catch the defects a coauthor found in a manuscript that `verify` and the judges had passed: counts that disagree with the data, near-verbatim citing sentences, several names or orders for one dataset, one letter with two meanings. Branch `feat/manuscript-consistency-checks` (worktree papersmith-ai-worktrees/manuscript-consistency, from `main` b5de50d2). Delivery: ask-on-risk; no push without the operator. Runner: `.venv/bin/python -m pytest`.

## Specs
- S1 operator, 2026-12-12, verbatim: «sí, implementa el grupo 1 en smith». Group 1 as approved: counts against data; near-verbatim copy of the cited source (7 words or more); one name and order per dataset, method and metric; one symbol with two meanings inside the methods. The rule "figure labels come from the data, never typed by hand" goes with names and order.
- S2 `cited-source-overlap` blocks from the first release (`clean` false; `write` and `write --precheck` refuse `CITED_SOURCE_OVERLAP`). The other three are warnings.
- S3 a sentence is compared only with the ingested Markdown of the sources it cites. Quoted text, the source's own title, declared entity names and the back matter do not count.
- S4 counts come from `datasets/<slug>/data-facts.json`, measured by `/datasets prepare` or `/datasets facts`, never typed by hand. An undeclared feature count stays `null`.
- S5 names, forbidden variants and dataset order are declared in `couplings.json` `entities`; text, captions, tables, the supplement and the figures' own text are read.
- S6 a paper without declarations keeps its verdict: warnings read `unmeasured`.

## Tasks
| ID | Specs | Route | Status |
| --- | --- | --- | --- |
| T1 | S4 | inline | `datasets facts` |
| T2 | S2, S3, S5, S6 | inline | `paper_consistency.py`, `verify`, `write`, `couplings` |
| T3 | S1 | inline | docs, CHANGELOG, full suite, check on the manuscript that motivated the rules |

## Log
- L1 (2026-12-12): operator request as in S1. The main checkout held uncommitted work of another branch, so this runs in its own worktree.

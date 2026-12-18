# The board shows the current state without being asked (release 0.92.0)
Objective: `smith ui`, "Update board", a new `smith ui --refresh-only` and the GitHub Pages export regenerate every deterministic artifact an agent used to rebuild by hand on "actualiza smith ui", so the board and the published snapshot show the current proposal, ideas and phase. Branch: feat/board-auto-refresh (from main 0.91.1, a4f4f4db). Delivery: work-unit commits, merged with --no-ff, then release 0.92.0. Runner: `.venv/bin/python -m pytest`.

## Specs
- S1. Operator request (2026-12-18), verbatim: «al levantar smith ui o pedir el github pages, no se reflejan los artefsctos ni se visualizan los avances en el dashboard. el usuario debe escribir textualmente actualizar smith ui, reconstruir fases segun lo actualizado, mira como esto se puede hacer de forma automatica y al levantar smith ui o github pages o al dar actualizar tablero desde el mismo tablero y boton, verdadaermante se vea el estado actual del peoceso».
- S2. The refresh (start-up, "Update board", `--refresh-only`, export) also runs the steps an agent ran by hand in cenizapaper (session ecc566a0):
  - proposal sky: for the latest published revision with an overlay, `merge_proposal_sky` + `check_atlas --pool` + `render_atlas` write `sota-pool/atlas.with-proposal.json` and `proposals/<revision>.graph.html`, only when the graph is missing or older than its overlay or `sota-pool/atlas.json`; a failing check never overwrites the graph.
  - novelty graph source: `.papersmith/novelty_graph.json` follows the specification: idea nodes (problem-tree causes and effects, pillars, hypotheses) are added, updated and pruned to the current ids; every other node and link an agent wrote is kept; a graph is created from the specification when none exists.
  - citations: the deterministic citations check runs and its failures are reported as a warning, never fixed.
- S3. Phases rebuilt from the state: the Concept Map phase badge shows the computed current phase (`/api/model` `phase_label`), not only the free-text `trl` an agent wrote; `trl` stays as its tooltip.
- S4. GitHub Pages and the snapshot export refresh first (`--no-refresh` opts out); `smith ui --refresh-only` refreshes and prints where the project stands, without serving.
- S5. The deliberation publish steps and the harness flow call `smith ui --refresh-only` instead of ad-hoc scripts. Docs, CHANGELOG.
- S6. «si, implementalo, luego push y release».
- S7. «luego actualiza smith en esta pc beelink y en cenizapaper».
- Non-goal: content a model writes (contribution type, enrichment prose) is not regenerated; the board keeps flagging it stale.

## Tasks
- T1 [x] S2 — board_refresh steps `proposal_sky`, `novelty_source`, `citations`; new `novelty_sync.py`, `proposal_sky.py`; message lines and i18n. Route: inline (no writer reason: one owner, sequential units). RED: import error; GREEN 63+3. Commit ec83ec25.
- T2 [x] S3 — `phase_label` in /api/model (localized), Concept Map badge with `trl` tooltip. Route: inline. RED 2 failing; GREEN. Commit bb6fe4a3.
- T3 [x] S4 — export refreshes, `--refresh-only` in server.py and ui.py, docs/cli.md, ui-github SKILL. Route: inline. RED 7 failing; GREEN. Commit eaf2526e.
- T4 [x] S5 — proposal-deliberation and experimental-deliberation SKILL, harness flow template, README/docs (CHANGELOG in the release). Route: inline. Commit 5b6d80e7.
- T5 [x] S6 — merge 5a72f3a6, release commit affb2911 merged as 8ce0b860, tag v0.92.0, pushed, GitHub release published, publish.yml run 50326457770 green, PyPI 0.92.0.
- T6 [x] S7 — pipx papersmith-ai 0.92.0 on the Beelink; cenizapaper `smith upgrade` (0 migrations, 16 files) to 0.92.0; `smith ui --refresh-only` and a live /api/model check.

## Log
- L1 (2026-12-18, user): the S1 request, verbatim above.
- L2: diagnosis. board_refresh.ARTIFACT_IDS covers ideas, atlas, atlas_manuscript, manuscript_graph, novelty viewer copy, health. server.main returns for --export-snapshot before the start-up refresh, so --publish-pages exports stale files. model_spec.trl is free text only agents rewrite. In cenizapaper "actualiza smith ui" made the agent run merge/check/render of the latest overlay, a hand-written novelty_graph.json builder, a trl rewrite, the citations check, then POST /api/board/refresh. The start-up refresh already waits and repaints in board-refresh.js.
- L3 (2026-12-18, user): «si, implementalo, luego push y release».
- L4: T1 probe on a copy of cenizapaper: proposal_sky up to date (r05), novelty_source changed H1-H4 labels to the spec titles (they now carry their equation), citations 40 ideas cited, every other artifact ok.
- L5: T2 neighbour suites (24 files touching the model API, localize, export, i18n, board): 2363 passed, 2 skipped.
- L6: T3 changes the pinned publish invariant on purpose: test_ui_pages_publish now asserts HEAD, branch, index and every pre-existing file unchanged and new files only among the refresh's derived artifacts (observed: .papersmith/manuscript_graph.json, novelty_graph.html); with --no-refresh the workspace stays exactly as it was. Risk: none of items 1-6 beyond the requested CLI behaviour change (item 3 excludes requested changes).
- L7: T4 harness flow paragraph changed in the template and its four projections; characterization golden harness-flow.json regenerated, diff limited to that paragraph.
- L8 (2026-12-18, user): «luego actualiza smith en esta pc beelink y en cenizapaper».
- L9: T4 checks: skill and deliberation suites 3457 passed; sync-repo-harness --check clean (215 files); proposal SKILL paragraph moved under the novelty graph section (test_novelty_graph_language reads its first mention).
- L10: full suite on the branch (-n 4): 12697 passed, 7 failed. Expected: test_shipped_changes_since_the_last_release_moved_the_version (the release moves it). Load-sensitive, pass alone: office linear scan, paper_clusters five hundred papers, journal_finder transparency and no-cache (3/3 pass alone on branch and on a4f4f4db). Pre-existing on a4f4f4db too: test_section_house_style venue templates quoted verbatim (2 subtests; back-matter contract, outside this change).
- L11: release 0.92.0: version sources, dashboard i18n, journals and PyPI checks 200 passed; pushed main 8ce0b860 and v0.92.0; publish.yml green; PyPI serves 0.92.0.
- L12: cenizapaper (branch feat/selective-ash-poc, 81 files already uncommitted from the 0.91.0 upgrade and project work; diff and untracked files backed up in the session scratchpad before upgrading). `smith upgrade .`: no migrations, 16 framework files. `smith ui . --refresh-only`: every artifact ok, citations 40 cited, Phase 5 ACTIVE, 8 of 11 phases, 4 of 6 gates, G-EXP-POC and G-NOVELTY open, missing 5.7-5.14. Live server: /api/model phase_label "Phase 5: Proof of concept and experiments · 8 of 11 phases passed" (es: "Fase 5: Prueba de concepto y experimentos · 8 de 11 fases aprobadas"). Nothing committed in cenizapaper.

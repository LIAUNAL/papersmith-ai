# Documentation index

Where each kind of document lives, and which ones describe the forge as it is
today. Start with the [README](../README.md) for installation and the order of
the work.

## Active guidance

These describe current behavior. When code and one of these disagree, the
document is the defect.

| Topic | Where |
|---|---|
| What each skill accepts and promises | `skills/<name>/SKILL.md` (source of truth) |
| Guided tour of every skill, with flow diagrams | [skills.md](skills.md) |
| Interactive guide in English and Spanish, from an empty terminal to the compiled paper (live at <https://liaunal.github.io/papersmith-ai/>, published on GitHub Pages by `.github/workflows/pages.yml`; Spanish text in `docs/guia/es.js`; captures retaken per language with `docs/guia/capture.mjs`, GitHub screens drawn by `docs/guia/github-screens.mjs`) | [guia/index.html](guia/index.html) |
| Connecting GitHub: browser login, classic and fine-grained tokens, and what each permission is for | [github-token.md](github-token.md); step by step in the guide's chapter [Connect GitHub](https://liaunal.github.io/papersmith-ai/#github-1) |
| Every `smith` command | [cli.md](cli.md); `smith <command> --help` is the source of truth |
| Project context for agents | [`openspec/project-context.md`](../openspec/project-context.md) |
| Current capability specs | [`openspec/specs/`](../openspec/specs/) (one `spec.md` per capability) |
| Harness support, per harness | [harness-support-matrix.md](harness-support-matrix.md) |
| Guard hooks | [guard-hooks.md](guard-hooks.md) |
| MCP server and tool catalogue | [mcp.md](mcp.md) |
| Per-user Asta/OpenAlex API keys (`smith keys`, the Doctor → API keys panel) and Ai2's Asta discovery | [mcp.md](mcp.md#literature-discovery-ai2s-asta-asta); the `keys` command in [cli.md](cli.md) |
| Idea shaping before `/plausibility` for a vague idea (`/idea-shaping`, `smith idea`, the *Idea* tab, `.papersmith/idea_brief.json`) | [cli.md](cli.md#smith-idea-verb-dir); [skills.md](skills.md#32-idea-shaping--a-vague-idea-shaped-into-two-sentences-before-plausibility) |
| The *Idea* tab's thematic help in step 4 (`banco-lia`, `uv`, offline behaviour) | [mcp.md](mcp.md#the-dashboards-thematic-help) |
| The dashboard's tabs, including *Experimentos* (results discussion) and *Novedad & Hallazgos* | [cli.md](cli.md#smith-ui-dir) |
| The eleven phases and their order: Phase 4's problem and pillars → hypotheses → mathematics → SOTA citations → judge-reviewer, Phase 5's protocol → proof of concept → its verification (`G-EXP-POC`) → full experiments, and the gates | [cli.md](cli.md#smith-ui-dir) ("The phases"); the "Paper construction flow" of [`CLAUDE.md`](../CLAUDE.md) |
| The SOTA citations contract (`.papersmith/citations.json`, each citation's verbatim `quote` of its abstract, `citations_cli.py check`/`routes`) and the judge-reviewer (`JUDGE_REVIEW_OWED`, see [skills.md](skills.md#3-proposal-deliberation--discuss-the-mathematics-and-publish-revisions)), and the `smith atlas` commands (`build`, `cited`, `coverage`, `summary`, `novelty`) | [`skills/_core/results/README.md`](../skills/_core/results/README.md); [cli.md](cli.md#smith-atlas-build-dir) |
| Novelty assessment, the proof-of-concept verification (`smith novelty --gate poc`, `G-EXP-POC`), the `G-NOVELTY` gate and `smith novelty`; the results-discussion tool | [cli.md](cli.md#smith-novelty-statusapproveiteratereset) |
| Choosing a journal by quartile range, the quartile source, the OpenAlex key and its budget, the free fallback providers when OpenAlex is unavailable (`--source`, unknown quartiles), the fit formula and facets, the review-time estimate and the response cache | [README](../README.md#choosing-and-adapting-to-a-journal); [skills.md](skills.md#19-journal-finder--a-journal-chosen-on-evidence-a-template-adapted-on-approval) |
| Adapting the manuscript to a chosen journal: the `venue` verbs, the `venue-adapter` agent and the approval gate | [skills.md](skills.md#9-paper-writing--from-the-section-contracts-to-the-pdf-with-nothing-assumed); `skills/paper-writing/SKILL.md` ("Venue adaptation") |
| The PDF Preview tab's journal block and its `/api/journals*`, `/api/venues*`, venue compile and `/api/pdf?venue=` routes | [cli.md](cli.md#smith-ui-dir) |
| Releasing | [releasing.md](releasing.md) |
| Dashboard under WSL | [wsl-dashboard.md](wsl-dashboard.md) |
| The support terminal: platforms, agents, activation | [terminals.md](terminals.md) |
| Flow diagrams | [diagrams/README.md](diagrams/README.md) |
| Repository maintenance (issues and PRs) | [`maintainer/skills/backlog-steward/SKILL.md`](../maintainer/skills/backlog-steward/SKILL.md) |

## History

These record how the forge got here. They are kept for audit and are never
edited to match today's behavior; a dated measurement in them is true of its
date.

| Record | Where |
|---|---|
| Release notes, newest first | [`CHANGELOG.md`](../CHANGELOG.md) |
| Completed OpenSpec changes, dated | [`openspec/changes/archive/`](../openspec/changes/archive/) |
| Feature task logs | [`odd/tasks/`](../odd/tasks/) |
| Maintenance essays | [`MAINTENANCE-the-forge-carries-no-paper-inside.md`](../MAINTENANCE-the-forge-carries-no-paper-inside.md), [`MAINTENANCE-seven-ways-to-fail-green.md`](../MAINTENANCE-seven-ways-to-fail-green.md) |

## Policy

- A new reference page goes under `docs/` and gets a row here; the README links
  to it instead of growing.
- When an OpenSpec change is done it moves to `openspec/changes/archive/<date>-<name>/`;
  its lasting requirements go to `openspec/specs/`.
- History is archived, never deleted: moving a page keeps its links working, and
  a dated record is not rewritten to match today.

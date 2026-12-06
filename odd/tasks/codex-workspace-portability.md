# Codex workspace portability
Branch: feat/codex-workspace-portability · Delivery: ask-on-risk · Forecast: ~300 authored lines
Verification: focused pytest, npm test, pytest, and local Codex discovery.

## Specs
- S1: "crea el mirror o la portablidad necesaria lara que sea funciinal en codex" — verify checkout discovery and add opt-in native skill discovery for Smith paper workspaces, using the canonical skills tree.
- S2: "sin alterar el flujo smith ni dañar la funcionalidad en otros agentes como claude, opencode, pi, agy" — preserve default harnesses, existing routing and projection; do not silently substitute agents or weaken permissions.

## Tasks
- T1 (S1–S2) — inline, opt-in skill projection, routing guidance, and CLI regression checks; `1aa3291d`; focused and live checks passed, full-suite evidence incomplete.
- T2 (S1–S2) — named-agent and automatic prompt-gate parity remains pending; a safe equivalent of the existing tool restrictions has not been established.

## Log
- L1: revsia el proyecto actual, revusa que tengas acceso a engram, y revisa que el proyecto sea compatible con codex, crea el mirror o la portablidad necesaria lara que sea funciinal en codex, sin alterar el flujo smith ni dañar la funcionalidad en otros agentes como claude, opencode, pi, agy
- L2: ok dale
- Evidence: live checkout discovery found 35 skills via .agents/skills. Codex custom agents inherit parent permissions; a Claude tools allow-list cannot be assumed to enforce the same boundary in Codex. Continue safe skill discovery independently.
- RED: CLI init and upgrade rejected the `codex` runtime. GREEN: 86 focused tests and 42 subtests passed, including simultaneous selection, a user-owned skills directory, and an invalid runtime that must not mutate the workspace.
- Live proof: Codex found 27 enabled Smith workspace skills without errors; clean-kit init and idempotent upgrade passed. Default, all legacy runtimes (including `agy`), and invalid tool arguments matched baseline stdout/stderr/exit status after normalizing scratch paths and kit provenance. Independent comparison also found the four existing harness render maps byte-identical.
- Independent full suites: npm and pytest stopped after eight-minute stalls; not green. Five observed npm deliberation test failures also reproduced at baseline. A scratch-only Git inventory failure did not reproduce in the actual checkout.
- Risk: item 3 (shared `--tools` runtime validation and skill projection); independent verification found no candidate-caused blocker in the skills-only scope. Native review was off in this clone.

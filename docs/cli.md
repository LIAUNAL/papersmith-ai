# The CLI commands

Moved out of the README (#79). `smith --help` and `smith <command> --help` are the source of truth; this page explains each command. Back to the [README](../README.md).

Every command runs as `smith <command> [options] [<dir>]` (`smith` is the only
command; the `papersmith` alias was removed in 0.70.0). `<dir>` defaults
to the current directory and has to point at an initialized workspace, except for
`init`. Global flag: `--version`.

| Command | What it does |
|---------|----------|
| `init` | Creates a standalone research workspace |
| `upgrade` | Syncs the framework's scaffolding while preserving the research |
| `kind` | Moves a workspace to the line of the paper type agreed after plausibility (`kind set <type> --by <name>`) |
| `idea` | Optional guided phase before plausibility: sources, profile, experience, interests, three topics and a two-sentence draft in `.papersmith/idea_brief.json` |
| `status` | Reports workspace health, proposals, runs and inbox |
| `ingest` | Ingests a literature PDF or URL into Markdown |
| `deliberate` | Talks to the `proposal-deliberation` engine |
| `implement` | Delegates to the `proposal-implementation` harness |
| `run` | Runs a compute profile (local / Kaggle / Slurm) |
| `remote` | Packs, pushes and follows remote jobs directly |
| `target` | Lists, selects and checks compute targets |
| `audit` | Audits the structure and detects drift in what was generated |
| `doctor` | One health table: framework, packages, tools, skills, agents and phases |
| `gpu` | Reports this machine's GPU (NVIDIA, AMD, Apple Silicon), what blocks it and the exact fix |
| `novelty` | Reads the novelty assessment and records the `G-NOVELTY` decision (approve, iterate, reset) |
| `ui` | Serves the local Paper Command Center (DAG, gates, sections, wiring) |
| `atlas` | SOTA atlas actions: `build`, `cited`, `coverage`, `summary`, `novelty` (the dashboard's graph buttons) |
| `paper` | Checks on the compiled manuscript (`paper qa`) |
| `mcp` | Exposes the orchestrator and the paper verbs over Model Context Protocol |
| `env` | Manages the workspace's micromamba Python environment |
| `team` | The team registry: remote accounts associated with distinct emails (`list`, `add`, `remove`) |
| `colab` | Signs team owners in to the official Colab CLI and reports their state (`login`, `status`) |
| `keys` | Your Asta and OpenAlex API keys, stored once per user and never printed (`set`, `status`, `clear`) |

### `smith init [<dir>]`

```bash
smith init ~/papers/sparse-ae \
  --title "Sparse Autoencoder Audit" \
  --topic "mechanistic interpretability" \
  --remote kaggle
```

| Flag | Effect |
|------|--------|
| `--title TEXT` | Paper title, written into the workspace documents |
| `--topic TEXT` | Research topic |
| `--tools TEXT` | Runtimes to provision, comma-separated |
| `--remote {kaggle,local,slurm}` | Default compute target (default: `kaggle`) |
| `--kind {experimental,review,observational-measurement,hardware,lab-simulation,data-resource,experiment-intervention,qualitative-participatory,restructure}` | The paper line (default: `experimental`). `review` creates a PRISMA 2020 systematic review workspace with no experiments: the review section contracts in `sections/`, a `review/` folder for the protocol, searches, screening and synthesis records of `/systematic-review`, the review flow in every harness entrypoint, and `paper_kind: "review"` in `.papersmith/config.json`, which `smith upgrade` keeps. `observational-measurement` creates an observational, diagnostic-validation or measurement-instrument study workspace: the study section contracts in `sections/`, the `protocol/`, `study/`, `analysis/` and `datasets/` folders of the shared empirical tools, the `/observational-measurement` skill, the line's flow in every harness entrypoint and `paper_kind: "observational-measurement"`. `hardware` creates an open hardware or instrument workspace with the same folders: the HardwareX section contracts in `sections/` (specifications table, hardware in context, hardware description, design files, bill of materials, build and operation instructions, validation and characterization), the measurement core's records under `study/`, the `/hardware` skill and its flow. `lab-simulation` creates a laboratory or simulation study workspace with the same folders and the measurement core. `data-resource` creates a data resource workspace (a corpus, dataset or benchmark released as the contribution) with the same folders: the data descriptor section contracts in `sections/` (background and summary, methods, data records, technical validation, usage notes, code availability), the `/data-resource` skill and its flow. `experiment-intervention` creates a trial with people or a field, crop or animal experiment workspace with the same folders: the CONSORT 2025-shaped section contracts in `sections/` (trial design, randomisation from the operator's allocation record, blinding, participant flow, harms, with optional field-experiment blocks for plots, blocks and experimental units, mixed models and animal husbandry), the `/experiment-intervention` skill and its flow. `qualitative-participatory` creates a qualitative or mixed-methods study, expert consensus or foresight study, or experience report workspace with the same folders: the SRQR-shaped section contracts in `sections/` (approach and paradigm, reflexivity, sampling and its sufficiency, data processing from the operator's transcript register, the analysis from the codebook versions and the theme sign-off, participant quotes checked verbatim, with optional consensus blocks for the panel, the pre-specified threshold, the rounds and the MICMAC map, and optional experience-report blocks), the `/qualitative-participatory` skill and its flow. `restructure` creates a workspace that rebuilds a base draft the operator already wrote: the draft's reconstruction from `draft-evaluation` (`.papersmith/revisions/draft-evaluation/artifacts.json`) is read, and the problem tree, hypotheses and experiments are written as the sections of `sections-restructure/`, each approved by the operator (`/restructure`; `python -m skills._core.command_center.restructure_rebuild --root <dir> rebuild-check`). A workspace never receives another line's files. See [The restructure line](../README.md#the-restructure-line-rebuilding-a-base-draft), [The review line](../README.md#the-review-line-systematic-reviews), [The observational and measurement line](../README.md#the-observational-and-measurement-line), [The hardware line](../README.md#the-hardware-line), [The lab-simulation line](../README.md#the-lab-simulation-line), [The data-resource line](../README.md#the-data-resource-line), [The experiment-intervention line](../README.md#the-experiment-intervention-line) and [The qualitative-participatory line](../README.md#the-qualitative-participatory-line) |
| `<dir>` | Where the workspace goes; omitted, it is the current directory (`smith init` alone sets up the folder you are in, on every operating system) |
| `--import-existing` | Explicitly initialize a nonempty directory while preserving existing files: keeps its `README.md`, merges papersmith's block into its `.gitignore`, and refuses any other file or symlink collision before copying |
| `--no-npm` | Skips the best-effort `npm install` (offline/hermetic use) |
| `--no-env` | Skips provisioning the workspace's Python environment; `smith ui` still opens, from the shared dashboard runtime it installs on first use (see `smith ui` below) |
| `--progress` | Forces a plain-text progress log with an estimate of the time left; useful in CI, where the bar is noise and the log is what matters |
| `--no-progress` | Draws no progress even when the output is a terminal |
| `--allow-dirty-kit` | Initializes even when the kit has uncommitted changes in its distributed paths, or when its git state cannot be read; the workspace records that it came from such a kit (see [Kit provenance](#kit-provenance)) |

By default `smith init` refuses a nonempty destination. For a directory with
existing research files, use `smith init <dir> --import-existing` (or
`smith init --import-existing` from inside it): it scaffolds alongside them.
Two root files nearly every repository has are not collisions: an existing
`README.md` is kept as it is, and an existing `.gitignore` keeps every line and
gains papersmith's managed block on top (the same merge `smith upgrade` does).
Any other existing generated path (`CLAUDE.md`, a `.gitkeep`, `package.json`…)
is refused rather than replaced. It is not an upgrade of an existing
Papersmith workspace; use `smith upgrade` for that. The merge requires filesystem
support for no-follow, directory-relative operations and fails closed if it is
unavailable. A failed merge attempts to remove only scaffold paths it can still
identify; concurrent directory moves or later npm/environment provisioning may
leave new artifacts requiring manual cleanup. Filesystem races and external
installers mean this is not an atomic transaction or a guarantee against other
processes changing the destination.

The step that dominates the run is environment provisioning, and until 0.9.0 it
ran with its output captured: several minutes with no signal at all. `init` now
draws a bar with an estimate of the time left on a terminal, and prints the log of
the two child processes it runs. The estimate starts from declared values and
recalibrates against the pace the run itself measures; a step that overruns its
share moves the number up rather than contradicting itself. When the output is not
a terminal — a pipe, the MCP server, the suite — nothing is printed, so a stream
another program is reading stays clean.

Creates `.papersmith/`, `guidance/{paper-guide,reference-papers,data-paper}/`,
`proposals/`, `paper/`, `experiments/`, `implementations/`, `kaggle-inbox/`,
plus the kit copy and its manifest. The full shape of the tree is in
[Inside the workspace](../README.md#inside-the-workspace).

### `smith upgrade [<dir>]`

```bash
smith upgrade ~/papers/sparse-ae
```

| Flag | Effect |
|------|--------|
| `--tools TEXT` | Replaces the active runtime generators |
| `--force` | Forces framework files to be written, replacing edited section contracts with the kit's |
| `--allow-downgrade` | Allows installing a framework version older than the one the workspace records |
| `--no-migrate` | Syncs the framework files without migrating artifacts; the recorded version does not advance |
| `--plan-migrations` | Reports the pending artifact migrations and exits without writing anything |
| `--allow-dirty-kit` | Syncs even when the kit has uncommitted changes or an unreadable git state; the workspace records it |

It only touches files the framework manages — never `guidance/`,
`proposals/`, `paper/`, `experiments/`, `implementations/`, `kaggle-inbox/`,
`papersmith.yaml`, `package.json`, `README.md` or the `.env*` files.
It renders the managed `.gitignore` block from `papersmith.yaml`'s
`track_research_content`: `false` (the default) keeps research content local,
`true` versions `paper/`, `proposals/`, `experiments/`, `guidance/` and
`protocol/` and ignores only their build products (see the README's workspace
layout). Changing the setting takes effect at the next `smith upgrade`, in
either direction; until then `audit --check-drift` reports the block.
A section contract in `sections/` that the workspace edited (its bytes differ
from the copy the manifest records) is kept and reported as
`Kept edited contract: <path>`; `status` lists it as drift, and `--force`
replaces it with the kit's.
Against a kit checkout without reinstalling:
`PAPERSMITH_KIT_ROOT=/path/to/papersmith-ai smith upgrade <dir>`.

#### Kit provenance

Since 0.14.0, `init` and every `upgrade` write `.papersmith/kit-source.json`:
the framework version, the commit the kit came from, whether it had uncommitted
changes (`dirty`) and where the CLI resolved it from (`checkout`, `bundled` or
`override`). `smith status` shows it on the `Kit source:` line. A workspace
created before 0.14.0 does not have it and `status` says
`unknown (recorded before 0.14.0)`; the next `upgrade` writes it, so no
migration is needed.

With an editable install (`pipx install -e`) the kit is the live checkout,
uncommitted edits included. That is why `init` and `upgrade` refuse, before
writing a byte, when the paths the kit distributes (`skills/`, `sections/`,
`.claude/agents/`, the provisioning scripts, `env/`, `requirements.txt` and
`src/papersmith/`) have changes or untracked files, and also when the kit's git
state cannot be determined (no `git`, the tree is not a repository): unknown is
treated as dirty, not as clean. Commit or stash the changes, or repeat with
`--allow-dirty-kit`; the record then carries `allowedDirty: true`. The bundled
kit of a wheel install records the commit `scripts/build-kit.py` captured when
it was built; a kit built from a dirty tree is refused too. If that kit carries
no provenance (it was built before 0.14.0 or without git), it is admitted with
the commit unknown, because its bytes are a frozen copy, not live edits. The
variable `PAPERSMITH_ALLOW_DIRTY_KIT=1` is equivalent to the flag; it exists for
the test suite, which runs from a checkout that is almost always dirty.

#### Artifact migrations

Syncing files is not enough. A release can change the shape of an artifact the
workspace already produced, and the new scaffolding is then left reading old
state with nothing to notice. That is why `upgrade` runs artifact migrations in
a single place: after copying the kit, because a migration may need the scripts
and assets of the release that just arrived, and before writing
`.papersmith/version`.

One rule with no exceptions follows from that order. **The recorded version
advances when that version's migrations are done.** If one fails, the marker
stays where it was, the command exits non-zero and the next run retries.
`--no-migrate` does not move the marker either when something was left pending:
advancing it there would turn the flag into a way of recording a release the
artifacts never reached, and `status`'s `version_match` would report that as
agreement.

The manifest is the opposite case and is written every time. It describes files,
and the files did move; withholding it would make `status` report everything it
had just synced as drift.

There are two classes of migration. One is **version-bound** and runs once, when
the workspace sits below its gate and the installed kit at it or above; it is
recorded in `.papersmith/migrations.json` and does not repeat. The other is a
**convergence** migration: it has no gate, asks the file system through a
read-only probe and is evaluated on every run, because the next release can
change what there is to converge on. A workspace that already satisfies it writes
nothing.

The current version ships four convergence migrations:

- **`sota-pool-scaffold`** creates `sota-pool/.gitkeep` in workspaces older than
  the release that began scaffolding the graph pool.
- **`atlas-render-refresh`** re-renders `sota-pool/atlas.html` when its atlas,
  its renderer or the viewer bundle it inlines changed. The decision is taken
  from hashes stored in `sota-pool/.atlas-render.json`, not from modification
  dates: the mtime of a copy says when the file was written, and `upgrade`
  rewrites it for reasons that have nothing to do with the page.
- **`mcp-legacy-papersmith-command`** points every server in `.mcp.json`,
  `.pi/mcp.json` and `.agents/mcp_config.json` whose `command` is the bare
  `papersmith` (what `mcp print-config` printed up to 0.18.x) at `smith`, the
  only command since 0.70.0. It rewrites that one field and keeps every other
  server, key and argument; an explicit path is left as written.
- **`paper-writing-asta-roles`** names Ai2's Asta first in `papersmith.yaml`'s
  `paper_writing.roles.resolution` and `discovery`, once (stamped in
  `.papersmith/connector-roles.json`, so removing it later is never overruled).
  Asta is asked only once its key is set (`smith keys set asta`), so without the
  key nothing changes. Only the lists the template seeded are edited, line
  endings kept; a customized list is left as written and reported once.

When the recorded version cannot be ordered — the marker was lost, or it says
something without a number — a version-bound migration cannot be placed on
either side of its gate. It is reported as `undetermined` and never applied:
migrating artifacts under a relation nobody established is exactly the silence
the downgrade guard already removes on the file side. Convergence migrations are
unaffected, because they ask the disk.

`--plan-migrations` is not called `--dry-run` on purpose. That name would suggest
it also previews the kit copy, the per-harness projections and the orphan sweep,
and it does not: a flag should not overstate its scope.

A damaged `.papersmith/migrations.json` makes `upgrade` refuse before writing a
byte, alongside the downgrade guard and for the same reason. Reading it as empty
would re-apply every migration it was recording. `status` answers differently on
purpose: it reports it as a warning, because a command that only informs and
also crashes leaves the workspace with no way to ask what is wrong with it.

### `smith kind set <type> [<dir>]`

```bash
smith kind set review --by "Ana" ~/papers/gnn-drug
```

Moves a workspace to the line of the paper type the operator agreed after
plausibility (`/paper-type`). `<type>` is a catalogue id
(`skills/_core/paper_types/paper_types.json`): `applied-ai` maps to the
`experimental` line, `review` to the `review` line, and
`observational-measurement`, `hardware`, `lab-simulation`, `data-resource`,
`experiment-intervention` and `qualitative-participatory` each to the line of the
same name. Every catalogue type has a line today; a type the catalogue marks
planned would have none yet and refuses. The command records the agreement in
`.papersmith/paper_type.json` (the idea must be scored first, or it refuses
with `SCORES_ABSENT`), writes `paper_kind` in `.papersmith/config.json` and
runs `smith upgrade`, which applies the line's section contracts and
regenerates the flow text of every harness entrypoint. The other line's files
are removed only when unedited; an edited one stays and is reported as
`Stranded (edited, kept): <path>`; a skill with one edited file stays whole.
The new line's research folders (`review/`; `protocol/`, `study/`,
`analysis/`, `datasets/`; or `proposals/`, `experiments/`, `implementations/`,
`kaggle-inbox/`) are created when missing. Leaving an empirical-line workspace
(`observational-measurement`, `hardware`, `lab-simulation`, `data-resource`, `experiment-intervention`, `qualitative-participatory`) also refuses once a study-protocol revision
(`protocol/study-protocol-*-v*.md`) or the protocol lock
(`study/protocol.lock.json`) exists, unless `--force`. A refusal
(including `upgrade`'s own, such as a downgrade) leaves the records as they
were. When the workspace already follows the type's line, only the agreement
is recorded.

| Flag | Effect |
|------|--------|
| `--by TEXT` | The operator who agreed the type (required) |
| `--force` | Moves the workspace even when a proposal revision (`proposals/*-r*.md`) or `paper/main.tex` exists (in an empirical-line workspace, also a study-protocol revision or the protocol lock) |
| `--allow-dirty-kit` | Moves the workspace even when the kit source has uncommitted changes, as `smith upgrade --allow-dirty-kit` |

### `smith idea [<verb>] [<dir>]`

```bash
smith idea                                   # start: the six steps, interactively
smith idea start --answers answers.json --bank none
smith idea bank --list
smith idea bank --choose banco-lia
smith idea profile --orcid 0000-0002-1825-0097
smith idea topics --propose
smith idea topics --choose t1,t3
smith idea draft --compose
smith idea draft --check
smith idea approve
smith idea handoff
smith idea show --json
```

The optional guided phase before plausibility (lane 2a of phase 2; the skill
is `/idea-shaping` and the dashboard's *Idea* tab shows the same record). It
helps an operator with a vague idea reach the two sentences `/plausibility`
needs, and records every step in `.papersmith/idea_brief.json`, which
plausibility and `/paper-type` may read. `smith idea` forwards to the engine
`skills/_core/idea/idea_cli.py`; plain `smith idea` runs `start`. Every verb
takes the workspace as `ROOT` or `--root DIR` (default: the current
directory) and `--json` to print one JSON object on stdout.

| Verb | What it does |
|------|--------------|
| `start` | Runs steps 1 to 6 interactively, one question at a time. `--answers FILE.json` runs them without interaction from a JSON object whose keys are the steps: `bank`, `profile`, `experience`, `interests`, `chosen`, `draft`, plus `n` (how many topics) and `approve`; `--bank banco-lia\|none\|<server>` sets the step-1 source; `--yes` approves the draft without asking when the prompt gate passes |
| `show` | Prints the brief |
| `bank` | Step 1, the sources. `--list` (also what `bank` with no option does) lists `banco-lia` and the other servers of the workspace's `.mcp.json` that smith does not manage; `--probe SERVER` runs `initialize` and `tools/list` and reports whether it is available and compatible (it exposes `search_bank`, optionally `taxonomy`) and its tools; `--choose banco-lia\|none\|SERVER` records the choice (a compatible server is searched like banco-lia; any other is usable only through the agent's own `mcp__<server>__*` tools; `none` queries no bank); `--add NAME --command CMD` or `--add NAME --url URL` writes a server entry to `.mcp.json`, keeping the other servers and the file's mode, and refuses a symlinked `.mcp.json` |
| `profile` | Step 2. `--orcid`, `--openalex`, `--scholar` or `--name` finds the author in OpenAlex and summarises their works into topics. A Google Scholar link is used only to find the author's name; Scholar is never scraped. Offline or unmatched, it records the reason and never fails |
| `experience` | Step 3: `--level student\|early-career\|experienced\|senior`, `--methods LIST`, `--resources LIST` (data, equipment, compute), `--time TEXT`; lists are comma-separated, and each answer is merged, never erasing the others |
| `interests` | Step 4: `--keywords LIST`, `--domain TEXT`, `--admired TEXT` (title or DOI) |
| `topics` | Step 5. `--propose` computes three candidate topics (`--n N` for another number) from the interests, the profile and, when the chosen bank is compatible, its hits, each evidence item naming its source, with OpenAlex counts of the last four years when reachable; it clears the previous pick. `--choose t1,t2` records the operator's pick or combination, and `--note TEXT` the angle they want with it |
| `draft` | Step 6. `--compose` composes a draft of two or more sentences naming a problem and a proposal from the chosen topics; `--text TEXT` (`-` reads stdin) records the operator's own text. Both record the draft, unapproved, with its prompt-gate result (score and what is missing). `--check` only scores the `--text` given, else the recorded draft, against the plausibility rules of the prompt gate and records nothing. With no option it prints the recorded draft |
| `approve` | Records the operator's approval of the draft and prints the handoff line; refuses while the gate fails |
| `handoff` | Prints `/plausibility <draft>`; refuses unless the draft is approved. It never launches plausibility |

A refusal prints `<CODE>: <message>` on stderr (with `--json`, `{"ok": false,
"error": <CODE>, "message": ...}` on stdout) and exits 1; a usage error exits
2. The codes:

- Brief and steps: `BRIEF_UNREADABLE`, `NOT_A_WORKSPACE`, `ANSWERS_UNREADABLE`,
  `LEVEL_UNKNOWN`, `STEP_UNKNOWN`, `STEP_INVALID`.
- Sources: `BANK_CHOICE_INVALID`, `SERVER_MISSING`, `SERVER_UNKNOWN`,
  `SERVER_MANAGED`, `SERVER_EXISTS`, `SERVER_NAME_INVALID`, `SERVER_SPEC`,
  `FIELD_TYPE`, `MCP_CONFIG_UNREADABLE`, `MCP_CONFIG_SYMLINK`.
- Topics: `TOPICS_ABSENT`, `TOPIC_MISSING`, `TOPIC_UNKNOWN`.
- Draft and handoff: `DRAFT_EMPTY`, `DRAFT_TOO_LONG`, `DRAFT_ABSENT`,
  `DRAFT_GATE_FAILED`, `DRAFT_NOT_APPROVED`.

### `smith status [<dir>]`

```bash
smith status --json
```

| Flag | Effect |
|------|--------|
| `--json` | Machine-readable snapshot (versions, proposals, runs, inbox) |
| `--verbose` | Also prints the projection notes (`note: ...`) to stderr |

The projection notes (for example `agent 'x': tool 'WebSearch' has no Pi tool;
not granted`, a Claude tool another runtime cannot grant) are emitted by `init`
and `upgrade` when they write the projections. `status` no longer repeats them
as a `UserWarning` on every call: they go into `framework.generator_notes` in
the JSON and are printed only with `--verbose`.

It includes the kit provenance the workspace recorded (`Kit source:`; see
[Kit provenance](#kit-provenance)).

The proposal stage (`Proposal: <file> (<stage>)`) is derived from the engine's
state for the latest managed revision: `published` when its publication receipt
(`.proposal-deliberation/receipts/<file>.json`) is committed and its
`documentShaAfter` is the document's current digest, `edited-after-publication`
when the bytes changed afterwards, and `draft` when there is no committed
receipt. The legacy `proposals/deliberated/` and `proposals/accepted/` folders
are still read first, for old workspaces.

Reports the drifted files by name; the exit code stays `0` while drift is
reported (a non-zero code is a known gap, recorded as a follow-up).

#### Release notice

`smith status`, `smith doctor` and `smith ui` say when a newer papersmith-ai
release is on PyPI. They read `info.version` from
`https://pypi.org/pypi/papersmith-ai/json` at most once a day (2 s timeout) and
keep the answer in `$XDG_CACHE_HOME/papersmith/latest.json` (default
`~/.cache/papersmith/latest.json`), reused for 24 hours; a failed attempt is
cached too, so an offline machine waits at most once a day. Only a final
release newer than `smith --version` counts: an equal, older or pre-release
version prints nothing, and no network, a timeout, an HTTP error or a
malformed answer print nothing and never change the exit code.

The notice names both versions, the command that upgrades the CLI the way it
was installed, and `smith upgrade <dir>` for each workspace:

| Installed with | Suggested command |
|----------------|-------------------|
| `pipx install papersmith-ai` | `pipx upgrade papersmith-ai` |
| `uv tool install papersmith-ai` | `uv tool upgrade papersmith-ai` |
| `pip install papersmith-ai` | `python -m pip install -U papersmith-ai` |
| a `git+` URL | `pipx install --force git+<url>` (with pip: `pip install --upgrade --force-reinstall "papersmith-ai @ git+<url>"`) |
| a clone (`pip install -e .`, `pipx install .`, or run from the tree) | `git -C <clone> pull` and the matching reinstall |

`smith status` prints it as a `note:` line on stderr, and `smith status --json`
carries it as `update` (`{installed, latest, command, channel,
workspace_command, message}`), `null` when there is nothing newer. `smith
doctor` reports it as the `framework` row `latest release` (see below), and
the dashboard shows a badge in its topbar (hover it for the command); the
dashboard only reads the cache, which `smith ui` refreshes in the background,
so a page load never waits on PyPI.

`PAPERSMITH_NO_UPDATE_CHECK=1`, or any value of `CI`, turns the check off
completely: no network call, no cache read, no notice.

### `smith ingest <file_or_url> [<dir>]`

```bash
smith ingest https://arxiv.org/abs/2309.08600
smith ingest ~/Downloads/reference-paper.pdf --ocr
```

| Flag | Effect |
|------|--------|
| `--ocr` | Balanced OCR-oriented extraction mode (heavier, for scans) |

Downloads/classifies the reference, extracts it to Markdown with LaTeX equations
and figure files (one folder per paper) and refreshes the index. The first run
downloads ~1.5 GB of Surya weights when the environment was not pre-provisioned.

It accepts only PDFs (a local `.pdf` or an arXiv/OpenReview/PDF URL); any other
source is refused, and the message names the two routes for material that is
already text, both owned by `proposal-deliberation`: Markdown to seed a new
proposal goes in `guidance/paper-guide/` (read by `CREATE_INITIAL_REVISION`),
and an existing draft that must become v1 as it stands goes in `proposals/` and
is adopted with `ADOPT_INITIAL_REVISION`.

### `smith deliberate [<dir>]`

```bash
smith deliberate . --action status
smith deliberate . --action init --instruction "First sentence. Second sentence."
smith deliberate . --action adopt --revision draft.md --instruction "Adopt as v1."
smith deliberate . --request-file request.json
```

| Flag | Effect |
|------|--------|
| `--action ACTION` | The engine's real operation (`status`, `init`, `adopt`, successors…) or a supported alias |
| `--request JSON` / `--request-file FILE` | Raw JSON object / the file holding it |
| `--serve` | Persistent JSON-lines mode |
| `--revision FILE` | Managed source file the operation applies to |
| `--instruction TEXT`, `--query TEXT` | Instruction / query payloads |
| `--selected-entry-id ID`, `--decisions JSON` | Resolved edit decisions, for mutation operations |
| `--accept`, `--acceptance-token TOKEN` | Accept a `CREATE_SUCCESSOR` preview |
| `--withdrawal-operation-id ID`, `--withdrawal-reason TEXT` | Withdraw a published revision |
| `--prior-conclusion TEXT` | Prior conclusion for follow-up operations |

Runs the deterministic, AST-verified deliberation engine, keyless and local (no
state operation calls a model).

`--action adopt` is `ADOPT_INITIAL_REVISION`: it turns an unmanaged `.md` in
`proposals/`, named with `--revision`, into v1, and like every operation except
`status` and `resolve` it requires `--instruction`. The bridge has no
`--dry-run`; a preview of `init` or `adopt` is requested with `--request` and
`"dryRun": true`, which the bridge passes to the engine unchanged:

```bash
smith deliberate . --request '{"operation":"ADOPT_INITIAL_REVISION","sourceFilename":"draft.md","instruction":"Adopt as v1.","dryRun":true}'
```

### `smith implement [<dir>]`

```bash
smith implement . --action verify --target implementations/demo
smith implement . --action probe --target implementations/demo
```

`--action` is required. The bridge runs only these actions: `env`, `name`,
`plan`, `apply`, `admit`, `handoff`, `compose`, `probe` (alias `benchmark`) and
`verify`. Supporting flags: `--target`, `--name`, `--plan`, `--finding`,
`--entry-text`, `--python`, `--shards`, `--revision`; whatever follows the known
flags is forwarded as `extra` to `implementation_cli.py`.

`--action materialize` still works, but it is an alias of `apply` (the layout
migration approved with `--plan`), **not** of the engine's `materialize`
(`--stage`/`--authored`/`--adopt`). Every use prints a note to stderr; write it
as `--action apply`.

The rest of the engine's commands do not go through the bridge and are run
directly with the skill's launcher, which sets the domain profile:

```bash
python3 skills/proposal-implementation/scripts/implementation_cli.py materialize \
  --target implementations/demo --name Demo --stage scaffold --plan plan.json --seed 7
```

Direct: `walk`, `materialize`, `adopt`, `position`, `discuss`, `propose`,
`gate`, `offer`, `launch-plan`, `close`, `step`, `settle`, `defect` (and `agree` in
`experimental-implementation`, with its own `implementation_cli.py`). Asking the
bridge for one of them (except `materialize`, the alias above) refuses and names
this route. If you set `IMPLEMENTATION_DOMAIN_PROFILE` by hand, it must be an
absolute path (a relative one is refused with
`IMPLEMENTATION_DOMAIN_PROFILE_NOT_ABSOLUTE`). The commands that write the
ledger (`position`, `propose`, `gate`, `offer`, `close`, `step`, `settle`,
`defect`, `walk`) require `--session <id>`; what that id is is in
`skills/proposal-implementation/references/usage.md`, "Session ids".

### `smith run <profile> [<dir>]`

```bash
smith run smoke_and_invariants --dry-run
smith run sweep_training --target kaggle-gpu-pool --consent <token>
```

| Flag | Effect |
|------|--------|
| `--target NAME` | Overrides the profile's compute target |
| `--dry-run` | Plans only — records the command, dispatches nothing |
| `--shard VALUE` | Runs a single shard of the campaign |
| `--consent TOKEN` | Consent token for remote submission (forwarded, enforced downstream) |
| `--implementation NAME` | The `implementations/` directory that `{target}` and `{target_python}` name (default: the only one there is) |

Profile placeholders: `{paper_slug}` (the workspace folder name), `{job_id}`,
`{shard_value}`, and since 0.14.0 `{target}` (`implementations/<name>`) and
`{target_python}` (the interpreter of the target's own `.venv`, created by the
implementation skill's `env` command). The default `smoke_and_invariants`
profile runs `{target_python} -m pytest {target}/tests/test_invariants.py`,
never a `pytest` from the PATH. If the target cannot be resolved (none or
several in `implementations/` without `--implementation`, or no `.venv` when the
profile names `{target_python}`), `run` refuses before dispatching or recording
anything; `--dry-run` does not refuse and reports it in `target_resolution`. A
pre-0.14.0 profile that names `implementations/{paper_slug}` keeps working
while that directory exists; if it does not, `run` refuses and says which lines
to change (`papersmith.yaml` is yours: `upgrade` does not rewrite it).

Dispatches per provider (local subprocess / Kaggle submit / `sbatch` over ssh)
and appends each job to `.papersmith/runs_ledger.jsonl`. The Python processes it
launches on the local machine (the local job and the Kaggle submit) run with
`PYTHONDONTWRITEBYTECODE=1`, as do the skill scripts the CLI invokes: they leave
no `__pycache__` inside the workspace.

### `smith remote {pack,push,status,pull,sync} [<dir>]`

```bash
smith remote pack --target kaggle-gpu-pool --entrypoint train.py
smith remote status --job <job-id>
smith remote pull --job <job-id> --dest ./results
```

Key flags: `--target`, `--entrypoint`, `--backend`, `--account`, `--job`,
`--submission-id`, `--dest`, `--consent`, `--smoke`, `--unit` (campaign scope,
repeatable), `--force`, `--resolve`, plus the job-definition flags (`--service`,
`--job-name`, `--product`, `--commit`, `--repo-url`, `--repo-ref`,
`--run-module`, `--run-function`, `--clone-path`, `--regenerate`). Extra tokens
are forwarded to `remote_cli.py`. A real submission spends quota: prefer
`--smoke` and `--dry-run` first (see
[Remote compute, carefully](../README.md#remote-compute-carefully)).

`smith remote` wraps five operations (`pack` = `generate-job`, `push` =
`submit`, `status`, `pull` = `fetch`, `sync` = `reconcile`). The rest of the
remote-execution CLI runs directly, under the workspace env interpreter:

```bash
python skills/remote-execution/scripts/remote_cli.py generate-jobs --target <repo> --product <Name> \
    [--from-schedule <schedule output.json>] [--dataset <slug>]... \
    [--smoke-module M --smoke-function F] [--smoke-kwargs '<json>'] \
    [--smoke-required-evidence <path>]... [--repo-url URL] [--repo-ref REF] \
    [--repo-credential <token file>] [--regenerate] [--workspace <dir>] \
    [--accept-unresolved] [--accept-unresolved-reads] [--accept-produced-reads] \
    [--smoke-kwargs-for <step> '<json>']... [--carry-path-for <step> <path>]... \
    [--input-dataset <owner/slug>]... [--input-dataset-for <step> <owner/slug>]... \
    [--only <step>]... [--skip <step>]...
python skills/remote-execution/scripts/remote_cli.py preflight --target <repo> \
    --entrypoint <repo>/tools/<service>/<job-name>/runner.ipynb [--entrypoint ...] \
    [--worker <id>]... [--expect-accelerator <name|sm_*>] \
    [--timing <Results/timing.json>] [--candidate <host>:<owner>/<machine>] \
    [--stage poc|full] [--units N] [--unit <id>]... [--deadline-block smoke|run] \
    [--local-smoke-kwargs '<json>'] [--local-timeout SECONDS] \
    [--skip-rehearsal] [--keep-rehearsal <new dir>] [--interpreter <python>] \
    [--repo-credential <token file>] [--workspace <workspace>]
python skills/remote-execution/scripts/remote_cli.py distribute --target <repo> \
    --entrypoint <runner.ipynb> --backend kaggle|colab --unit <id>... [--timing <file>] [--stage poc|full]
python skills/remote-execution/scripts/remote_cli.py remaining --target <repo> \
    --entrypoint <runner.ipynb> --unit <id>... [--unit-field <field>]
```

- `generate-jobs` writes one job folder per remote step the product's
  `__steps__` declares and prints the single `preflight` command over all of
  them; `--only`/`--skip` choose the steps, and the `--*-for` flags set one
  step's smoke kwargs, carry paths or input datasets.
- `generate-job --dataset <slug>` (and `generate-jobs --dataset`) declares a
  workspace dataset as the job's input, with the preparation's sha256 values
  as `datasetChecks`; it uploads nothing.
- `preflight` checks each job locally before its first remote rehearsal
  (pin, diagrams, interpreter, code reachability, inputs, a local rehearsal,
  each account, the accelerator, a deadline rehearsal for a session chain,
  session fit) and exits non-zero on any `fail`; it never submits.
- `distribute` and campaign `submit` (`--unit`, `--timing`, `--stage`,
  `--no-carry`) place every unit: past the granted slots, units join per-slot
  queues, and units already `done` or `inFlight` are left out.
- `remaining` lists the units with no complete result; a returned result no
  longer on disk is `unknown`, with the `refetch` command that brings it back.

The refusal codes, the report shapes and the session-chain rule are in the
remote-execution section of the [skill tour](skills.md#8-remote-execution--the-record-of-what-was-sent-out)
and in `skills/remote-execution/SKILL.md`.

### `smith target {list,set,check}`

```bash
smith target list
smith target set kaggle-gpu-pool
smith target check
smith target check slurm-cluster
```

- `list [<dir>]` — configured targets, marking the active one with `*`.
- `set <name> [<dir>]` — persists the default target in `.papersmith/config.json`.
- `check [<name>] [<dir>]` — connectivity test: `local` looks for Python, `kaggle`
  goes through the accounts helper, `remote-ssh` tries
  `ssh -o BatchMode=yes -o ConnectTimeout=5 <host> true`.

### `smith audit [<dir>]`

```bash
smith audit --check-drift
```

| Flag | Effect |
|------|--------|
| `--check-drift` | Also reports drift in generated files as findings (never repairs) |
| `--verbose` | With `--check-drift`, also prints the projection notes to stderr (the same as `status --verbose`) |

Audits the workspace's structure and consistency. It is bound to the `skill-audit`
subject today; drift is reported, not fixed.
When `paper/main.pdf` exists it also prints one read-only `manuscript qa:` line:
the finding count of the stored `paper/.qa/qa.json` and whether `main.pdf` changed
since (`smith paper qa`). It never changes the exit code.

> **Note:** `kaggle-accounts` (validate/remove/list/discover/materialize) has no
> `smith` subcommand yet — it runs as
> `python3 skills/kaggle-accounts/scripts/accounts_cli.py …` or indirectly
> through `target check`.

### `smith doctor [<dir>]`

```bash
smith doctor            # readable table
smith doctor --json     # {summary, rows}
```

| Flag | Effect |
|------|--------|
| `--json` | Prints `{summary, rows}`; each row is `{area, item, state, detail}` |

One table of the workspace's health, read-only. Each row has a state: `ok`,
`absent` (an optional piece that is not there, or a phase still pending),
`warn` or `fail`; the summary is the worst state present. The areas:

- **framework**: installed CLI, kit and workspace versions, drift (the same
  generator, manifest and surplus checks as `smith audit --check-drift`),
  pending migrations, the sync of each harness projection, and the `latest
  release` row ([release notice](#release-notice)): `warn` when PyPI has a
  newer release, `ok` when the CLI is current, and `ok` with `not checked:
  <reason>` when the check is turned off or PyPI cannot be reached, so the
  network never moves the summary.
- **packages**: the workspace interpreter's Python and the packages the forge
  needs (`numpy`, `pyyaml`, `fastapi`, ...).
- **tools**: `git`, `node`, `micromamba`, TeX (`latexmk`, `lualatex`,
  `pdflatex`) and the rasterizers (`pdftoppm`, `pdftocairo`, `gs`, `sips`).
  Tools are looked up on `PATH` and then in the known TeX directories
  (`/Library/TeX/texbin`, `/usr/local/texlive/*/bin/*`, `/opt/texlive/*/bin/*`),
  so it works on macOS, Linux and Windows under WSL. A missing tool is a row,
  never a crash; with no TeX engine or no rasterizer at all, a `warn` row says so.
  Two more rows say whether the `asta key` and the `openalex key` are
  configured (stored, or exported) — offline, never the value: `absent` when not
  (both are optional), `warn` when a stored file is ignored as insecure.
- **skills** and **agents**: each one present, projected to every enabled
  harness, and each skill front door answering `--help`.
- **flows**: the dashboard's phases and their status (`PASS`, `ACTIVE`,
  `PENDING`).

The packages, skills, agents and phases are measured by the workspace
interpreter (`python -m skills._core.command_center.doctor_view <dir>`), the
same one `smith ui` runs; if it cannot run, those areas report one `warn` row
with the reason. The dashboard shows the same table in its **Smith Doctor** tab
(`GET /api/doctor`). Its backend runs under the workspace interpreter, which
does not hold the `papersmith` package, so `smith ui` passes the CLI's own
interpreter as `PAPERSMITH_CLI_PYTHON` and the tab builds its rows there.

Exits `0` unless a row is `fail` (a skill without its `SKILL.md`, a missing
agent file, an unresolvable kit); then it exits `4` (`EXECUTION_ERROR`).

**Which model each agent runs on.** `smith doctor` checks that the agents are
there; the model they run on is listed by the workspace interpreter, read-only:

```bash
python -m skills._core.command_center.agent_models .          # readable report
python -m skills._core.command_center.agent_models . --json   # the dashboard's payload
```

For every agent and each harness it is projected to (Claude Code, OpenCode,
Pi, Antigravity) it prints the model it runs on: `pinned` (the Claude Code
`model:` line, a Pi `subagents.agentOverrides.<name>.model`, or
`CLAUDE_CODE_SUBAGENT_MODEL` forced with `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`),
or `inherits` and the model the harness's config files name, else "the
session's model" and how to see it. A judge (`contract-auditor`,
`section-grounding-auditor`, `ai-auditor`, `paper-reviewer`) not confirmed on
a top-tier model (Opus or Fable) prints a `WARNING` with how to pin another
model in that harness; every inherited model prints a note. See
[terminals.md](terminals.md#the-agents-office-panel) for where each harness keeps its
model and which pins survive `smith upgrade`. It reads only the model keys of
those files, never a credential. Exits `0`.

### `smith gpu [<dir>]`

```bash
smith gpu                                   # readable report
smith gpu --json                            # the probe as JSON
smith gpu --python .micromamba/envs/papersmith-marker/bin/python
```

| Flag | Effect |
|------|--------|
| `--json` | Prints the whole probe: `vendor`, `cards` (PCI id, VRAM/GTT bytes), `gfx_targets`, `rocm_supported`, `nodes`, `accessible`, `group`, `sg_remedy`, `llama`, `torch`, `accelerators`, `remedies` |
| `--python <interpreter>` | Probes that interpreter's PyTorch (default: the workspace interpreter, else this one) |

Read-only. Runs the kit's shared probe (`skills/_core/gpu/gpu_probe.py`, the
one paper ingestion and `scripts/setup_env.py` use) and reports the GPU
vendor, the AMD gfx target (`gfx_target_version` 110500 is `gfx1150`), VRAM
and GTT, whether this process can open `/dev/kfd` and `/dev/dri/renderD*`,
the `render` group state, the Vulkan devices of the `llama-server` beside the
interpreter (`LLAMA_CPP_BINARY` overrides it) and the PyTorch backend (`cuda`,
`hip`, `mps` or `cpu`). Each blocker is one `remedies` entry with its code
and exact command:

| Code | Command |
|------|---------|
| `GPU_GROUP_MISSING` | `sudo usermod -aG render,video $USER`, then log in again |
| `GPU_GROUP_NOT_IN_SESSION` | `sg render -c '<command>'` (ingestion re-runs itself this way) |
| `ROCM_TORCH_MISSING` | `<python> -m pip install --index-url https://stable.repo.amd.com/rocm/whl-next/ ... torch[device-<gfx>]==... torchvision[device-<gfx>]==...`, or `smith env install --rocm` |
| `ROCM_TARGET_UNSUPPORTED` | none; Vulkan still serves Marker, `smith env install --rocm` forces the wheels |
| `HSA_OVERRIDE_SET` | `unset HSA_OVERRIDE_GFX_VERSION` (a natively supported target needs no override) |
| `CUDA_TORCH_MISSING` | `smith env install --cuda` |
| `LLAMA_SERVER_MISSING` | `smith env install` |
| `VULKAN_MISSING` | none; install your distribution's Mesa Vulkan driver |

Works outside a workspace (the probe then comes from the kit). Always exits `0`.
`smith env install` takes `--rocm` to force AMD's ROCm PyTorch wheels and
`--cpu` to forbid every GPU build; without either it picks CUDA on NVIDIA,
ROCm on a supported AMD target and the CPU build otherwise, and prints why.
It builds the environment from that build's lock, `env/<cpu|cuda|rocm>.conda-lock.yml`.
An environment already built from the same lock bytes (recorded in its
`conda-meta/papersmith-environment.json`, with whether the ingestion layer went
in) is left as it is, unless `--rebuild` asks for a rebuild anyway (after packages
were changed by hand); any other existing
environment is rebuilt so it holds exactly the lock's packages, after every
package has been downloaded, so a failed download leaves it untouched (packages
added to it by hand are not kept); on
a platform the lock does not cover (`env/locks.json`) it solves
`env/environment.yml` live and warns that the result is not reproducible. The
ROCm wheels and, unless `--no-ingestion`, `env/ingestion.txt` go in on top.

### `smith ui [<dir>]`

```bash
smith ui --port 8080
smith ui ~/papers/sparse-ae --no-browser
smith ui --refresh-only                 # update the board, print where the project stands, exit
smith ui --export-static ./dashboard-static
smith ui --export-snapshot ./site
smith ui --export-snapshot ./site --snapshot-lang en --no-ai-history
smith ui . --publish-pages              # asks before pushing
smith ui . --publish-pages --yes --no-ai-history
```

| Flag | Effect |
|------|--------|
| `--host HOST` | Bind address (default `127.0.0.1`) |
| `--port PORT` | Preferred port; if it is taken, the next free one |
| `--no-browser` | Does not open the browser |
| `--no-refresh` | Does not regenerate the board's derived artifacts when the server starts, nor before `--export-snapshot` or `--publish-pages` (see *Board refresh* below); only forwarded when supplied |
| `--refresh-only` | Regenerates the board's derived artifacts, prints each one's state, the current phase, its missing steps, the open gates and what needs attention, and exits without serving; exit code 1 when an artifact failed, 2 outside a workspace |
| `--export-static <dir>` | Copies the dashboard build to `<dir>` and exits |
| `--export-snapshot <dir>` | Writes a static, read-only snapshot of this workspace's dashboard to `<dir>` (for GitHub Pages) and exits; see *Read-only snapshot* below |
| `--snapshot-lang en,es` | Languages the snapshot answers in (default `en,es`) |
| `--ai-history` / `--no-ai-history` | Includes the AI History tab and its conversations in the snapshot, masked (default: included) |
| `--publish-pages` | Exports a fresh snapshot and publishes it to GitHub Pages; see *Publishing to GitHub Pages* below |
| `--pages-branch <branch>` | With `--publish-pages`: the branch Pages serves (default `gh-pages`) |
| `--pages-remote <remote>` | With `--publish-pages`: the git remote pushed to (default `origin`) |
| `--yes` | With `--publish-pages`: publishes without the interactive confirmation |
| `--allowed-host HOST:PORT` | Also accepts that `Host` header (repeatable); only forwarded to the backend when supplied |
| `--allow-unauthenticated-network` | Permits a non-loopback `--host` (see *Network exposure* below); only forwarded when supplied |
| `--no-terminal` | Does not offer the dashboard's support terminal (offered by default on a loopback bind only; see `--network-terminal`) |
| `--network-terminal` | Also offers the support terminal and the API keys panel on a non-loopback `--host`, behind a secret (see *Network exposure* below); needs `--allow-unauthenticated-network`; only forwarded when supplied |
| `--lan` / `--no-lan` | Serves the dashboard to the other machines on your network in one switch: `0.0.0.0`, this machine's own addresses and names for the `Host` check, and the terminal behind a secret kept in `~/.config/papersmith/terminal-token` (see *One switch for your home network* below); `PAPERSMITH_UI_LAN=1` makes it the default |
| `--terminal-token-file <path>` | With `--network-terminal`: reads the secret from `<path>` (mode `600`, 32 to 256 characters from `A-Z a-z 0-9 . _ ~ -`) instead of generating one at each start, and never prints it; a relative path is resolved from where `smith ui` runs |

**Board refresh.** When the server starts it regenerates, in the background,
every artifact the board draws from local files without a key or the network:
first the ideas sync (`idea_sync.py`: the pillars, hypotheses and problem tree
of `.papersmith/model_spec.json` brought to the latest proposal revision's sky
overlay, retiring what that revision dropped), then the latest revision drawn
inside the SOTA sky (`proposal_sky.py`: the workspace's own
`merge_proposal_sky.py`, `check_atlas.py` and `render_atlas.py` write
`sota-pool/atlas.with-proposal.json` and `proposals/<revision>.graph.html`,
only when that picture is missing or older than its overlay or the atlas, and
never over a good picture when the check fails), the SOTA atlas page (`sota-pool/atlas.html`, through the workspace's own
`check_atlas.py` and `render_atlas.py`, written only when the check passes),
the atlas manuscript layer, the manuscript graph
(`.papersmith/manuscript_graph.json`), the novelty graph's source
(`novelty_sync.py`: the idea nodes of `.papersmith/novelty_graph.json`, the
causes, effects, pillars and hypotheses, added, updated and pruned to the
specification's current ideas, every other node an agent wrote kept; built from
the specification when there is none) and its viewer copy
(`.papersmith/novelty_graph.html`), the SOTA citations check (read-only; what
the ideas still owe is reported as *needs attention*) and the wiring health. An artifact whose
input is not there yet is skipped, and one generator that fails never stops
the others. The files land in watched folders, so the board repaints itself;
the page then reports where the project stands. The topbar's **Update board**
button (`POST /api/board/refresh`, same origin only, one refresh at a time)
runs the same refresh on demand and shows the current phase, the steps still
missing in it, the phases locked behind it, the open and failed gates, and
which artifacts were regenerated, skipped or failed. `GET /api/board/summary`
answers the same summary read-only, with the last refresh. What an agent
writes (the proposal's overlay and prose, the contribution type, the journal
ranks that need OpenAlex) is not regenerated: the summary names it as a missing
step instead. `--no-refresh` keeps the start read-only. `smith ui
--refresh-only` runs the same refresh without serving and prints the summary;
the deliberation skills run it after publishing a revision, so the board is
current without anyone asking. The Concept Map's phase badge shows the phase
the evidence on disk puts the project in (`/api/model` `phase_label`); the
agent's own note (`trl`) is its tooltip.

**Read-only snapshot.** `--export-snapshot <dir>` runs the workspace's own
backend once, in-process: it first runs the board refresh above (`--no-refresh`
skips it), so the snapshot, and the GitHub Pages site made from it, shows the
current state rather than the last time someone updated the board, and writes every read-only answer the dashboard needs
as a file under `<dir>/snapshot/`, indexed in `snapshot/manifest.json`, next to
the shipped assets, an `index.html` and `.nojekyll`. Any static host serves the
folder, under a sub-path too (`https://<user>.github.io/<repo>/`). In it,
`snapshot.js` answers the page's `/api/` requests from those files, refuses every
write with `403 STATIC_SNAPSHOT`, hides every control that runs something (phase
runs, agents, the support terminal, rebuilds, novelty decisions, PDF edits,
journal searches) and shows a "Read-only snapshot of <workspace> · <date>"
banner. Nothing is written into the workspace while it exports, and a previous
snapshot in `<dir>` is replaced; any other non-empty `<dir>` is refused.

A Pages site is public even for a private repository, so the snapshot copies an
allow-list only. It never carries the Smith Doctor or the support terminal, the
experiments tab's accounts, team members, credential status and local
environment, the operator's PDF annotations, or files under `guidance/` and
dot-folders, and the workspace and home paths become `.` and `~`. The AI History
tab and the conversations it lists are included unless `--no-ai-history` is
given. Every text answer, those conversations included, is masked first:
credentials and tokens become `[secret]`, email addresses `[email]`, and the
people the workspace declares (the authors of `papersmith.yaml`,
`.papersmith/config.json`, `.papersmith/model_spec.json` and `paper/main.tex`,
the members and accounts of `.papersmith/team.json`, the system user, its full
name and git's `user.name` and `user.email`) `[author-N]`, `[member-N]` and
`[user]`. A name typed free-form that the workspace does not declare cannot be
recognized, and the compiled PDF and figures are copied as they are, so they
show the paper's own author block.

**Publishing to GitHub Pages.** `smith ui [<dir>] --publish-pages` (the
`/ui-github` skill runs it) puts that snapshot on the web. It is a flag of
`smith ui`, like `--export-snapshot`, because `smith ui` already takes the
workspace as its positional `<dir>`, so a `pages` subcommand word would be read
as a directory. In order, it:

1. reads the URL of the remote (`--pages-remote`, default `origin`) as
   configured and refuses unless it is a `github.com` repository
   (`https://github.com/<owner>/<repo>(.git)`, `ssh://git@github.com/...` or
   `git@github.com:<owner>/<repo>.git`), or when the workspace is not a git
   repository or has no remote of that name;
2. exports a fresh snapshot with the workspace's own backend into a temporary
   directory outside the workspace (`--snapshot-lang` and `--no-ai-history`
   apply; the AI history is included by default), refuses if the export
   fails, and copies the snapshot's paper PDF, when it has one, to `paper.pdf`
   at the root, so `<site>/paper.pdf` opens the paper;
3. prints what it is about to publish: that the site is PUBLIC, whether the
   AI history is included, the file count and size, and that the PDF and
   figures are published as they are; then it asks `[y/N]`, or needs `--yes`
   (without a terminal and without `--yes` it refuses);
4. commits the snapshot, and only the snapshot, as one orphan commit
   (`Publish the read-only dashboard snapshot (<UTC timestamp>)`, authored by
   the repository's configured git user) built with a temporary index file,
   and force-pushes it by commit id to `refs/heads/<branch>` (`--pages-branch`,
   default `gh-pages`). The workspace's working tree, index, HEAD and current
   branch are never touched, and the Pages branch always holds a single
   commit;
5. makes GitHub Pages serve that branch: `gh api repos/<owner>/<repo>/pages`;
   on 404 `gh api -X POST repos/<owner>/<repo>/pages -f 'source[branch]=gh-pages'
   -f 'source[path]=/'`, and `-X PUT` with the same fields when Pages serves
   another branch or folder. It prints the site URL (`html_url`, else
   `https://<owner>.github.io/<repo>/`); GitHub takes a minute or two to build
   it after each push.

When `gh` is not installed or not authenticated, the branch is still published
and the exact `gh api` command to enable Pages is printed; it exits `1` only
when `gh` answered with an error (a private repository needs GitHub Pro, Team
or Enterprise for Pages). The privacy rules are those of the snapshot above:
the site is public even for a private repository.

**Right after `smith init`.** The dashboard runs from the workspace's environment
when it exists (`.micromamba/envs/papersmith`, then a hand-made `.venv`). A fresh
`smith init` defers that environment and the pipx install declares no runtime
dependency, so on its first run `smith ui` installs the dashboard's own
packages (`fastapi`, `uvicorn`, `watchfiles`, `PyYAML`, `httpx2`, with the bounds
the kit's `env/environment.yml` declares) once into `$XDG_CACHE_HOME/papersmith/ui-env-py<version>`
(`~/.cache/...` by default), outside every workspace, and serves from it. Only
when that install fails (offline) does it refuse, naming `smith env install`.

Serves the **Paper Command Center**: a local dashboard inside the workspace with
its tabs (fifteen in an experimental workspace), the eleven phases of the paper flow, the gates (`G-EXP-POC`,
`G-NOVELTY` and `G1` to `G4`), the ten-section matrix and the health of the
harness wiring. It updates by itself as the phases advance: the server watches
`sections/`, `openspec/`, `experiments/`, `paper/`, `sota-pool/`,
`proposals/`, `implementations/`, `guidance/`, `kaggle-inbox/`, `review/`,
`.papersmith/` and `papersmith.yaml` (a folder created after the server
started is picked up within 2 s), coalesces a burst of writes into one flush
(300 ms debounce, at most one flush per second), and pushes a `state_update`
over Server-Sent Events (`/api/events`). The page redraws the phase board and
refreshes the tab in view; any other tab refreshes when it is opened, and the
open artifact reloads when it is the file that changed. The server's own
writes (`.papersmith/ai-history/`, `.papersmith/cache/`) wake nothing. While
the event stream is down the page polls `/api/status` every 5 s, and every
30 s while it is up.

The backend lives in `skills/_core/command_center/` (part of the kit, so it
travels with every workspace) and runs standalone without Node/npm:

```bash
python -m skills._core.command_center.server --port 8080
```

**The tabs.** The dashboard opens on *Flujo Archify* (the interactive flow diagram,
served at `/api/flow`, and the table of the workspace's agents from `/api/agents`).
The rest, in order, in an experimental workspace: *Pipeline y Avance*, *Idea*,
*Tipo de paper*, *Mapa Conceptual & Modelo*, *Experimentos*, *Novedad &
Hallazgos*, *Oficina de Agentes*, *Secciones del Paper*, *Atlas de Grafos*,
*Previsualización PDF*, *Artefactos*, *Historia con IA*, *Telemetría y Costos*
and *Smith Doctor* (the table `smith doctor` prints). The English catalogue
calls them Archify Flow, Pipeline and Progress, Idea, Paper Type, Concept Map &
Model, Experiments, Novelty & Findings, Agents Office, Paper Sections, Graph
Atlas, PDF Preview, Artifacts, AI History, Telemetry and Costs, and Smith
Doctor. A review workspace shows *Revisión* after *Pipeline y Avance* and an
empirical one *Estudio*, in place of the three experimental tabs. A workspace
moved to another line (`smith kind set`) that still holds the experimental
tabs' data keeps them: `/api/status` lists in `experimental_views` each of
`modelo` (`.papersmith/model_spec.json` or a proposal), `experiments` (an
`experiments/experiments-*.md` protocol), `novelty`
(`.papersmith/novelty_gate.json`), `atlas` (`sota-pool/atlas.json`) and
`novelty-graph` (`.papersmith/novelty_graph.json`) whose file is on disk, and
the page shows those tabs and graph buttons under any line.

**The Idea tab.** *Idea* is the optional idea-shaping phase before
`/plausibility` (lane 2a; [`smith idea`](#smith-idea-verb-dir) is its terminal
front end and `/idea-shaping` its skill), shown on every line. A six-step
stepper (sources with their status chips, profile, experience, interests,
topics as cards with their evidence, and the draft with its live prompt-gate
score) records every step in `.papersmith/idea_brief.json` through the same
engine as `smith idea`; a reload opens the first unanswered step. Step 4
carries the bank's thematic help (*Ask the bank*): for `banco-lia` it calls
`POST /api/plausibility/suggest` (below), for another compatible bank the
`search` action of `/api/idea/bank`; *Use as the draft* records the bank's
proposed idea as the step-6 draft. *Talk to the guide* types `/idea-shaping`
into the agent without pressing Enter, and *Launch plausibility* is enabled
only while the editor holds the approved draft unchanged: it types
`/plausibility <draft> [prompt-gate: approved]` into the agent. Its routes,
each same-origin only (else `403`) except the `GET`, and each answering the
tab's whole state (`{ok, brief, choices, levels, ready, handoff}`, plus
`result` for the step):

- `GET /api/idea` returns the brief, the bank choices of `.mcp.json` and,
  once the draft is approved, its handoff line.
- `POST /api/idea/bank` with `{"action": "list"|"probe"|"choose"|"add"|"search", ...}`
  (`server`, `choice`, `name`, `command`, `url`, `query`); `list` is the
  default; `add` writes the server to `.mcp.json` like `smith idea bank --add`
  and chooses it.
- `POST /api/idea/profile` with `{"text"}` (an ORCID iD, OpenAlex id, Scholar
  link or name) or the explicit `orcid`, `openalex_author`, `scholar_url`,
  `name`.
- `POST /api/idea/experience` (`level`, `methods`, `resources`, `time`) and
  `POST /api/idea/interests` (`keywords`, `domain`, `admired_paper`).
- `POST /api/idea/topics` with `{"n"}` proposes topics; `POST /api/idea/choose`
  with `{"topic_ids", "note"}` records the pick.
- `POST /api/idea/draft` with `{"action": "compose"|"text"|"check", "text"}`:
  `compose` (the default) and `text` record the draft with its gate result,
  `check` only scores the text (or the recorded draft).
- `POST /api/idea/approve` approves the recorded draft.

A refusal of the engine answers `{"ok": false, "code", "message"}`: `409` for
a damaged file the operator must fix (`BRIEF_UNREADABLE`,
`MCP_CONFIG_UNREADABLE`), `422` for every other code (the list under
[`smith idea`](#smith-idea-verb-dir), plus `ACTION_UNKNOWN`, `PROFILE_MISSING`,
`QUERY_MISSING`, `TOPICS_N_INVALID`, and `FIELD_TYPE` for a field that is not
text or a list of texts).

**The Paper type tab.** *Tipo de paper* (*Paper Type* in English) shows every
type of the paper-type catalogue as a card: its score for the accepted idea,
a short description, its reporting guideline, why it fits the idea or not,
and the suggested and agreed types highlighted. Phase 2 carries the same state
as its advisory sub-step 2.5 *Paper Type* (`PASS` once a type is agreed for
the current idea; it locks nothing). Its routes:

- `GET /api/paper-type` returns `{catalogue, plausibility, decision, line,
  subphase, error}`: the catalogue, the accepted idea
  (`.papersmith/plausibility.json`), the scores and agreement
  (`.papersmith/paper_type.json`), the workspace's current line and the
  sub-step; an unreadable record or catalogue is named in `error`.
- `POST /api/paper-type/score` (same origin only, else `403`) scores the
  accepted idea again, since the SOTA pool may have changed: `200` with
  `{"ok": true, "decision": ...}`, or `422` with `IDEA_ABSENT` (no accepted
  idea yet) or `RECORD_UNREADABLE`.
- `POST /api/paper-type/agree` (same origin only, else `403`) records the
  operator's agreement from a JSON body `{type, variant, by, rationale}`:
  `200` with the record plus `line` and `layout` (`current`,
  `switch:<line>` or `planned`, as in `paper_type_cli.py agree`), or `422`
  with `OPERATOR_ABSENT`, `SCORES_ABSENT`, `SCORES_STALE`, `TYPE_UNKNOWN`,
  `VARIANT_UNKNOWN` or `RECORD_UNREADABLE`. It never moves the workspace: for
  `switch:<line>` the tab names the `smith kind set` command
  ([`smith kind set`](#smith-kind-set-type-dir)).

**The Review tab (review workspaces only).** A workspace whose `paper_kind` is
`review` shows a *Review* tab (*Revisión* in Spanish) right after *Pipeline and
Progress*; an experimental workspace never shows it, and its routes answer `409`
with `{"ok": false, "code": "NOT_A_REVIEW_WORKSPACE", "paper_kind": ...}`.
`GET /api/review` reads the `review/` records through the workspace's own
`review_cli.py` (the dashboard's copy, with a visible warning, when that one does
not load) and answers one section per panel: `summary` (`review_cli.py status`),
`protocol` (research questions, criteria, sources and queries, dates, the G-PROTOCOL
approval, whether the protocol changed after it, and the amendments; the
registration is the `review-registration` declaration of `/paper-writing`), `searches`
(the search log and the protocol sources not searched yet), `screening` (per stage:
eligible, decided, partial, conflicts with each reviewer's vote, pending per reviewer,
and Cohen's kappa or why it is not computable, since it needs exactly two reviewers),
`prisma` (the PRISMA 2020 counts, whether `review/prisma.json` still matches them, and
the flow figure `paper/Figures/prisma-flow.svg`, embedded through `/api/artifact`),
`extraction` (the protocol's fields by included study, each value with its quote or
page), `appraisal` (the risk of bias as the protocol records it: each study's
appraisal score against the protocol's threshold; no risk-of-bias domains are
invented) and `signoffs` (G-SCREENING and G-SYNTHESIS, and whether each is still
current). A record that cannot be read turns only its section into
`{"available": false, "code", "message"}`. The 27-item PRISMA 2020 checklist runs
`paper_cli.py`, so it loads only when the operator clicks its button, from
`GET /api/review/checklist`, off the server's event loop.

**The Study tab (empirical workspaces only).** A workspace whose `paper_kind` is an
empirical line (`observational-measurement`, `hardware`, `lab-simulation`, `data-resource`,
`experiment-intervention`, `qualitative-participatory`) shows a
*Study* tab (*Estudio* in Spanish) after *Pipeline and Progress*; an experimental or
review workspace never shows it, and its routes answer `409` with
`{"ok": false, "code": "NOT_A_STUDY_WORKSPACE", "paper_kind": ...}`. `GET /api/study`
reads the study records through the shared readers (`skills/_core/empirical`,
`skills/_core/participant_flow` and the workspace's `datasets_cli.py`, the dashboard's
copy with a visible warning when that one does not load) and answers one section per
panel: `protocol` (the G-STUDY-PROTOCOL lock, whether the protocol changed after it,
the latest managed revision and the amendments), `ethics` and `registration` (the latest
record, whether it is bound to the current lock or stale after an amendment, the
retrospective flag, the reason when not applicable), `data` (each own dataset's
data-use statement, dictionary summary, QC status with its domain checks, and the
de-identification and whether it is current; never a data value), `analysis` (every
logged analysis with its label and why, outcome, plan entry and exit code, the
interrupted runs, the repairs and the log's warnings), `flow` (whether
`study/flow.json` is valid, the figure `paper/Figures/participant-flow.svg` current
and embedded through `/api/artifact`, the sign-off current, and the counts) and
`reporting` (the agreed type and variant, the guideline the catalogue names for them,
and the line's other guidelines under `additional_guidelines`: a hardware workspace
names `hardwarex` and `gum-reporting`). A `hardware` or `lab-simulation` workspace, or any
workspace holding measurement records, adds `instruments`, `measurements` (each
registered raw data file, never a reading), `uncertainty` (each GUM budget with its type
A/B components, sensitivity coefficients, combined and expanded uncertainty, effective
degrees of freedom and coverage, current or stale with why, and any past-due override)
and `agreement` (bias, limits of agreement and ICC(2,1)), read through
`skills/_core/measurement/records.py`. A `data-resource` workspace, or any workspace
whose `datasets/registry.json` holds a deposit record, adds `deposit`: each dataset of
the resource (every registry entry but a toy set) with the repository, the persistent
identifier and its scheme, the licence, the landing page, the version, the deposit date,
who recorded it and the files it binds, and whether it is current or stale (a file
changed, added or missing since), read only through `datasets_cli.py`'s
`deposit_state`; a data-resource workspace's `reporting` names `datasheets`. An
`experiment-intervention` workspace, or any workspace with a `study/allocation.json`,
adds `allocation` (gate G-ALLOCATION): the method, block size, strata, concealment
statement, the list's path, row count and short sha256, the protocol revision it is
bound to, who recorded it, and whether it is current or stale (the list changed,
missing, unreadable or outside the workspace, or the protocol amended or not current),
read only through `records.allocation_state`; the allocation list itself stays the
operator's and concealed, and the tab never shows any of its values. A
`qualitative-participatory` workspace, or any workspace holding the matching record,
adds `transcripts` (gate G-TRANSCRIPTS: per registration the participant code, kind,
file, character count, short sha256, consent and de-identification statements, who
and when, current or stale, and the totals), `themes` (gate G-ANALYSIS: the codebook
versions and the operator's theme sign-off with the codebook version and the number
of transcripts it covers) and `consensus` (gate G-ROUNDS: the panel's codes and
expertise, the plan, per round and item n, percent agreement, median, IQR, consensus
and the change from the previous round, and the MICMAC ranks and quadrant per
variable at the power used), read only through `qualitative/records.py` and
`consensus.py`; never a transcript's text, a comment or an individual rating. The
`experiment-intervention` board has eleven steps with the gates G-STUDY-PROTOCOL,
G-REGISTRATION, G-ETHICS, G-ALLOCATION, G-DATA-QC and G-FLOW. A trial with people
(`human-trial`, and any workspace with no variant agreed) needs a current
registration made on or before its first enrolment (ICMJE): a retrospective
registration, one without `--first-enrolment` and a not-applicable record fail
with their reason; it also needs the signed-off CONSORT 2025 participant flow
before writing. A field experiment passes with any current registration record,
and its flow is optional and never blocks writing. G-ALLOCATION is current while
the operator's allocation list and the protocol lock are unchanged; the board
shows the record's method, row count and concealment, never the list, and the
pre-specified analyses wait for it. The `qualitative-participatory` board has ten steps with G-STUDY-PROTOCOL, G-ETHICS,
G-TRANSCRIPTS, G-ROUNDS (consensus-foresight only) and G-ANALYSIS, decided by the
agreed variant. A qualitative or mixed study (and any workspace with no variant
agreed) needs the protocol, the ethics record, current transcript registrations and
a current theme sign-off. A consensus study needs the protocol, the ethics record,
the consensus plan and every planned round, with any recorded MICMAC analysis
current; its transcripts are optional. An experience report keeps the protocol and
the transcripts optional, and G-ANALYSIS does not apply. Writing waits for every
gate. The board never shows a transcript's text, a response or a comment. A record
that cannot be read turns only its section into `{"available": false, "code",
"message"}`. The variant's reporting checklist runs the checklist engine, so it loads
only when the operator clicks its button, from `GET /api/study/checklist` (another of
the line's guidelines with `?guideline=<id>`; any other answers `400`
`GUIDELINE_NOT_THIS_LINE`), off the server's event loop; without an agreed variant or
guideline data it says "no checklist data yet".

**Experiment protocol visibility.** In *Experiments*, the protocol and its
hypotheses appear immediately after any launch-blocking warnings, before service
and environment setup. Expand an experiment to inspect its hypothesis, success
criterion and planned reports. Open and closed protocol, run, worker and HPO
study disclosures survive panel refreshes, tab returns and language changes
within the current page; a full browser reload starts a new disclosure state.

**The phases.** *Pipeline y Avance* draws the eleven phases the server reports
under `fases` in `/api/status`, each with its sub-phases and the gate that guards
it, and lights each one up from what is on disk — `sota-pool/`, `guidance/`,
`proposals/`, `implementations/`, `.experimental-deliberation/`, `experiments/`,
the credentials store, the inbox, `paper/Figures/` and `sections/`. A phase with
no artifact is reported inactive saying what is missing, never with an invented
progress. Each phase stays locked until the one before it passes (an explicit
override is available), and its card's command is the phase's first real slash
command or `smith` subcommand (Phase 10 compiles from its panel and names none).

Two phases also order their own steps:

- **Phase 4 (proposal deliberation)**: the central problem and its pillars, then
  the hypotheses, then the mathematics (sub-phases 4.1 to 4.3), then the SOTA
  citations (4.7), then the judge-reviewer (4.8), each read from its own evidence — `.papersmith/model_spec.json` or the revision's `.sky.json`
  overlay for the first two, a `$$ … \tag{N} $$` block in the latest
  `proposals/research-concept-<slug>-rNN.md` (or slugless `research-concept-rNN.md`)
  for the third (the 40-equation cap counts tagged equations only), 2 to 5 valid citations
  per central problem, direct cause, pillar, hypothesis, layer and equation in
  `.papersmith/citations.json` for the fourth (each with a `quote`: 20 to 300
  characters of the pool record's `abstract`, verbatim and starting and ending on
  word boundaries, so a reference without an abstract cannot be cited), with both concept trees whole and
  Q1 or Q2 journal articles of at most 4 years on the problem, causes, pillars and
  hypotheses (`citations_cli.py rank` records them), a valid `contribution_type` in `.papersmith/model_spec.json` for the
  fifth — and each
  locked until the one before it passes, so Phase 5 waits for the judge.
  *Mapa Conceptual & Modelo* shows the five steps with a *Generar y deliberar*
  button that types the step's `/proposal-deliberation`
  into the agent terminal (the mathematics step also offers `/math-tutor`), and the
  paper-reviewer's contribution type right after the hypotheses, with the
  *Lanzar el juez-revisor* button on that card. Each idea shows its citations
  beside it (`GET /api/citations`) with its title, year, reason and quote, or a
  mark that it owes them. `python skills/_core/results/citations_cli.py routes
  --root .` prints each pool reference with the ideas it is cited for, their
  quotes and `grounded`, plus the `uncited` ones. The phase ends with
  `smith atlas coverage .`.
- **Phase 5 (proof of concept and experiments)**: the experimental protocol
  (5.1 to 5.5), the toy set (5.6), the replication of the comparison methods
  (5.7), the proof of concept (5.8), its verification by the operator (5.9,
  `G-EXP-POC`), the timing estimate (5.10), the optional hyperparameter search
  (5.11), the full experiments (5.12, `LOCKED` until `G-EXP-POC` passes, like the
  `/experimental-implementation` action), the code review (5.13) and the remote
  rehearsal and launch (5.14). The SOTA citations of the experiments (5.15) hold
  `/proposal-implementation`, `/experimental-implementation`, the `G-EXP-POC`
  approval (`SOTA_CITATIONS_OWED`) and the phase. 5.8 and 5.12 need a product of that stage with a
  complete `Results/discussion.json` (a bare `Results/` folder reads as active)
  and 5.13 reads `Results/reviewer_report.json`. The phase passes only with a
  published protocol, a proof of concept discussed and verified, and a full
  experiment discussed, so no later phase unlocks over an unverified proof of
  concept. *Experimentos* steps through SOTA citations → proof of concept →
  verify → full experiment with one button each. An experiment is any heading,
  of any level, carrying `[exp:<id>]`.

The gates follow the same order: `G-EXP-POC` passes once a proof of concept closes
with a complete discussion and the operator verified it (`smith novelty approve
--gate poc`, or the verification card of *Novedad & Hallazgos*); `G-NOVELTY` turns
`ACTIVE` once Phase 5 passes and `PASS` when the operator approves the findings;
`G1` to `G4` read Phases 6 to 9. Phase 2's console offers **Shape the idea
first** (*Construir la idea primero*), which opens the *Idea* tab; the thematic
help lives in that tab's step 4. `/api/state` carries the diagram's edges (`pipeline_chain`
and `gate_links`) in its payload instead of the frontend; its tramos follow the
same order and map onto the eleven phases (Phase 5 as five tramos: protocol,
proof of concept, full experiments, credentials, remote run).

**Thematic help for `/plausibility`.** In step 4 (interests) of the *Idea*
tab, with `banco-lia` chosen as the source, **Ask the bank** (*Consultar el
banco*) turns 3 to 5 keywords — each trimmed, non-empty, at most 40
characters, duplicates ignored regardless of case — into a query to the
`banco-lia` MCP. The panel shows the ranked LIA items, the topics they fall
under and a proposed `/plausibility` idea (at least two sentences, in the
dashboard's language); **Use as the draft** (*Usar como borrador*) records it
as the step-6 draft, which you edit, approve and launch from step 6 with
**Launch plausibility**; nothing is launched without that click. The route is
`POST /api/plausibility/suggest` with `{"keywords": [...], "language": "es"|"en"}`;
it is same-origin only (`403` otherwise), answers `422` with the refusal
`KEYWORDS_INVALID` when the keywords break the rule above, and `200` otherwise,
including `{"available": false, "reason": "..."}` when the bank cannot be
reached. It never writes to the workspace. What it calls, what it needs and how
it behaves offline is in [mcp.md](mcp.md#the-dashboards-thematic-help).

**Results discussion in *Experimentos*.** Every proof-of-concept and full-experiment
card opens with *Summary and discussion*, read from the product's
`Results/discussion.json`: its status (`complete`, `draft` or `invalid`, with the
check's errors and warnings), the hypotheses with their metric, test, criterion,
observed result, verdict and evidence links, the novelty verdict, the performance
measures and why each was chosen, the qualitative or interpretability gallery with
its reading (or the reason none applies), limitations and next steps. A product
without the file shows how to create it:
`python skills/_core/results/discussion_cli.py scaffold --product <path>`, then
`check`. A **PoC vs full experiments** section compares each hypothesis's verdict
across the two stages, and the significance table names the hypothesis and
experiment of each test.

**Novelty & Findings.** *Novedad & Hallazgos* reads `GET /api/novelty/status` (the
same overview `smith novelty status --json` prints): the hypotheses of every
discussion against their evidence and tests, the novelty claims contrasted with the
`sota-pool/candidates.json` candidates, the reviewer-defense checklist (leakage-free
partitioning, significance tests, empirical support, SOTA contrast) and the
decision gate. Once a proof of concept closes with a complete discussion, a
*Verificar la prueba de concepto* card comes first: its approve and iterate buttons
post the same decision with `"stage": "poc"`, which is what `G-EXP-POC` reads.
The buttons *Aprobar Novedad & Proceder a Redacción*, *Iterar en
Experimentos*, *Iterar en Propuesta / Modelo*, *Iterar en Plausibilidad / SOTA* and
*Reiniciar a Pendiente* post `{"action", "notes", "actor"}` to
`POST /api/novelty/decision` (`approve`, `iterate_experiments`, `iterate_proposal`,
`iterate_plausibility`, `reset`; same-origin only, `422` with the refusal code for
anything else; an optional `"stage"` of `poc` or `full`, default `full`). The gate
`G-NOVELTY` is `PASS` once approved and `ACTIVE` while Phase 5 has passed (which
needs the verified proof of concept) and the decision is pending or iterating. It records the
operator's decision in `.papersmith/novelty_gate.json`. It changes no phase's
status, but Phase 6 stays locked until it passes.

Endpoints: `/api/state`, `/api/health/wiring`, `/api/health/run-wiring-smoke`
(POST) and `/api/events` (SSE); the dashboard build is served at `/`. The frontend
is built once with `npm run setup:ui` (it installs from the lockfile) and then
`npm run build:ui`, which emits into `skills/_core/command_center/static/`;
`npm run dev:ui` starts the Vite server with a proxy to the backend for work on
the interface. The install step uses `npm ci` and not `npm install` on purpose:
`install` rewrites the lockfile with the local npm's metadata, and that noise does
not belong to any dependency change. The end-to-end smoke is
`bash scripts/command-center-smoke.sh`.

**Dark and light themes.** The header's theme button switches the dashboard
between dark (the default) and light, and the framed views (the Archify flow and
the manuscript summary) follow it. The Vite frontend's colour tokens live in
`ui/src/styles.css`; a Vitest test rejects any literal colour outside `:root`
and checks the contrast (WCAG AA) of the token pairs.

**Two frontends.** The tabs listed above are those of the dashboard shipped in
`skills/_core/command_center/static/index.html`. The Vite frontend under `ui/`
(`npm run build:ui` emits into that same `static/` folder) has its own layout, and
the next three paragraphs — clickable diagram and deep links, the in-memory *History*
tab and the *Decisions* tab — describe that frontend. In the shipped dashboard the
same `/api/decisions` events feed *Historia con IA*.

`npm --prefix ui run test:e2e` covers both: `ui/e2e/shipped/` drives the shipped
dashboard, and the other specs drive a throwaway build of the Vite frontend.

**Clickable diagram and deep links.** Every node (stage, gate, section) and every
edge of the pipeline diagram can be selected with the mouse or the keyboard
(Enter or Space on the focused element, Escape to close) and opens a detail panel
with its data, its connections and its history. The selection goes into the URL
(`#pipeline?el=gate%3Awriting-readiness`), so a link opens that element directly.

**History in memory.** The *History* tab shows what changed since the dashboard
started: section state and blocks, word counts, gates, stages, wiring health and
the smoke. It lives in memory (a ring of 1,000 entries per process; nothing is
written to disk), so it is lost when the server restarts.
`GET /api/history?boot_id=<id>&after_seq=<n>` returns pages of entries oldest
first (`element`, `kind` and `limit` are optional; an invalid `element` or `kind`
answers 422); the response carries `has_more`, `reset` (another process: a reload
is needed) and `gap` (older entries were dropped). New entries arrive over SSE as
`history_append`.

**Allowed-host list.** The server only accepts the `Host` header of its own bind
address (`<host>:<port>`, IPv6 in brackets), plus `127.0.0.1:<port>`,
`localhost:<port>` and `[::1]:<port>` on a loopback bind, and answers 421 to any
other, which stops DNS-rebinding pages. Another host (when forwarding a
port, for instance) is accepted with the repeatable flag
`smith ui --allowed-host HOST:PORT`. With `npm --prefix ui run dev` the Vite
proxy keeps the `Host` `localhost:5173`; the backend is started like this (the
module accepts the same flag):

```bash
python -m skills._core.command_center.server --port 8080 --allowed-host localhost:5173
```

**Network exposure.** The dashboard has no authentication: whoever reaches its
port can read the workspace, edit it through the PDF annotations, and start its
compile and wiring-smoke runs. So it only serves on a loopback address
(`127.0.0.1` by default, `localhost`, `::1` or another `127.x.y.z`) and refuses
any other `--host`, `0.0.0.0` included, with exit code 2. To use it from another
machine, keep the loopback bind and forward the port over SSH
(`ssh -L 8080:127.0.0.1:8080 <server>`, then open `http://localhost:8080/`; a
different local port needs `--allowed-host localhost:<port>`). On a network you
trust, such as a container whose port is published only to its host,
`--allow-unauthenticated-network` lifts the refusal. The `Host` check stays on,
so name every address clients use with `--allowed-host`.

**The support terminal on a network bind.** A non-loopback `--host` does not
offer the support terminal (a shell with your privileges) or the API keys
panel, not even with `--allow-unauthenticated-network`; the console says
"Terminal disabled". `--network-terminal` offers both behind a secret. The
server prints it once at start, inside one login URL per address a browser may
use (`http://<address>/api/terminal/login?token=…`, the bind address unless it
is a wildcard, then each `--allowed-host`); it is new at each start, or read
from `--terminal-token-file <path>` (a mode-`600` file you own, never printed).
Opening that URL once in a browser trades the secret for an HttpOnly,
SameSite=Strict session cookie, new at each start. Every terminal and key route
answers `403` without it, a state-changing call must also carry this server's
`Origin`, and the access log shows the URL as `token=[REDACTED]`. A bad token
file, `--network-terminal` with `--no-terminal`, or `--network-terminal` on a
loopback `--host` stops the server with exit code 2. The rest of the dashboard
stays unauthenticated, and plain HTTP carries the secret and every keystroke
unencrypted, so the SSH tunnel above remains the safer route. Details:
[terminals.md](terminals.md#on-a-network-bind---network-terminal).

```bash
smith ui --host 0.0.0.0 --allow-unauthenticated-network \
  --allowed-host 192.168.1.10:8080 --network-terminal
```

**One switch for your home network: `--lan`.** `smith ui --lan` does all of the
above without naming any address: it binds `0.0.0.0`, adds
`--allow-unauthenticated-network` and `--network-terminal`, and feeds the
`Host` check this machine's own names: each of its non-loopback IP addresses
(VPN interfaces such as Tailscale included), its host name,
`<hostname>.local`, its Tailscale MagicDNS name (`<host>.<tailnet>.ts.net`, when
`tailscaled` runs) and the loopback names. It never accepts an arbitrary name,
so a DNS-rebinding page is still refused (`421`). The terminal's secret lives in
`~/.config/papersmith/terminal-token` (or `--terminal-token-file`), created on
the first `--lan` start with mode `600` in a mode-`700` folder and printed that
once, inside the login URLs to bookmark; later starts read it and never print
it. A bookmarked login URL keeps working across restarts; open it once after
each start, because the session cookie is still new at each start. A device
without it opens the plain dashboard and pastes the secret into the terminal
window's password box (the browser can remember it). An existing
token file is never rewritten: delete it to get a new secret. `--no-terminal`
creates none. Put `export PAPERSMITH_UI_LAN=1` in your shell profile to make
`--lan` the default of every `smith ui`; `--no-lan` turns it off for one run.
The same warnings apply: plain HTTP, an unauthenticated dashboard, so only on a
network you trust. When the machine has a public IPv4 address, `--lan` warns
that the dashboard is reachable from the Internet unless a firewall blocks the
port; to reach it from outside your network, use Tailscale (its name and
address are picked up automatically) or an SSH tunnel, never a public port.
The addresses are read once at start: restart after the machine changes
networks.

```bash
smith ui --lan --no-browser --port 8765
```

**A new workspace starts clean.** `smith init` copies only the framework (the
kit's skills, section contracts, agents and setup scripts) into an empty folder
and seeds `papersmith.yaml`; it never copies artifacts, graphs or data from
another project. The dashboard draws every part of the *Mapa Conceptual &
Modelo* tab — novelty pillars, hypotheses, concept-map layers, proof-of-concept
experiments, equations — from the workspace itself, and shows a neutral "pending
deliberation" state until its own proposal and experiments exist. A workspace may
provide `.papersmith/model_spec.json` and `.papersmith/novelty_graph.json` to
draw its own model and novelty graph; nothing project-specific ships with the
framework (`tests/test_clean_init.py` scans the kit and a fresh workspace's
dashboard for traces of earlier projects).

**Math panel and Socratic tutor.** *Mapa Conceptual & Modelo → Matemática &
Tutor* shows the paper's own mathematics as LaTeX rendered by KaTeX 0.16.22
(vendored, offline): a lema, then one card per equation (heading, display
equation, a one-line *Conexión*, variables), beside a compact *Idea y novedad*
card (central idea, novelty, problem, contributions, key equation).
`GET /api/model/math` builds it from the latest
`proposals/research-concept-<slug>-rNN.md` (or slugless `research-concept-rNN.md`; every `$$`-fenced block with its
`\tag{N}`, the heading above it and the first sentence after it) and its
`.sky.json` overlay, else from `.papersmith/model_spec.json`; an empty
workspace says so instead of inventing equations. The **tutor** beside it is
the `math-tutor` skill: drop, paste or pick photos of your hand-written pages
(PNG/JPEG/WebP, up to 8 MiB, at most 6 per turn), write, choose *Preguntar*,
*Explícame* or *Evalúame*, and each turn runs the `math-tutor` agent headless
with your own agent CLI — `claude -p` with only the `Read` tool, the turn's JSON
schema, no MCP and only local settings, or `pi -p` as a fallback — so no API key
lives in the dashboard. The tutor reads the image back as LaTeX and parts, asks
one question at a time, rates understanding 0–4 (*reconoce*, *explica*,
*deriva*, *justifica*) with evidence quoted from you, and ties every step to the
paper's novelty. Uploads and the thread live in `.papersmith/math-tutor/`
(git-ignored: they are the reader's own). Routes
(behind the terminal's secret cookie and origin guards):
`GET|DELETE /api/terminal/tutor/thread`, `POST /api/terminal/tutor/images`,
`GET /api/terminal/tutor/images/<id>` and `POST /api/terminal/tutor/turn`.

**Experiments tutor.** The *Experimentos* tab closes with a second tutor card,
the `experiments-tutor` skill, for consulting and iterating on the experiment
decisions: pick a decision area (*Arquitectura de la red*, *Hiperparámetros y
búsqueda*, *Estudios de ablación*, *Pruebas de significancia estadística*,
*Propósito del toy set*, *Estrategias de entrenamiento*, *Techos*, *Métodos a
comparar y su implementación*, *Esquema de validación y fuga de datos*,
*Presupuesto de cómputo y sesión*, *Reproducibilidad* or *General*), a mode
(*Preguntar*, *Explícame*, *Evalúame*) and write. Each turn runs the
`experiments-tutor` agent headless the same way as the math tutor, with only
`Read`, `Glob` and `Grep`, grounded in a size-capped digest of the experiments
(the latest protocol, and per product its kind, significance rows,
hyperparameter summaries, table headers, timing, run counts and diagrams, plus
the datasets registry) and in the files it names: the protocol, each
`AGREED.md` and `Experimental_AGREED.md`, and `implementations/<repo>/src/`.
The digest never carries a credential store, `.papersmith/team.json`, a
`.remote-execution/` file or a token. The tutor asks one question at a time,
rates the design 0–4 (*declarada*, *justificada*, *controlada*, *defendible*)
with quoted evidence, lists the paths it read and the risks it sees, and says
"nothing measured yet" instead of supplying numbers when no result exists. It
never edits anything: when a decision should change, the turn carries a draft
instruction, and **Deliberar este cambio** types it into the CLI assistant as
`/experimental-deliberation …` without pressing Enter. The thread lives in
`.papersmith/experiments-tutor/` (git-ignored). Routes (same guards):
`GET|DELETE /api/terminal/tutor/experiments/thread` and
`POST /api/terminal/tutor/experiments/turn`.

**Run options.** The *Experimentos* tab's *Opciones de corrida* table gives,
per stage (`poc`, `full`) and host, availability, a ±20% estimate from that
host's own measurements in `Results/timing.json` (a host without one reads
*sin medir*, never scaled from a local timing) and a recommendation under the
placement rules (over 20 local minutes runs in the cloud; a proof of concept
fits 5 hours where it runs). Below it, *Candidatos* lists one row per
candidate, measured or not —`local-cpu-<N>`, a local accelerator, each
account's machine, a CPU-only remote session— with its device, serial
estimate, settings and load share, and the latest recorded `remote-parallelism
plan`'s pick per stage with its reason (`<product>/.remote-parallelism/plan-*.json`);
without a recorded plan it says which command records one.

**Graph toolbar and cross-panel links.** The *Atlas* tab keeps its three graph
switches and adds **⚡ Regenerar grafo** (the SOTA atlas through
`POST /api/atlas/build`, same as `smith atlas build`; on the novelty graph it
rebuilds the view) and **🧩 Disposición de grupos**, which asks the atlas frame to
rearrange its systems by family cluster and back. The dashboard and the
sandboxed atlas frame talk through `postMessage`: the dashboard sends
`{type: 'atlas-command', command: 'group-layout' | 'sky-layout' | 'toggle-layout' | 'reset' | 'pause' | 'resume' | 'view-2d' | 'view-3d'}`,
or `{type: 'atlas-command', command: 'focus', key}` to fly to one paper and open
its side panel (a citation clicked in any dashboard panel lands there, answered by
`{type: 'atlas-focused', key, system}`)
(`pause` while another tab is shown, so the atlas stops drawing; it loads the
first time its tab opens, and it also stops while the browser hides the page) and the atlas answers `{type: 'atlas-layout', mode}` and, on a click,
`{type: 'atlas-planet-selected', key, label, slot, system: {id, title}}`. A
selected node shows **📄 Ver en PDF** (finds the node's label, or its system's
title, in the compiled PDF's text and jumps to that page) and **🗂️ Ver
artefacto** (opens `sota-pool/atlas.json` in the artifact viewer).

**Smith CLI assistant ("CLI de apoyo").** The round button at the bottom right,
with Smith's face, opens a floating xterm.js console (780×520, maximizable;
closing it only hides it, the session keeps running) bound to a pseudo-terminal
in the workspace root. The agent picker offers **herdr** (default: it focuses or
creates the herdr workspace labelled after the project, so the console mirrors
your herdr panes), `claude`, `opencode`, `pi` and a login shell; binaries are also
found in `~/.local/bin`, `~/.npm-global/bin`, Homebrew and `~/.cargo/bin`, and the
choice is remembered. **🖥️ Ghostty** (or WezTerm) opens herdr on the project in a
native terminal. The footer shows the agent and project path, a *Comandos smith…*
menu (`smith status`, `smith atlas build`, `smith audit` in the shell; the projected
slash commands in an agent) and *Limpiar*. The server answers the terminal
capability queries full-screen TUIs send (DA1, OSC 10/11, `?u`, `?996n`, `16t`) on
the PTY itself and strips them from the output, keystrokes are coalesced, and the
console refits and repaints when the tab regains focus. Each phase card has
**⌨️ Enviar a CLI**, which types that phase's command and waits for your Enter;
**▶ Ejecutar** keeps its own path. Routes: `GET /api/terminal/agents`,
`GET /api/terminal/tools`, `POST /api/terminal/launch-external`,
`POST /api/terminal/sessions`, `GET /api/terminal/sessions/<id>` (agent and
liveness, for a reload to reattach), `POST /api/terminal/sessions/<id>/input` (`data`, or
`cols`/`rows` to resize), `DELETE /api/terminal/sessions/<id>` and
`GET /api/terminal/sessions/<id>/stream` (SSE, base64 `output` frames then `exit`;
it waits for output and pings every 15 s). A closed console drops its stream
unless a phase is running, and reattaches when opened again.
At most four live sessions; they close with the server. The console is a shell
with your privileges, so it is only offered on a loopback bind, or on a network
bind started with `--network-terminal` (see *The support terminal on a network
bind* above; `smith ui --no-terminal` turns it off). Each server start creates a
secret: the browser it opens (or the `dashboard login URL` it prints, for
`--no-browser`) goes through `GET /api/terminal/login?token=…`, which trades it
for an HttpOnly, SameSite=Strict session cookie (a second secret, never the
login one), and every terminal route requires that cookie, so another local user
or a `curl` without the token gets `403`; the access log shows the login URL as
`token=[REDACTED]`. Every call must also be same-origin: a foreign
`Origin` or `Sec-Fetch-Site`, a missing `X-Papersmith-Terminal: 1` header or a
non-JSON body answers `403`.

**Branding.** The LabIA UNAL logo appears once, centred in the footer on a white
badge; the header carries Smith's avatar, the laboratory line, the run selector
(the short run id, such as `r07`, with the file name as its tooltip), the theme
button and the text-size control (A ×1, ×1.25, ×1.5, ×2). The footer
names the framework version the workspace was last initialized or upgraded to
(`/api/status` → `framework_version`).

**Live PDF preview.** The *Previsualización PDF* tab renders `paper/main.pdf`
with pdf.js 3.11.174, vendored in `skills/_core/command_center/static/vendor/`
(no network). `GET /api/pdf` answers with an `ETag` and `Cache-Control: no-cache`
(`304` when `If-None-Match` matches), and `/api/status` reports
`run_details.pdf_mtime`; when a recompile moves that token the open preview
reloads in place and keeps the page you were reading.

**LaTeX editor in the PDF tab (Caztor).** Caztor comes with papersmith: an
install (`pipx install papersmith-ai`) carries it prebuilt in
`papersmith/_caztor` (its server bundled into one file and its web app), and
`pipx upgrade papersmith-ai` brings the matching version. It runs on `node`
(Node.js 26 or newer) and compiles with `tectonic`. The ones on the `PATH` are
used; when one is missing (or `node` is older), the first time the PDF tab opens
smith downloads it from its official release (Node.js 26.13.1, Tectonic 0.17.0;
about 45 MB; Linux and macOS on x64 and arm64, Windows on x64), checks it against the
SHA-256 pinned in `skills/_core/command_center/caztor_tools.py`, and keeps only
the executable under `~/.cache/papersmith/tools/`.
`PAPERSMITH_NO_TOOL_DOWNLOAD=1` turns the download off. Tectonic itself fetches
the TeX packages a document needs on its first compile. Nothing from npm is needed. Its source lives in this repository's `caztor/` folder: in a checkout,
`npm run setup:caztor` (part of `npm run setup`) installs its dependencies and
builds it, and smith then runs that source. `pip install .` from a checkout does
not build Caztor; `python3 scripts/build-caztor.py --require` packages it for a
wheel (it needs Node.js 26 or newer and npm, and says why when it skips; the
publish workflow runs it before `python -m build`). Each bundle ships a
`THIRD_PARTY_NOTICES.md` with every npm package it includes, its version,
licence and full licence text.
`CAZTOR_HOME` names another Caztor copy. With Caztor available, the tab shows Caztor's four vertical panes
in place of the viewer: files, LaTeX editor, the PDF it compiles with Tectonic
(into `.caztor/build`, never `paper/main.pdf`), and the assistant chat, filling
the window under the tab's toolbar. The toolbar serves both views: the LaTeX
editor switch, Style & redundancy, open the PDF in a new tab, and the Change
Control toggle with its pending count. The change-control panel folds to a
narrow handle (folded by default with the editor, open with the viewer, the
choice remembered per view); a venue or translation view and a jump to a page
show the viewer over the editor with a way back. Opening the CLI assistant gives
it the keyboard even while Caztor holds it. Unfolded, text selected in Caztor's
PDF fills its selection card, and running the batch records it as before
(`.papersmith/anotaciones_pdf.{json,md}`) and puts one instruction for the
assistant in the chat box, which you review and send yourself. `POST /api/terminal/caztor`
(same origin only) starts Caztor the first time the tab opens, as
`node apps/server-local/src/main.ts <workspace> --embed-origin <the dashboard's origin>`
(once for each loopback twin, `127.0.0.1:<port>` and `localhost:<port>`, so a tab
on either does not restart it): it binds loopback whatever
`CAZTOR_HOST`/`CAZTOR_PUBLIC_NAME` say, only those origins may frame it, it
cannot switch to another project, and it stops with the dashboard. Each start
gets a fresh key in its environment (`CAZTOR_EMBED_KEY`, never on the command
line, removed from Caztor's own environment once read); Caztor hands its page
token only to a request carrying that key, and the dashboard returns the key
only from `POST /api/terminal/caztor` to a browser holding the terminal login
(the access link `smith ui` prints, the same one the CLI assistant needs), so
another local user or process cannot open the editor. Without that login the
tab says so, offers Activate and shows the viewer. With the terminal disabled
(`--no-terminal`) the key is returned to any same-origin request, as before.
Node.js and Tectonic are downloaded outside the editor's lock, so turning the
editor off or stopping `smith ui` never waits for a download; a failed download
is retried after five minutes, and a cached tool is checked once per run
against the SHA-256 recorded when it was installed. Without Caztor or Node the tab falls back to the viewer above and
says why. The workspace `.gitignore` ignores `.caztor/`.

Inside the dashboard Caztor shows no top bar of its own and takes the dashboard's
light or dark theme, when it loads and on every toggle (`caztor:ready` and
`caztor:theme` messages, pinned to Caztor's origin). Its chat offers opencode,
Claude Code, Pi and Antigravity, counts a provider you are already signed in to on
this computer as signed in, and offers the workspace's conversational PaperSmith
agents as switches above the message box: **Math tutor** and **Experiments tutor**,
with **Paper reviewer** and **Writing auditor** under **More**. While one is on,
every message runs with that agent's instructions (its skill is read from
`skills/`), and the agent is told the exact paths of the latest proposal revision,
`.papersmith/model_spec.json`, the latest experiments protocol and
`paper/main.tex`; switching one on sends nothing. The passages the latest reply quotes are marked
in soft yellow in the LaTeX editor and on the PDF; **Highlight explained passages**
above the message box turns that off and on.

**Paper preview (read-only).** Two GET routes, no writes:
`GET /api/paper/preview` returns the sections in the same order and with the same
ids as `/api/state`, with the plain text of each block of `paper/main.tex`
(markers `%% paper-writing block <id> begin|end`), its `\cite{...}` keys, words,
`written` and the `truncated`/`duplicate` flags, plus the PDF state (`pdf.main`
with `stale` when `main.tex` is newer than `main.pdf`, and the list of figures;
both carry `mtime` in milliseconds, which the UI appends as `?v=` to reload the
PDF and the thumbnails on recompile) and `sections_dir` (`status`: `ok`, `absent`,
`unsafe` when `sections/` is a symlink pointing out of the workspace, and
`truncated` when there are more than 100 non-canonical sections; the canonical
ones always resolve by name). The declarations and provenance regions are
ignored; a block with no closing marker is dropped, and with repeated ids the
first one wins (marked `duplicate`). `GET /api/paper/file?name=<n>` serves only
`main.pdf` (`paper/main.pdf`) and `figures/<id>.pdf|png` (the real directory is
`paper/Figures/`, with a capital F). Id rule: a single segment `[A-Za-z0-9._-]`,
no separators, no NUL and no leading dot, up to 100 characters (stricter than
`paper_figure.py`). Responses: 400 for a malformed name, 404 for absent or not
allowed, 413 above 25 MiB; fixed headers `Content-Type` by extension, `nosniff`,
`inline`, `X-Frame-Options: SAMEORIGIN` and `no-store`. It carries no CSP
`sandbox` (it would break the PDF viewer) and does not accept `Range` (the whole
file is sent). Read limits: `main.tex` 2 MiB (above that, status `too_large` and
no content), each section contract 256 KiB, 32 KiB of text per block and 200 KiB
of text in total (with `truncated`). Every read resolves the path, requires it to
stay inside the workspace (a symlink that escapes gives `unsafe`/404) and
requires it to be a regular file. papersmith does not generate `main.pdf`: the
file not existing is normal. The `Host` protection (421) covers these routes on
every bind (see *Allowed-host list*).

**The *Preview* tab.** Shows the text of the written blocks and the compiled PDF
in one view. On the left the sections appear in order with their state; each block
is painted as escaped plain text (never as HTML: a `<b>` or a `<script>` in
`main.tex` is shown literally), the `\cite{...}` keys come out as chips, unwritten
blocks show a marker with their id, and every truncation or duplicate id is
reported, along with `main.tex` absent, too large, unsafe or unreadable, and
"Preview truncated" when the response ceiling is reached. On the right, if
`paper/main.pdf` exists it is embedded in an `<iframe>` with a *stale* badge when
`main.tex` is newer than the PDF; when it does not exist, the text explains that
papersmith does not compile the full paper and that it has to be built
separately. Below, the figures of `paper/Figures/` are listed with an *Open* link
(PNGs with a thumbnail). It loads when the tab is opened (`#preview`) and is
requested again when the workspace state changes over SSE, without overlapping
requests; a failure shows the error with *Retry*.

**Suggested journals and venue adaptation (the *Previsualización PDF* tab).**
Below the preview, the tab carries a *Revistas sugeridas* block and, once a
journal is chosen, a *Revista elegida* card. Nothing in either submits the
paper or contacts an editor. Every `POST` is same-origin: a request whose
`Origin` header names another origin is refused with `403`, and one with no
`Origin` (curl, an agent's shell) is allowed, except `approve`, which also
refuses a missing `Origin`. The routes keep their paths inside the workspace
and answer with an error object instead of raising:

| Route | What it does |
|---|---|
| `GET /api/journals[?scope=international\|national]` | `{ok, candidates, sjr, sjr_download_url, notes_md, busy, busy_scopes}`: the contents of `paper/journal-candidates.json` (or `null`, with `candidates_error` when it cannot be read); with `scope`, that scope's own `paper/journal-candidates-<scope>.json`, else the latest result when it is of that scope (`null` otherwise), so the panel always shows the scope it is on. Also the SJR state from `journal_cli.py status` (the imported file and its year, or `null`), whether `paper/journal-candidates.md` exists, whether a search of that scope is running (`busy`) and of each scope (`busy_scopes`) |
| `POST /api/journals/search` | Body `{quartiles, oa_only, max_apc, max_review_days, limit, no_cache, source, include_unknown_quartile}`; only `quartiles` is required. Runs `journal_cli.py search` in a worker thread (330 s) and returns the CLI's JSON, `api_calls`, `providers` and `fallback` included. `no_cache: true` adds `--no-cache` (the *Forzar actualización* checkbox). `source` is `auto` (the default), `asta` (needs the Asta key), `openalex` or `crossref` and becomes `--source`; `include_unknown_quartile: true` adds `--include-unknown-quartile`. Both are validated like the other filters and passed through unchanged. One search per scope at a time (`409 SEARCH_RUNNING`): a slow international search never blocks a national one, and the panel counts the seconds of a running search on its button. `422` for an invalid range (`QUARTILE_RANGE_INVALID`) or filter (`FILTER_INVALID`: `limit` 1-50, `max_apc` 0-10000000, `max_review_days` 1-3650, `oa_only` and `no_cache` booleans). A CLI refusal keeps its shape: `409 PAPER_ABSENT`, `404 WORKSPACE_ABSENT`, `502 NETWORK_UNAVAILABLE` (with `source: openalex`, an unreachable OpenAlex or a spent daily quota whose message names `OPENALEX_API_KEY`; with `auto` or `crossref`, only when the fallback providers cannot be reached either: an unavailable OpenAlex under `auto` answers `200` with `fallback.used: true`), `504 TIMEOUT`; a CLI that prints no JSON is `502 JOURNAL_CLI_FAILED` |
| `POST /api/journals/sjr` | The SCImago "Download data" CSV as the **raw request body** (not multipart), its file name and optional year in the query string (`?name=scimagojr 2025.csv&year=2025`). Capped at 16 MiB (`413 FILE_TOO_LARGE`); an empty body or an invalid CSV is `422 SJR_FILE_INVALID`. Runs `journal_cli.py sjr-import` and returns its JSON |
| `GET /api/venues` | `{ok, venues: [{slug, journal, quartile, state, blockers, next_action}]}`, one per `paper/venues/<slug>/` that holds a `venue.json` |
| `POST /api/venues/select` | Body `{candidate}` (an OpenAlex source id from `paper/journal-candidates.json`) or `{journal, issn}`, plus an optional `slug` (else derived from the journal's name). Runs `venue select`; `409 VENUE_EXISTS`, `404 CANDIDATE_UNKNOWN`, `409 CANDIDATES_ABSENT`, `400 VENUE_SLUG_INVALID` and `422` for a body that gives neither or both modes |
| `GET /api/venues/{slug}` | Everything the card shows, read-only: `status` (the state machine, the next action, stale audit/build), `venue`, `requirements`, `template`, `audit`, `build`, `plan` (`text` and `sha256`), `approval` (with `valid`: whether it is bound to the current plan), `pdf` and `compile_env`; `404 VENUE_ABSENT` |
| `POST /api/venues/{slug}/approve` | Body `{statement, plan_sha256}`. Runs `venue approve` with `via: dashboard`. **Requires the page's `Origin` header**, as *Validar diagrama* does, so a `via: dashboard` record always came from the page. `409 PLAN_HASH_MISMATCH`, `422 STATEMENT_EMPTY` |
| `POST /api/venues/{slug}/build` | Runs `venue build` under the paper lock (`409 PAPER_BUSY` when a compile is running); `409 PLAN_NOT_APPROVED`, `AUDIT_STALE`, `BLOCK_HAND_EDITED` keep their codes |
| `POST /api/paper/compile?venue=<slug>` | The paper compile with a venue target: the same `pdflatex`/`bibtex` sequence, in `paper/venues/<slug>/`, under the same lock, with only `TEXINPUTS` and `BSTINPUTS` taken from the template's `compile_env`. `404 VENUE_ABSENT`, `409 VENUE_NOT_BUILT`, `400` for a malformed slug; without `venue` it compiles the canonical `paper/main.tex` |
| `GET /api/pdf?venue=<slug>` | Serves `paper/venues/<slug>/main.pdf`, with the same `ETag` handling as `GET /api/pdf`; `400` for a malformed slug, `404` when the PDF is absent, `413` over 100 MiB |

A venue slug is lowercase letters, digits and hyphens (up to 63 characters). The
approval button writes the same `approval.json` record as `venue approve`, with
`via: dashboard`; the other venue state (`select`, the audit, the plan and the
build) is written through the `paper-writing` `venue` verbs these routes call.

*Revistas sugeridas* has two quartile selects (from Q? to Q?), an open-access
checkbox, a source selector (*Auto*, *OpenAlex*, *Crossref*; `source`), a toggle
to include journals of unknown quartile (`include_unknown_quartile`), a
*Forzar actualización* checkbox (the search skips the response cache and
spends the OpenAlex budget again) and the max-APC, max-review-days and limit
inputs. *Buscar revistas* runs the search with a loading state, and a
refused search shows the CLI's code and message (a spent OpenAlex quota under *OpenAlex* names
`OPENALEX_API_KEY`); *Analizar con agente* types
`/journal-finder <range> [flags]` into the CLI assistant through
`window.sendToCli`, as the phase cards do. A line states the SJR state: the file
and its year, or "sin archivo SJR: cuartil aproximado OpenAlex" with the
download link and an upload button. The results table shows, per journal, the
homepage link, the quartile badge with its source (`sjr` or the OpenAlex proxy),
the SJR or proxy value, OA and DOAJ state, the APC, the h-index, the fit score,
the review-time estimate (median and interquartile range in weeks, `n` and its
source; "sin datos públicos" when there is none, and the table can sort by it),
the fit score with its three components (`fit`: similar works, cited in the
paper, topic overlap), the facet hits and the application gate (`facets`), the
flag badges (`no-application-evidence`, `apc-unknown`, `review-time-unknown`)
and the similar works, expandable, with DOI links. Each row also carries
source badges from the candidate's `sources` (which providers contributed it),
and a journal of unknown quartile carries the `quartile-unknown` flag. Above the table, the panel prints the providers line
(`providers`), a banner with the reason when `fallback.used` is true (with the
pointer to the OpenAlex key), the count of journals excluded for an unknown
quartile (`excluded_reasons.quartile_unknown`) beside the toggle that includes
them, the scoring formula and the application gate from `query.scoring`, and
the `api_calls` line: calls made and served from the cache in total and per
service, "caché desactivada" after a forced refresh, and the OpenAlex budget
(remaining and limit in USD, or the exhausted state with the wait and a pointer
to `OPENALEX_API_KEY`). A link to `paper/journal-candidates.md` appears when the
agent wrote it.

Each row has *Elegir esta revista* (`venue select`). The *Revista elegida* card
shows the state machine (`selected -> requirements -> template -> audited ->
planned -> approved -> built`) with the next action: *Analizar plantilla con
agente* (the agent reads the guidelines, then `venue requirements`, `venue
acquire`, `venue diff`, `venue plan`), the audit findings table (severity
badges, smith's side against the venue's with its quote and url links), the plan
with *Aprobar plan* (a statement textarea; the approval is bound to the plan's
sha256) and *Pedir cambios* (sends the operator's note to the agent to revise
the plan), *Aplicar plan con agente* (sends `/paper-writing` instructions that
reference the approved plan), *Construir y compilar versión de la revista*, and
a toggle between the canonical PDF and the venue PDF. Everything is escaped, and
the Spanish and English catalogues have the same keys.

**SOTA atlas (read-only, backend).** Two GET routes over `sota-pool/atlas.json`
and `sota-pool/atlas.html` (the `plausibility` skill writes them; the dashboard
never writes or regenerates them). `GET /api/atlas` returns `json` and `html` with
their status (`ok`, `absent`, `too_large`, `unsafe`, and for the JSON also
`unreadable` or `invalid`) and size, `stale` (`atlas.json` newer than
`atlas.html`; `null` when either is missing), `mtime` in milliseconds (the UI
appends it as `?v=` to the iframe to reload it), `validation` (`ok`, `failed` with
`errors`, up to 50, or `unavailable` with `detail`) and `summary` (systems with
id, title, number of planets and families; number of links; count by `rel`;
evidence with system, planet, origin and date, up to 100) or `null`. An invalid
JSON gives `json.status: invalid` and `validation.status: failed`, never a 500.
`GET /api/atlas/view` serves the bytes of `atlas.html` (404 when it is missing,
unsafe or not a regular file; 413 above 2 MiB) with
`Content-Type: text/html; charset=utf-8`, `Content-Security-Policy:
sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src
'unsafe-inline'; img-src data:`, `nosniff`, `no-store`,
`X-Frame-Options: SAMEORIGIN` and `Referrer-Policy: no-referrer`. Every read
resolves the path, requires it to stay inside the workspace (a symlink that
escapes is `unsafe`) and requires it to be a regular file, and checks the size
(2 MiB per file) before reading. **Workspace Python execution:** to validate, the
server loads `skills/plausibility/scripts/check_atlas.py` from the workspace
itself (a fixed path, never derived from the request) and calls its validator
inside the server process, writing no bytecode; it is a code-execution surface, so
the dashboard should not be pointed at a workspace you do not trust. If the script
is missing, cannot be loaded or fails, `validation.status` is `unavailable` with
the reason. `GET /api/atlas/manuscript` returns the manuscript layer
(`sota-pool/atlas.manuscript.json`, see `smith atlas cited`) as `{status: ok |
absent | invalid, stale, layer}`, where `stale` is true when an input digest
changed since it was written; `POST /api/atlas/manuscript/build` (same-origin only)
rewrites it and answers `200`, `404` (no `atlas.json`) or `422`. The atlas tab's
**📚 Cited in manuscript** button lists it, and the file watcher covers
`sota-pool/`. `GET /api/atlas/cited-papers` returns every paper the manuscript cites, joined live
and read-only from `paper/main.tex`, `paper/refs.bib`, the SOTA pool, the evidence
ledger and `.papersmith/citations.json`; each input is optional, and the Graph Atlas
tab's Cited papers view searches this list. `GET /api/atlas/manuscript-graph` returns the manuscript summary graph
(`.papersmith/manuscript_graph.json`, see `smith atlas summary`) as `{status: ok |
absent | invalid, stale, graph}`; `GET /api/atlas/manuscript-graph/view` draws it as
offline HTML (no CDN) in eight columns, a stored graph when there is one and a live,
unwritten reading otherwise; `POST /api/atlas/manuscript-graph/build` (same-origin
only) rewrites it and answers `200` or `422`. The **✨ Novelty & Findings** tab
shows that view at its top, with a rebuild button. `GET /api/atlas/coverage`
returns what `smith atlas coverage` prints, and `GET /api/atlas/reference?id=`
returns one cited reference's pool record and its constellation system (`400`
without `id`), for the citation buttons. The `Host` protection (421) covers these routes on every
bind (see *Allowed-host list*).

**The Atlas tab.** `#atlas` consumes the routes above. On the left, a native
summary (text always escaped): a table of systems with planets and families, the
number of links and a breakdown by `rel`, a bounded evidence list ("showing N of
evidence_total"), and a validation chip (`valid`; `failed` with the first errors
and "N more"; `unavailable` with the reason). On the right, the constellation:
`atlas.html` inside an `<iframe src="/api/atlas/view" sandbox="allow-scripts"
referrerpolicy="no-referrer">`, without `allow-same-origin` (the HTML runs in an
opaque origin and cannot read the dashboard). The states are explained on screen:
no atlas ("No atlas yet. Run the plausibility skill..."), `atlas.json` too large,
unsafe, unreadable or invalid, "JSON present, HTML missing" (`scripts/render_atlas.py`
is needed), HTML without JSON, and a STALE badge when `atlas.json` is newer than
`atlas.html`. The atlas files are not watched: they are requested when the tab is
opened and with the *Refresh* button (without overlapping requests; a failure
shows the error with *Retry* and keeps the previous data). Note: Chromium does not
paint an isolated iframe that falls outside the viewport in `--full-page` captures
(at 700x900 it comes out blank); inside the viewport it is complete.
Above the constellation a coverage notice counts the cited references it does not
draw yet, with a *Complete the constellation* button that asks the agent to add
them. The constellation opens in 3D and falls back to 2D only when WebGL is
missing or software-only, when the operator chose 2D, or when it draws under
20 fps in its first seconds (that fallback is not remembered). Clicking a planet
or a paper name opens a side panel with the paper's summary (topics, problem,
application, novelty, contributions, results, conclusions, family) and its
linked papers.

**Decisions line (read-only, backend).** `GET /api/decisions` mixes, when asked,
normalized events `{ts, source, kind, summary, ref}` from records the workspace
already keeps; it writes nothing and stores no snapshots. Sources: `declarations`
(the `%% paper-writing declarations` region of `paper/main.tex`; `ts` is
`recorded`, and that region only keeps the CURRENT state: earlier values cannot be
recovered), `proposal` and `experiment` (`receipts/*.json` and
`lifecycle/v1/transitions/*.json` in `.proposal-deliberation/` and
`.experimental-deliberation/`) and `remote-execution` (the `ledger.jsonl` under
`implementations/<repo>/<Name>/.remote-execution/`, discovered exactly two levels
down, without recursion; `kaggle-inbox/` is never read). Edit receipts carry no
timestamp: their events have `ts: null`, come after the dated ones (by file name)
and the mtime is never used; the initial-revision receipt
(`CREATE_INITIAL_REVISION`) does carry `createdAt`, used as `ts` ("Created initial
revision r01"). Transitions use `committedAt`; every outcome (`COMMITTED`,
`ALREADY_COMMITTED`, `REJECTED`, `INCONSISTENT`, `RECOVERY_REQUIRED`) has its
summary. Everything is read as plain JSON without repeating the lifecycle's hash
and consistency checks, so those events carry `verified: false` (the UI marks them
as *unverified*). Order: dated ones newest first, with a stable tie-break by
source; an unreadable `ts` counts as `null`. Each source returns `status` (`ok`,
`absent`, `unreadable`, `too_large`) and `count` in `sources`, so a broken source
does not break the response. Ceilings: 500 events per source and 1000 in total
(`truncated` and `total`), `main.tex` 2 MiB, 256 KiB per receipt or transition,
500 files per sidecar directory, 20 ledgers of up to 2 MiB and 2000 lines each
(the most recent 2000 lines are kept and `detail` counts the older ones ignored;
malformed lines are skipped and counted in `detail`). Optional filters: `source=`
(comma-separated list; 422 on an unknown name) and `limit=` (1 to 1000). Every
read resolves the path, requires it to stay inside the workspace and to be a
regular file, and checks the size before reading. There is no author field: it is
never recorded. The `Host` protection (421) covers the route on every bind.

**The Decisions tab.** `#decisions` consumes `/api/decisions` when it opens and
with the *Refresh* button (the sources are not watched; without overlapping
requests; an inline error with *Retry*, keeping the previous data). It shows the
events as they arrive (dated ones newest first; then, under the *Undated*
subheading, the edit receipts with no timestamp). Each row carries the date as UTC
text (`YYYY-MM-DD HH:MM:SS UTC`), a source label (declarations, proposal,
experiment, remote ledger), the kind, the summary and the `ref` path as text (it
is not a link). Rows with `verified: false` show *unverified* with the title "Read
from the lifecycle files without hash or consistency checks.", and rows carrying
`note` show it in grey (declarations only keep the current value). Above, a status
chip per source (`ok`, `absent`, `unreadable`, `too_large`, with its count,
`detail` and the *truncated* mark), checkboxes to filter by source in the client
and, when the response was truncated, "Showing N of total". All text is escaped.
There is no link to the Sections tab: the tab has no per-element anchors and a
declaration's id does not allow deriving the section without heuristics, so it is
omitted on purpose.

**Visual checker.** `scripts/command-center-visual-check.mjs` opens the dashboard
in Chromium, captures every tab at 1280x800, 1600x1000 and 700x900 (bottom sheet)
and fails on console errors:

```bash
node scripts/command-center-visual-check.mjs --out /tmp/shots --full-page --click-check --drag-check
```

| Flag | Effect |
|------|--------|
| `--out <dir>` | Capture directory (required) |
| `--url <url>` | Dashboard to check (default `http://127.0.0.1:8099/`) |
| `--tabs a,b` / `--viewports 1280x800,...` | Narrows tabs or sizes |
| `--full-page` | Captures the whole page, not only the viewport |
| `--drag-check` | Checks that dragging the canvas does not open the panel |
| `--click-check` | Clicks a stage, a gate, a section and an edge, and tries the keyboard |
| `--timeout <s>` / `--chromium <path>` | Time limit and Chromium executable |

It is a development tool (it needs Chromium); it does not run in CI. The UI tests
(`npm --prefix ui test`) do run in CI.

### `smith novelty {status,approve,iterate,reset}`

```bash
smith novelty status
smith novelty status --json
smith novelty approve --gate poc --notes "PoC verdicts and contrasted hypotheses hold"
smith novelty approve --notes "H1 and H2 supported with paired tests; novelty holds against the SOTA pool"
smith novelty iterate --stage experiments --notes "H3 is inconclusive: add the missing ablation"
smith novelty reset
```

The novelty assessment and its gate (`G-NOVELTY`, the "Novelty & Findings Gate"),
between the experiments and the manuscript, and the proof-of-concept verification
(`G-EXP-POC`) that comes before the full experiments. Every verb takes
`--workspace <dir>` / `-w` (default: the current directory, which must be a
workspace).

`approve`, `iterate` and `reset` take `--gate {poc,full}` (default `full`).
`--gate poc` records the operator's verification of the proof of concept — its
results and contrasted hypotheses — in the `poc` record of the same file, beside
the full decision and without touching it: `approve --gate poc` refuses
`POC_DISCUSSION_INCOMPLETE` until a proof of concept holds a complete
`Results/discussion.json`, and it is what unlocks the full experiments (sub-phase
5.12 and `/experimental-implementation`). `--gate full` is the novelty decision
below.

- `status [--json]` — prints the gate (state, who decided and when, rationale,
  target stage) and the proof-of-concept verification, the hypotheses read from every product's
  `Results/discussion.json` with their verdict, test and observed result, and the
  scientific-rigor checklist (leakage-free partitioning, significance tests,
  empirical support for the hypotheses, SOTA contrast). `--json` prints the whole
  overview, including the paper-reviewer's `contribution_type` for the
  findings (`{type, why, product, stage}`, or `null` until it is classified), the same one the dashboard's *Novedad & Hallazgos* tab reads from
  `GET /api/novelty/status`.
- `approve [--notes TEXT]` — records that the empirical evidence supports the
  novelty (`approved`, target stage `scaffolding`). With either `--gate`, it refuses
  `JUDGE_REVIEW_OWED` while a complete discussion of that stage has no
  `contribution_type`.
- `iterate [--stage {experiments,proposal,plausibility}] [--notes TEXT]` — records
  that the work returns to Phase 5 (default), Phase 4 or Phase 2
  (`iterating_experiments`, `iterating_proposal`, `iterating_plausibility`), with
  the instructions in the notes.
- `reset` — returns the gate to `pending`.

The decision, its actor, timestamp and rationale are written atomically to
`.papersmith/novelty_gate.json`, together with the history of earlier decisions (the
last 50). The gate records the operator's decision; it changes no phase's status, but
Phase 6 stays locked until it is approved (the dashboard names `G-NOVELTY` as
the lock, with the same override as any other phase lock). The dashboard shows `G-NOVELTY` as `PASS` once approved, and as `ACTIVE`
while Phase 5 has passed and the decision is pending or iterating. The engine is
`skills/_core/results/novelty_gate.py`; `smith novelty` locates it in the workspace
kit, the installed kit or a papersmith-ai clone.

**The results discussion tool.** The hypotheses `smith novelty` reads come from
`Results/discussion.json`, which each product closes its proof of concept and its
full experiments with. It has its own command line, outside `smith`:

```bash
python skills/_core/results/discussion_cli.py scaffold --product implementations/<repo>/<Name>
python skills/_core/results/discussion_cli.py check    --product implementations/<repo>/<Name>
python skills/_core/results/discussion_cli.py status   --product implementations/<repo>/<Name>
```

`scaffold` writes a pending skeleton from the latest experiments protocol
(hypotheses and success criteria copied verbatim, every verdict `pending`) and
never overwrites an existing file; `check` validates it and exits non-zero when it
is invalid or absent; `status` prints the same report but exits `0` whenever the
product exists. Each prints one JSON object, and a refusal prints
`{"ok": false, "error": <CODE>, "message": ...}`. The dashboard's sub-phases 5.8 and
5.12 pass only when a product of the stage holds a complete discussion. The schema
and the refusal codes are in
[`skills/_core/results/README.md`](../skills/_core/results/README.md).

### `smith atlas build [<dir>]`

```bash
smith atlas build
smith atlas build ~/papers/sparse-ae --json
```

| Flag | Effect |
|------|--------|
| `--json` | Prints the result object instead of one line |

Regenerates the SOTA atlas page, the same action as the dashboard's
**⚡ Regenerar grafo** button (`POST /api/atlas/build`). It runs the workspace's
own `skills/plausibility/scripts/check_atlas.py` on `sota-pool/atlas.json` (with
`--pool sota-pool/candidates.json` when the pool exists) and, only when the
checker is green, `render_atlas.py` to `sota-pool/atlas.html`. A failing atlas
never replaces a good page. When `paper/refs.bib` or the manuscript layer exists,
it also redraws the manuscript's citations into the constellation (as
`smith atlas cited --sync`). Exit `0` when the page was written, `1` otherwise.
The route answers `200`, `404` (no `atlas.json` or no scripts), `422` (the
checker or renderer refused) or `504` (timeout), always with
`{ok, stage, detail}` plus the system, planet and link counts on success.

### `smith atlas coverage [<dir>]`

```bash
smith atlas coverage
```

| Flag | Effect |
|------|--------|
| `--json` | Prints the result as JSON (already the default) |

Lists, as JSON, the references the paper cites that the SOTA constellation does
not draw: `proposal.undrawn`, the `.papersmith/citations.json` references no
system of `sota-pool/atlas.json` draws, and `manuscript.placeholders`, the
`paper/refs.bib` entries the constellation draws only as placeholders of the
"Manuscript Citations" family (each with `in_pool`). Exit `0` when every cited
reference has its own system, `1` otherwise. The Graph Atlas tab shows the same
counts (`GET /api/atlas/coverage`) with a button that asks the agent to complete
the constellation: abstracts for the manuscript's references
(`resolve --references`), the pool (`sota-scout`), then the systems
(`sota-grapher`) and `smith atlas build`. Read-only.

### `smith atlas cited [<dir>]`

```bash
smith atlas cited
smith atlas cited ~/papers/sparse-ae --json
```

| Flag | Effect |
|------|--------|
| `--json` | Prints the result object instead of one line |
| `--sync` | Also synchronizes the 3D constellation with every citation: writes `sota-pool/atlas.with-manuscript.json` and re-renders `sota-pool/atlas.html` with the manuscript's cited papers |

Writes the manuscript layer of the SOTA atlas, `sota-pool/atlas.manuscript.json`,
through the workspace's `skills/_core/command_center/atlas_manuscript.py`. It joins
`sota-pool/atlas.json` and `candidates.json` with `paper/main.tex`,
`paper/refs.bib` and the per-block evidence records: every system `cited` or not,
with its `cite_keys`, `blocks` and `claims` (claim and verdict), plus
`extra_systems` (cited papers outside the pool), a `summary` and the
`generated_from` digests. It never modifies `atlas.json`. Exit `0` when the layer
was written, `1` otherwise (no `atlas.json`, or an unreadable input). The same
layer is rebuilt by `paper_cli.py bib build`, by `verify` when its `citations`
check passes and by a successful dashboard compile; those report it under
`atlas_manuscript` and never fail because of it.

The dashboard's cited-papers view (`GET /api/atlas/cited-papers`) fills each
paper from `paper/refs.bib`, then the SOTA pool, then
`paper/.paper-writing/references.json`. `paper_cli.py bib build` writes
`refs.bib` (the papersmith paper, `perezrosero2026papersmith`, from the kit's own record whenever the text cites it), and `paper_cli.py resolve --references [--force]` writes that sidecar
through the `resolution` role, the only step here that reaches the network.
`paper_cli.py verify` fails its `references` check while a cited key has no
record. A paper that could not be resolved, offline included, has one and passes
with a note.

### `smith atlas summary [<dir>]`

```bash
smith atlas summary
smith atlas summary ~/papers/sparse-ae --json
```

| Flag | Effect |
|------|--------|
| `--json` | Prints the result object instead of one line |

Writes the manuscript summary graph, `.papersmith/manuscript_graph.json`, through
the workspace's `skills/_core/command_center/manuscript_graph.py`. Its typed nodes
are `topic` (`papersmith.yaml`, else the proposal sky's `sun`), `problem` (fact
`problem-statement`, else the sky's `problem` planet), `pillar` and `hypothesis`
(the latest proposal `.sky.json`'s `pillars`/`hypotheses`; else
`.papersmith/model_spec.json` pillars and the protocol's `Hypothesis` bullets),
`sota` (only the systems and papers the manuscript cites, from `smith atlas
cited`'s join), `base_concept` and `novelty_concept` (displayed equations of
`materials-and-methods.mm-borrowed-machinery` and `mm-proposal`, the latter falling
back to the latest proposal's `$$ … \tag{N} $$` blocks, plus the declared
contributions), `experiment` (the protocol's `[exp:<id>]` entries), `finding` (each
`Results/discussion.json` verdict, folded to `supported`, `refuted` or
`inconclusive`) and `conclusion` (the first sentence of each
`conclusions.concl-block-*`). Each node carries `label`, `detail`, `source` (path
and locator), `paper_blocks` and `status`; a source that does not exist yet is one
node with `status.state: missing`, its `reason` and the `phase` that fills it.
Edges are drawn only from explicit references (sky links, `\eqref`, names,
experiment ids, observed numbers), never inferred. `generated_from` holds the
SHA-256 of every input, so staleness is detectable. Exit `0` when the graph was
written, `1` otherwise. `paper_cli.py bib build`, `verify` (citations passing) and a
successful dashboard compile rebuild it in a workspace (`papersmith.yaml` present)
and report it under `manuscript_graph`, never failing because of it.

### `smith paper qa [<dir>]`

```bash
smith paper qa
smith paper qa ~/papers/sparse-ae --json
```

| Flag | Effect |
|------|--------|
| `--json` | Prints the full report instead of one summary line and the findings |

Runs the visual QA of the compiled manuscript through the workspace's
`skills/_core/figure/manuscript_qa.py`, under the workspace's provisioned
interpreter (it needs pypdfium2). It infers the text block of each page of
`paper/main.pdf` from its body lines and reports every text span, image, figure
or drawing passing it by more than 1 pt (`overflow`), text inside a figure or a
ruled table that prints outside 0.70–1.00 × the body size (`figure-font`,
`table-font`), and every `Overfull \hbox` of `paper/main.log` with its source
lines and page (`overfull`). It flags every `tabular` of two columns or two rows
(`table-shape`: a bar or pie chart, or the sentence, carries it better) and
estimates the length in Elsevier pages, references included, from `main.tex`
(`page_budget`; past 45 single-column or 25 two-column pages, a `page-budget`
finding). It writes `paper/.qa/qa.json`, holding the sha256
of the `main.pdf` it measured, and 100 dpi page images under `paper/.qa/pages/`
(`pdftoppm`). It reports; it never repairs. Exit `0` when the report was written,
findings or not; `1` without `paper/main.pdf` or the module. A successful
dashboard compile runs the same pass and reports it under `manuscript_qa`, never
failing because of it; `smith audit` prints the stored count and whether
`main.pdf` changed since. The check reads the PDF itself because Playwright
renders HTML, not PDFs; Playwright stays for the dashboard UI (`ui/e2e`).

### `smith keys {set,status,clear} [<provider>]`

```bash
smith keys set asta             # hidden prompt; prints where to request a key
smith keys set openalex --verify
printf '%s\n' "$KEY" | smith keys set asta --stdin
smith keys status               # offline: configured, from where, never the value
smith keys status asta --json   # that provider's status object
smith keys status --verify      # one read-only call per configured key
smith keys clear asta
```

The per-user API keys of the literature connectors, `asta` (Ai2's Asta, the
Semantic Scholar corpus) and `openalex`. Both services answer without a key, so
both keys are optional: without the Asta key nothing changes and OpenAlex stays
the default; with it, Asta is asked first wherever `papersmith.yaml`'s
`paper_writing.roles` name it (resolution, journal-finder, the scout's
discovery). An OpenAlex key raises OpenAlex's daily budget. The dashboard asks
for the same keys in **Doctor → API keys**.

| Flag | Effect |
|------|--------|
| `--stdin` | (`set`) Reads the key from one line of stdin. Without it, `set` uses a hidden prompt and refuses when there is no terminal, so a key never lands in an agent's transcript |
| `--verify` | (`set`) Checks the key with the service first and stores it only if accepted. (`status`) Makes one read-only call per configured key and exits 1 unless every one is accepted |
| `--json` | Prints JSON. `status <provider> --json` prints that provider's status object (`configured`, `source`: `env`, `store` or `none`, `stored`, `shadowed`, `problem`, `path`, ...) |

- **Where it lives:** `$XDG_CONFIG_HOME/papersmith/keys/<provider>`
  (`~/.config/papersmith/keys/` by default), directory `0700`, file `0600`,
  written atomically, outside every workspace. On POSIX a stored file that is a
  symlink, belongs to another user or is readable by others is never used (the
  same rule as the Kaggle token). `PAPERSMITH_KEYS_DIR` moves the store; it is
  for tests and CI only.
- **Precedence:** an exported `ASTA_API_KEY` / `OPENALEX_API_KEY` wins over the
  stored key (`status` says when a stored key is shadowed).
- **Never printed:** no command prints a key, takes one as an argument or puts
  one in its JSON. `--verify` sends it only to its own service (Asta: one
  `get_paper` call in the `x-api-key` header; OpenAlex: one `/works?per-page=1`
  call with `api_key`), follows no redirect, and reports `ok`, `refused` or
  `unreachable` — for OpenAlex with the remaining daily budget. A keyed Asta
  lookup answers within a second or only after 30 s or more, so a call silent
  for 5 s is asked again, within 30 s in all.
- **Sessions:** the dashboard exports each stored key into the sessions its CLI
  assistant starts (unless already exported). For an agent started elsewhere,
  `status` prints the line to export it from the file, e.g.
  `export ASTA_API_KEY="$(cat "$HOME/.config/papersmith/keys/asta")"`.
- **Asta's terms:** Ai2 licenses Asta for academic and non-commercial use, asks
  that you acknowledge it in what you publish, and the key is personal
  ([license](https://allenai.org/asta-corpus-license)); request a key at
  <https://share.hsforms.com/1L4hUh20oT3mu8iXJQMV77w3ioxm>. OpenAlex keys:
  <https://openalex.org/settings/api-key>. papersmith never requests a key on
  your behalf.
- A key pasted into an agent chat is in that chat's history: rotate it.

### `smith mcp {serve,inspect,print-config,kaggle}`

```bash
smith mcp serve --workspace ~/papers/sparse-ae
smith mcp inspect
smith mcp print-config --workspace ~/papers/sparse-ae
```

Exposes the workspace orchestrator and the `paper-writing` verbs to any Model
Context Protocol client over `stdio` (JSON-RPC 2.0).

- `serve --workspace <dir>` — starts the MCP server over `stdio`, bound to a single workspace.
- `inspect` — prints the capability catalogue as JSON (the source of truth).
- `print-config [--workspace <dir>]` — emits the `mcpServers` fragment that Claude Code (`.mcp.json`), Pi (`.pi/mcp.json`) and Antigravity (`.agents/mcp_config.json`) read. OpenCode uses another shape (`mcp.<name>` with `type: local` and the command as one array); copy its snippet from [mcp.md](mcp.md#opencode-opencodejson).

- `kaggle activate [--token-stdin] [--no-verify] [--replace] [--workspace <dir>]` — activates Kaggle's official MCP server (`https://www.kaggle.com/mcp`, registered as `kaggle` by `init` and `upgrade`). It reads a `KGAT_` token (kaggle.com/settings → Account → API → Generate New Token) from a hidden prompt, verifies it with a read-only `get_accelerator_quota` call, and stores it where Kaggle's own client reads it, `~/.kaggle/access_token` (directory `0700`, file `0600` on POSIX), so the same token serves the `kaggle` CLI and `kagglesdk`. A different token already there is kept unless `--replace`. A token the official client left in `access_token` or `access_token.txt` is used as is, and the location 0.20 used (`$XDG_CONFIG_HOME/papersmith/kaggle-mcp-token`) still reads. The dashboard injects it as `KAGGLE_API_TOKEN` into the sessions its CLI assistant starts, unless that variable is already exported; on POSIX a stored file that is a symlink or readable by others is never used.
- `kaggle status [--verify]` — reports where the token comes from, never its value, plus the detected environment (macOS, Linux, WSL or Windows; zsh, bash, fish or PowerShell) and the exact command and profile file to export it outside the dashboard.
- `kaggle deactivate` — removes the stored token files (the official client reads the same file, so this signs out the `kaggle` CLI too).

`smith init` and `smith upgrade` print one offline line about the activation state (no network call) and warn when Pi or Antigravity are wired but `npx`, which their `mcp-remote` bridge needs, is missing. `pip install` runs no post-install step, so nothing is checked there.

The dashboard's Experimentos tab shows the activation state and runs `smith mcp kaggle activate` in the CLI assistant.

The full catalogue of 38 tools (15 read-only and 23 mutating), the
`papersmith://` resources and the security model are documented in detail in
**[docs/mcp.md](../docs/mcp.md)**.

---

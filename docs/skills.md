# Anatomy of each skill

Moved out of the README (#79). Each skill's own `skills/<name>/SKILL.md` is the source of truth; this page is the guided tour. Back to the [README](../README.md).

The sections above describe **what you do**. This one describes **what happens
inside**. It is written for someone who has never seen the project: each skill is
explained from nothing and **in full** — its steps, its parts, its connections to
the others, its known limits and its diagram — without sending the reader
elsewhere in the document.

Two things before the first skill.

**What a skill is here**, because it is not a program that runs once and stops.
Each one has two halves that do different jobs:

| Half | What it is | Who runs it |
| --- | --- | --- |
| `SKILL.md` | A prose contract: when to activate, what to ask, what never to do. It is not code; it is the instruction of conduct. | **The agent** reads it and behaves according to it. |
| The engine (`scripts/`, `engine/`) | Deterministic code: same input, same output. No model, no network, no keys. | **The machine** runs it and returns a verdict the agent cannot negotiate. |

Every harness loads every skill's frontmatter `description` into every
session, so each description stays within 250 units (UTF-16, what JS `length` counts;
`tests/test_skill_descriptions.py`) and names only the
trigger and the verbs; what the skill covers is the **Scope** paragraph at the
top of its body, read only when the skill runs. A large skill is a core
`SKILL.md` plus verbatim slices under `references/`, each read when its
`Section reference:` line says so, and every agent names only the slices it
applies; `tests/test_skill_read_budget.py` keeps every `SKILL.md` and Markdown
reference under the 50 KB single read of Pi and OpenCode.

That division is the forge's central idea: **the agent decides, the engine
verifies**. The agent proposes a change; the engine checks that the change broke
nothing and refuses when it did. An agent can be wrong. A deterministic engine does
not change its mind.

**How they chain.** The skills are not islands: each one receives something
specific from another and hands something specific to the next. This is the map,
and each skill explains its own seam in detail in its own section. The arrows state
**what** crosses the seam rather than merely that a seam exists, and every label
below is read from the declaration of the skill that receives it, not inferred from
the folder name.

```mermaid
flowchart TD
    VAGUE["a vague idea (optional)"] --> IS["32. idea-shaping"]
    IS -- "/plausibility <draft>, launched by the operator" --> PL
    IDEA["the idea, in two sentences"] --> PL["1. plausibility"]
    PDF["PDFs placed in guidance/"] --> PI["2. paper-ingestion"]
    PL -- "the accepted idea" --> PT["30. paper-type"]
    PT -- "applied-ai: this flow, unchanged" --> PD
    PT -- "review: smith kind set review" --> SR["21. systematic-review"]
    PT -- "an empirical type: smith kind set" --> EL["24-29. the empirical line skills"]
    EL -- "the protocol stage" --> SP["31. study-protocol-deliberation"]
    SP -- "protocol/ locked by the operator" --> EL
    SR -- "review/ records" --> PW
    EL -- "protocol/, study/, analysis/ records" --> PW

    PI -- "guidance/paper-guide (optional)" --> PD["3. proposal-deliberation"]
    PL -- "top-5 + provisional report" --> PD
    PI -- "guidance/data-paper (mandatory)" --> ED["4. experimental-deliberation"]
    PI -- "guidance/paper-guide (optional)" --> ED

    PD -- "proposals/ — the published revision" --> ED
    PD -- "STATUS + the revision text" --> IMP["5. proposal-implementation"]
    ED -- "experiments/ — the published protocol" --> EIM["8. experimental-implementation"]
    PD -- "proposals/ — document 1 of the pair" --> EIM

    IMP -- "corrections, behind a gate" --> PD
    EIM -- "corrections, behind a gate" --> ED

    IMP -- "the target repo in implementations/" --> EIM
    IMP -- "the job folder in tools/" --> RE["7. remote-execution"]
    EIM -- "the job folder in tools/" --> RE
    KA["6. kaggle-accounts"] -- "worker + path to the token, never its value" --> RE
    RE -- "the ledger, read-only" --> IMP

    PD -- "proposals/" --> PW["9. paper-writing"]
    ED -- "experiments/" --> PW
    EIM -- "the target's code and what its runs returned" --> PW
    PW --> PAPER["paper/main.tex + Figures/"]
    PAPER -- "Figures/<id>.pdf already compiled" --> FR["10. figure-review"]

    SA["11. skill-audit"] -. "reports, never changes" .-> PI
    SA -. " " .-> PL
    SA -. " " .-> PD
    SA -. " " .-> IMP
    SA -. " " .-> KA
    SA -. " " .-> RE
    SA -. " " .-> ED
    SA -. " " .-> EIM
    SA -. " " .-> PW
    SA -. " " .-> FR
    SA -. "and at itself" .-> SA
```

**Three things the map states.**

*The two upward loops are the forge's core.* The mathematics goes down to code and
what the code discovers goes back up to the document; the same holds between the
experimental protocol and its implementation. In both cases the return passes
through a gate the operator opens: the code proposes a correction and never
publishes one.

*The four in the middle are two pairs over two engines.* Skills 3 and 5 share a
deliberation engine; 4 and 6 share an implementation engine. The only thing that
differs between the two hosts of a pair is their `profile.ts` or their
`impl_profile.py`, which is why a defect in one engine appears in two skills at once
and why the engine's limits are recorded in both.

*Skill 9 is the only one that reads everything before it at once*, and 11 is not in
the chain: it stands aside and looks at any of them, itself included.

The map draws the eleven skills that take part in the experimental flow, and
where the paper type sends a workspace instead: section 30, `paper-type`,
agrees the type after plausibility; an applied-AI type keeps the flow above,
and any other moves the workspace with `smith kind set` to its own line, whose
skill (sections 21 and 24 to 29) routes to its records and, on an empirical
line, to section 31, `study-protocol-deliberation`. Skill 12,
`upgrade-project`, is not a stage: it operates on the workspace the flow runs
inside, and its own section below explains it. Sections 13 to 19 cover the
skills that serve the flow from beside it — `datasets`, `experiment-diagrams`,
`hyperparameter-search`, `remote-parallelism`, `math-tutor`,
`experiments-tutor` and `journal-finder` — and each names its own seams.
Section 20, `ui-github`, publishes the dashboard itself, read-only.
Section 23, `prompt-gate`, measures the prompt every skill receives before it runs.
Section 24, `observational-measurement`, is the observational and measurement
line's own skill; it routes to the shared empirical modules described after it.
Section 25, `hardware`, is the hardware line's own skill; it routes to the same
modules and to the measurement core. The `lab-simulation` line is registered
beside it (`smith init --kind lab-simulation`) and its skill is documented with
it, in section 26. Section 27, `data-resource`, is the data-resource line's own
skill; it routes to the shared empirical modules and to the `datasets` skill.
Section 28, `experiment-intervention`, is the experiment-intervention line's
own skill; it routes to the shared empirical modules, the allocation record
included. Section 29, `qualitative-participatory`, is the
qualitative-participatory line's own skill; it routes to the shared empirical
modules and to the qualitative core (transcripts, codebook, theme sign-off,
verbatim quotes, consensus rounds and MICMAC). Section 30, `paper-type`, agrees
the paper type after plausibility and so chooses the line; section 31,
`study-protocol-deliberation`, is the deliberation engine's third profile, the
protocol every empirical line locks before its data exist. Section 32,
`idea-shaping`, is the optional guided phase before plausibility (lane 2a)
that turns a vague idea into the two sentences plausibility needs.

---

### 1. `plausibility` — map the territory before collecting it

Before any PDF is ingested there is an idea, and this is the skill that tests it.
It needs no PDFs, which is why it runs first: all three of its stretches work from
the idea and from what can be found about it.

**The three stretches.**

| Stretch | Delegated to | Begins after | Ends at |
| --- | --- | --- | --- |
| Scout | `sota-scout` | the idea is stated in at least two sentences | the pool: 25 candidates with abstracts, in 3 to 7 families |
| Constellation | `sota-grapher` | the pool holds its 25 candidates | one `atlas.html` beside `atlas.json`, with the checker green |
| Screen | `novelty-screener` | the hypothesis is stated and the pool holds its candidates | the plausibility report: graded claims, a ranked top 5, and one closing paragraph on where the proposal stands |

What moves between the stretches is execution, never doctrine. The rules for
scouting and mapping live in the skill; the rules for screening live in the
agent's own section; and each agent's first instruction is to load the skill.

**The slot contract.** Every system in the constellation carries exactly these
slots, and the 20-planet limit per system is absolute.

| Slot | Planets | What it holds |
| --- | --- | --- |
| `sun` | exactly 1 | the paper: title at the center |
| `branch` | 0 to 2 | research branches the paper claims |
| `topic_app` | exactly 1 | the topic as the application domain states it |
| `topic_ai` | exactly 1 | the same topic framed as an AI problem; for a paper whose method is not AI, framed by its method |
| `problem` | exactly 1 | the problem the paper faces, in one claim |
| `application` | exactly 1 | where it lands in the world |
| `family` | exactly 1 | the group this system belongs to: one per paper, 3 to 7 families per pool |
| `novelty` | exactly 1 | what the paper adds over those families |
| `contribution` | 0 to 5 | concepts argued beyond the one novelty claim |
| `result` | 1 to 3 | punctual results, one claim per planet |
| `conclusion` | 1 to 2 | conclusions, one claim per node |

**What leaves it.** Nothing is ingested, nothing is filed into `guidance/`, and
nothing is published. Everything lands in `sota-pool/`, which travels gitignored
like `guidance/`. The pool is what `proposal-deliberation` shows beside the
mathematics, and the ranked top 5 is what tells the ingestion step which PDFs are
worth having.

**The acceptance gate.** The report is not handed on until the operator accepts
it. The gate is narrow: it approves the reading and not the idea, it publishes
nothing and it files nothing. Every re-screen is a new reading and carries its own
gate, because an acceptance of a previous report is not an acceptance of this one.

**Its refusals.** An idea under two sentences is refused before the search starts.
Fewer than 25 resolvable candidates is reported short, with what was tried, and is
never padded with unquoted entries. More than 7 families means keeping the 7 the
abstracts lean on hardest and naming the ones left out. A claim with no abstract
passage behind it does not become a planet: a quoteless planet is a drawing.

**What it never does.** It never writes a planet whose quote was not read in the
same pass from the abstract its evidence names, and never grades a claim whose
abstract was not read in the same reply. An invented quote reads as a finding and
is acted on as one.

**Ai2's Asta in discovery and resolution.** With the operator's Asta key (the
dashboard's Doctor → API keys, or `smith keys set asta`), the scout searches Asta
(the Semantic Scholar corpus, an MCP server every harness registers) before the
web, but only when `smith keys status asta --json` reports the key loaded in its
session; candidates resolve with `--resolver auto`, Asta first, OpenAlex next,
keeping the first whole record that carries an abstract. A keyed Asta lookup
answers within a second or only after 30 s or more, so one silent for 5 s is
asked again, within 30 s per paper. Asta's `tldr` and its
snippets are never abstracts or quotes. Without the key nothing changes. Details
in [mcp.md](mcp.md#literature-discovery-ai2s-asta-asta).

**Thematic help, when the operator has no sentences yet.** The skill itself only
ever receives an idea. An operator without one goes first to the optional idea
shaping ([section 32](#32-idea-shaping--a-vague-idea-shaped-into-two-sentences-before-plausibility)):
`/idea-shaping`, `smith idea`, or the dashboard's *Idea* tab, which phase 2's
console opens with **Shape the idea first**. In step 4 of that tab, with
`banco-lia` as the source, **Ask the bank** sends 3 to 5 keywords to the
dashboard's server, which queries the lab bank through the `banco-lia` MCP
(`search_bank`); the panel shows the best-matching LIA items, the topics they
belong to and a proposed idea, composed deterministically from the keywords and
those matches (no model call). **Use as the draft** records it as the step-6
draft, which the operator edits, approves and sends with **Launch
plausibility** as `/plausibility <idea>`; nothing runs without that click. For
the skill, a draft that arrives this way is an idea like any other: the
two-sentence minimum still applies, and the bank items are LIA continuity
context, never SOTA evidence and never cited as such. The help needs `uv`/`uvx`
and the `banco-lia` entry of `.mcp.json`; what it calls and how it behaves
offline is in [mcp.md](mcp.md#the-dashboards-thematic-help).

### 2. `paper-ingestion` — from PDF to Markdown

**What it is for.** Papers arrive as PDFs, and for an agent a PDF is a closed box:
the text is mixed with the layout, the equations are drawings and the tables are
loose lines. This skill turns each PDF into clean Markdown —equations in LaTeX,
tables in Markdown, figures as separate image files— so that the rest of the forge
can **read** the paper instead of trying to decipher it. Everything runs locally:
no keys, no external service.

**What it receives and what it hands on.** It is the start of the chain: the only
thing it receives is the PDFs left in `guidance/`. What it hands on has a
consequence that matters before it is used:

- `guidance/paper-guide/` — what lands here is what `proposal-deliberation` loads
  **automatically**, from the `GUIDE_DIRECTORY = "guidance/paper-guide"` constant in
  its engine. But it loads it **only once in the entire life of the proposal**: at
  the creation of v1, and never again.
- `guidance/reference-papers/` — a consultation corpus. **It is never loaded on its
  own.** It is there for the operator or the agent to read when needed.

> **The order matters.** If a guide paper is ingested **after** the v1 of the
> proposal has been created, that paper no longer enters by that route: the load is
> unrepeatable by design. Ingestion comes first, deliberation after.

**What it needs first.** A single per-machine preparation: running
`./.claude/skills/paper-ingestion/setup.sh`. It is idempotent and provisions the
`papersmith` environment with `pypdfium2` (the fast path), `docling` (the heavy
pages) and, on Apple Silicon, `mlx-vlm` (the formula model on the GPU). The first
page that needs Docling downloads its models (about 1 GB) and caches them; from
then on it works offline. A paper with no heavy page loads no model at all.

**Page routing, and why it is fast.** Most pages of a paper are prose with an
exact digital text layer. The default engine, `auto`, probes every page without
loading a model — characters, fonts, images — and reads prose pages with
**pypdfium2** in milliseconds. Only pages with a display equation, a table or no
text layer go to **Docling**, through its page range: equations become LaTeX
(Granite-Docling-258M on MLX on Apple Silicon, CodeFormulaV2 on CUDA), tables
become Markdown (TableFormer, run only on pages with a table), scanned pages are
OCR'd (RapidOCR). Every page is cached by the PDF's SHA-256, so the same PDF never
converts twice. Measured on two arXiv papers (Apple Silicon, warm models):
21.5 s and 28.6 s, against 6.8 s and 28.2 s for Marker, with more display
equations as LaTeX (6 and 30, against 1 and 23); a cached re-ingestion takes 0.2 s.

**Licenses.** Every default engine is license-unrestricted — no copyleft, no
revenue or user threshold: pypdfium2 (Apache-2.0/BSD-3), Docling (MIT) and its
models (Apache-2.0, CDLA-Permissive-2.0), RapidOCR (Apache-2.0), MLX (MIT).
`engine: marker` stays as an explicit opt-in (`pip install marker-pdf==2.0.0`):
its weights are free only below USD 5M in funding or revenue, and the run says so.

**The stages it declares.** The flow is not the list of commands: it is what each
stage establishes, and when it can be considered passed. This table is read
from `OBJECTIVE_FLOW` in the script, which a test keeps equal to the `SKILL.md`.

| Stage | What it establishes | It is passed when |
|---|---|---|
| `filed` | The PDF sits inside a topic folder of its own — that is what turns it into a paper and not a download | it stops appearing among the loose ones |
| `extracted` | The Markdown exists beside it, with its figures written as files instead of staying inside the page | the paper folder holds the document and its images |
| `readable` | The equations are LaTeX and the tables are Markdown, so a later reader can **cite** a formula instead of describing a photo of one | it is the arrival; it is behind no one |

**Arrival:** a document that a person can read and a later session can cite — which
a PDF is not. Its equations are drawings and its tables are ink.

**A declared tension, not a defect.** The `humanStops` field of this skill is **empty**: no
*stage* stops to wait for a person. But its Activation Contract says
*"Never ingest without asking first"*, and the Phase 2 confirmation is
mandatory. The two things coexist because the confirmation happens
**before** the flow starts, and the script has no consent mechanism of its
own — the rule lives in the `SKILL.md` and the agent enforces it.
`kaggle-accounts`, which also writes, does declare *"consenting to
validate at all"* as a stop that belongs to a person: the two skills do not
describe the same consent in the same way.

**The flow, step by step.** It is **two commands, not one**, and that split exists
so that there is a moment of consent.

*Phase 1 — Discover (free, touches nothing):*

1. The agent runs the script with `--list`. This reads `papersmith.yaml`, validates
   the configuration, discovers the source folders and looks for loose PDFs. **It
   loads no model and moves no file**: the code stops before that.
2. The list is printed: relative path and page count of each PDF.
3. If there are PDFs lying directly in `guidance/` —outside any topic folder— they
   are reported separately, together with the existing topics as options.

*Phase 2 — Confirm (mandatory):*

4. The agent asks **which** ones to ingest, as a multiple selection. This rule lives
   in `SKILL.md`, not in the script: the script has no consent mechanism. The split
   into two commands is what makes the approval step possible.
5. If nothing is approved, it ends there. Nothing moved.

*Phase 3 — Execute:*

6. The agent runs the script again with exactly the approved paths. Each path is
   validated **before** the engine loads: that it exists, that it is a `.pdf`, that
   it is still loose. That way a misspelled argument does not cost a model load.
7. The engine is built locally and keyless — no LLM service. With `auto`, each page
   is probed and routed; Docling loads only when a page needs it.
8. For each paper, the conversion is **transactional**: everything is staged in a
   temporary directory beside the PDF, and only when the `.md` and the figures are
   complete is the final folder created, the files moved, and **the PDF moved last**.
   Until that happens, the paper stays loose and retrying is simply running again.
9. If a paper fails, it is reported and **the batch continues** with the others. If
   it fails halfway, the folder is deleted only if this run created it.

*Re-ingest:* there is no "force" flag and no state file. Idempotence is purely
structural: a PDF is *loose* when the name of its parent folder does not match its
own name. Once it lives in `<name>/<name>.pdf`, it has stopped being loose and
nobody touches it again. **Re-ingestion means deleting the paper folder** and the
PDF becomes loose again for the next run.

**The modules.**

| File | What it does and why it exists |
|---------|---------------------------|
| `SKILL.md` | The behavioral contract: run `--list` first, ask for approval per paper, how to handle an unfiled PDF. The script says none of this — it only returns exit codes. |
| `setup.sh` | Environment provisioning, idempotent: a thin wrapper over `scripts/setup_env.py`. |
| `env/ingestion.txt` (repository root) | Pins `docling==2.141.0` and `mlx-vlm==0.7.10` (Apple Silicon), the pip layer `scripts/setup_env.py install` adds after the locked environment unless `--no-ingestion`. Without the pin, a new version could change the converter API and break extraction silently. Every default engine is license-unrestricted: pypdfium2 Apache-2.0 / BSD-3-Clause, docling MIT (its models Apache-2.0 or CDLA-Permissive-2.0), mlx-vlm MIT. |
| `scripts/extract_pdf.py` | The orchestration: config validation, discovery, listing, filing, engine selection, transactional conversion, reference stripping and capture, figure writing, the `.json` page map, and the exit-code contract. |
| `scripts/pdf_pipeline.py` | The page probe and router, the pypdfium2 fast path, the Docling adapter (page ranges, formula model by hardware, OCR only for scans) and the verified per-page cache. |
| `scripts/pdf_fragment.py` | One page, heading section, equation or search hit of an ingested paper, never the whole document; also the MCP tool `papersmith.ingest_fragment`. |

The functions that matter, if the code is going to be read: `is_loose()` —the whole
idempotence check, in one line—, `discover_source_roots()`, `find_loose_pdfs()`,
`resolve_single_target()` (the validation before loading the engine),
`build_engine()`, `RoutedEngine.render()` (routing, cache and the page map),
`ingest_loose()` (the transaction) and `file_into()` (the filing of a PDF with no topic).

**What it writes to disk.**

```
guidance/reference-papers/<name>/
├── <name>.pdf                the original PDF, moved here at the end
├── <name>.md                 text + LaTeX + tables, no bibliography; <!-- page N --> per page
├── <name>.json               page map: routes, engines, offsets, headings, equations, references by page
└── _page_4_Figure_2.png      the figures that the .md references
```

Keys it honors from `papersmith.yaml`, under the `paper_ingestion:` block: `engine`
(`auto` by default, `pdfium`, `docling`, or the opt-in `marker`), `mode` (`fast` or
`balanced`), `strip_references` (bool, default `true`), `force_ocr` (bool, default
`false`; same as the `--force-ocr` flag), `cache` (bool, default `true`),
`formulas_on_cpu` (bool, default `false`), `source_base` (default `guidance`) and
`source_roots`.

**The safeguards.**

- **It never converts without having been asked.** `SKILL.md` protocol, enabled by
  the split into two commands.
- **It fails closed on invalid configuration.** A malformed `papersmith.yaml` exits
  with code 2 without touching anything — chosen over reporting "there is nothing to
  do", which would be indistinguishable from a healthy case.
- **It never merges with an existing folder.** If content is already there, it refuses.
  The only route to re-ingest is deleting it: explicit, and destructive on purpose.
- **It never guesses the topic of an unfiled PDF.** Converting it where it is would
  permanently turn it into a "topic folder" of its own.
- **It reverts only what it created.** A folder that already existed is never deleted.

**Known limitations.** None open today. The one that used to appear here
—`.claude/agents/paper-ingestion.md` described an interface the script does not have:
`--output-dir`, `--force`, a versioned manifest and extraction with PyMuPDF— **no longer
applies**: that definition was corrected and today it only names the skill and delegates
the contract to it. Measured: the script exposes `--list`, `--file` and `--into`, does not import
PyMuPDF and writes no manifest; the only appearance of the word *manifest* in the agent
definition is the note explaining that it stopped restating the contract. A rule written
twice is two copies that drift apart, and the old one reads as authoritative as the new one.

**Diagram.**

```mermaid
flowchart TD
    A["Operator requests ingestion"] --> B["Script with --list"]
    B --> C["Reads papersmith.yaml"]
    C --> D{"Valid config?"}
    D -- No --> E["Exits with code 2. Nothing touched"]
    D -- Yes --> F["Discovers source folders and loose PDFs"]
    F --> G{"Are there loose PDFs in topic folders?"}
    G -- No --> H["Reports: nothing to ingest + unfiled PDFs"]
    H --> I["Agent asks which topic each one goes into"]
    I --> J["Script with --file and --into: moves only"]
    G -- Yes --> K["Prints the list with pages"]
    K --> L["Agent asks which ones to ingest"]
    L --> M{"Does the operator approve any?"}
    M -- No --> N["End. Nothing moved"]
    M -- Yes --> O["Script with the approved paths"]
    O --> P{"Does each path exist, is it a PDF and still loose?"}
    P -- No --> E
    P -- Yes --> Q["Probes each page; loads Docling only if a page needs it"]
    Q --> R["For each paper"]
    R --> S{"Does the paper folder already exist?"}
    S -- Yes --> T["This paper is refused. The batch continues"]
    S -- No --> U["Temporary staging directory"]
    U --> V["Converts, strips references, writes figures and .md"]
    V --> W{"Did it succeed?"}
    W -- No --> X["Deletes what it created. The PDF stays loose"]
    W -- Yes --> Y["Moves the generated output and the PDF last"]
    Y --> Z["Final report and exit code"]
    T --> Z
    X --> Z
    Z --> AA["The Markdown is ready for proposal-deliberation"]
```

---

### 3. `proposal-deliberation` — discuss the mathematics and publish revisions

**What it is for.** Writing a mathematical paper proposal is a long back-and-forth:
an idea is discussed, an equation is corrected, a section is reordered. The risk is
that during that back-and-forth a model rewrites an equation in passing, without
anyone noticing. This skill does two things at once: it turns the agent into a
mathematical tutor that discusses the proposal, and it places a deterministic engine
between that discussion and the file, so that **nothing changes except what was
approved**.

**What it receives and what it hands on.**

*It receives from `paper-ingestion`:* the Markdown files in `guidance/paper-guide/`,
and **only on the creation of v1**. The engine loads them itself in that single
operation; the agent does not pass them in. For any revision that already exists,
that load **is not repeated** — the `SKILL.md` states it without qualification: that
ingest is spent only once, at the true creation of v1.

*It receives from `proposal-implementation`:* corrections. When the implementation
finds a defect in the mathematics and validates it, it comes back here to publish it.
But **it enters through the normal door**, with no shortcut: it locates the section,
builds the replacement, and passes through the same preview, the same mathematical
integrity gate and the same audit as any other change. That the correction comes from
a measurement exempts it from nothing.

*It hands to everything else:* two things. The published file
(`proposals/research-concept-<slug>-rNN.md`) and —just as important— the `STATUS` operation,
which is where **the whole forge** gets the answer to which revision is current.
Nobody inspects the directory by eye. That is a hard rule, and it exists because the
directory listing can show files the engine considers invalid.

**What it needs first.** Nothing but Node. It uses no API keys and calls no model:
the engine is keyless. The "model" of this skill is the agent already in the
conversation — which is why the engine needs no model of its own.

**The stages it declares.** Read from the `objective` field of its own
`profile.ts`, which a test keeps equal to the `SKILL.md`. `STATUS` reports them
above the inventory, and both of the engine's error paths carry them too.

| Stage | What it establishes | It is passed when |
|---|---|---|
| `bound` | Which revision is current and which entry of it the change touches | `STATUS` named the latest and the target resolved to an entry |
| `deliberated` | The change was **argued through**, not typed | **the user said so** — nothing here measures it, and nothing may |
| `composed` | The replacement exists written AS mathematics —the equation, with its tag— and not as a description of it | a block exists carrying the equation and the tag it lands on |
| `published` | The successor exists carrying the artifact marker and is the current revision | it is the arrival; it is behind no one |

**Arrival:** the successor revision published and current, which is the only form the
mathematics travels in.

**`deliberated` is a person's stop, and being unmeasurable is deliberate.** The
engine can check that a block exists; it cannot check that the change was argued
through. That is why that stage advances only when the user says so.

**The flow, step by step.**

1. **Start.** The first thing the agent does is ask the engine for `STATUS` —a
   read-only operation— to learn which revision is current. It does not open
   `proposals/` on its own.
2. **Branch.** If no managed revision exists, the path is *create v1*. If one already
   exists (`r01`, `r05`, `r17`…), the path is *edit*.
3. **Create v1.** The agent asks the user for the idea and sends the initial creation.
   **The idea needs at least two sentences**: the engine takes the title from the
   first and the section heading from the second, and with only one the two come out
   byte-identical — which would leave the document impossible to edit afterwards,
   because every query that names a place would be ambiguous. With a single sentence
   it refuses on the spot (`INITIAL_IDEA_SINGLE_SENTENCE`) and writes nothing. A
   sentence ends in `.`, `!` or `?`; a line break is not enough. The engine loads the
   papers from `guidance/paper-guide/` **only once** —here and never again—, renders
   the document from the idea, takes a single project lock (so that two parallel ideas
   cannot create two v1s) and writes `proposals/research-concept-r01.md`. v1 is
   published directly: there is nothing previous to protect.
4. **Deliberate.** With an existing revision, the discussion happens **in the
   conversation**, not in the engine. The agent proposes, refutes, and demands
   mathematical necessity before formalizing. The engine learns nothing of this, and
   that is how it should be: the state of the conversation lives where it can be seen.
5. **Locate the change.** When something is approved, the engine has to be told
   *where* it applies. It is named with words from the heading, and the engine scores
   them against the document's real structure. If the two best candidates are too
   close, **it blocks and asks** instead of choosing. It never guesses.
6. **Preview.** The agent builds the concrete decision —`replace`, `insert`, `delete`,
   `move` or `copy`— and asks for the successor. Here the engine **does not publish**:
   it compiles the candidate document by pasting the approved bytes at the exact
   offset, revalidates the whole of it, and returns a single-use token together with
   —the important part— the list of **what mathematics would disappear**.
7. **The gate.** The agent shows the operator, in plain language, every equation,
   every `\tag` and every `(Ec. N)` citation that would be lost. The operator
   confirms. Only then is the same operation resent with the token and with each loss
   acknowledged by name. If even one is missing, it is refused and nothing is written.
8. **Publish.** The engine reads the source file again, verifies that its hash has not
   changed since step 6, applies the patches, validates the result, verifies the
   source **a second time** just before writing, and only then writes
   `research-concept-r<N+1>.md` atomically.
9. **Accounting.** It rebuilds the derived indexes and writes a **receipt** with the
   document's sha256 before and after.
10. **Audit.** After every publication *all* revisions are reread and each file is
    checked to still match its receipt byte for byte. If something does not add up,
    the result is downgraded to `blocked` even though the bytes are already written —
    and that is intentional: the work is not finished until the accounting closes.

A **revision lifecycle** also exists: withdrawing a revision copies it to an immutable
quarantine, moves the public artifacts, marks the operation as pending audit and
confirms it only if the audit passes; restoring is the exact mirror. `r01` can never
be withdrawn, nor can a revision that has descendants.

**The modules.** The engine is about 50 TypeScript files. Grouped by job:

| Group | Files | What it does and why it exists |
|-------|----------|---------------------------|
| Entry point | `engine/cli.mjs` | The only access point to the engine. It handles `STATUS` and target resolution itself, and dispatches the rest. It starts once per deliberation so as not to pay the startup cost on every call. |
| Public router | `proposal-workspace.ts` | Registers the tool the agent calls and decides which stage each request goes to. It also contains the primitives for safe writes to disk. |
| Coordinator | `orchestrator.ts` | The state machine: resolves, previews, accepts and publishes. Its `publish()` is the **only** place in the system through which a write can pass. |
| Location | `target-resolver.ts`, `ambiguity-gate.ts`, `document-index.ts` | They turn "the normalization section" into an exact byte range. `ambiguity-gate` is the one that refuses when there is a tie. |
| Byte application | `patch-compiler.ts`, `successor-composite-engine.ts`, `ambient-supplied-planner.ts` | They paste the approved text at the exact offset and verify, separately, that everything left outside the change remains identical. |
| Preservation gate | `preservation.ts` (neutral) + `proposal-deliberation/preservation-math.ts` (mathematical extractor) | It enumerates the atoms the domain profile recognizes (for mathematics: equations, `\tag`, macros and citations) before and after. It reports what was lost, and **blocks on its own** on canonical-form violations: unbalanced `$$`, `\(...\)` delimiters, a Unicode math symbol placed inside a `$...$`. |
| Candidate validation | `candidate-validator.ts` | Re-parses the whole resulting document: well-formed Markdown, unique tags, references that resolve, symbols with no conflict, untouched outside bytes. |
| Audit | `consistency-audit.ts`, `self-audit.ts` | They recompute the sha256 of each revision and cross-check it against its manifest and its receipt. `RECEIPT_SHA_MISMATCH`, `ORPHAN_STATE` and company come out of here. |
| Receipts and state | `revision-receipt.ts`, `derived-state-store.ts`, `derived-state-builder.ts` | They write and reread the accounting: what was published, from what, with which hash. |
| Lifecycle | `revision-lifecycle-store.ts`, `revision-lifecycle-transaction.ts` | Transactional withdrawal and restoration, with reverse-order rollback if something fails halfway. |
| Concurrency | `mutation-lock.ts` | Prevents two simultaneous publications on the same file. |
| Acceptance token | `successor-acceptance-registry.ts` | Ties a preview to its acceptance. It lives in memory, is single-use and dies with the process: a preview from today cannot be accepted tomorrow. |
| Delegated agent | `.claude/agents/deliberation-publish.md` | The **terminal** stretch, and it starts only after the change has been accepted: it resolves the entry, composes the replacement substituting **inside** it instead of returning a bare block, and publishes. `Read`, `Bash`, `Glob`, `Grep` — **no `Write` or `Edit`**, because only the engine writes. The deliberation itself is not in its stretch and cannot be: nobody but the operator closes it. |

**What it writes to disk.**

```
proposals/research-concept-<slug>-rNN.md           the revision, with an artifact marker at the top
.proposal-deliberation/
├── state/research-concept-<slug>-rNN.md.json      derived indexes + hashes
├── receipts/research-concept-<slug>-rNN.md.json   the receipt: sha before, sha after, which patches
├── withdrawn/<uuid>/                              immutable quarantine of a withdrawn revision
└── locks/initial-revision.lock                    v1 creation lock
```

**The safeguards.**

- **Nothing is lost silently.** An equation that disappears requires the operator to
  acknowledge it by name before publishing.
- **It blocks before guessing.** An ambiguous target asks; it does not pick the most
  likely one.
- **The audit is byte for byte.** Manually editing a published revision breaks its
  receipt, and the engine says so on the next operation.
- **No keys.** No engine operation goes out to the network.
- **It fails closed.** An unknown operation is refused; it does not fall through to
  the default path.

**Known limitations.** They come in three groups, and they are deliberately not
counted here: a number written by hand next to a list ages the first time someone
adds one, and this document has already had three such cases. First those of the
**editing engine** —what happens, what can still be done, what cannot, and how it
would be fixed—; then those of the **scope of the guarantees**, that is, what this
skill, measured, cannot assert; and finally those of the **shared engine**, which
apply equally to the other domain that uses it.

*The query that locates a change is sensitive to how it is written.* To apply a
change, the section it points at has to be named. That query is compared **by
substring against the heading line**, and that has two edges. **Accents count**:
`Normalizacion terminos adaptacion` does not find `## 5. Normalización de los términos
de adaptación`, even though it is the same phrase. It only matters when the accented
word is exactly the one that distinguishes: if other distinctive unaccented words
remain, it still resolves. And the query is **cut at the first punctuation mark**, so
`Sección 3. Formulación…` reduces to `3` before searching for anything. **What can be
done:** write the query as **distinctive words from the heading**, without
punctuation, without the section number, and with the accents exactly as they are
written. `Normalización términos adaptación` works; the full sentence with
punctuation does not. Stopwords (`de`, `los`, `la`) are filtered out on their own.
**How it is fixed:** by comparing without accents on both sides, and by keeping the
full query instead of cutting it at punctuation.

*Moving or copying by naming a section can be ambiguous.* In a `move` or a `copy`,
the section is searched with a different scorer than normal edits: that one looks at
the **whole body** of each entry, not only its heading. Since a section's paragraphs
contain the same words as its title, the section and its own paragraphs tie and the
operation blocks, asking for disambiguation. **What can be done and what cannot:** it
blocks, it does not err — a different piece from the one requested is never moved
without notice. To disambiguate, name the concrete block to be moved instead of the
whole section. **How it is fixed:** by making `move`/`copy` score the heading line,
as normal edits already do.

*A change is applied over the whole section.* The smallest unit that can be targeted
is a `##` section. To correct a single equation, the skill returns the entire
section rewritten. Nothing inside that section is protected byte for byte: the
identical-bytes guarantee covers what remains **outside** the change. **What can be
done and what cannot:** what does protect the inside is the mathematical integrity
gate — before publishing, the skill lists every equation, every symbol, every `\tag`
and every `(Ec. N)` citation that existed before and is now gone, and **does not
publish** until that disappearance is explicitly acknowledged. An equation cannot be
lost silently; prose around it can change with no one pointing it out. **How it is
fixed:** with finer loci — being able to target a paragraph or a concrete equation,
not only the section that contains it.

*Moving content to the wrong place is detected by no one.* The mathematical
integrity gate compares what was there before and what is there after. A `move` that
takes the wrong block **does not lose** mathematics: it relocates it intact. Since
nothing is missing, the gate has nothing to object to. **What can be done and what
cannot:** the real risk dropped considerably —today an ambiguous query blocks instead
of resolving to what it was not— but even so, the result of a `move` should be
reviewed before continuing to build on top of it. **How it is fixed:** by also
comparing **where** each block is, not only whether it still exists.

*Editing a published revision by hand breaks the audit.* Open
`proposals/research-concept-r14.md` in the editor, correct one word, save. The next
operation of the skill reports `auditStatus: FAIL` and does not allow continuing.
**Why:** every publication leaves a receipt in `.proposal-deliberation/receipts/`
with the document's sha256. Before any operation, the audit rereads the file, hashes
it again and requires it to be byte-identical to what the engine published
(`consistency-audit.ts`, `RECEIPT_SHA_MISMATCH`). A different word changes the hash
and the receipt stops backing anything. **It is not a defect: it is the guarantee
working.** Without receipts the engine cannot assert that a revision is what it says
it is, and the byte-exact lineage is left without backing. Removing them is not an
option. **What can be done:** today, either revert the manual edit until the file
matches again, or reconcile the receipt by hand. The second is delicate and is best
avoided: a receipt updated without care leaves the lineage asserting something no one
checked. **How it is fixed:** with an authorized re-base operation —something like
`ADOPT_MANUAL_EDIT`: *"I edited this revision on purpose, adopt the current bytes as
the new baseline"*— that updates the receipt after explicit confirmation. With that,
a manual edit would stop being a break and become a declared act.

*No manual edit is prevented; at best it is detected afterwards.* There is no
barrier in the forge that stops someone —or an agent— from opening a managed file and
writing it outside the engine. `.claude/settings.json` has **a single** `PreToolUse`
hook (`refuse_offpath_push.py`, with matcher `Bash`, and it belongs to
`remote-execution`, not to this skill), and its `permissions` key **has no `deny`
entry**. **What it means:** everything this skill opposes to a manual edit arrives
after the fact — the audit of the previous point warns on the next operation, with
the bytes already written. **What it does not cover:** the moment of the write, nor
anything that happens between that write and the next time someone invokes the
engine. **How it is fixed:** with a `deny` rule over `proposals/` and over
`.proposal-deliberation/`, so that writing outside the engine does not occur.

*The persisted index is a cache that heals itself, not a guard.* It is tempting to
read `.proposal-deliberation/state/<file>.json` —a manifest with the whole document's
`documentSha256` and, for each entry of the structure, its own `textSha256` over a
byte range— as a defense against a manual edit. **It is not.** `loadDocumentState`
**always** rebuilds the state from the bytes on disk, and uses the stored one only if
it validates against that same document; if it does not validate —which is exactly
what happens after a manual edit— it **silently overwrites** it with the fresh
reconstruction. No error, no report, nothing that reaches the caller. **What it
means:** the stored state does not contradict a manual edit; it accommodates to it.
**What it does not cover:** `consistency-audit.ts` has a `MANIFEST_SHA_MISMATCH`, but
there is no operation that can be invoked to ask it, and by the time the audit runs
the cache has already healed. What does notice a manual edit is the **receipt** —the
limitation above—, not the index. **What contains it:** the neighboring skill. The
position block of `proposal-implementation` stores the `sha256` of the revision it
was derived from, so changing a proposal's bytes raises `POSITION_STALE` in `gate`
and in `close` —verified by execution—. The deliberation engine does not detect it;
the implementation does. **How it is fixed:** by making the cache, when it does not
validate, say so before healing.

*State does not survive a clone.* `.proposal-deliberation/` is a `.gitignore` entry
(line 40), so nothing inside it —neither the indexes, nor the receipts, nor the
quarantine— travels in a fresh clone. **What it means:** a fresh clone starts without
accounting and rebuilds it from the bytes it finds in `proposals/`, accepting them as
they are. If those bytes were manually edited, the clone has nothing against which to
notice it: for the clone that is the document, and the audit closes. **What it does
not cover:** byte-for-byte verification is a property **of the machine where the
publication happened**, not of the repository. A lineage verified here does not
arrive verified there. **How it is fixed:** it is not decided. It would be necessary
to separate which half of that accounting is project history and which is machine
state, and to version only the first. For now it is noted, not resolved.

*Nothing proves who decided.* The engine records what was published, against what
base and with which hash. What it does not record —nor can it— is that the gate's
confirmation was given by a person: the acceptance token is single-use and ties a
preview to its approval, but it is consumed by whoever calls the engine, and the
agent that built the preview can call it. **What it means:** a recorded decision
proves that it reached the record, never that someone made it. An agent can open the
question and answer it itself, and no one later in the chain can distinguish that
case from the other. **What it does not cover:** any reading of the record as "this
was approved". What it says is "this was recorded". **How it is fixed:** not with
more record. The confirmation would have to come in through a channel the engine
cannot originate, and today none exists.

**Maintenance debt.** It does not limit whoever uses the skill; it limits whoever
modifies it. *The name of the state directory is repeated.* The
`.proposal-deliberation/` folder holds the accounting —`receipts/` and `state/`— at
the repository root, and its name is written as literal text in **21 places spread
across 7 files** of the engine (`consistency-audit.ts` alone has 7). All 21 say the
same thing, so the folder is always found. **What does work:** two different
proposals coexist without a problem, because both the receipts and the state are
stored in **one file per revision, named with the proposal's file**
(`state/research-concept-r01.md.json`). Different names, different files, zero
collision. **What cannot be done:** having the **same document under two independent
deliberations** —two isolated states over the same files, to explore two paths in
parallel— or moving the state outside the repository root. Both things need the
location to be configurable, and today it is not. **And the failure mode is ugly:**
if someone renames the folder and forgets one of the 21 places, nothing fails — half
of the accounting keeps being written to the old folder, silently, until someone
notices that receipts are missing. **How it is fixed:** with a single
`stateRoot(root)` from which the 21 derive. It is a small refactor and it unblocks
both things above.

*Resolved.* `proseReferenceText` was mandatory at the engine level with no reader in
the core —its only real reader was always the mathematical side
(`preservation-math.ts`)—, and the other host declared it because it had to, without
ever invoking it. It is now optional in `domain-profile.ts`; `preservation-math.ts`
requires its own need locally (it fails with `PROSE_REFERENCE_TEXT_REQUIRED` if
absent), and the experimental profile stopped declaring it. In the same entry file,
`cli.mjs` imported `pathToFileURL` without using it except for a closing
`void pathToFileURL;`; both were deleted.

**The ordered Phase 4 steps.** The dashboard builds a proposal in five steps,
each locked until the one before it holds: the central problem and its pillars,
the hypotheses, the mathematics, the SOTA citations and the judge-reviewer. The
fourth step justifies every pillar, hypothesis, concept-map layer and numbered
equation with 2 to 5 references of `sota-pool/candidates.json` in
`.papersmith/citations.json`, each with its reason and a `quote`: 20 to 300
characters of the pool record's `abstract`, verbatim (whitespace aside) and
starting and ending on word boundaries, so a reference with no abstract cannot
be cited. `python skills/_core/results/citations_cli.py check --root .` says
what is owed and `routes --root .` prints each pool reference with the ideas it
is cited for, their quotes and `grounded`, plus `uncited`. The step ends with
`smith atlas coverage .`, which lists the cited references the SOTA
constellation does not draw yet. The fifth step is the judge-reviewer (the
`paper-reviewer` agent, step id `judge_review`), which records the proposal's
`contribution_type`; G-EXP-POC and G-NOVELTY refuse `JUDGE_REVIEW_OWED` while a
complete discussion of their stage has none. The full contract and its refusal
codes are in [`skills/_core/results/README.md`](../skills/_core/results/README.md).

**Diagram.**

```mermaid
flowchart TD
    A["Operator invokes /proposal-deliberation"] --> B["Agent asks the engine for STATUS"]
    B --> C{"Does a managed revision exist?"}
    C -- No --> D["Agent asks for the idea"]
    D --> E["Creates v1: loads paper-guide ONCE"]
    E --> F["Writes research-concept-r01.md"]
    C -- Yes --> G["Deliberation in the conversation. The engine takes no part"]
    G --> H["Resolve target: locate the section"]
    H --> I{"Single candidate?"}
    I -- "No, tie" --> J["Blocked: the engine asks which one"]
    J --> H
    I -- Yes --> K["Preview of the successor"]
    K --> L["Compiles the candidate and validates it entirely"]
    L --> M{"Validation OK?"}
    M -- No --> N["Blocked: candidate refused"]
    M -- Yes --> O["Token + list of mathematics that would be lost"]
    O --> P["The agent shows what would disappear"]
    P --> Q{"Confirms every loss?"}
    Q -- No --> R["Refused. Nothing is written"]
    Q -- Yes --> S["Revalidates, rehashes the source, writes atomically"]
    S --> T["Writes research-concept-r-next.md"]
    T --> U["Rebuilds state and writes the receipt"]
    U --> V["Byte-for-byte consistency audit"]
    V --> W{"Does it pass?"}
    W -- No --> X["status: blocked. The accounting does not close"]
    W -- Yes --> Y["Published. STATUS now reports this revision"]
    F --> U
    Z["Correction arriving from proposal-implementation"] --> H
```

---

### 4. `proposal-implementation` — from the mathematics to code that tests itself

**What it is for.** A published proposal is a document. This skill turns it into a
working Python repository, and then **proves mechanically** —not by assertion— that the
code is faithful to the mathematics: that it runs, that its invariants hold, that the
defects it reports are real, that the corrections it proposes are validated, and that
its reports say what the numbers say.

**After the pilot.** The proof of concept closes with the same checked
`Results/discussion.json` (`discussion_cli.py scaffold|check|status`), filled from the
results on disk. A pilot may cite descriptive evidence (a missing `significance:` citation
is a warning here, an error at the full stage) but still states whether each hypothesis
and the novelty look supported so far. The dashboard gates sub-phase 5.8 on a complete
discussion.

#### The connection with `proposal-deliberation`

It is the most important seam of the forge, it runs in both directions, and **it behaves
differently in each of the two flows**.

**From deliberation to here, three different things enter:**

1. **Which revision is current.** Step 1 of **both** flows, without exception:
   `node .claude/skills/proposal-deliberation/cli.mjs '{ "operation": "STATUS" }'`
   → `latest` is taken. The skill **never guesses the base and never reads `proposals/`
   by eye**.
2. **The text of the revision.** The engine does read the file: `revision_source()`
   lifts it from the proposals directory. It uses it to judge **admissibility**: each
   finding declares which notation it *uses* —which has to appear verbatim in the
   revision— and which notation it *introduces*. A correction that cites an equation
   that does not exist, or that rests on notation the document never defined, is not a
   defect to validate with a sweep: it is a decision that belongs to deliberation, and
   the skill is forbidden to report it as resolved. (The path is configurable by
   environment with `IMPLEMENTATION_PROPOSALS`, and the reason is written in the code:
   *a paper forge must not have its test suite depend on one paper*.)
3. **The provenance seal.** Each module written declares which revision it was written
   against, and that string has to equal `latest`. That seal is what makes drift
   **measurable** rather than a matter of opinion.

**From here to deliberation, a single route, and gated:** when the audit finds a real
defect in the mathematics and validates it, the correction returns to the document.
Behind an explicit authorization, this session **drives the deliberation engine**:
`handoff` sizes each finding, the entry is located, `compose` assembles the replacement
text by matching on the equation's `\tag{n}`, and the successor is published. It is
gated because **publishing advances the real lineage**. There is no shortcut: the
correction goes through the same preview, the same mathematical-integrity gate and the
same audit as any other change.

**And now what distinguishes the two flows.** The skill routes by **existence, not by
fidelity**: it looks at whether `src/` has an implementation, and nothing more. That is
deliberate — asking about fidelity here would send a repository bound to `r14`, with
`latest` at `r16`, into a full first pass, reimplementing from scratch something that
only needs to be brought up to date. **Drift is the fourth step of flow B, not a reason
to start over.**

| | **Flow A — first pass** | **Flow B — every later pass** |
|---|---|---|
| When | `src/` has no implementation | `src/` already has one, bound to whatever revision |
| What it does with `latest` | **Binds**: it is stamped as provenance in each module written | **Measures**: `verify` crosses what is declared against what is current and reports the distance |
| The return to deliberation | Step 14, gated: the corrections that came out of the audit are published | Step 5, if there are differences, and it first asks whose they are |
| How it ends | Step 16: if it is faithful, **it does not stop** — it continues at step 3 of flow B | In `probe`, which says what is next |

**Flow A leads into flow B.** Ending at A would make the answer depend on how the
operator arrived rather than on what the repository holds.

**And the most important gate of the whole skill is in flow B**, when fidelity does not
hold: the question is **whether those changes are the operator's**.

- **The changes are the operator's** → the code runs *ahead* of the proposal. The
  operator is reminded to update the mathematics and handed the prompt that does it.
  **The operator's code is never edited to match an old proposal.**
- **The changes are not the operator's** → the code drifted. It is corrected and
  revalidated, with a cap of three passes.

A fine distinction avoids invented work: the drift report crosses which sections
actually changed against which sections each module declares. A module bound to an old
revision **whose own sections never moved** needs **re-binding, not rewriting** —
bookkeeping, not mathematics. Saying "nine modules are old" when one equation changed
reports that there is work and nothing about where.

#### The connection with `remote-execution`

Much narrower and one-way: **read only**. The skill imports by path exactly two
modules —the ledger and the entry gate— and **never** the adapter or anything under
`adapters/`, which is the only place in that skill that names a service. With that it
folds the ledger and reports what was sent, what came back and what stayed in
quarantine. **It never sends, never reconciles**: reconciling is the territory of a
human running that skill's command, never of `verify`. And it never names a worker: it
reports only a count. The `poll-first` rung comes out of that fold.

**What it needs beforehand.** A published revision, and a target repository under
`implementations/` that is already a git repository.

**The flow, by stages.** This section had none. The stages are read from
`OBJECTIVE_FLOW`, which a test holds equal to the `SKILL.md`, and they are
deliberately **independent of what is on disk**: they have to read the same in an
empty repository as in one mid-campaign. They exist for the moment something breaks
— a session that hits an error locates itself here, resolves what blocks it and
rejoins, instead of improvising forward.

| Stage | What it establishes | Behind the operator when |
|---|---|---|
| `standing` | A repository to write the mathematics into: isolated under `implementations/`, with an interpreter of its own, laid out the way this skill expects, the kit's destinations materialized, and **the map** from mathematical object to module **approved** | `structure` reports no scaffold gaps and the benchmark declaration carries the revision and the premises with which the map was approved — which is what `materialize --stage objects` refuses to do without them |
| `fidelity` | The code says what the bound revision says, and every claim carries an invariant with its test | `fidelity` is clean and the target's own suite is green under its own interpreter |
| `audit` | What the formulation gets wrong, established over the declared sweep, **each remedy judged admissible before it is measured** and validated afterwards | `audit` is no longer `incomplete` |
| `declaration` | What the experiment compares, over which statistical unit, by which metric, and what it produces | the benchmark declaration is answered rather than sitting at its scaffolded empty value |
| `rehearsal` | The declared flow runs end to end with its own notebooks, and the document a person reads agrees with the run | the pilot is complete and `report` gives `ok` |
| `full-scale` | Every step routed to where it was decided it should run, and executed there at the scale the protocol declares | this is the arrival; it is behind nobody |

**Arrival:** complete runs at the declared scale, local or remote as each step declares,
with the record they leave. **Not** a green verification, **not** a rehearsal that
passed.

**Four stops belong to a person, and none is a defect to repair.** Two stand in the
first stage and a session that starts from zero meets them before anything else:
**authorizing that code be written**, without which nothing below that gate can begin,
and **approving the map** from mathematical object to module, with the revision and the
premises recorded beside it. The other two stand at the end: **publishing the commit** a
worker would clone, and **authorizing a launch**. An agent that reads any of them as a
blocker will stall on it or skip it — both are wrong.

**The commands.** All with the same form:
`python3 .../implementation_cli.py <command> --target implementations/<repo> [--name <Name>] [--revision research-concept-<slug>-rNN.md]`.
**That `python3` has to be 3.10 or newer** — and it is not enforced: under an older one,
`verify` reaches the `remote-execution` adapter, which evaluates `tuple[int, int] | None`
at import, and the command dies with a `TypeError` instead of refusing. Worse: `main()`
records that exception as an open defect, and an open defect denies eight other commands
until someone closes it. They are not counted here on purpose: a number written by hand
beside a roster the machine publishes ages the first time someone adds a command, and
this table said nine when it was already twenty.

| Command | What it does |
|---------|----------|
| `env` | Creates and verifies the virtual environment **of the target repository** (it refuses if run from a forge interpreter). It also reports the state of the Git LFS pointers — here, because it is the first command after a clone, just when a repository full of markers looks complete. |
| `name` | Pure function, no repository. It normalizes what was typed to the folder form `<Name>/` and the importable form `src/<Package>/`. **It rejects any character that is not ASCII alphanumeric** (`NAME_NOT_ALPHANUMERIC`, naming the character): before, those characters fell silently and the name came out mutilated — `Ñandú` gave `And`. Separators and camelCase still work the same. |
| `plan` | **Read-only** migration plan: what is renamed, what is moved, which directories are missing, which references have to be rewritten, which conflicts exist and which files it cannot classify. It refuses on a dirty tree. |
| `apply` | Runs an **already approved** plan as a single atomic commit. It revalidates that the plan has not gone stale; on any failure it reverts hard and reports. It never leaves a half-migrated tree. |
| `admit` | Decides the **admissibility** of a correction before measuring whether it works: it checks against the text of the revision that the notation it cites really exists. The verdict is written in the target; the text of the proposal stays in the forge. |
| `handoff` | Measures how much reach each finding has within the document and decides whether it can be resolved on the spot or deserves its own deliberation session. |
| `compose` | Assembles the replacement text to take a correction back to the proposal, matching on the equation's `\tag{n}`. |
| `probe` | Read-only report of what is missing to be able to run the benchmark. The `nextStep` ladder lives here. |
| `verify` | The great static reader: layout compliance, fidelity to the revision, integrity of prior work, agreements, stale prose, search declarations, remote-execution state, report contract, audit and validation ladder. All in a single JSON. |

**The two phases.** They are separated on purpose:

1. **Structure.** `plan` → `apply`: purely mechanical. Renames, directory creation,
   reference rewriting, one commit. **It does not touch the semantics of the code.** And
   if the reorganization needs more decisions than someone can actually read, it refuses
   to apply it directly and hands it over as work for a separate session — because a list
   that long gets approved without being read, and an approval without reading is not an
   approval. What counts is the decisions the operator reads, not the files dragged
   along: renaming a folder of two hundred files is **one** line to read and **one**
   command to undo.
2. **Materialization.** Only then is the mathematics written, with human approval at each
   hinge: the object-to-module map, the name, and the authorization to implement.

**The `nextStep` ladder.** `probe` answers a single question: *what is next?* The base
rungs, in order:

1. `nothing-to-compare` — there is no baseline. And without a baseline the backend is
   nobody's concern: numpy is where the mathematics is tested —without autograd, without
   a device, without an optimizer that hides a wrong formula— and for a proposal nobody
   is going to train, that is where it belongs and where it can stay. It is a legitimate
   state, not an error.
2. `convert` — there is a baseline but the implementation computes in numpy, that is, it
   is not trainable, that is, the comparison cannot happen. Proposing the benchmark first
   would mean asking for approval of a run that cannot pass.
3. `piloted` — there are results, but only at pilot scale. **It never reads as "ready"**,
   and no three-button menu is offered either: the pilot exists precisely so that someone
   looks, adds a test, moves a proportion and runs it short again.
4. `already-benchmarked` — there is a complete and current record.
5. `benchmark` — the default case when everything else is clean.

Over that, four blockages apply, and **the order among them is argued, not a
preference**:

- `wiring-first` — an arm declares mathematics it never calls. It goes first because any
  number produced under broken wiring is answering the wrong question from the start.
- `poll-first` — there is already a submission out, on a remote worker, with nothing
  terminal recorded. It exists so that a duplicate is not sent, burning real quota for a
  question already in flight. It goes *after* `wiring-first` (waiting does not fix broken
  wiring) and *before* `search-first` (the in-flight submission may be precisely the
  search that this rung would send the operator to repeat).
- `search-first` — the declared search has no record on disk: a run whose governing scalar
  has not yet been chosen has no configuration with which to start.
- `report-first` — the report does not agree with the run. It goes last because it is the
  narrowest failure —it describes a healthy run badly, it is fixed with a sentence— but it
  still blocks, because a wrong sentence printed with the authority of thirty repetitions
  behind it is worse than no sentence.

**The validation ladder, five levels.** From the cheapest to the most expensive, and that
order **is** the design: each level fails more cheaply to diagnose than the next, so money
is spent only when the cheap part is already clean.

| Level | What it tests | Why it is where it is |
|-------|------------|-------------------------|
| 1. Smoke | Does it start? Only that the package imports and that each module declares its provenance. | It asserts nothing mathematical. It costs zero and catches scaffold breaks before anything serious is attempted. |
| 2. Invariants | One test per mathematical claim of the proposal, bound by name to the module's declared provenance. | Deterministic and cheap. `verify` crosses that every declared invariant has its test. |
| 3. Synthetic | Deterministic, fixed seed, truth known by construction. The expectation is written in the docstring **before** the claim. | That way a passing test cannot be mistaken for a hypothesis fitted after seeing the result. |
| 4. Audit | That every declared finding is a real defect: a sweep of **200 configurations** independent per finding, shifted per run so that two runs audit disjoint configurations. | The first genuinely expensive step. It runs only once it is known that the code at least imports and does what it declares. |
| 5. Remedies | Every correction validated with the same rigor, and required to show **both poles**: that the remedy meets the criterion *and* that the original formulation does not. | Closed behind `admit`: nothing expensive is measured on an inadmissible remedy. Without the control pole, a remedy test would be measuring itself. |

And there is a rule that `verify` cannot replace: **running the suite and verifying are
two different questions**. `verify` *reads* —that each module declares its revision, that
each invariant has a test, that no claim is unfalsifiable, that the notebook really was
executed—; what it cannot say is whether any of those tests **passes**. Skipping the run
is exactly how a repository reaches a benchmark with a broken invariant: all the
provenance intact, all the ids matched, fidelity clean, and one claim failing below. That
gap is wider than ever just after a backend change, which rewrites how every number is
computed while leaving every declaration the same.

**The modules.**

| File | What it does and why it exists |
|---------|---------------------------|
| `scripts/implementation_cli.py` | The whole engine. Standard library only, keyless, offline. **It never imports or runs the target code**: it reads declarations statically with `ast`. |
| `scripts/materialize.py` | **The forge's own** scaffolder, not a step of Flow A: the agent fills the gaps by reading step 5, and this script does the same so that the suite can examine a freshly scaffolded target. It copies the kit substituting the markers, and writes only the templates that can already be written: those of step 9 wait for the object map. It accepts an alternative kit, and the reason is written in its docstring: *a paper forge must not carry one paper's content*. |
| `references/usage.md` | Real, copyable invocations of each command, with example output and the table of refusal codes. It exists so that the agent does not invent flags. |
| `assets/pyproject.template.toml` | The isolation marker. Without its `pythonpath` configuration, the target's suite cannot import its own package offline. |
| `assets/requirements-dev.txt` | What gets installed in the **target's** `.venv`, never in the forge's. |
| `assets/kit/src/module.py` | Template of a module: docstring, declared provenance (revision, sections, equations, invariants) and a stub. Provenance is what makes drift against the revision detectable. |
| `assets/kit/tests/*` | The complete five-level ladder, plus its shared fixtures and the admissibility gate. Each missing file removes exactly one rung. |
| `assets/kit/nb/benchmark.py` | Trains both implementations under the same bounded reduction. It refuses to run under a foreign interpreter —because wall time and peak memory **are** the measurement— and refuses to run without declared wiring. |
| `assets/kit/nb/verdict.py` | The judging logic: it grants a winner only when the means differ by more than the pooled standard error, and below three repetitions **it gives no verdict**, it prints only a point estimate. |
| `assets/kit/nb/report_digest.py` | Hashes all of `src/` into a seal that the report prints and that `verify` recomputes, so that a report can be proved to be bound to the exact code that produced it. |
| `.claude/agents/implementation-build.md` | The stretch **between two of the operator's gates**: from the approved object-to-module map to the findings report the operator decides on. It materializes the scaffolding, writes one module per mathematical object with its provenance and its invariant tests, sweeps the declared configurations, and **fails on the admissibility of each remedy BEFORE measuring it**. `Read`, `Write`, `Edit`, `Bash`, `Glob`, `Grep`. It decides nothing and asks nothing: it ends by reporting what it found and what it cost to establish. |
| `.claude/agents/implementation-walk.md` | The stretch **from the placements already decided to the launch the operator has to authorize**: it walks the declared flow act by act in its own order, runs the local steps, commits each one's product, refreshes the position, and generates the working folders a remote step needs. `Read`, `Bash`, `Glob`, `Grep` — no `Write`. **It stops at the launch and has no path to submit a campaign**, nor to run a rehearsal: no engine act performs a rehearsal, and `walk` stopped promising it — it stops there and tells the operator to run it by hand, which is what the doctrine always prescribed. |
| `walk` | Walks the declared flow toward the rung the position header points at. It runs the local steps, commits each one's product and generates the working folders a remote step needs. **It stops at the launch**, and at a rehearsal too: no engine act performs one. |
| `step` | Runs **one** declared local step, isolated, under the target's own venv. Never the forge interpreter. |
| `position` | The only writer of the position section of `<Name>/AGREED.md`. It marks what was measured, what is missing and what went unmeasured, and binds each mark to the revision and its sha256 — because a revision can be rewritten in place under the same file name, and only the hash detects it. |
| `discuss` | Discussion as an operation with a return value: it publishes a question and returns the bucket it falls into, instead of leaving it in the conversation. |
| `settle` | Places **one** settled agreement, and only one, under a label that names the caller. |
| `close` | The closing precondition: it writes the position and leaves the cycle closed. A second call does not close again. |
| `propose` | The campaign proposal: which jobs, with which workers, with which justification. It records, it does not send. |
| `gate` | The launch authorization record. It is the gate that separates "ready to run" from "running", and a person opens it. |
| `offer` | The action menu derived from the state: a closed set of what can happen next, computed and not offered from memory. |
| `defect` | Declares that some forge file is broken right now. While it stays open, eight commands refuse with `FORGE_DEFECT_OPEN`; `probe`, `verify`, `position`, `plan`, `compose`, `handoff`, `discuss` and `propose` remain reachable. `main()` also records it on its own, when any other exception reaches it. |
| `materialize` | Writes the scaffolding approved by stages (`scaffold`, `objects`, `harness`). `--plan` is an approval given by a person, and `--seed` the number the experiment draws from: no skill chooses that for a repository. |

**What it writes to disk.**

```
implementations/<repo>/           its own git, its own .venv, ignored by the forge
├── <Name>/                       Notebooks/  Data/  Results/  Models/
├── src/<Package>/                one implementation per mathematical object, each with its provenance,
│                                 plus __implementation__ (revision/premises) and the flow's own
│                                 declarations (__levels__/__steps__/__records__)
├── src/<Package>_Benchmark/      the comparison harness — it exists only once accepted
├── tests/                        the five-level ladder
├── tools/                        only if needed: it operates runs, it does not implement equations
└── pyproject.toml
```

`src/<Package>_Benchmark/` is **not** a destination of the initial scaffolding (`materialize
--stage scaffold`): a freshly scaffolded target does not have that directory. It is written
only by `materialize --stage harness`, and only after a comparison is accepted —never if it
is rejected, and never by running the single-arm validation rehearsal in its place—. It
declares which sections and equations each arm exercises. **It declares no provenance on
purpose**: it implements no equation, and stamping one on it would falsify precisely the
check that binds code to mathematics. The agent writes it when wiring; `verify` and `probe`
read it, always statically. Which revision the method was built against, and under which
premises, lives apart, in `__implementation__` inside `src/<Package>/__init__.py` —these are
facts about the METHOD, not about the comparison.

**The safeguards.**

- **It never runs the target code** to inspect it. Everything is read with `ast`.
- **Path guard.** The target has to resolve inside `implementations/` and already be a git
  repository.
- **It never migrates a dirty tree.** Nor does it apply a plan that has gone stale.
- **Isolated environment.** It refuses to build the target's venv from a forge
  interpreter.
- **A finding without a validated remedy is not reported.** This is enforced
  structurally: the audit stays `incomplete` while there are findings without a remedy or
  without a test that validates it.
- **It never writes to `proposals/`.** Publishing is the exclusive territory of
  `proposal-deliberation`, and it is reached only through the gate described above.
- **It never names a remote worker.** It reports only a count.

**Limitaciones conocidas.**

*Files under Git LFS arrive empty.* A cloned repository that uses Git LFS looks complete:
every path is there, every file exists. But each file under LFS weighs a few hundred bytes
— it is a text marker, not the file. The first code that opens it as data fails with an
error about the **file format**, which resembles the real cause in nothing. **Why it is on
purpose:** the clone skips the filter that materializes those files, and the skip is fixed
in the clone's local configuration. The markers are enough to reorganize the repository and
read the code, and downloading gigabytes only to move them between folders spends an LFS
quota that does not come back. **What the forge does:** `env` reports them as soon as the
clone finishes —the moment the illusion is strongest— and `verify` repeats it on every
later pass, because the only thing worse than not knowing it is forgetting it. Each marker
declares the size of the real file, so the report carries **a total, not a warning**. In
this repository, for example: 18 markers, **5.09 GiB** if they were downloaded. Nothing in
the flow reads them, no test or notebook is written against them, and **the download never
happens on its own**: the command is printed instead of run. **The shortcut that does not
exist:** downloading them from the GitHub page with the download button **costs exactly the
same**. GitHub counts every download against the repository owner's bandwidth, by any
route — the command, the browser, and even the source-code zip if it contains those
objects. The free allowance is 1 GiB per month. There is no route that avoids it, and
believing there is one is the most common way to spend the month without meaning to.
**What can be done before spending it:** look at what `probe` reports under `acquisition`
— material that the repository downloads, clones or unpacks **on its own** costs no quota,
and what came out of a training run is produced again by training. Quota is spent only on
what genuinely does not exist anywhere else. **What it does not do:** it cannot stop a
hand-written wiring from trying to load one —if that happens, the error speaks of the
format and the `env` report is where the reason is— and it does not distinguish a marker
from a genuinely corrupt file: both read as absent material, which is the conservative
reading.

*A long run on this machine is invisible while it runs.* `probe` can tell that there is a
submission out whose answer has not returned —it is the `poll-first` rung— and it can tell
because `remote-execution` keeps an append-only record that the forge reads. A query
mid-submission returns the answer, and the operator moves on to something else. **Why the
same does not happen locally:** a run on the operator's own machine leaves what the target
repository decided to leave —a partial, a checkpoint, a lock— under a name only that
repository knows, and looking at it would mean wiring a paper's vocabulary inside a tool
that has to serve everyone. **What happens then:** an operator launches a search or a long
campaign, queries while it runs, and `verify` reads that the declared record does not exist
— it reports the work as not started and `probe` offers to launch it again. **What can be
done meanwhile:** look at whether the record the declaration names in `record` already
exists, or whether a partial was left beside it; two `ls` answer the question. **What it
does not do:** it erases nothing and it does not overwrite the run in progress, and if the
target repository knows how to resume from its partial, the second launch skips what was
already measured. What is missing is not the protection: it is the notice, which is
precisely what one queries for. **What it would need to close:** that the fact be
**declared and not guessed** —just as today the location of the record is declared— and
that it distinguish *nothing is running* from *this repository does not declare it*,
because a fact whose empty value does not separate those two cases is good for triggering
nothing. It is the same reason `smokeReady` is reported and never decides.

*`verify` compares revision names, not content.* The provenance seal each module declares
is checked against the current revision with a single comparison:
`module["stale"] = bool(revision) and module["revision"] != revision`. It is a comparison
**of strings**, and the module's `__provenance__` carries no hash of the text it was
written against. **What it means for the operator:** if a revision is rewritten **under its
same name** —an equation is corrected and the file keeps its name—, `verify` sees nothing:
no module is marked old and the pass comes out clean. The drift appears only later, in
`gate` or in `close`, as `POSITION_STALE` —"bound to a revision whose bytes no longer
match"—, which does compare bytes. **What it does not cover:** a clean `verify` **does not
mean the mathematics held**. It means that no module names a revision other than the
current one. **How it is fixed:** by having the seal also carry the content hash, so that
the comparison is against the bytes and not against the label.

*A witness proves that the test exists, never that it passes.* An agreement can declare
which test backs it, with a `test_<id>` token. The CLI **runs no suite**: to resolve that
token it walks `tests/` with `ast` and collects the function names. Finding the name proves
that such a function exists, and nothing more. **What it means for the operator:** a
well-formed witness whose test exists is reported `unmeasured`, and `unmeasured` is a
**terminal** state — the only thing that can take it out of there is the test disappearing,
and only then, with the item ticked, it becomes `disagrees`. Crossing a witness against the
result of a run does not exist. **What it does not cover:** a test that exists and fails, or
that exists and does not prove what it says. Both read the same as one that passes. **How it
is fixed:** with a cross-check against the real result of the suite, which today has no way
in.

*No hand edit is prevented, and here it is not even detected.* The same observation holds
as in `proposal-deliberation` —a single `PreToolUse` hook, which belongs to
`remote-execution`, and no `deny` entry—, but the difference between the two skills
matters. There a manual edit breaks a receipt and shows up in the next operation; here
there is no receipt to break. This skill's `SKILL.md` says it plainly about the witness
token: hand-typing it is unsupported doctrine, **not** a technical prevention — the parser
cannot distinguish, and does not distinguish, a token written by the skill from a hand-typed
one, and `verify` and `close` evaluate both exactly the same way. **What it means for the
operator:** a mark or a witness placed by hand in the agreements file is indistinguishable
from the ones the tool placed. **What it does not cover:** neither the moment of writing nor
any later read that would separate them. **What contains it:** the launch does not depend on
that file. `gate` reads the position ladder, the authorization, the campaign proposal and
the election — the agreements file, **zero times**. An agreement edited by hand corrupts the
record of what was decided, but **it cannot cause a launch or a cost**: it does not reach
the action. **How it is fixed:** with a `deny` rule over the agreements file, or with a
byte-for-byte bookkeeping, like the one the other skill does have.

*The ledger does not travel in a clone.* `.implementation/` is a required entry of the
target repository's `.gitignore` (in this forge's reference target, line 61). For one half
of what it holds that is correct: a launch authorization that shows up in a clone is an
authorization nobody in that clone gave. For the other half it is not: the deliberation
—what was asked, what was answered, and why the agreements say what they say— is project
history, and the clone receives none of it. **What it means for the operator:** a fresh
clone starts without a ledger and takes the agreements file as it is, with nothing to check
it against. **What it does not cover:** everything that depends on having seen the prior
deliberation. **How it is fixed:** by splitting the two halves, which is a change in what
every reader of the ledger expects to find in a single place. It is noted in the skill's
`SKILL.md`, not resolved.

*Nothing proves who decided.* The precondition that an agreement was discussed before being
placed is satisfied by **any** answered discussion event. Nothing verifies that the answer
came from a person. **What it means for the operator:** the same holds as on the other side
of the seam — a recorded agreement proves it reached the record, never that someone decided
it. An agent can open the question and answer itself, and nobody further down the chain can
distinguish that case from the other. **What it does not cover:** any reading of the ledger
as proof of consent. **How it is fixed:** a confirmation channel the skill cannot originate
is needed, and today none exists.

**Maintenance debt.** *The `SKILL.md` inventory names 5 of the 9 commands.*
In its references section, the line describing `implementation_cli.py` lists `env`,
`plan`, `apply`, `admit` and `verify` — `name`, `handoff`, `compose` and `probe` were left
out. It breaks nothing, and the line immediately above already points to
`references/usage.md`, which does document them all with examples. But it is a list that
aged without warning, and the next one added will age the same way. **How it is fixed:**
by completing it, or by deleting the enumeration and leaving only the pointer to
`references/usage.md` — an inventory that maintains itself is better than one that has to
be remembered and updated.

*Resolved: an absence no longer reads as "not stale".* Under two documents,
the staleness check of `admissibility_record` did `continue` when the entry of a declared
document was missing or when its source could not be read, and the incomplete record fell
to the return below as current. Now each of those two cases answers `unknown` with its
detail. The shape of the failure is the one this repository repeats most:
**an absence that inherits the good value**.

*The "no position" branch returns one key fewer, and the lock that claims to hold the shape
cannot see it.* `position_state` returns 13 keys when there is no position and 14 when
there is: `unmeasurable` is missing. A consumer that reads it directly blows up with
`KeyError` — `sequence_block_detail` already defends itself with `.get`, which is the clue.
The docstring says the shape is held by an agreement rule between returns, but that helper
only reads returns that are **literal dictionaries**, and this branch returns a name. **How
it is fixed:** make the absent branch return the key, or make the lock able to read a
`return <name>`.

*Resolved: `__benchmark__` has a single reader again.* `resolve_benchmark_declaration`
called itself "the one place every reader gets `__benchmark__` from" while
the `INTROSPECT` script, which runs inside the target interpreter, read it from the
imported module's attribute. A declaration that lived in `config.py` without being
re-exported was real for the resolver and nonexistent for `INTROSPECT`: one fact, two
readers, opposite verdicts. `INTROSPECT` now follows the same `__init__` → `config` order
as the resolver.

*"The one place" where `accelerator`/`localBudget` are read was false at birth.*
`cmd_gate` assembles them on its own from its own `run_config` and passes them to the same
classifier. Both sites cite the same design change, so it is not drift: the quantifier was
never true. Today they read the same file the same way, and nothing binds them.
**How it is fixed:** one reader, or a test that fails if they separate.

*Resolved: the kit's three loose pieces, each with its own answer.*
`ruled_revision` **was wired in**, because it closed a real window: `require_admissible`
looked at the verdict and never at the revision, so an old failure passed at measurement
time and appeared only in `verify`. `resolve_device` **was deleted**: zero references in the
whole forge, including the notebooks. And the `rng` fixture **was wired in where it
belongs** —`test_synthetic.py`, which is indeed an item pytest collects— leaving
`sweep.py`'s local generator with the reason written down: it is a flat function, it cannot
receive a fixture, and it needs a seed per index. Wiring, deleting and separating with a
reason are three different answers to the same shape, and choosing only one would have been
the error.

*Resolved: six dead justifications and six dead imports.* Four engine docstrings
justified a pattern by appealing to `raised_refusal_codes`, a sweep that did not see a
refusal hidden inside a helper — and which had already been replaced by
`reachable_refusal_codes`, which does see it. The location of the pattern was right; the
reason written beside it was dead. **A false comment is a defect with a life of its own**,
because the next person who passes believes it. One piece remains, and it is of the same
class: the test that keeps `latest_revision` alive justifies itself with "Five unit tests
**and one production caller**", and that caller no longer exists.

*Six dead imports, and a test that keeps a symbol alive by citing a caller that does not
exist.* Three import lines in the engine bring seven names it does not use. And
`latest_revision` is dead in production since a change replaced its only caller with
`revision_discovery` — nothing calls it, and no dynamic dispatch reaches it. It is kept
alive on purpose, by a spec and eight unit tests; the defect is in the pin itself: the test
that holds it up justifies itself by saying *"Five unit tests **and one production caller**
read it as `str | None`"*. That caller is gone. It is prose that outlived its mechanism
**inside the test that keeps the symbol alive**. **How it is fixed:** correct the pin's
justification —or withdraw the pin— and delete the imports.

**Diagram.**

```mermaid
flowchart TD
    A["User asks to implement or verify"] --> B["STATUS to proposal-deliberation → latest"]
    B --> C{"Does src/ already have an implementation?<br/>It routes by EXISTENCE, not by fidelity"}
    C -- No --> D["FLOW A: clone, env, plan"]
    C -- Yes --> E["FLOW B: read src/ and measure"]
    D --> F{"Is the plan reviewable or large?"}
    F -- Large --> G["It is not applied. It is handed over as a separate session"]
    F -- Reviewable --> H["apply: an atomic migration commit"]
    H --> I["Gate: confirm Name and Package"]
    I --> J["Step 5: the agent fills each scaffold gap<br/>from assets/kit/, into src/, tests/ and Notebooks/"]
    J --> K["Gate: authorization to implement"]
    K --> L["Writes modules BINDING latest as provenance"]
    L --> M["Audit sweep: 200 configurations"]
    M --> N["admit: reads the revision text.<br/>Does the cited notation exist?"]
    N --> O["Validates remedies with both poles"]
    O --> P["Gate: do we publish the corrections?"]
    P -- Yes --> Q["handoff → locate → compose → publish successor<br/>RETURNS to proposal-deliberation"]
    P -- No --> R["Runs the suite AND verify. They are different questions"]
    Q --> R
    E --> R
    R --> S{"Green suite and clean fidelity?"}
    S -- "Red test" --> T["That is the finding. It stops here"]
    S -- "There are differences" --> U{"Gate: are those changes the operator's?"}
    U -- Yes --> V["The code runs ahead.<br/>The operator is handed the prompt to update the mathematics.<br/>The operator's code is NEVER edited backwards"]
    U -- No --> W["The code drifted. Correct, at most 3 passes"]
    W --> R
    S -- Yes --> X["probe: nextStep ladder"]
    X --> Y{"What is next?"}
    Y -- wiring-first --> Z["Fix the arm-to-module wiring"]
    Z --> X
    Y -- poll-first --> AA["There is a submission in flight: wait, do not duplicate"]
    Y -- search-first --> AB["The search record is missing"]
    Y -- report-first --> AC["The report does not agree: rerun"]
    AC --> X
    Y -- convert --> AD["Convert to a trainable backend"]
    AD --> X
    Y -- benchmark --> AE["Gate: do we run the benchmark?"]
    AE --> AF["Trains both arms and emits a verdict"]
```

---

### 5. `experimental-deliberation` — discuss the experimental design and publish the plan, never the result

**What it is for.** A mathematical paper needs experiments that support its claims,
and that design has a temptation of its own: a model writing "the adapted term beats
the baseline" before anyone has run anything, or inventing a repository URL because
it sounds plausible. This skill is the **second** domain on the same engine as
`proposal-deliberation` — it turns the agent into an experimental-design tutor and
applies the agreed changes through the same deterministic, byte-exact engine. They
share the entire writing scaffold: resolve a locus, patch, preview, acknowledge,
publish. What they do **not** share is what makes a change "sufficient". For
mathematics, deriving it and closing it inside the document is enough — a proof does
not expire. For an experiment, only what a real and current source still says is
enough — a repository moves, a baseline is superseded, a protocol changes. That
difference is the reason this skill exists, and it is why its central stage is called
`validated`, not bare `deliberated`: the one place where the sibling engine has no
equivalent at all.

**What it receives and what it hands on.**

*It receives from three sources, two of them required:*

- **`guidance/data-paper`** (required) — the data paper. It is the **ceiling**: it bounds what
  may be claimed, and a claim the data does not support is not an experiment, it is a wish.
- **`proposals`** (required) — the managed directory of `proposal-deliberation`, read here and
  never written. But the engine only requires that the directory **exist**; the content never
  enters through the engine, because managed revisions are loose `.md` files and the loader
  descends only one level inside each source. The proposal's claims reach the document because
  **the author carries them**, in the idea that is written and in the deliberation that follows.

*It hands to `experimental-implementation`:* the published file
(`experiments/experiments-<slug>-vNN.md`) is, measured, the document 0 that skill reads as its
"declared protocol" — that is what it is called in its own profile (`impl_profile.py`). No engine
operation pushes that file to the other side; `experimental-implementation` fetches it when it
runs.

*It hands to everything else:* the `STATUS` operation, which is where the answer to which
revision is current comes from. Nobody opens the directory by eye.

*It also decides, before any run, the discussion each experiment owes:* the performance
measures (which answers the hypothesis, which is primary), a hypothesis matrix
(hypothesis → metric → test → success criterion → the verdict each outcome yields:
supported, partially supported, not supported, inconclusive), the novelty claim and the
comparison that justifies it, whether a qualitative, interpretability or explainability
analysis applies (or why not), and the type of discussion. They are declarations with no
number in them, and they are what `Results/discussion.json` reports against at the end
of the proof of concept and of the full run.

**What it needs first.** Nothing but Node. The engine is keyless — it calls no model and uses
no `ANTHROPIC_API_KEY` — because the "model" of this deliberation is the agent already in the
conversation.

**The stages it declares.** Read from the `objective` field of its own
`profile.ts`. This domain does **not** state the mathematical sibling's north, and the
proof is structural: it has a stage, `validated`, of which the sibling has no
equivalent at all.

| Stage | What it establishes | Behind the operator when |
|---|---|---|
| `bound` | Which revision is current and which entry of it the change touches | `STATUS` named the latest and the target resolved to an entry |
| `validated` | The protocol, the metric, the baseline, the dataset and the scheme are stated and **came from a search, not a guess** | a URL with no dated tag, a baseline with no repository or no venue year, a `**Dataset:**` line not given or given twice, or a scheme that shows no test, seeds or repetitions stops this stage |
| `deliberated` | The change was discussed, not typed | **the user said so** — nothing here measures it, and nothing can |
| `composed` | The replacement exists written **as the experiment**, not as a description of it | a block exists that carries the experiment and what it must meet |
| `published` | The successor exists with the artifact marker and is the current revision | it is the arrival; it is behind nobody |

**Arrival:** the successor revision published and current, which is the only form in
which the experiments travel.

**`validated` is the stage that justifies this skill existing separately.** A
protocol invented from memory reads the same as one that was searched for; the
difference appears only when someone asks for the source. That is why external
validation runs **before any draft**, not after.

**The flow.**

1. **Start-up.** `STATUS` over `experiments/`, read-only. The directory is never inspected by
   hand.
2. **Branch.** Zero managed revisions → create v1. One already exists → edit.
3. **Create v1.** The engine loads the three sources once, includes them verbatim under
   `## Reference Sources` (a heading of this domain's own; the shared engine wrote
   `## Paper Guide Reference` for any domain until this profile declared its own,
   finding L6), and composes the document from the idea text. **The idea
   needs at least two sentences.** The title comes from the first and the section heading from
   the second; with a single sentence the two compute the same text, `# X` and `## X` come out
   byte-identical, and every later locus query stays ambiguous forever.
   `CREATE_INITIAL_REVISION` refuses this on the spot with `INITIAL_IDEA_SINGLE_SENTENCE`,
   writing nothing — there is no later repair, because the engine cannot write a heading the
   author did not write. And since v1 has no skeleton and fills in nothing, the `**Dataset:**`
   and the `**Validation scheme:**` lines the document requires must already be in the idea or
   in a required source, or v1 is refused as well, by the same canonical-form gate that runs on
   every successor — never a second gate.
4. **Validate** (delegated to the `experimental-validation` agent). It searches the web for the
   area's standard protocol, the accepted metrics, the current baselines with repository, venue
   and year, and the validation scheme the area expects. **The search is bounded to the three
   years before today**, computed from the run's date, never from memory. The bound is on what is
   **searched**, not on what may be cited: a protocol fixed earlier is still the one the area
   uses, as long as the citation says which year fixed it.
5. **Deliberate**, in the conversation, never in the engine. The agent proposes, refutes, and
   demands the baseline a reviewer will ask for.
6. **Locate the change** with `RESOLVE_TARGET`: distinctive words from the heading, without
   punctuation, without the section number.
7. **Preview** with `CREATE_SUCCESSOR`. The engine compiles the full candidate, validates it
   against the canonical form, and returns a single-use token together with what would be lost
   (`preservationDelta`) and which source conflict it detected (`ACHIEVED_RESULT`, see **The
   safeguards**).
8. **The gate.** The agent shows in plain Spanish what disappears and which phrase it read as an
   achieved result. Each one is acknowledged by name.
9. **Publish** (delegated to the `experimental-publish` agent, which starts only after the
   change was accepted). It resends the same operation with the token, `acknowledgedRemovals`
   and `acknowledgedSourceConflicts`. It writes `experiments-<slug>-vNN+1.md` atomically.
10. **Audit.** A receipt with sha256 before and after, and a byte-for-byte reread of every
    revision.

**The modules.**

| File | What it does and why it exists |
|---------|---------------------------|
| `SKILL.md` | The complete contract of this deliberation: a five-stage north, what it delegates and to whom, the external-validation gate, the canonical-form rules. None of this lives in the shared engine. |
| `references/usage.md` | Request/response examples and a worked transcript. Backed by its own drift guard (`tests/experimental-deliberation-usage-doc-drift.test.mjs`): every `../SKILL.md#anchor` link has to resolve to a real heading, and the worked example is extracted from the document and **actually run**, comparing the response against what the engine returns today. |
| `profile.ts` | The domain profile: directory `experiments`, revision label `v` (not `r`), the `ACHIEVED_RESULT` detector, the three sources with their requiredness, and the five-stage objective (`bound` → `validated` → `deliberated` → `composed` → `published`). The engine under `_core/` gained not one line to admit this second domain. |
| `preservation-experimental.ts` | `extractAtoms`/`violations`: the six atoms that may not vanish in silence (table, baseline, success criterion, figure, URL, dataset) and the hard form rules — verification tag, empty cell, baseline with URL and year, dataset/scheme declared exactly once. |
| `reference-experimental.ts` | `declares`/`cites`: an experiment declares `[exp:E1]` (outside the engine, any heading of any level carrying `[exp:<id>]` is an experiment: its SOTA citations, the Experimentos tab and the results discussion read it that way); a claim cites `[tests:E1]` or `(Exp. E1)` in prose. It makes visible, mechanically, both the claim with no experiment and the experiment that supports none. |
| `cli.mjs` | 13 lines. It sets `DELIBERATION_DOMAIN_PROFILE` to this `profile.ts` and delegates the entire rest — arguments, stdin mode, exit codes — to the shared engine's `cli.mjs`. |
| `.claude/agents/experimental-validation.md` | The `validated` stretch: it searches and verifies, never composes. It ends when no finding depends on memory instead of a search from this same run. |
| `.claude/agents/experimental-publish.md` | The terminal stretch: it starts where the operator has already accepted the change and ends with the successor published and current. It has no `Write` or `Edit` — only the engine writes. |
| `_core/deliberation/engine/` (~50 TS files) | The engine shared with `proposal-deliberation`, with no changes to admit this domain. See the full breakdown in the `proposal-deliberation` section; a single file — `revision-lifecycle-store.ts` — still writes the artifact marker as a literal, on purpose, for a Python cross-language guard (see **Known limitations**). |

**The safeguards.**

- **The verification tag is required, and its absence is the violation.** Every external URL
  carries `[pending-verification]` or `[verified: YYYY-MM-DD]` immediately after it. The bytes
  cannot know whether someone searched; that is why silence is what is refused.
- **No number in a report-table cell.** A report table is a promise about a future run; a number
  in it is a result nobody measured. Baselines tables are exempt — they are reference, not
  promise — and they are recognized only because their first header cell reads
  `Baseline`/`Baselines`.
- **The achieved-result detector is a warning, not a hard block.** `ACHIEVED_RESULT` searches for
  `outperform`, `beats`, `state-of-the-art`, etc. It blocks the accept turn, not the preview —
  and acknowledging the conflict in writing is available, for when the document legitimately
  cites somebody else's published result.
- **Dataset and validation scheme, exactly once each.** Zero and two-or-more are refused alike —
  two lines are an ambiguity about what the plan runs, and the engine does not choose for the
  operator.
- **A single-sentence idea does not become v1.** See step 3 of **The flow**.
- **A repository, a URL, a venue or a year is never invented.** What did not come from a search
  in this run is marked `[pending-verification]`; a plausible URL is worse than an absent one,
  because it looks verified.

**Known limitations.** The three below were open and have already been resolved.

*Resolved: the artifact marker is no longer duplicated without cause.* `patch-compiler.ts` and
`draft-materialization.ts` wrote `<!-- proposal-workspace:artifact:v1 -->` as a literal constant
instead of reading it from `DOMAIN.artifact.marker` — the second one, moreover, with no reader
at all: the constant was dead. The first now reads `artifact.marker` like the other engine
sites; the second lost the constant entirely. Only `revision-lifecycle-store.ts:19` still writes
the literal, and on purpose: a Python cross-language guard reads it by regex.

*Resolved: the domain-profile loader no longer accepts entirely empty sections.*
`domain-profile.ts` checked that `REQUIRED` had no top-level `undefined` keys, and rechecked
`artifact.*`/`objective.*` explicitly, but the same lesson did not reach `vocabulary`,
`preservation`, `references` or `sources`, and the check of `stages[].establishes`/
`.behindWhen` only tested `=== undefined` (an empty string went through). Now the eight
`vocabulary` fields, the `preservation`/`references` functions, a `sources` list that is
non-empty and well formed, and non-empty strings in
`objective.arrival`/`.purpose`/`.humanStops`/`stages[].*` are checked just as explicitly, with
the same error code naming the nested field. This skill never suffered from it — it declares
the eight `vocabulary` fields filled in — but the engine already demands it of the next one.

*Resolved (decision taken): the seven self-audit counters that started at zero were retired.*
`runtime-metrics.ts` defined `recordScientificMetric`, with zero production callers and zero
tests — the only occurrence of the symbol was its own definition. The seven counters it fed
travelled unchanged into the `metrics` block that every self-audit returns, indistinguishable
from a real measurement. They were retired (`scientificMetrics`, `recordScientificMetric` and
the type that declared them) instead of inventing call sites for them: deciding WHERE to
instrument each one is a real design question that this fix cannot answer by guessing, and a
wrong placement would still be false signal, only no longer visibly at zero.
`recordLifecycleMetric` (two real call sites, two tests) stands as the pattern to follow if real
producers for these seven are ever designed.

**Diagram.**

```mermaid
flowchart TD
    A["Agent asks experiments/ for STATUS"] --> B{"Does a managed revision exist?"}
    B -- No --> C["Asks the user for the idea"]
    C --> D{"Does the idea have at least two sentences?"}
    D -- No --> E["Refused: INITIAL_IDEA_SINGLE_SENTENCE. Nothing written"]
    E --> C
    D -- Yes --> F["Composes v1 with the 3 sources loaded once"]
    F --> G{"Does it pass the canonical form?<br/>dataset x1, scheme x1, no numbers in cells"}
    G -- No --> H["Refused: INITIAL_REVISION_CANONICAL_FORM_VIOLATION"]
    H --> C
    G -- Yes --> I["Writes experiments-slug-v01.md"]
    B -- Yes --> J["Delegated: experimental-validation<br/>searches protocol, metrics, baselines<br/>window: 3 years before today"]
    J --> K["Deliberation in the conversation.<br/>The engine takes no part"]
    K --> L["RESOLVE_TARGET: locate the locus"]
    L --> M["CREATE_SUCCESSOR: preview"]
    M --> N{"Is any atom lost, or<br/>is ACHIEVED_RESULT detected?"}
    N -- Yes --> O["The agent shows what is lost<br/>and which phrase it reads as an achieved result"]
    O --> P{"Does the user confirm each one?"}
    P -- No --> Q["Nothing is published"]
    N -- No --> R["Delegated: experimental-publish"]
    P -- Yes --> R
    R --> S["Resends with acceptSuccessor + token +<br/>acknowledgedRemovals/SourceConflicts"]
    S --> T["Writes experiments-slug-vN+1.md"]
    T --> U["Receipt + byte-for-byte audit"]
    I --> V["experimental-implementation reads this revision<br/>as its document 0"]
    U --> V
```

---

### 6. `experimental-implementation` — the second host, two documents, one engine left untouched

**What it is for.** A published experiments protocol (`experiments/experiments-<slug>-vNN.md`)
is also a document. This skill turns it into a Python repository that runs, and
proves —does not assert— that this code does what the protocol says and that its complete
runs leave a record that agrees with what the protocol declares. Up to that point it would be
a clone of `proposal-implementation`. What distinguishes it is that it **verifies two declared
documents, each under its own claim vocabulary**: `documents[0]` is
`experiments/`, with keys `experiments`/`remedy_experiments`; `documents[1]` is
`proposals/` —the mathematics that protocol answers— with keys `equations`/
`remedy_equations`, the same nomenclature the sibling already uses. `impl_profile.py`
itself writes it in its comment: document 1 declares its complete overlay
(`claim_key`, `locus_key`, `remedy_locus_key`, `notation_keys`,
`citation_pattern`) **never inheriting** document 0's `experiments` values.

**What it receives and what it hands on.** It receives a protocol published under
`experiments/` and, through it, the mathematical proposal that protocol cites. On
`remote-execution` the seam is identical to the sibling's: read only, two modules by
path —the ledger and the entry gate— never the adapter. And toward `experimental-deliberation`
it hands local findings over by `handoff`, never publishing itself: the correction returns to
the document through the same gate as any other change.

**After the runs.** The full run closes with one checked `Results/discussion.json` per
product: `python skills/_core/results/discussion_cli.py scaffold|check|status --product
implementations/<repo>/<Name>`. `scaffold` copies each experiment's declared hypothesis
and success criterion and leaves every verdict `pending`; the author fills it from the
results on disk (never a number without a source, each verdict from its declared criterion
and its significance row) and runs `check` until it reads `complete`. At the full stage
every decided hypothesis cites a `significance:<comparison>`. Qualitative figures live
under `Results/qualitative/`, and significance rows may carry `hypothesis` and
`experiment` keys. The dashboard gates sub-phase 5.12 (full experiments) on a complete discussion.

**Then the novelty gate.** The discussions are what the dashboard's *Novedad &
Hallazgos* tab and `smith novelty status` read to judge whether the evidence
supports the proposal's novelty: the hypotheses with their verdicts and tests, the
novelty claims contrasted with `sota-pool/candidates.json`, and a reviewer-defense
checklist (leakage-free partitioning, significance tests, empirical support, SOTA
contrast). The operator records the decision with the tab's buttons or with
`smith novelty {approve,iterate,reset}`; `G-NOVELTY` reads `PASS` once the novelty
is approved. An *iterate* decision names the stage the work returns to
(`experiments`, `proposal` or `plausibility`). The gate records the decision and
does not itself lock a later phase; see [cli.md](cli.md#smith-novelty-statusapproveiteratereset).

**What it needs first.** A published experiments protocol, and a target repository
under `implementations/` that is already a git repository. No virtual environment of the
forge's own: the `.venv` is always the target's.

**The stages it declares.** Read from `OBJECTIVE_FLOW`, with the same property
as `proposal-implementation`'s north: independent of what is on
disk, so that a session that hit an error can locate itself and rejoin.

| Stage | What it establishes | Behind the operator when |
|---|---|---|
| `standing` | A repository set up the way this skill expects, with an interpreter of its own and **the protocol's declared steps laid out as runnable commands** | `structure` reports no scaffold gaps and the protocol the run answers to is named and readable |
| `binding` | The code that runs says what the bound experiments revision says, with every declared step traced to a runnable command | `fidelity` is clean against that revision and the target's own suite is green under its own interpreter |
| `instrumentation` | **Every measurement the protocol declares has a place to land** — a metric, a record, a check that can fail | every declared measurement resolves to something that can be run and read back |
| `rehearsal` | The declared flow runs end to end at a small scale, and the record it leaves agrees with the document a person reads | the rehearsal is complete and its own report is `ok` |
| `full-scale` | Every step routed to where it was decided to run, and executed there at the scale the protocol declares | this is the arrival; it is behind nobody |

**Arrival:** complete runs at the scale the protocol declares, with a
record **checkable against the experiments revision**. Not a green
verification, not a passing rehearsal.

**Four stops are a person's, and none is a defect to repair:**
authorizing that code be written, approving the map from declared steps to runnable
commands, publishing the commit a worker would clone, and authorizing a
launch — which is hours of somebody's quota.

**The flow.** This skill **is** almost entirely the shared engine under
`_core/implementation/engine/` —some 21,000 lines across 12 files, the same base that
holds `proposal-implementation`— and what it adds is small and its own: a
domain profile (`impl_profile.py`), a byte-for-byte copy of the sibling's
launcher (`scripts/implementation_cli.py`), this `SKILL.md`, two agents and its
own sealed corpus under `tests/`. No line of the engine changed to admit this
second host.

It routes the same way as the sibling: by **existence**, not by fidelity. If `src/` has no
implementation, Flow A; if it already has one, Flow B, which now measures drift against **both**
documents before deciding anything.

*Flow A — first pass.* This skill ships no scaffold kit (its `assets/kit/` holds
only the figure helper `ps_figures.py`): `materialize --stage scaffold` is unavailable, so the target's scaffold is written by hand. The rest
follows the sibling's shape: clone, `env`, ask for the name, authorization gate,
present the object-to-module map **for both documents** —which module implements which
experiment section and which module implements which equation of the proposal that
experiment answers— write code with the corresponding provenance claim key
(`experiments`, `equations`, or both), and hand off to its own two agents when the time comes.

*Flow B — every later pass.* It reads `src/` and takes the newest revision of **each**
declared document separately —never a single name assumed for both—. It runs the
target's suite and then `verify`. A difference in fidelity **in either of the
two documents** opens the sibling's same gate ("did the user make this change?"), without
waiting for the other document to disagree as well. With both clean, `agree` —available
only because this skill always declares more than one document— names every cross-citation
one document makes and the other does not recognize, in both directions, and never issues a
verdict on which side should change. Only with `agree` free of pending discrepancies,
`handoff` sizes the open findings toward `experimental-deliberation`.

**The modules.**

| File | What it does and why it exists |
|---------|---------------------------|
| `impl_profile.py` | The entire domain profile: two documents, each with its own vocabulary overlay. Every path is derived from the location of **this** file, never from the engine's —so the same shape the sibling uses resolves to this profile without a single domain-specific line. |
| `scripts/implementation_cli.py` | The launcher, byte-for-byte identical to the sibling's. It implements no command: it sets `IMPLEMENTATION_DOMAIN_PROFILE` to this profile before handing control to the shared engine, and before that it refuses (`IMPLEMENTATION_DOMAIN_PROFILE_SIBLING`, exit 2) if the environment already carries another skill's profile. Every remaining argument, subcommand and exit code is the engine's. |
| `SKILL.md` | This skill's doctrine: the two documents, their vocabulary, its own flows A and B, and what is unavailable (`materialize --stage scaffold`) and why. |
| `tests/test_experimental_implementation.py`, `tests/test_experimental_implementation_mutation.py` | The skill's own sealed corpus, outside this folder (it lives in the repository's `tests/`), which anchors the two-document behavior against the shared engine. |

**The commands.** Twenty-one, measured with `implementation_cli.py -h`: `walk`, `env`,
`name`, `plan`, `apply`, `admit`, `handoff`, `compose`, `probe`, `verify`, `position`,
`discuss`, `propose`, `gate`, `offer`, `close`, `step`, `settle`, `defect`, `materialize`,
`agree`. The sibling serves exactly the same twenty and this skill adds the twenty-first,
`agree`, enabled only when the profile declares more than one document —which
this skill always does and the sibling never does.

**The safeguards.**

- **It never runs the target code** to inspect it. Everything is read with `ast`,
  exactly as in the sibling —it is a property of the engine, not of this profile.
- **Non-negotiable isolation.** Every run works inside `implementations/<repo>/`
  and uses that repository's `.venv`, never the forge's or the system's.
- **`Data/` is demandable per product, not per root.** If the experiments revision
  declares a `**Dataset:**`, `verify` demands `{Name}/Data` exactly as it already demands
  `Notebooks/`, `Results/` and `Models/` —but bound to the method (`--name`), never to the
  whole repository, because the same clone may host another method without that data.
- **A finding without a validated remedy is not reported.** Structural, shared with the
  engine: the audit stays `incomplete` while anything remains unmeasured.
- **`agree` never issues a verdict.** It names the two directions of discrepancy and
  leaves the decision of which side to correct to the conversation, never to the machine.

**Known limitations.**

*The two-document vocabulary does not reach four consumers of the shared engine —
`cmd_admit`, `finding_impact`, `cmd_handoff` and `verify`'s audit rows.* These
four read a finding under document 0's keys regardless of which document it
named: a finding from `documents[1]` citing `equations: ['99']` was looked up under
`experiments`, found nothing, and an absence read as "no objection" —admitting
false findings and rejecting legitimate ones with invented reasons. **It is already
fixed**, in three commits dated the same day as this section: `e88afec` extracted the
correct reader (`finding_locus_scopes`/`finding_named_source`) that already existed in
`remedy_compatibility` and made `cmd_admit` call it; `5e8d277` did the same for
`finding_impact`, with a nuance the first attempt lacked —reading the document's own key
**when the finding declares it**, and `remedy_loci` in the general case—; and the
same pair of readers now feeds `cmd_handoff` and `verify`'s audit rows.
It is documented here as the current mechanism, not as history.

*`walk` no longer promises a `rehearse` act that nothing executed.* Its roster included
`rehearse` among the acts it "performs", but dispatch had only two command forms
—one for local steps, another for generating job folders— and the second never
passed `--regenerate`, so in the only state `rehearse` exists for
(the folder is already created and is not ready to run) the command refused itself.
**Fixed** in `7fdec85`: the act moved from "what `walk` performs" to "what `walk`
stops to ask for", and the `experiments-walk` agent already describes it that way —"generate
the job folders a remote step needs and stop at the rehearsal, which no act
here performs and the doctrine leaves to a person". The rehearsal is done by hand, as
the doctrine always prescribed; what changed is that the tool no longer promises to
automate it.

*`-h` no longer introduces itself with the sibling's name.* The engine reads its own module
docstring to build the `argparse` help, and that docstring was written for
`proposal-implementation` —so this skill's front end introduced itself with the wrong
name and described 4 of its 21 subcommands. **Fixed** in `8e92d40`: the name
now comes from the root of the loaded profile (`kit.root`), so a future third host
receives its own name the day it is written, with nothing to update by hand; and the command
list was retired rather than corrected, because a hand-made copy of a roster that
`argparse` already builds on its own can only be right by accident.

*`admit` can still admit a finding whose cited notation does not appear in the
document it names, if that notation belongs to another valid document.* Measured: the
engine shares with `proposal-implementation` the check that the cited notation
exists in the text, but that check does not distinguish the correct document from the
incorrect one except by the keys already fixed above; a well-formed finding that cites
the real notation of a document other than the one it names still has no dedicated
cross-check beyond the ones that already exercise the fixed path. **How it is
fixed:** a test that pins down, with two real and distinct documents, that a citation valid in
one and absent in the other is rejected by naming which one.

*The "sealed corpus untouched" safeguard compares against git's index, not against what is
written on disk.* As in the sibling, the tests that protect `tests/seal/` run
`git diff --exit-code`, so a file planted and never added to the index, or an
edit already staged, passes unmarked. Since this host shares the same engine
and the same test pattern, it inherits the same window. **How it is fixed:** change the
check to `git status --porcelain` (or `git diff HEAD` plus an untracked
check), exactly as is noted for the sibling.

*Resolved: the foreign-interpreter guard can now be turned red.*
`require_non_forge_interpreter` —the doctrine both `SKILL.md` files call "Non-negotiable
isolation"— had a single production call site and no test capable of failing: its
condition could be retargeted, leaving the `raise` intact in the source code so the
roster sweeps would not notice, and it silently accepted a forge `sys.prefix` with
every suite green. There is now a test that mutates exactly that and turns red.

*The reference-rewriting module can become a no-op and no suite notices.*
`scan_reference_updates`, `scan_stale_references` and the reference pattern
can be emptied simultaneously without any of the suites that exercise this host
turning red. Under that mutation, `apply` would stop rewriting references after a
rename and a migrated repository would silently keep broken imports, and
`verify`'s `structure.staleReferences` would stay permanently empty. Since the module
lives in the shared engine, this host inherits the same blind window as the sibling.
**How it is fixed:** a test that mutates each of the three pieces separately and
verifies that some suite breaks.

*Resolved: that refusal can now fire, and what it fixed was worse than publishing it
in excess.* `NAME_NOT_ALPHANUMERIC` sat behind a pattern that only emitted already
alphanumeric tokens, so it could not be reached. The damage was not the decorative
refusal: the characters no pattern captured **fell silently**, and the name came out
mutilated — `Ñandú` became `And`, `münchen` became `M-Nchen`, `test@here` became
`Testhere`. It was made reachable instead of being retired, because losing letters without
warning is worse than rejecting the name. With a detail that without it fixed nothing: `str.isalnum()`
is Unicode-aware and accepted `é`, so the check needed `isascii()` as well.

**Diagram.**

```mermaid
flowchart TD
    A["User invokes the skill on an experiments protocol"] --> B{"Does src/ already have an implementation?"}
    B -- No --> C["FLOW A"]
    B -- Yes --> D["FLOW B"]

    C --> C1["Clone under implementations/, env with the target interpreter"]
    C1 --> C2["[GATE] Confirm name"]
    C2 --> C3["[GATE] Authorization to implement"]
    C3 --> C4["Object→module map for BOTH documents:<br/>experiment sections and equations of the proposal"]
    C4 --> C5["Write modules with their own __provenance__<br/>(experiments, equations, or both)"]
    C5 --> C6["Delegates to experiments-build up to instrumentation"]
    C6 --> C7["Delegates to experiments-walk up to the launch"]

    D --> D1["Read the newest revision of EACH document separately"]
    D1 --> D2["Run the target's suite, then verify"]
    D2 --> D3{"Is fidelity clean in BOTH documents?"}
    D3 -- No, in either --> D4["[GATE] Did the user make this change?"]
    D4 -- Yes --> D5["The code runs ahead; the mathematics or the protocol is updated"]
    D4 -- No --> D6["Correct and revalidate"]
    D6 --> D2
    D3 -- Yes --> D7["agree: names unrecognized cross-citations, in both directions"]
    D7 --> D8{"Unrecognized discrepancies?"}
    D8 -- Yes --> D9["Resolve in conversation with --acknowledge"]
    D9 --> D7
    D8 -- No --> D10["handoff: sizes open findings"]
    D10 --> D11["settleInline via compose, or schedule for experimental-deliberation"]

    C7 --> E["remote-execution: probe says what is next"]
    D11 --> E
```

---

### 7. `kaggle-accounts` — the gatekeeper of the credentials

**What it is for.** Kaggle tokens expire and rotate without warning: an account that
worked yesterday can fail today in the middle of a run. This skill answers the one
question the machine can truly verify —**does this credential still
authenticate?**— and keeps a small store, ignored by git, with the ones that pass.

**What it receives and what it hands on.** It receives files the user leaves in
`kaggle-inbox/`: a `kaggle.json`, or a `.txt`/`.md` with one credential per line. It
hands `remote-execution` two things, and only two:

- **Worker identity**, through its `list` command, which returns **nothing but
  usernames**. The output dictionary is rebuilt from scratch with only that field, so
  a key cannot reach it even by accident.
- **A path to a token file**, never the value. Its handoff command writes the
  token as a loose file with `0600` permissions in a `0700` directory and prints **the
  path**.

On the other side, `remote-execution` never opens that store: it runs these two commands
as child processes and reads their output. It is a one-directional seam with a single
shape.

**What it needs first.** Python 3.10+ and a network connection. **Nothing else**: there is
no virtual environment, no `pip install kaggle`. Everything is done with the standard
library and a raw HTTPS call.

**The stages it declares.** Read from `OBJECTIVE_FLOW`, held equal to `SKILL.md` by a
test. `list` answers *where am I*; this answers *what is this for*, which no listing
implies: an account is in the store because somebody put it there, not because it works.

| Stage | What it establishes | Behind the operator when |
|---|---|---|
| `taken-in` | What the user handed over is in the store, **one row at a time**, so a bad row never costs the ones around it | the inbox gave up everything it held and was consumed, or it stayed because rows are still in it |
| `proven` | Each stored account was asked of the service, under whichever of the two token schemes it actually uses | every account carries a verdict **from this run** |
| `decided` | What happens to the ones that stopped working — which is the user's decision and never a side effect of asking | this is the arrival; it is behind nobody |

**Arrival:** every account with a **current** verdict, and the ones that fail
answered, not merely reported. A verdict expires: tokens are rotated and
expire, so *"it authenticated once"* is not arrival either. A session that runs
`validate`, sees a failure reported and stops, **has not arrived**.

**Two stops are a person's:** consenting to validate at all, because it writes — it
stores credentials and consumes the inbox — and deciding what happens to an
account that stopped working. A dead credential is reported and **is never deleted
on its own**, on purpose: deleting it is the user's other option, not a consequence of
asking.

**The flow.** When activated it runs `list` silently to learn what is stored, and
then asks **a single question**: validate or remove. The remove option appears only
if there is something to remove.

*Validate:*

1. It loads the store. If it is corrupt it **fails closed** and writes nothing — it never
   treats it as "empty", because that would let a later write overwrite
   credentials that are still good.
2. It re-checks **every stored account** against the real API. Each one gives its own
   pass or fail line.
3. It decides where the new ones come from: by default, whatever is in `kaggle-inbox/`.
4. It parses each file. A `kaggle.json` yields one credential; a `.txt` or `.md` yields one per
   line, and a bad line is flagged without ruining the others.
5. It validates each one: basic authentication first and, **only if a 401 comes back**, it
   retries as a bearer token. A network timeout retries nothing: a network failure is not
   evidence about the credential.
6. The one that passes is stored or has its key replaced; the one that fails is reported by
   line number.
7. It writes the store atomically, and only if the file is effectively
   ignored by git.
8. An inbox file is deleted **only if it went in whole**. If any row was left out, the
   file is kept and tells the user how many.
9. An account that stopped authenticating is **reported, not deleted**. Deleting is a
   separate decision of the user's.

*Remove:* the real accounts are listed, the user chooses from a list —never typing a name
by hand— and if any of the chosen ones does not exist **the entire batch is refused**. A
partial deletion caused by a typo is worse than deleting nothing.

**The modules.**

| File | What it does and why it exists |
|---------|---------------------------|
| `SKILL.md` | The behavior contract: when to ask, what never to read, how to report. Without this, the agent would have no reason to ask before writing. |
| `scripts/accounts_cli.py` | The entire implementation, with no external dependencies. Subcommands: `list`, `discover`, `validate`, `remove` and `materialize`. The first four are for a person; **`materialize` is for code**: it writes a worker's stored credential to a plain-text file and returns **where**, never **what**. That is the contract that lets `remote-execution` use a token without any skill reading or printing it. `validate --account <username> [--json]` (repeatable) re-checks only that stored account, takes in nothing and writes nothing: it is the read-only probe `remote-execution`'s `preflight` runs per Kaggle worker. `--json` without `--account` is refused `JSON_NEEDS_ACCOUNT` (exit 2) before anything is read. |
| `store/accounts.json` | The store. Permissions `0600`, atomic writes. |
| `store/.gitignore` | Ignores **all** the contents of `store/` by rule, not by name — so it also covers the temporary file of an atomic write and any future file. It is committed so that the rule exists *before* the first credential is written. |
| `store/workers/<username>/token` | Created only on the first handoff. It contains only the token, with no JSON wrapper: it is the shape the Kaggle client expects. |

**The safeguards.**

- **The credential never crosses as a value.** `list` returns only usernames; the handoff
  returns only a path.
- **There is no flag for passing the key.** A secret as an argument would remain in the
  process list and in the shell history. The interactive input uses hidden input and
  **refuses if there is no real terminal** — which is exactly how it detects an agent
  trying to do it on the user's behalf.
- **It does not write if git does not ignore it.** It verifies the ignore rule *before*
  creating any directory, so a refusal leaves not even the scaffold.
- **Atomic writes always**, with permissions set before the first byte.
- **It never reads the store to answer "which accounts exist".** For that there is `list`.

**Known limitations.**

*The auditor looks at it, but only from one side.* Validation touches the real API, so what
it reports is evidence and not inference, and the weak point of the chain is on the other
side of the seam, in `remote-execution`'s adapter (see its section). This skill already has
its `accepted-operations` recipe in `skill-audit`, which derives its five operations from
the CLI's own refusal. What it does not yet have is the other half: its `SKILL.md` declares
that set in prose and not in a closed table, so the auditor answers
`comparison: not-run` — it derives what the code accepts and cannot compare it against what
the document promises. **How it is fixed:** a closed table in `SKILL.md`, like the one
`remote-execution` already has.

**Diagram.**

```mermaid
flowchart TD
    A["User invokes the skill"] --> B["list silently"]
    B --> C{"Is the store empty?"}
    C -- Yes --> D["Question: validate only"]
    C -- No --> E["Question: validate or remove"]
    D --> F["validate"]
    E -- validate --> F
    E -- remove --> G["List of accounts to choose from"]
    G --> H{"Do all the chosen ones exist?"}
    H -- No --> I["Refuses the entire batch"]
    H -- Yes --> J["Rewrites the store and reports"]
    F --> K["Re-checks every stored account"]
    K --> L["Reads kaggle-inbox/"]
    L --> M["Parses each credential"]
    M --> N["Basic authentication against the API"]
    N --> O{"Did it return 401?"}
    O -- Yes --> P["Retries as bearer"]
    O -- "No, another failure" --> Q{"Does it pass?"}
    P --> Q
    Q -- No --> R["Reports by line number. Does not store"]
    Q -- Yes --> S{"Does git ignore the store?"}
    S -- No --> T["Refuses to write"]
    S -- Yes --> U["Atomic write 0600"]
    U --> V{"Did the inbox file go in whole?"}
    V -- Yes --> W["Deletes the inbox file"]
    V -- No --> X["Keeps it and says how many were missing"]
    W --> Y["Final report to the user"]
    X --> Y
    R --> Y
    U --> Z["remote-execution asks for a worker:<br/>receives username and path, never the value"]
```

---

### 8. `remote-execution` — the record of what was sent out

**What it is for.** Sending a training run to a remote machine is done today by copying
a command, running it by hand and **remembering** whether it went out, whether it came
back, and whether what came back still corresponds to the code that produced it. This
skill replaces that human memory with a durable, append-only record: what was sent, what
came back, whether that result is still reliable against the current code, and how many
jobs a worker can accept at once.

**What it receives and what it hands on.**

*It receives from `kaggle-accounts`:* the identity of the workers and the path to the
credential, through the two seams described in that section. The value of the token
lives in the store of `kaggle-accounts`; the handoff writes it as a loose file; this
skill reads **only the path** from that child process's output; that path travels inside
a frozen handle; and its only destination is an environment variable in the child
process that runs the service client. **The value of the secret never enters the memory
of this skill or of the agent.**

*It receives from `proposal-implementation`:* the job folder, which lives under
`<destination>/tools/<service>/<job>/` inside the implementation repository.

*It hands to `proposal-implementation`:* the record. That skill folds it read-only,
reusing **this same** fold code instead of reimplementing it — two definitions of "this
result is no longer current" would be one silently derived from the other. That fold
yields its `poll-first` rung.

**What it needs first.** Python 3.10+, the standard library, no virtual environment. To
talk to a real service, a registered adapter and a credential are required.

**The flow, by stages.** This section did not have one either. Read from
`OBJECTIVE_FLOW`, independent of any ledger, job folder or result on disk:
`status` answers *where am I* by folding what happened, this answers *what is this
for*. The fourteen refusal paths of this CLI carry it, and that required creating
the single place through which all of them reach a reader.

| Stage | What it establishes | Behind the operator when |
|---|---|---|
| `reachable` | A job folder **pinned to a commit the declared remote can actually serve**, which is what a worker clones | `generate-job` wrote the folder — it proves the pin against the remote **before writing a byte**, so a folder that exists is a pin that was published |
| `wire` | That this worker, at this pin, carries current — paid in minutes rather than in the hours a campaign costs | `readiness` says ready, from a verdict **derived from a rehearsal's evidence**, never asserted |
| `authorized` | A launch bound to this commit, this entrypoint and this unit list, with a token minted for it and consumed once | a `gate` record matches; a bound fact that moved makes it stale, which is not the same as time passing |
| `sent` | The submission is out and the ledger knows it, so no second one answers a question already being answered | the ledger holds it with a terminal state |
| `returned` | The result is on disk, current, and not quarantined | this is the arrival; it is behind nobody |

**Arrival:** the result on disk and verified as the current one — the only thing
anybody can read a number out of. **Not** the accepted submission: a submission
the service took is a receipt, not a result.

**`reconcile` is not a stage and never advances one.** It is the way back when
the ledger and the service stop agreeing —`drift`, or a line that could not be
read— and it returns to `sent`.

**Two stops are a person's:** **publishing the commit** a worker would clone,
without which `generate-job` refuses and names it precisely, and **authorizing
the launch**, which is hours of somebody's quota.

**The commands.**

| Command | What it does | When it is used |
|---------|----------|---------------|
| `generate-job` | Builds the job folder: run configuration, executor notebook and the service metadata file. It is built in a partial directory and renamed atomically when it finishes — **a half-written folder cannot exist**. `--dataset <slug>` (repeatable) declares a workspace dataset from `datasets/registry.json` as the job's input, with the official preparation's sha256 values recorded as `datasetChecks`; it uploads nothing (see *Job inputs* below). | Once, before the first submission. |
| `generate-jobs` | Generates every remote step's job folder in one call from the product's declared `__steps__`, each byte-identical to what `generate-job` writes with the equivalent flags, and prints one row per job plus the single `preflight` command to run next. One refused job never stops the others. | When a product declares several remote steps. |
| `preflight` | Checks generated jobs **locally**, before their first remote rehearsal: one `pass`/`warn`/`fail` row per check, with its evidence and its fix, including a local rehearsal of the smoke and, for a chain, a deadline rehearsal. Exits non-zero on any `fail`; it **never submits**. | Before the operator is asked to authorize the first rehearsal, and again after any re-pin. |
| `submit` | The complete submission path, in fixed order: path guard → resolve the product → fresh digest of the source → capacity clamp → real submission → **and only then** record it in the ledger. Recording last means that something which never went out is never recorded. `--smoke` marks the run as a rehearsal and sends it to the rehearsal record. With `--unit` (a campaign) it sends **one submission per granted slot** —a Kaggle account granted two slots runs two jobs side by side, each with its share of the units, its own id and its own ledger line— and it refuses `CAMPAIGN_WORKERS_NOT_READY`, naming them, unless every worker given units has its own passing rehearsal at the current pin. When units outnumber the granted slots, each slot's share is a **queue** its one job runs in order (see *Slot queues* below). | Every time work is submitted. |
| `status` | Folds the record and shows the state per entrypoint: pending, returned, errored, quarantined, in flight for too long. **It accepts no adapter**: it is structurally incapable of resolving anything, it only reports. | When the current position has to be known. |
| `remaining` | Reports which declared units still have no complete result —`complete`, `inFlight` and `remaining`, in the declared order— from the record alone: each campaign submission records its own share of units, and each is paired with the event that settled it. With `--unit-field`, the per-unit records inside a kept partial result count too. A unit whose returned result is no longer on disk is `unknown`: it stays in `remaining`, and `refetch` names, per submission, the exact `fetch` command that brings it back before anything is resent. Its list goes to `distribute` and `submit` unchanged. **It accepts no adapter.** | After a campaign ends, before sending anything again. |
| `poll` | Asks about one submission and **re-validates** that the returned state is inside the seam's five-value vocabulary. A defence against an adapter that misbehaves. | While waiting. |
| `fetch` | Brings the result back. It evaluates currency **before** writing anything; if the result no longer corresponds to the current code, it is redirected to quarantine. It materializes in a partial directory, verifies that it is complete, renames, and only then records the return. A result that comes back incomplete is **never recorded as returned**: its bytes are kept under `.remote-execution/partial/<id>/<stamp>/`, and when the run is over without finishing (failed, timed out, or a reclaimed session) it is recorded `errored` naming that kept path. A run still going records nothing, and no partial directory is left to block the next fetch. | When the run has finished. |
| `reconcile` | Compares what the service says it has against what the record believes, in both directions. It reports orphans; it never adopts them or cancels them on its own. | When something does not add up. A human always runs it. |
| `smoke record` | Records a rehearsal's verdict, and that verdict comes from **the evidence of the artifact brought back**, not from somebody saying that it worked. | After the rehearsal is brought back. |
| `readiness` | Reports —it never submits— whether a job is ready for its full run. It binds that worker's own last rehearsal to three things: that it passed, the same commit, the same worker — a rehearsal on another account never revokes it. **It reads no clock**: a rehearsal expires because the commit or the worker changed, never because time passed. | Before spending a large run. |
| `prune-caches` | Lists, or with `--apply` removes, the dataset caches, bytecode, virtual environments and VCS metadata an older fetch brought back under `<product>/.remote-execution/**/clone/`; results, models, logs, notebooks and rehearsal evidence stay. `fetch` itself skips every file under a `.cache`, `__pycache__`, `.venv` or `.git` directory of `clone/`. | Once, to reclaim the disk an older fetch used. |

**The record and its fold.** The record is a file of one JSON line per event,
append-only. It is written with a raw descriptor in append mode, checking that the
number of bytes written is the expected one, with a cap per event. Nothing is stored as
"mutable current state": the state is **derived** by re-reading the log in two passes —
the first resolves which is the latest submission of each entrypoint, the second decides
whether each returned result is still current. Two passes are needed because **a result
that was current when it arrived stops being current the instant a later resubmission
lands**.

**The capacity clamp.** The packer reads the cap directly from the adapter —it never
receives it as a parameter and never has it written by hand—, starts from what is
pending according to the record, and refines it by asking the service what it has
active. The count is `granted = max(0, min(requested, cap) - in_flight)`, and it is
reported as four different numbers so that nobody confuses "asks for five and receives
two because the cap is two" with "asks for exactly two".

**The modules.**

| File | What it does and why it exists |
|---------|---------------------------|
| `scripts/adapter.py` | The seam: an abstract class with exactly six abstract operations, the frozen shapes that cross it, and a name-to-class registry. Because of this, everything above is blind to which service is below. A new backend enters without touching anything else. Optional capabilities are **not** operations: the class attributes `CODE_BUNDLE_MAX_BYTES`, `INPUT_DATASETS_ROOT`, `INPUT_DATASETS_HOST`, `CARRY_UPLOAD` and `PROVIDED_REQUIREMENTS`, the methods `session_limit_seconds` and `carry_source`, and the three hooks `preflight` asks for when an adapter answers them — `interpreter_check`, `account_check` and `accelerator_request`. |
| `scripts/ledger.py` | The record: the reliable write path and the fold that derives state, including currency. It is the module `proposal-implementation` imports. |
| `scripts/packer.py` | The capacity clamp. The only place that combines what the repository knows with what the service knows. |
| `scripts/remote_cli.py` | The front door. Also the path guard, which resolves symbolic links **before** checking containment and admits exactly two path shapes. |
| `scripts/credentials.py` | The only producer of a credential handle. It imports nothing but `subprocess`, `json`, `pathlib` and the seam: **it structurally cannot read a secret**. |
| `scripts/jobfolder.py` | Generates and reads the job folder, and computes the only staleness condition: that the source has moved beyond the pinned commit, inside the declared paths. |
| `scripts/shard_io.py` | A single evidence-completeness predicate, shared by the rehearsal record and by the later merge step. One definition, zero drift. |
| `scripts/adapters/kaggle.py`, `colab.py` | The service adapters authorized to name a backend. They invoke the corresponding official CLI (`kaggle` or `google-colab-cli`); they never import private packages or read secrets directly. |
| `assets/runner_bootstrap.py` | Cell 0 of every generated notebook: it validates the configuration, clones the pinned commit, puts `src/` on the path and imports the declared modules, verifying that they resolve **inside the clone**. It runs on the remote machine, before any of the user's code. |
| `assets/runner_invoke.py` | Cell 1: it chooses the normal block or the rehearsal one and calls the declared entrypoint. |
| `distribute` | Spreads the declared units across the available workers and returns the distribution, with each worker's per-slot shares (and, when units outnumber the slots, each slot's `queues` and their `sessionFit`), the units already returned complete under `done` and those still running under `inFlight` (neither placed again), and the `consentToken` that launch needs, **without submitting anything**. It is the answer to "how many pieces does this go into and who runs each one?", kept separate from `submit` on purpose: deciding the distribution and spending quota are two different acts. |

**What it writes to disk.**

```
<destination>/<Product>/.remote-execution/
├── ledger.jsonl              the main record
├── smoke.jsonl               the rehearsals: a physically separate file
├── partial/<id>/<stamp>/     incomplete results, kept and never merged
└── quarantine/<id>/          results that arrived no longer current
<destination>/tools/<service>/<job>/
├── run-config.json           what is run, with which arguments, at which commit
├── runner.ipynb              the notebook that clones the pinned commit and executes
└── <service metadata>
```

Rehearsals go to a separate file and not to a fourth kind of event in the main
record, and the reason is concrete: a rehearsal submission would become the "latest
submission" of the entrypoint and **would silently mask a real run that is still
pending**.

**The safeguards.**

- **Append-only.** A submission is a fact once it happened; a resubmission adds a new
  line and never deletes the one it supersedes.
- **It fails closed.** A child process that exits with an error or times out is a
  refusal, never an invented state.
- **Quarantine cannot be forgotten.** A result out of currency is written structurally
  outside the only tree the result reader walks: there is no filter somebody could
  forget to apply.
- **Readiness is proven, not declared.** A rehearsal's verdict comes from the evidence
  brought back, and no clock is involved anywhere.
- **Only the adapters name a service.** `scripts/adapters/kaggle.py` and
  `scripts/adapters/colab.py` are the only authorized places; there are guards at
  source-code level that verify that the rest of the skill is blind to the backend.

**Sessions, checkpoints and resume.** Every service stops a session after a
continuous run time it publishes (Kaggle: 12 h for a GPU session; Colab Pro:
24 h, with idle reclaim possibly earlier), and each adapter declares that
limit (`session_limit_seconds`). The rule for agents: **every unit fits one
session with margin, or checkpoints and resumes**; long units are split (for
example by fold) or checkpointed. For a job folder, the runner exports
`FORGE_SESSION_DEADLINE` (session start + limit − max(10 %, 30 min), in epoch
seconds): the target checks it before each unit or trial, and when the next
one may not finish, writes its checkpoint and a `partial.json` naming the units
it did not finish (`{"remaining": [...]}`; without that list, none counts as
finished) and exits 0. `remaining` keeps those units, and every unit of a
quarantined result, in its list.
Fetch promptly —a Colab session keeps its file manifest current during the
run, so each fetch saves a snapshot— and resubmit only the units `remaining`
names. The full rule, naming no service, is the skill's "The session-chain
rule".

**Continuations carry their checkpoints.** A job declares what a continuation
needs with `generate-job --carry-path <path>` (repeatable, relative to the
product folder). A campaign `submit` then places each unit left to be
continued on the worker that produced its earlier output —a unit whose
worker is not in the pool refuses `CARRY_WORKER_MISMATCH`, and `--no-carry`
starts it fresh (`carry: fresh`)— and hands the job one carry row per earlier submission:

- **Kaggle mounts** the earlier kernel's output as a kernel input
  (`carry: attached`).
- **Colab uploads** it. A backend that cannot mount an earlier output but can
  put files into the session it starts declares `CARRY_UPLOAD`; the Colab
  adapter uploads the declared carry paths from the directory `fetch` left
  into `<root>/<session>.carry/<k>/` before the launch (`carry: uploaded`).
  The ledger records only `submissionId` and `ref`, never the local path.
- A backend that can do neither reports `carry: unsupported`.

Before the entrypoint starts, the runner restores each declared path in both
layouts it can sit in (`clone/<product>/<path>` and `<path>`), never follows a
symbolic link in the mount, and exports `FORGE_CARRY_IN`. A single send (no
`--unit`) of a job that declares carry paths is still sent, but reports
`carry: no-share` and a `carryWarning`: it records no share, so if its session
is cut `remaining` lists none of its units. Send a chain as `submit --unit
<id>`.

**Slot queues.** A campaign with more units than granted slots is launched
whole: unit `i` joins slot `i mod slots` (slot 1 of every account before any
slot 2), and each slot's one job carries its whole queue in
`FORGE_RUN_UNITS`. `distribute` and `submit` add `queues` (`{worker, slot,
units, sessions, minutes, chained}` per slot) and `sessionFit`: with a timing
record (`--timing`, default `<product>/Results/timing.json`, at `--stage`) and
a declared session limit, each queue is cut into the chained sessions that run
it on the same account inside 80% of the limit, with the setup paid once per
session; without one, `sessionFit` says `measured: false` and why. A unit
whose share already returned complete is reported under `done`, and one still
running under `inFlight`; neither is placed again, so the campaign's full unit
list can be passed every time. Each share takes the lowest slot no in-flight
submission of the same entrypoint holds on its worker, so two shares never
share a ledger lane. Such a campaign's consent token has two parts,
`<campaign>.<placement>`: the campaign part is checked before the digest and
before any backend call, and the placement part (each slot's units, `done` and
`inFlight`) right after the read-only distribution, before anything is sent —
`PLACEMENT_NOT_CONSENTED` when capacity moved, a unit was launched or a result
returned since `distribute`. A campaign with no more units than slots and
nothing done or in flight behaves exactly as before.

**Before the first rehearsal: `preflight`.** It checks every generated job
locally and never submits; it reaches a service only through the read-only
probes `generate-job` and the adapters already run.

```
python3 scripts/remote_cli.py preflight --target <repo> \
    --entrypoint <repo>/tools/<service>/<job-name>/runner.ipynb \
    [--worker <id>]... [--expect-accelerator <name|sm_*>] \
    [--timing <Results/timing.json>] [--candidate <host>:<owner>/<machine>] \
    [--stage poc|full] [--units N] [--unit <id>]... [--deadline-block smoke|run] \
    [--local-smoke-kwargs '<json>'] [--local-timeout SECONDS] \
    [--skip-rehearsal] [--keep-rehearsal <new dir>] [--interpreter <python>] \
    [--repo-credential <token file>] [--workspace <workspace>]
```

`--entrypoint` is repeatable (the command `generate-jobs` prints); with more
than one, the report is `{jobs, summary}`. `--workspace` decides whose env
interpreter, dataset registry, team registry and account store are checked.

| Check | Fails (or warns) when |
|---|---|
| `pin` | the job's clone paths moved since its pin |
| `diagrams` | an approval owes an experiment diagram that is not `validated` (`submit` would refuse `DIAGRAM_NOT_VALIDATED`) |
| `interpreter` | the service's driver is not usable under this interpreter (the adapter's `interpreter_check`) |
| `code-reachability` | the job carries no code bundle and the runner could not clone the pin |
| `inputs` | warns: the service attaches inputs, the job declares none, and the workspace registry names a remote source |
| `local-rehearsal` | the smoke, run locally under runner conditions in a scratch directory outside the target, raises, overruns `--local-timeout`, or leaves no complete `shard.json` |
| `account` | per worker: fails when the account does not authenticate (`account_check`), warns when it has no passing rehearsal of its own at this pin |
| `accelerator` | the machine the job will request (`accelerator_request`) is not the one `--expect-accelerator` names; warns that a service default GPU is a default, not a measured choice |
| `deadline-rehearsal` | only for a job that declares carry paths or overruns the usable session: run twice, the first session under a deadline that has already arrived must leave `partial.json` (ids among the `--unit` ids) and its carry paths, and the second, handed only the remaining ids, must finish them |
| `session-fit` | one unit's upper-bound estimate (on a schema 2 timing record, the `--candidate` named or the slowest candidate on the job's kind of machine) exceeds the usable session and no passing deadline rehearsal covers it |

**Every job at once: `generate-jobs`.**

```
python3 scripts/remote_cli.py generate-jobs --target <repo> --product <Name> \
    [--from-schedule <schedule output.json>] [--dataset <slug>]... \
    [--smoke-module M --smoke-function F] [--smoke-kwargs '<json>'] \
    [--smoke-required-evidence <path>]... [--repo-url URL] [--repo-ref REF] \
    [--repo-credential <token file>] [--regenerate] [--workspace <dir>] \
    [--accept-unresolved] [--accept-unresolved-reads] [--accept-produced-reads] \
    [--smoke-kwargs-for <step> '<json>']... [--carry-path-for <step> <path>]... \
    [--input-dataset <owner/slug>]... [--input-dataset-for <step> <owner/slug>]... \
    [--only <step>]... [--skip <step>]...
```

It reads each `__steps__` entry with `placement: "remote"` (with `ast`, never
running the target's code) and derives the service (or the one a
`remote-parallelism schedule` output chose), the notebook or callable, the
clone paths, a code bundle when the pin is not anonymously reachable, the
target's pinned requirements minus the adapter's `PROVIDED_REQUIREMENTS`, and
the carry paths. A step may declare its own `smoke` (`module`, `function`,
`kwargs`, `requiredEvidence`) and `carry`; `--smoke-kwargs-for` wins over
both for one step, `--carry-path-for` adds a carry path, `--input-dataset`
declares a public input on every job whose service attaches inputs and
`--input-dataset-for` on one job. `--only` and `--skip` choose the steps, so a
finished job is left alone; what they leave out is listed under `skipped`. A
call without these options writes what 0.38.0 wrote.

**Job inputs: `--dataset`.** `generate-job --dataset <slug>` (also on
`generate-jobs`) resolves the slug in the workspace's `datasets/registry.json`
through the `datasets` skill: the published remote when it is public, else the
public dataset page its source names. The ref is declared as an input dataset
and the official preparation's sha256 values are recorded as `datasetChecks`,
which the runner exports as `FORGE_DATASET_CHECKS` so the target verifies the
data it reads. **Nothing is uploaded**: an unpublished or private dataset
refuses, naming `/datasets publish` with the operator's consent. `--workspace`
chooses whose registry `--dataset` reads.

**The refusal codes.** A refusal that carries a stable code prints it first,
so a caller branches on it without parsing prose. The skill's own table is the
source of truth; these are the codes of the commands above.

| Code | Raised by | Meaning |
|---|---|---|
| `WORKSPACE_WITHOUT_DATASET` | `generate-job --workspace` | `--workspace` without `--dataset`, which alone would change nothing |
| `DATASET_UNKNOWN` | `generate-job`/`generate-jobs --dataset` | the slug is not in the workspace's `datasets/registry.json` |
| `DATASET_LICENSE_NOT_ALLOWED` | same | the license decision is missing or refused: `/datasets license` first |
| `DATASET_NOT_PREPARED` | same | no official preparation (`/datasets prepare`), so no sha256 to record |
| `DATASET_NOT_PUBLIC` | same | published privately, and its source names no public page; the fix names `/datasets publish ... --public` with consent |
| `DATASET_NOT_PUBLISHED` | same | not published, and its source names no public page a worker can attach |
| `DATASET_HOST_NOT_ATTACHABLE` | same | served by a host other than the one the adapter attaches from (`INPUT_DATASETS_HOST`) |
| `DATASETS_SKILL_MISSING` | same | the workspace has no `datasets` skill beside this one; the fix names `smith upgrade` |
| `STEPS_UNREADABLE` | `generate-jobs` | the product's `__init__.py` or `config.py` does not parse, or its `__steps__` is not a literal |
| `SCHEDULE_UNREADABLE` | `generate-jobs --from-schedule` | not readable JSON, no `steps` list, or a step without `id` or `services` |
| `SCHEDULE_IS_A_PLAN` | `generate-jobs --from-schedule` | the file is the schedule's input plan; pass the output of `parallelism_cli.py schedule --plan <file>` instead |
| `STEP_UNKNOWN` | `generate-jobs --only`, `--skip`, `--*-for` | the name is not a remote step the product declares; refused before anything is written |
| `STEP_SELECTION_CONFLICT` | `generate-jobs --only`, `--skip` | one step under both, a `--*-for` value for a step left out, or a selection that leaves nothing |
| `STEP_DECLARATION_MALFORMED` | `generate-jobs` (that job's row) | the step's `smoke` or `carry` declaration is malformed; only that job is refused |
| `CARRY_WORKER_MISMATCH` | campaign `submit` | a continuation unit's earlier output was produced on another worker than the one it is placed on; the message names that worker and `--no-carry` |
| `PLACEMENT_NOT_CONSENTED` | campaign `submit` | the token's placement part does not approve the placement at launch; run `distribute` again |

**Known limitations.**

*The Kaggle adapter was never tested against a real service.* It is verified against the
driver's source —today `kagglesdk==0.1.37` with a Bearer token, not the CLI's Basic-auth
path, which the skill retired— and against a fake binary in the tests, but **no test in
this skill touches the network or a real account**. That last point is not an oversight: a
tripwire test fails if a module-level network call appears, and it proves itself against a
poisoned module. **What it means in practice:** everything *above* the seam —the record,
the fold, currency, the clamp, quarantine— is tested, and those are the parts whose
failure would be silent. What is not
tested live is the file below, whose failures are loud: a malformed command fails and is
visible. **What can be done:** if something fails live for the first time, start looking
there and not in the seam. **How it is fixed:** with a real rehearsal —that is what
`submit --smoke` exists for—, which is exactly the cheapest path to discover it before
spending a large run.

*Resolved: the nine print sites carry a net.* `status` crashed with
`TypeError: Object of type PosixPath is not JSON serializable` on every invocation,
because somebody added a nested sub-block and nobody checked the print sites. The fix
—`json.dumps(..., default=str)`— reached four of the nine: **exactly the four that had a
regression test**. The other five stayed bare, and three of them were proven crashable by
mutation. Now all nine carry a net and all nine have their test. The defect was never
"three commands can crash": it was **a fix applied where there was coverage instead of
where the shape repeats**.

**Diagram.**

```mermaid
flowchart TD
    KA["kaggle-accounts delivers worker + path"] --> C
    B0["proposal-implementation leaves the folder in tools/"] --> A
    A["generate-job"] --> B["Job folder: config + notebook + metadata"]
    B --> C["submit"]
    C --> D{"Does the path pass the guard?"}
    D -- No --> E["Rejected"]
    D -- Yes --> F["Fresh digest of the source"]
    F --> G["Capacity clamp"]
    G --> H{"Is granted greater than zero?"}
    H -- No --> I["Nothing is submitted: the worker is at its cap"]
    H -- Yes --> J["The adapter submits via the service's CLI"]
    J --> K{"Did the service confirm an id?"}
    K -- No --> L["Fails closed. Nothing is recorded"]
    K -- Yes --> M["Records the submission"]
    M --> N["ledger.jsonl or smoke.jsonl"]
    N --> O["status: folds the record and reports"]
    N --> P["poll: asks about one submission"]
    P --> Q["fetch"]
    Q --> R{"Is the result still current?"}
    R -- No --> S["Quarantine, outside the results tree"]
    R -- Yes --> T["Writes into a partial directory"]
    T --> U{"Did it arrive complete?"}
    U -- No --> V["Nothing is recorded. It can be retried"]
    U -- Yes --> W["Atomic rename into place"]
    W --> X["Records the return"]
    X --> Y["smoke record: verdict from evidence"]
    Y --> Z["readiness: did it pass, same commit, same worker?"]
    N --> AA["reconcile: record against service. A human runs it"]
    N --> AB["proposal-implementation folds this read-only"]
```

---

### 9. `paper-writing` — from the section contracts to the PDF, with nothing assumed

**What it is for.** Writing a paper by hand has a silent problem: a sentence
outlives the datum that supported it, a citation stays unresolved, a diagram is
declared "compiled" without ever having compiled. This skill takes `paper/` from an
empty scaffold to a rendered document in which every block, every decision and
every citation is recorded and verifiable — never assumed. It is the reverse of
`paper-ingestion`: that skill pulls papers *inward* as readable Markdown; this one
pushes prose *outward* as LaTeX that compiles, with the same underlying rule
(`no-claim-without-a-source-that-holds-it`) applied from the other side.

**What it receives and what it hands on.** It reads three things it does not
write: the section contracts in `sections/*.md` (versioned JSON front matter, ten
files), what `proposals/` and `experiments/` declare, and the code of a target
implementation repository. From these it resolves citations against OpenAlex,
Crossref and arXiv, and hands the operator a `paper/main.tex` with every block
substituted, its `refs.bib` rebuilt from cached metadata, and a PDF compiled
through `latexmk`. There is no skill "after" it — `verify` is the last step before
the document leaves the repository.

**What it needs first.** Python 3.10+ with the standard library only — no
`pip install` for anything in the CLI. `render`/`place` need `latexmk` installed
(measured: `/Library/TeX/texbin/latexmk`, present). `resolve` needs network access
to `api.openalex.org`, `api.crossref.org` and `export.arxiv.org` — no API key, no
secret: OpenAlex asks only for a courtesy contact (`papersmith.yaml`,
`paper_writing.contact`), never sent as a credential. Verified live:

```
$ paper_cli.py resolve --identifier 10.1038/nature14539 --resolver crossref
{"status": "ok", "title": "Deep learning", "doi": "10.1038/nature14539", ...}
```

**The flow, by groups of verbs.** This skill declares no stage table: it declares
**thirty-four verbs behind a single door** (`scripts/paper_cli.py`; `mark`, `bib`,
`figure`, `venue` and `translate` count once each and carry their own sub-verbs), and the flow
is the order in which those groups enable one another.

| Group | Verbs | What it establishes |
|---|---|---|
| The document exists | `scaffold`, `status` | `paper/main.tex`, `refs.bib`, `Figures/`. `scaffold` is idempotent: a second run **never touches an existing byte**, hand edits included |
| The section contract | `contract`, `readiness`, `order` | What every section has to satisfy. The contract is **data, not code** |
| The paper's own decisions | `declare`, `observe`, `plan` | What the paper decides about itself. `observe` validates a report from `insumos-observer` against the schema **before** a person runs `declare` |
| The supporting evidence | `resolve`, `bib build`, `validate` | Citation resolution, a sourced bibliography, and the verdict/placement gate: **no claim without a source that holds it**. `resolve --references` stores every cited paper's metadata and abstract in `paper/.paper-writing/references.json` after the citations change, because `refs.bib` comes from `bib build` and carries no abstract |
| Writing and drawing | `write`, `render`, `place`, `figure optimize`, `figure audit` | Drafting bound to evidence, contract audit and the style-leak proof. TikZ optimization and semantic figure audit. `render`/`place`: a diagram that compiles or says why, with its repair budget |
| Style audit & style revision | `ai_audit`, `humanize` | Measures writing quality — cadence (sentence-length $CV \ge 0.38$), overused academic phrasing, lexical diversity — as a `style_score`, plus a located `flow` report (connector density and repetition, repeated sentence openings, *because*/*where*/*, which* density with the equation *where* exempt, cross-paragraph repeated phrases and near-duplicate sentences, template phrasing) whose `needs_revision` verdict also blocks `--apply`, and applies a revised block only when it meets `--style-target` (or `--force`) under the untouchable F5 invariant gate (citations, statistics, and formulas). A readability check, never an AI detector: it does not change the obligation to declare AI use |
| Final judge's rounds | `review` | Records one round of the `paper-reviewer`'s review of the whole paper (`--input <file>`, or `-` for stdin) in `.papersmith/paper_review.json`, which the dashboard's final-judge panel reads: numbers and dates it, requires overall 1-6, confidence 1-5 and the four 1-4 ratings, and from the second round on a verdict (`resolved`, `partly`, `not resolved`) on every revision the previous round raised. On every rubric the round also compares the paper with the approved plan, one answer per item that `--plan` lists, and `--decide` records the operator's decision (`restore` or `accept`) on each gap, with their words; a round is refused without the comparison or while a decision is owed. In a review workspace the round is judged on the systematic-review rubric (`"rubric": "systematic-review"`: the 16 AMSTAR 2 answers, the overall confidence derived by the AMSTAR 2 rule, and PRISMA 2020 reporting gaps; items 9 and 13 may be `not applicable` only when `review/protocol.json` declares a scoping or bibliometric `review_type`, recorded in the round's `amstar2_basis`), and on an empirical line on the empirical-study rubric (protocol adherence, design validity, risk of bias per domain with the overall derived, reporting-checklist gaps; see `skills/paper-writing/SKILL.md`), and on the hardware and lab-simulation lines on the measurement-science rubric (design validity, calibration and traceability, uncertainty, reproducibility and open materials, agreement or validation, each adequate / limited / inadequate, agreement also not applicable; the overall rating derived: any inadequate is major concerns, else any limited minor concerns, else sound; gaps against the line's checklist, hardwarex or gum-reporting), and on the data-resource line on the data-descriptor rubric (documentation completeness, collection and consent, quality and technical validation, access, licence and persistent identifier, reuse potential, each adequate / limited / inadequate; the overall rating derived by the same rule; gaps against the datasheets checklist); the qualitative-study rubric for qualitative-participatory (reflexivity, sampling and sufficiency, analytic rigour and audit trail, fit between quotes and claims, transferability for every variant; panel composition, pre-specified threshold, rounds and feedback, dissent reported for `consensus-foresight`; context, what was done, what it taught, honest limits for `experience-report`, which may rate sampling and quote fit not applicable with a reason; the round's variant must match the agreed one; gaps against `srqr` or `coreq`, or `accord`, none for an experience report); a round whose rubric does not serve the workspace's line (`paper_kind`) is refused (`RUBRIC_KIND_MISMATCH`). A refused round leaves the file unchanged |
| Checking | `verify`, `couplings` | Read-only coupling verification, citation integrity, semantic figure consistency and contract currency; `couplings` validates and writes `paper/couplings.json` whole, the producer declaration `verify` reads `verify` also warns, without failing, on a sentence that narrates the iteration behind the final experiments (rounds, pilot runs, a proof of concept: `iteration-history`), on the word hypothesis or a criterion told as not met (`plan-language`) and on a future-work sentence with no citation (`future-work-uncited`), on a source cited more than once in a section or in more than three sections (`repeated-citation`), on an introduction or related-work paragraph with no citation (`uncited-paragraph`), on a float note over three lines (`long-float-note`), on a subsection of the methods, the setup or the results with one or two paragraphs (`short-subsection`), on a table dash nobody explains (`unexplained-dash`), on a unit abbreviated before it is spelled out (`undefined-unit`), on conclusions of more than five paragraphs (`conclusion-paragraphs`), on a float whose test values are labelled `p`, do not say against which method or give no significance level (`unexplained-p-value`), and on a related work with a subsection, a lower heading or a run-in label (`related-work-headings`); the paper reports only the final, approved experiments |
| Structure, sources and reuse | `phases`, `skeleton`, `bind`, `separate`, `mark`, `packet`, `full_text`, `reuse`, `exhaustion` | The derived "what can I write now" report and the one-time opening of the empty section/block structure; the source-section binding loop and the revision/class declarations of a source root or `guidance/` folder; the redactor's own context; one already-resolved identifier's PDF placed under `guidance/<section>/`; and the read-only reports of which ingested papers carry no verdict yet and of the exhaustion state of the evidence papers |
| Venue adaptation | `venue select`, `requirements`, `acquire`, `diff`, `plan`, `approve`, `build`, `status`, `list` | Measures the manuscript against a chosen journal's guidelines and template and builds the journal's own `main.tex` under `paper/venues/<slug>/`, never touching the canonical one (below) |
| Spanish translation | `translate plan`, `store`, `build`, `audit`, `status` | For a journal that only receives Spanish: the finished, verified English paper translated block by block to neutral academic Spanish under `paper/translations/es/`. The `translator` agent writes each block from the English text, the glossary of protected terms and its last style findings; `store` refuses a block that loses a citation key, label or reference target, formula, number or paragraph; `audit` scores style, flow and redundancy and the `translation-style-reviewer` agent proposes fixes with each location quoted. The English paper stays the source, and the PDF tab compiles and previews the Spanish version |

An empirical paper adds five study facts: `protocol`, `sample`, `outcomes` and `analysis-plan`, read from the study protocol revisions under `protocol/` (mark them with `mark revisions --root protocol --revision-prefix v --ordinal-digits 2`), and `participant-flow`, read from the counts in `study/flow.json`. That file is a structured record, hashed the way the participant flow module hashes it (timestamps ignored), so changing a count marks the fact stale in `phases` and `readiness`. The `study-registration` declaration records a primary study's registry, id, registration date and first-enrolment date; `review-registration` stays the review line's.

**Figures over tables, and short captions.** Every paper line's Methods and
Results contracts tell the writer to show comparisons, distributions, trends,
effects with their intervals and time series as data figures or diagrams, and
to keep a table only for values a reader looks up exactly or that the venue
requires, aiming at about 60 % figures and 40 % tables among those sections'
floats. The run script draws them with the `ps_figures` helpers
(`interval_plot`, `grouped_bars`, `distribution_plot`, `line_plot`), and
`verify` reports the balance as `figure-table-balance`: figure environments
against table environments (`longtable` included) inside the Methods and
Results blocks, passing at a figure share of 0.6 or more. Captions follow one
sentence too: "A figure or table caption is at most four lines: a title that says what the float shows, plus the one definition a reader needs to read it. Notation and further definitions go in a table note below the table or in the text." A caption is at most four lines (checked as at most 70 words): `verify`'s `caption-length` fails one over 70 words.
The redactor drafts to both rules, the paper-reviewer reads them under
Clarity, and a venue's own limits on figures and tables still win.

**Illustrative results before performance.** In an applied-AI paper (the
experimental line), the Results show what the novelty does at its basic stages
before any error, R², accuracy or other aggregate number: the improved
representation as imshow maps or plots on representative examples; a new loss or
regularizer converging, term by term; prediction examples on the toy set and the
most relevant real or semi-synthetic dataset, with the input window, the target,
the most relevant comparators and a confidence or variability band (model-native,
Monte Carlo or Monte Carlo dropout); and, for classification or clustering, latent
spaces (UMAP, t-SNE or similar), confusion matrices and ROC curves. The results
contract holds these in a required block, `rd-illustrative`, ordered before the
general task, and disqualifies aggregate performance shown first; the
experimental-setup contract declares the examples, comparators, band method and
embedding method they read. The run script draws them with `forecast_plot`,
`loss_terms_plot`, `heatmap_plot`, `embedding_plot`, `confusion_matrix_plot` and
`roc_plot`; the redactor drafts `rd-illustrative` first, and the paper-reviewer
reads a Results that opens on aggregate metrics without them as a Quality and
Clarity weakness.

**Venue adaptation: the `venue` verbs and the `venue-adapter` agent.** A journal
asks for its own document class, section list, limits, declarations and
reference style, and smith's base template (`sections/*.md`, `paper/main.tex`)
asks for its own. The `venue` group measures the one against the other and
builds the journal's file without ever writing `paper/main.tex` or `sections/`;
everything about one journal lives under `paper/venues/<slug>/`. The journal is
chosen first, with `/journal-finder` (section 19); formatting for a venue comes
after the venue is chosen, not before. The state machine is `selected ->
requirements -> template -> audited -> planned -> approved -> built (->
compiled)`, and `planned` and `approved` are owed only while the audit holds a
`blocker` finding.

| Verb | What it does |
|---|---|
| `venue select --slug <s> (--candidate <openalex id> \| --journal <name> --issn <issn>)` | Writes `venue.json`: the journal, and the quartile, its source and the review-time estimate copied from `paper/journal-candidates.json` |
| `venue requirements --slug <s> --file <json>` | Validates and stores `requirements.json` (schema 1). **Every requirement carries the `quote` from the guidelines and the `url` it came from**; one without them is refused `REQUIREMENT_UNSOURCED` |
| `venue acquire --slug <s> (--texlive <class> \| --file <zip\|cls\|sty\|bst\|tex> --url <origin>)` | Records the template: a TeX Live class by name and resolved path, or a publisher template copied into `template/` with its origin url, sha256 and date. An archive that escapes its directory is refused `TEMPLATE_UNSAFE` |
| `venue diff --slug <s>` | Writes `audit.json`: smith's section contracts and the written `main.tex` against `requirements.json`, as findings (`missing-section`, `extra-section`, `out-of-order`, `over-limit`, `under-limit`, `missing-declaration`, `class-mismatch`, `reference-style-mismatch`, `missing-extra`, `undecidable`), each with a severity (`blocker`, `major`, `minor`), both sides, the quote and url, and the affected block ids |
| `venue plan --slug <s> --file <md>` | Stores the agent's plan and returns its sha256; the plan must cite a finding id, and storing it resets any earlier approval |
| `venue approve --slug <s> --statement "<words>" --plan-sha256 <hex>` | Records the operator's statement verbatim, bound to the current plan's hash (`PLAN_HASH_MISMATCH`, `STATEMENT_EMPTY`); the dashboard button writes the same record with `via: dashboard` |
| `venue build --slug <s>` | Assembles `paper/venues/<slug>/main.tex` with the venue's class, the canonical blocks copied verbatim with their markers in the venue's section order, and the venue's bibliography style. Refuses `PLAN_NOT_APPROVED` while a blocker finding has no approved plan, and `AUDIT_STALE` when `main.tex` or the requirements changed after `diff` |
| `venue status --slug <s>`, `venue list` | Read-only: the state, the finding counts and the next action |

Every verb prints one JSON object, and a refusal exits 2 having written
nothing. The `venue-adapter` agent (`Read`, `Glob`, `Grep`, `WebFetch`,
`WebSearch`; it writes nothing) reads the author guidelines and the template,
drafts the requirements, reads `audit.json`, alerts on sections to adjust,
sections the venue needs and smith lacks, and inconsistencies between the two
templates, and proposes a plan only when one is prudent: with an audit clean
except class and preamble there is nothing to plan and it stops at `venue
build`. It iterates the plan with the operator until they approve its exact
text. The text changes the plan calls for are applied only through the existing
`write` loop (redactor, `write --precheck`, contract-auditor and section-grounding-auditor in parallel, `write --draft --audit`), one block at
a time, after the approval; a section the venue needs and smith lacks is a plan
item the operator decides, never something drafted on the agent's authority. It
never submits. The literal contract is the "Venue adaptation" section, in
`skills/paper-writing/references/venue.md` (reached from
`skills/paper-writing/SKILL.md`), and `.claude/agents/venue-adapter.md`.

**The substitution engine is four of those thirty-one** — `scaffold`, `status`,
`open`, `substitute` — and they carry one rule: **there is no `--force`**. Nothing
here ever discards a person's on-disk text in favor of an incoming body. The only
exit from a hand-edited block is `--adopt`, which re-baselines the digest and
**leaves the body untouched**.

**And it never claims the document compiles.** A successful `substitute` always
adds `"rendering": "unproven"`: this engine has no LaTeX toolchain and makes no
claim about how the page comes out.

**The flow.** Seven stages, declared in `paper_objective.OBJECTIVE_FLOW` and read
by the agents' tests, not by loose prose: `scaffold` creates `paper/main.tex`,
`refs.bib` and `Figures/` idempotently, never overwriting a hand edit; `plan`
reports read-only the class of every `guidance/` folder, the state of every
declaration and fact, and the provenance of every block already written; `declare`
fixes those declarations and fact resolutions — always a human decision, never
inferred from evidence; `cite` resolves, rebuilds and validates every citation a
block requires; `write` substitutes every writable block, in the order `order`
derives from the block graph, but never invoking an agent itself — that is done by
a shuttle procedure that runs outside the CLI (see The safeguards);
`render`/`place` prove that the document actually compiles, not that it "should";
and `verify` closes with a read-only report on couplings, citation integrity and
contract currency, run again after any `substitute`, `render`, `place` or
`declare`. The declared arrival: a rendered, decision-complete document in which
nothing was asserted without a run having checked it.

**The modules.**

| File | What it does and why it exists |
|---------|---------------------------|
| `SKILL.md` | The conduct contract: the 31 verbs, their refusals, the shuttle procedure to the 10 agents. |
| `scripts/paper_cli.py` | The front door — 35 verbs: `scaffold, status, open, substitute, contract, readiness, phases, skeleton, order, declare, bind, mark, separate, observe, resolve, full_text, bib, validate, plan, write, render, couplings, verify, place, figure, venue, packet, reuse, exhaustion, ai_audit, humanize, review, translate, reorder, recheck`; `mark` (`revisions`, `class`), `bib` (`build`, `refresh`), `figure` (`optimize`, `audit`) and `venue` (`select`, `requirements`, `acquire`, `diff`, `plan`, `approve`, `build`, `status`, `list`) take a sub-verb. No external dependencies. |
| `scripts/paper_ai_metrics.py` | Writing-quality metrics: cadence (sentence-length coefficient of variation), a closed catalog of overused academic phrasing, lexical diversity, the composite `style_score` (`analyze_style`; `analyze_ai_signatures` and the `composite_score`/`verdict` keys are deprecated aliases for one release), and the F5 invariant gate. Every report carries a `disclosure_notice`: a style score never changes the AI-use declaration. |
| `scripts/paper_venue.py` | The `venue` verbs: the venue folder under `paper/venues/<slug>/`, the requirements schema (every requirement quoted and sourced), the audit against smith's section contracts and `main.tex`, the plan and its sha256-bound approval, and the build of the journal's own `main.tex`. It never writes `paper/main.tex` or `sections/`. |
| `scripts/paper_scaffold.py` | Creates and re-enters `paper/` without clobbering — the same pattern as `proposals/`/`experiments/`. |
| `scripts/paper_block.py` | Marker grammar: delimits, locates, substitutes and refuses over named blocks inside `main.tex`, byte by byte. |
| `scripts/paper_region.py` | The shared grammar in which the `declarations`/`provenance` regions are written. |
| `scripts/paper_declarations.py` | The `declarations` region — operator values and fact resolutions, fixed once recorded, reopened only by name. |
| `scripts/paper_provenance.py` | The `provenance` region — contract digest and declaration generation with which each block was written, never reconstructed. |
| `scripts/paper_contract.py` | Front-matter grammar and schema validation over `sections/*.md`. |
| `scripts/paper_graph.py` | Assembles the corpus, the flat id namespace, resolves the `after` edges, derives the writing order. |
| `scripts/paper_readiness.py` | Per block: writable or blocked, given the facts and declarations already satisfied. |
| `scripts/paper_vocabulary.py` | The three closed vocabularies a contract header may use — no I/O, no state. |
| `scripts/paper_guidance.py` | Classifies every `guidance/` folder as `style-reference` or `evidence` by its own marker. |
| `scripts/paper_evidence.py` | The claim↔source record: a span quoted verbatim from an already-ingested `.md`, which makes a citation truth a measurement rather than an opinion. |
| `scripts/paper_bindings.py` | The redactor's input contract and its binding map — detects "nothing asserted outside the evidence set", rather than only instructing it. |
| `scripts/paper_audit.py` | Extracts `## Disqualifiers` verbatim and reconciles the auditor's account against the real draft. |
| `scripts/paper_style.py` | Resolution and recording of the equivalent block in every `style-reference` folder — the record, not the content. |
| `scripts/paper_leak.py` | The three-draft test (register distance + n-gram overlap) and the eight-token tripwire — separated by signature on purpose, so that adjusting the tripwire can never move the test. |
| `scripts/paper_write.py` | The `write` pipeline: readiness, gate, draft, evidence audit, contract audit, `substitute --contract` — with exactly one bounded re-draft shared by every judge, controlled by an on-disk ledger whose terminal `escalated` state stops the loop and escalates to the operator (`AUDIT_EXHAUSTED`). `write --precheck` runs its deterministic checks before any judge, spending no attempt. |
| `scripts/paper_resolve.py` | Pure `urllib` client for resolving citations and metadata against OpenAlex, Crossref and arXiv. No key. |
| `scripts/paper_bib.py` | Rebuilds `paper/refs.bib` exclusively from cached, resolved metadata — "never by hand" is a checked property. |
| `scripts/paper_validate.py` | The only citation gate: verdict, placement by regime, and a search loop bounded to three rounds that never lets a half-cited block through. |
| `scripts/paper_obligation.py` | What a diagram has to contain, read from the contract's `figure:` declaration — never hardcoded against a section or block id. |
| `scripts/paper_figure.py` | Diagram source/manifest layout, the manifest's two-way cross-check, and the per-figure repair-budget ledger. |
| `scripts/paper_tikz.py` | TikZ code optimizer: prunes unused libraries, detects missing libraries and factors repeated styles into `\tikzset`. |
| `scripts/paper_figure_audit.py` | Semantic figure auditor: compares manifest nodes against the section's prose and the pipeline steps. |
| `scripts/paper_latex.py` | The only module this skill permits to import `subprocess` — toolchain discovery, the single `latexmk` call, log parsing, three-signal verdict. |
| `scripts/paper_coupling_evidence.py` | Every disk read `verify` needs, isolated here and nowhere else. |
| `scripts/paper_verify.py` | Eight pure checks over that evidence (including `figure-semantics`) — zero I/O of its own, read-only report. |
| `scripts/paper_objective.py` | The declared north: `OBJECTIVE_FLOW`, read by `tests/test_agents.py` via `ast.literal_eval` — pure literals, no calls and no imports. |
| `sections/*.md` | The ten real contracts, versioned: JSON front matter + prose. Real input, not a fixture. |
| `.claude/agents/insumos-observer.md` | Reads the paper's **declared sources** — `proposals/`, `experiments/`, the target repo's code and what its runs returned, and for an empirical study `protocol/` and `study/flow.json` — and reports, for each observable fact, whether it is satisfied and **with what evidence**. `Read`, `Glob`, `Grep`. **It never decides a value and never runs `declare`**: its report is what a person reads before running `declare`. The report is passed by file and `observe` validates it against the schema — an agent's own account is never trusted. |
| `.claude/agents/style-sampler.md` | Resolves the equivalent block, **whole**, from every `guidance/` folder the record classifies as `style-reference`, and returns it **verbatim, never trimmed**. `Read`, `Glob`, `Grep`. What it returns is the only material against which a later overlap test can compare a styled draft: if it trimmed, the test would compare against something no one wrote. |
| `.claude/agents/figure-auditor.md` | Audits TikZ diagrams against their section's prose and the declared manifest; runs `figure audit`, then `figure-review probe` and, when the probe resolves a link, `figure-review measure`, and reports the measured verdict. Never judges by eye: `figure-visual-reviewer` owns that pass, and the orchestrator runs both on the same figure. |
| `.claude/agents/paper-reviewer.md` | Reviews the compiled paper with the main-track review form and reports each rating with quoted evidence; a review paper (`paper_kind: review`) is judged with AMSTAR 2 and PRISMA 2020 instead; an empirical line is judged on the empirical-study rubric (protocol adherence, design validity, risk of bias per domain, reporting-checklist gaps); a hardware or lab-simulation paper is judged on the measurement-science rubric (design validity, calibration and traceability, uncertainty, reproducibility and open materials, agreement or validation, line-checklist gaps); a data-resource paper is judged on the data-descriptor rubric (documentation completeness, collection and consent, quality and technical validation, access/licence/persistent identifier, reuse potential, datasheets gaps); a qualitative-participatory paper is judged on the qualitative-study rubric (reflexivity, sampling and sufficiency, analytic rigour and audit trail, fit between quotes and claims, transferability, plus panel, threshold, rounds and dissent for consensus and foresight, or context, what was done, what it taught and honest limits for an experience report). |
| `.claude/agents/redactor.md` | Drafts one contract block's LaTeX from exactly five inputs (the contract's prose, the evidence set, the mode, the style set, the bound source sections) and hands back a binding map naming every sentence's source. `Read`, `Glob`, `Grep`; `write` judges what it returns, it never calls it. |
| `.claude/agents/contract-auditor.md` | Reads a contract's `## Disqualifiers` verbatim and judges a drafted block against each one: fires, clear or undecidable, with a quoted span for every `fires`. `Read`, `Glob`, `Grep`. |
| `.claude/agents/section-grounding-auditor.md` | Reads a transposition block's bound source section verbatim and judges each subject sentence's support: supported, unsupported or undecidable, with a quoted span for every supported. `Read`, `Glob`, `Grep`. |
| `.claude/agents/diagram-author.md` | Authors one standalone TikZ diagram (`<id>.tex` plus `<id>.diagram.json`) and drives its own compile loop through `render`, up to the repair budget. `Read`, `Write`, `Edit`, `Bash`. |
| `.claude/agents/venue-adapter.md` | Reads a chosen journal's author guidelines and template and measures the manuscript against them: requirements (each a quote and its url), sections to adjust, missing sections, inconsistencies with smith's base template, and a plan only when one is prudent. `Read`, `Glob`, `Grep`, `WebFetch`, `WebSearch`; it writes nothing. |

**The safeguards.**

- **The CLI never invokes an agent.** An AST scan (`NoSubprocessScanTests`)
  certifies that no module under `scripts/` imports `subprocess`, `os.system`,
  `os.popen`, `os.exec*` or `multiprocessing` — with one named exception, currently
  unused, reserved for `latexmk`. `write` cannot run unattended by construction: the
  orchestrating agent assembles the redactor's inputs, delegates, writes the
  JSON to a file, and only then runs `write --draft <path> --audit <path>`.
- **A single re-draft, counted on disk.** The one re-draft is shared by every judge;
  when it still fails, `write` records the terminal `escalated` state and refuses
  `AUDIT_EXHAUSTED`, and so does every later `write` or `--precheck` under the same
  contract/evidence/mode, until the operator decides — the count lives in a file
  ledger, not in the memory of a process that might restart.
- **The style test and its tripwire are separated by signature on purpose**
  (`paper_leak.py`, Decision D6): adjusting the eight-token tripwire can never move
  the three-draft test. An all-`noEquivalent` style channel reports `unmeasured`,
  not a silent pass.
- **`paper_verify.py` is pure:** zero `Path(`, `open(` or `.read_` in the file —
  confirmed by direct grep, not by trusting its docstring.
- **Citation discovery fails by name, not silently.** With
  `paper_writing.roles.discovery: []` in `papersmith.yaml` and
  `.mcp.json`→`"mcpServers": {}`, any discovery attempt is refused
  `DISCOVERY_UNAVAILABLE`; an empty resolution role is refused `RESOLVER_ROLE_EMPTY`.
  It never degrades to "found nothing" indistinguishable from "did not search".
- **Citation resolution works today:** `resolution` in `papersmith.yaml` ships
  `openalex`, `crossref` and `arxiv` wired in — verified live above, not merely
  declared.

**Known limitations.**

*Resolved: the `mode` count.* The skill once said none of the ten shipped
contracts carried `mode` while all ten did (commits `d99ee93`, `9986e11`);
`skills/paper-writing/references/write.md` now says ten of the ten.

*The build accumulates symbols with no production caller, and the count of how
many there are is no longer reliable even by citing the commit history itself.*
Four recent cases (`Verdict.__post_init__`, `register_distance_holds`,
`relative_overlap_holds`, `RedactorInput`) were audited and **are not defects**:
they are mechanism tests or shape contracts for a fixture, documented as such in
their own code. The pattern is real and has a history: commit `eab6496` recorded
`paper_contract.install_header` as *"the eleventh instance of that shape"* — yet
that same function had already been **deleted** in commit `ab10c21`, earlier than
the one that cited it as live. The number "eleven" was left fossilized in a commit
message that was already out of date the day it was written.
**How it is fixed:** stop citing a count from a commit message; a sweep by
identifier occurrence (top-level `def`/`class` that does not appear outside its own
definition line, over the 27 scripts + the `tests/test_paper_*.py`) gives the real
number at the moment it is run, and that is the only number worth writing.

**Diagram.**

```mermaid
flowchart TD
    A["scaffold: creates paper/main.tex, refs.bib, Figures/"] --> B["plan: guidance/ classes,\ndeclaration/fact state, provenance"]
    B --> C{"Any block blocked?"}
    C -- Yes --> D["declare: fixes declaration or fact\n(always a human decision)"]
    D --> B
    C -- No --> E{"Any citation pending?"}
    E -- Yes --> F["resolve against OpenAlex/Crossref/arXiv"]
    F --> G["bib build: refs.bib from the resolved cache"]
    G --> G2["resolve --references: abstracts of every cited key"]
    G2 --> H["validate: verdict + placement,\n3 bounded rounds"]
    H --> E
    E -- No --> I["order: derives the writing order from the graph"]
    I --> J["Shuttle procedure --\nthe CLI never invokes an agent"]
    J --> K["redactor assembles the LaTeX + binding map"]
    K --> K2["write --precheck: every deterministic check,\nno attempt spent, no judge yet"]
    K2 -- refusal --> K
    K2 -- precheck-passed --> L["contract-auditor and section-grounding-auditor\njudge the same draft in parallel"]
    L --> M["write --draft --audit --grounding: reconciles"]
    M -- audit-fired, 1st attempt --> K
    M -- "re-draft fails too: escalated,\nAUDIT_EXHAUSTED" --> N["Stop: the operator decides"]
    M -- written --> O{"Does the block have a figure?"}
    O -- Yes --> P["diagram-author: TikZ + render (latexmk)"]
    P --> Q["place: figure already measured"]
    O -- No --> R["Next block in the order"]
    Q --> R
    R -- blocks remain --> J
    R -- none remain --> S["render/place: compiles the whole document"]
    S --> T["verify: couplings, citation integrity,\ncontract currency"]
    T -- fail --> D
    T -- ok --> U["Decision-complete document,\nnothing asserted without a run that checked it"]
```

---

### 10. `figure-review` — what a raster can settle, and what it cannot

`render` compiles a diagram source to a PDF and stops. `figure audit` checks that
PDF's declared manifest against the prose describing it. Between the two, nothing
looks at the picture, so every visual dimension is reported `unmeasured` —
honestly, because nothing ever rasterized it. This skill closes that gap and only
that gap.

**Answerable from pixels alone, with a computed verdict:**

- Whether non-background ink sits inside the outermost pixel row or column — ink
  running off the canvas.
- Whether two ink regions' bounding boxes collide, reported by coordinates only
  and never by a component's name, because a raster carries no names.

**A number worth reporting, with no verdict attached:** how much of the canvas
each band occupies. A canvas that is a third blank is a fact; deciding whether
that is too much is a composition judgement this skill does not make.

**Read from the figure PDF, with a computed verdict** (`measure`; the rules
live in `skills/_core/figure/figure_dimensions.py`, the same ones `place`
refuses with):

- `printed-font-range` — every text span (labels, ticks, legends,
  annotations), at its printed size, is between 0.70 and 1.00 x the
  manuscript body font (`skills/_core/figure/print_scale.py`); a `fail`
  names `TEXT_BELOW_PRINT_FLOOR` or `TEXT_ABOVE_PRINT_CAP`. It replaces
  the former `legibility` silence and, since 0.54, the floor-only
  `min-printed-font`: the range is a declared rule, measured whenever the
  PDF carries a text layer (`NO_TEXT_LAYER` otherwise).
- `background` — no filled rectangle covering the page.
- `whitespace` — no margin wider than 4 pt between the drawn content and
  the page.
- `in-figure-title` — no title row above the plotting area: the caption
  carries it.

**Never answerable from pixels, and never claimed to be:**
arrow or connection correctness, style, aesthetics, legend quality, and which
declared component an overlap belongs to. Each stays an announced silence —
`unmeasured` with a reason naming why — rather than a guess dressed as a
measurement. A `pass` on any of them would be worse than the silence.

**The front door is a command, not a session claim.**

```bash
python scripts/review_cli.py probe [--json]
python scripts/review_cli.py raster --pdf <path/to/example-figure.pdf> [--dpi 150] [--out <dir>]
python scripts/review_cli.py measure --pdf <path/to/example-figure.pdf> [--out <dir>] [--tex <path>]
                                     [--body-pt <pt>] [--main-tex <path>] [--printed-width-pt <pt>]
```

`probe` names the first tool its fallback chain finds, in order `pdftoppm`,
`pdftocairo`, `gs`, `sips`, and exits 2 naming all four it probed plus the exact
`PATH` it searched when none resolves. That refusal is never reported as an
`unmeasured` dimension: an absent tool is an unreadable invocation, not a
dimension this skill declined to judge.

`raster` writes a PNG and its provenance — which tool produced it, at what DPI,
and whether that DPI was requested or derived — beside the figure it rasterized.
It reads no ledger and writes no ledger, so a full pass leaves `render`'s repair
budget byte-identical: rasterizing a picture that already exists is not a compile.

**What it never does.** It never invokes a LaTeX toolchain and never opens a
repair-budget ledger, under any code path including a failed rasterization. It
never repairs or redraws a figure. It imports no other skill's scripts and no
other skill imports its own; the two sides meet through a plain-data file on
disk. It never reports a judgement as a measurement. And `raster.py` is the only
module in the skill permitted to spawn a process, always as a list of arguments
never a composed shell string, with the figure path resolved to an absolute path
before it reaches argv.

### 11. `skill-audit` — the auditor that derives both halves of a closed set, and reads neither

**What it is for.** Any skill or CLI that declares a closed set —the
subcommands it accepts, the error codes it can return, the files it says it
ships— runs the same risk: that the set is restated by hand in more than one
place and that, over time, those restatements drift from each other and from
what the code actually accepts. This skill looks for exactly that, and only
that. It does not read the code to guess what it accepts, nor read the
documentation to trust what it says: it **derives** the code side by driving the
subject as a real process and taking the roster from its own refusal message,
and derives the documented side by parsing a table. It compares the two halves
and **stops there** — the report is the deliverable, and the repair belongs to
whoever owns the audited subject.

**Where it receives from and what it hands to.** It receives a named subject
—a skill, a CLI, anything that enumerates a closed set— and a probe recipe
(`--probe-spec`) that tells it how to drive it and where to read its doctrinal
table. The real work runs in the `audit-report` agent, delegated in a context of
its own: the reason is methodological, not cosmetic. A context that already
loaded the subject has seen one of the two halves before deriving it, the same
as a fixture written and read by one hand. The agent loads `SKILL.md` in full
before moving, has `Read`, `Write`, `Bash`, `Glob`, `Grep` and **has no
`Edit`** — so "reports; never repairs" stops being a sentence and becomes a
fact about what it can reach. It hands the report to whoever asked for the
audit; it does not touch the subject again afterwards.

**What it needs first.** A real shell. Without `Bash` the skill **refuses** —
it names the missing capability and emits no report, finding, candidate or
partial verdict. There is no virtual environment: everything runs on the
standard library. It touches no network, with one declared exception: the
optional `driver` step of `structure`. The refusal without a shell is not a
failure of the audit, it is its correct output — an audit whose claims are pure
readings tells the user nothing they could not have read on their own.

**The flow, by stages.** A differential audit against a second subject runs in
**six stages, from cheapest to most expensive**. Each one is a row of a table,
never a numbered heading, and **every report carries all six rows**, whether
differential or not.

| # | Stage | Models spent | What it demands |
|---|---|---|---|
| 0 | Freeze the subject | 0 | `frozen` |
| 1 | Decide by tool | 0 | `undecidable` |
| 2 | Drive it from ignorance | 1 | `user-drive` |
| 3 | Two blind readings, over that list only | 2 | `reading-diff` |
| 4 | Differential drive: one box with the skill and one without | 2 | `drives` |
| 5 | Partition the two transcripts | 1 | `found-by` |

**Six model runs in total**, and only if every stage after the first three
actually runs. The first two spend none: the order exists so that whatever a
tool can decide never costs a model.

**Stage 2 is not differential.** It demands that the subject be driven from
ignorance whenever there is something reachable to drive — it is what separates
*"the documentation says X"* from *"the code does X"*.

**The flow.** `roster` is the central verb and the one that reconstructs both
halves: `probe_code_side` (`audit_cli.py:308-372`) runs the subject's own argv
with a nonce it cannot accept (`__AUDIT_NONCE__`), and takes the roster from the
text of its own refusal by regex — it never opens or parses a source file of the
subject for this. `doctrine_side` (`audit_cli.py:92-135`) does the symmetric
thing on the other side: it parses a Markdown table named by its heading and
returns one column, without running any process. The result compares `code`
against `doctrine` and publishes `unregistered`, `phantom`, `duplicated`,
`numeralMismatch`. The other eight subcommands —measured via `--help`, see the
table below— cover different dimensions of the same problem: `structure`
compares what is declared, what is on disk and what a from-zero scaffold
produces; `walkthrough` drives a recipe step by step up to the index where it
stalls; `reading-diff` compares two given readings of the same prose surface;
`sensitivity` varies a declared input and measures whether the output moves;
`inversion` inverts a fact guarded by a lock and observes whether the lock
fires; `exits` drives, for each state a recipe declares, the published act that
corresponds to it; `enumeration-reach` classifies whether the iteration source of
each declared check is bounded or derives from the subject.

**The modules.**

| File | What it does and why it exists |
|---------|---------------------------|
| `SKILL.md` | The complete doctrine: the nine subcommands, their exit codes, the shipped-files table and the decision gates. The agent loads it in full before moving. |
| `scripts/audit_cli.py` | The entire implementation of the nine verbs, with no external dependencies. `doctrine_side` and `probe_code_side` are the two derivations that are never read against each other. |
| `references/usage.md` | One worked invocation per subcommand. |
| `references/example-report.md` | A report that `check-report` accepts as valid — the shape against which any new report is validated. |
| `references/probes/skill-audit.*.json` (eight files) | The self-audit recipes: `subcommands`, `structure`, `first-run`, `reading-a`/`reading-b`, `sensitivity`, `self-guarded-facts` (for `inversion`), `exits`, `enumeration-reach`. `skill-audit` is the only subject with all nine dimensions covered. |
| `references/probes/proposal-deliberation.accepted-operations.json`, `proposal-implementation.accepted-operations.json` | `roster` recipes against foreign subjects, with their own doctrinal table as the documented side. |
| `references/probes/remote-execution.accepted-operations.json`, `remote-execution.smoke-subcommands.json` | `roster` recipes against `remote-execution`, top-level and nested in `smoke record`. The only two that declare `minInterpreterVersion` (see The guarantees). |
| `.claude/agents/audit-report.md` | The agent that runs the stretch. No `Edit`; no `stretch:` in its frontmatter, because this skill declares no north an agent could tie a stage to — that is legitimate, not an oversight, and the file itself says so. |

**The guarantees.**

- **No shell, refusal, no degradation.** There is no "read the code and
  describe it" mode when `Bash` is missing; that would produce a document with
  the appearance of an audit and none of an audit's authority.
- **An extraction that matches nothing raises.** `roster` never turns
  "found nothing" into an empty set — returning empty would turn every
  documented row into a phantom finding, a broken probe disguised as a result.
- **The inability to look never shares an exit code with an empty finding.**
  Each of the nine subcommands explicitly separates its exit `2` reasons (it
  could not look) from its exit `0` verdicts (it looked and reports, even when
  the report is that nothing was found).
- **The agent has no `Edit`.** "Reports; never repairs" is a tool restriction,
  not a promise of conduct.
- **An interpreter floor, named instead of failing silently.** The two
  recipes against `remote-execution` ran with a bare `argv[0]="python3"`; on
  this machine that resolves to 3.9.6, and `adapter.py:373` of the subject needs
  ≥3.10 on import, so it died before reaching its own refusal and `roster`
  answered `{"status": "unprobeable"}` without saying why. Commit `0275fa6`
  resolved it with a declared field, `minInterpreterVersion`, which
  `probe_code_side` uses to look on `PATH` for the name and its version-suffixed
  variants and substitute the first one that satisfies the floor — or fail
  **naming** which version was needed and which it found. The roster was never
  wrong; only the interpreter selection.

**Known limitations.**

*One of nine skills is audited whole; the other eight, halfway.* Measured on
2026-09-13 by driving each recipe: only `remote-execution` answers
`comparison: run` —nine code operations against nine from its table, with no
leftovers and no phantoms—. The other eight answer `comparison: not-run` and
name the reason, `no-closed-roster`: their documents declare the roster **in
prose**, and prose is exactly where the documented side cannot be read from. The
`unregistered: []` that appears beside it **is not a clean verdict**, it is an
empty field of a comparison that never ran. The auditor is honest; what is
missing is the subject's other half. **How it is fixed:** each `SKILL.md`
publishing its roster in a closed table — work inside each skill, not in the
auditor.

*One recipe ties a mutation to an exact line number.*
`references/probes/skill-audit.self-guarded-facts.json` pins the `inversion`
mutation at line 3873 of `audit_cli.py` (`REPORT_SCHEMA_VERSION = 1` →
`= 97`). Any edit above that line moves the real number and breaks the recipe
without touching the fact it says it guards — it has already happened once:
commit `0275fa6`, by adding eighty lines further up, shifted the pin and left
two tests red until someone corrected it by hand. The fragility is real and
still stands; the commit names it explicitly as "left standing because
redesigning it is not this change". **How it is fixed:** the recipe anchoring by
content (the literal `REPORT_SCHEMA_VERSION = 1` searched in the file) instead
of by line number, or `inversion` resolving the line by searching for the
literal before mutating.

**Diagram.**

```mermaid
flowchart TD
    A["A subject plus a --probe-spec recipe are named"] --> B{"Is there a shell (Bash)?"}
    B -- No --> C["Refusal: names Bash, no report and no finding"]
    B -- Yes --> D["audit-report starts in a context of its own"]
    D --> E["probe_code_side: runs the subject's argv\nwith a nonce, reads its refusal"]
    D --> F["doctrine_side: parses the subject's\ndoctrinal table"]
    E --> G{"Exit code and extraction\nas the recipe expects?"}
    G -- No --> H["unprobeable / exit 2\n(inability to look, not a finding)"]
    G -- Yes --> I["code = roster derived from the refusal"]
    F --> J["doctrine = roster derived from the table"]
    I --> K["Compares code vs doctrine"]
    J --> K
    K --> L["unregistered / phantom / duplicated / numeralMismatch"]
    L --> M["Report to the subject's owner"]
    H --> M
```

**Known limitations.** The audit skill does not prove containment by
content: two commands were left out for budget and remain out — `manifest --root
<dir> [--baseline <f>]` (a per-file `sha256` fingerprint over a declared folder
and, against a previous snapshot, what was added, deleted and changed) and
`counts --before <f> --after <f>` (a test count before and after, **separately
in the two suites**, with a number that does not rise treated as a finding).
While they are absent, the proof that a working folder was left clean and that
`implementations/Domain_Adaptation` was not touched rests on `git status`, which
over an ignored directory comes out empty **by construction**: it does not prove
containment, it only looks as though it does; and "the suite stayed green" still
passes as evidence of added coverage, when what it proves is that the count
rose. The decision to defer them is recorded in the archived change
`the-skill-that-audits-the-others` and is explicit: *"The budget decision is
made — do not reopen."* The follow-up change that was going to collect them was
never created, and that note pointed at nothing; this paragraph replaces it.

---

### 12. `upgrade-project` — the upgrade, reachable from inside the workspace

A workspace is not a checkout. `smith init` copies a release's skills, renders
its slash commands and agents for every harness, and records which release the
workspace received in `.papersmith/version`. None of that is live: when the
installed distribution moves ahead, the workspace keeps the release it was born
with until someone upgrades it.

This skill is the in-workspace surface for that upgrade. It exists because the
work was reachable only from a terminal, so an agent working inside a workspace
could see that it was stale and could not act on it.

**It performs no upgrade of its own.** Every byte written is written by
`smith upgrade`, and that is deliberate: the upgrade is not a file copy. It is
a kit copy, a symlink repair, a re-derivation of every projection, an orphan sweep
over previously baselined dynamic paths, and an ordered run of artifact migrations
-- with the version marker written last, and only when the artifacts actually
reached that version. A reimplementation here would be a second answer to all of
that, and two answers that can disagree are worse than one that can be wrong. So
the skill decides whether to call the CLI and with which arguments, and reports
what it said. It also never decides to upgrade on its own: a stale workspace is a
fact to report, and moving it is the operator's call.

**Preflight, before anything is written.** Two conditions, both of which fail
better before a write than during one.

- **Is this a workspace?** `.papersmith/manifest.json` must exist. The CLI checks
  it too, but checking here lets the refusal name the directory the user is
  actually in. When it is absent, the answer is that this directory was not
  created by `smith init`, and `smith init .` is what creates one.
  Running `init` as a recovery is not offered: initializing a directory somebody
  believed was already a workspace is how a misunderstanding becomes a tree of
  files.
- **Is the CLI reachable?** `smith --version`, then
  `python -m papersmith.cli --version`. The module path matters: it is
  `papersmith.cli`, not `papersmith`, because the package ships no `__main__.py`,
  and `python -m papersmith` fails with a message that looks like a broken install
  and is not one.

**The verbs.** `plan` runs `smith upgrade . --plan-migrations` and writes
nothing. It previews migrations only, and the flag is deliberately not called
`--dry-run` for that reason: the kit copy, the projections and the orphan sweep are
not previewed and have no preview at all. `apply` runs `smith upgrade .` with
the flags that matter — `--tools` replaces the active harness set, `--force`
rewrites kit files whose hashes already match, `--no-migrate` syncs files and leaves
the version marker where it was, and `--allow-downgrade` installs an older kit over
a newer workspace and is deliberately separate from `--force`. `status` reports the
recorded version against the installed one, and is preferred over reading
`.papersmith/version` directly, because the marker is a claim about artifacts and
`status` is where that claim is interpreted.

**What is never overwritten.** The upgrade preserves authored work by pattern. Read
the set from `PRESERVE_PATTERNS` in `src/papersmith/core/manifest.py` rather than
from a list restated here: a roster copied into prose is a roster that drifts the
first time the real one changes. When asked whether an upgrade is safe, state the
limit: there is **no backup and no dry run for files**. A hand-edited file outside
those patterns is replaced by the release's own copy, so the answer for such edits
is to commit them first.

**Reading the result.** The report names the workspace, the version and the count
of changed files, then four warnings rather than failures: a kit file that could
not be written, an orphan that could not be deleted, a blocked harness `skills`
symlink, and a recorded version that did not advance. Exit codes are `0` success,
`1` a user error, `2` a source error, `4` a migration failure. An upgrade that
printed a migration failure and exited 4 did not succeed, and a summary that calls
it done is the outcome this skill must never produce.

---

### 13. `datasets` — data the experiments can stand on, and why it may be used

**What it is for.** A proof of concept should never wait on a download, so a
**seeded toy set** comes first and always. The real dataset comes second, and the
questions that matter about it are not technical: may we use it, may we
redistribute it, is it what it claims to be, and is the split the one the paper
reports? Each answer is written to disk —`datasets/registry.json` and one folder
per dataset— so a later session reads it instead of deciding it again.

**What it receives and what it hands on.** It receives a research question or a
paper. It hands both experiment stages one official subject-wise preparation
(`datasets/<slug>/splits.json` and `PREPARATION.md`, tied to the source sha256),
which neither stage re-splits in its own code, and it hands `remote-execution`
the registry `generate-job --dataset <slug>` reads through `job_input()`.

**What it needs first.** Python 3.10+ and the standard library: no virtual
environment, no API key. The network is used only by `search` and `publish`;
publishing needs the official `kaggle` client in the operator's environment,
which reads its own token. This skill never reads, stores or prints it.

**The stages it declares.** Read from `OBJECTIVE_FLOW` in
`scripts/datasets_cli.py`, held equal to `SKILL.md` by a test.

| Stage | What it establishes |
|---|---|
| `toy` | a seeded synthetic set exists, so the proof of concept never waits on real data |
| `sourced` | candidate real datasets were searched for, each hit on disk with its URL and date |
| `licensed` | the source license was read and mapped to a decision before any data moves |
| `checked` | shape, gaps, balance and subject structure are measured in `qc.json` |
| `prepared` | one versioned subject-wise split both experiment stages read |
| `published` | the prepared set sits on the remote dataset host, private unless made public on consent |

**Three stops are a person's, and the CLI enforces each one:** overriding a
refused license (`--override "<reason>"`, recorded), consenting to an upload
(`publish --consent <slug>`, per dataset), and consenting to make it public
(`--public --consent-public <slug>`, a second token). An agent never types any
of them on its own initiative.

**The verbs.** `python3 skills/datasets/scripts/datasets_cli.py <verb>`:
`synth` (a seeded toy CSV, or the `capacity` family of EEG replicates that tests
what a classifier can represent), `search` (Kaggle, Hugging Face Hub, OpenNeuro
and Zenodo, every hit recorded), `license`, `own` (the operator's own data,
registered with their data-use statement, `--by` naming them, instead of a
license classification), `dictionary init|check` (`datasets/<slug>/dictionary.json`:
per column its type, unit, range or levels, missing codes, description and PII
flag), `qc` (checked against the dictionary when one exists: out-of-range values,
unknown levels, type mismatches, undeclared or absent columns and PII columns,
with counts and row numbers but never a PII value), `deidentify --slug --by <operator> --statement "<how>"` (records how the PII columns the dictionary flags were removed or transformed, bound to those columns and to the sha256 of every registered file; `publish` refuses, `pii-not-deidentified`, a dataset whose dictionary flags PII, or ever flagged it (`pii_columns_seen`), until that record is current; the agent never records it on the operator's behalf), `deposit --slug --repository <name> --identifier <DOI or PID> --license <licence> --by <operator> [--scheme doi|handle|ark|accession] [--url] [--version] [--date]` (records the deposit the operator made, bound to the sha256 of every registered file (G-DEPOSIT); refused unless the licence decision is `allowed`, PII has a current `deidentify` record and every file exists; `status` reports it stale on `file-changed`, `file-added` or `file-missing`; it never uploads and the agent never records a deposit on the operator's behalf), `prepare` (stratified group
k-fold by subject; `--seeds` for repeated cross-validation), `publish` (a dry run
without consent) and `status`. The `dataset-scout` agent runs the search and
license stretch, and `dataset-curator` the rest.

**What it never does.** It never records an own-data statement on the operator's
behalf, never publishes without the operator's consent token,
never makes a dataset public on one token, never splits a subject across folds,
and never decides on the operator's behalf whether a recording holds personal
data: that check is the operator's responsibility.

---

### 14. `experiment-diagrams` — one figure per approval, validated by a person

**What it is for.** An approval is a document; a reader checks it faster as a
picture. When a product's proof of concept is approved (`AGREED.md`) and again
when its full experiments are (`Experimental_AGREED.md`), this skill draws one
TikZ diagram of each —`poc` and `experiments`— stating the experiment's single
scientific claim along one reading spine, compiles it to PDF and PNG and reviews
the picture against a fixed design discipline, grayscale included.

**What it receives and what it hands on.** It reads whether the approval markers
exist and the protocol they name; it never edits them. It hands the dashboard's
Experimentos tab the PNG to validate, and it hands `remote-execution` the
validation record `<Name>/diagrams/<kind>.validated.json`, which holds the PNG's
SHA-256: `submit` (rehearsals included) refuses `DIAGRAM_NOT_VALIDATED` while an
approved kind's diagram is not `validated`, and `preflight`'s `diagrams` row says
so before any remote hour.

**The verbs.** `derive` drafts the spec from the product's evidence, `render`
writes `.tex`, `.pdf` and `.png` (and drops any earlier validation, so a diagram
drawn again is validated again), `status` reports each kind as `absent`,
`pending`, `validated` or `stale` and how it was validated, and `validate` records
the operator's approval given in the conversation, with the operator's words
verbatim and the hash of the PNG that was shown.

**What it never does.** It never validates a diagram on its own initiative: the
operator does, with **Validar diagrama** in the dashboard or by approving that
diagram explicitly in the conversation. It never writes the approval markers,
never runs an experiment, and never writes outside `<Name>/diagrams/`.

---

### 15. `hyperparameter-search` — a fair search, recorded so it can be read

**What it is for.** A search for the settings an experiment leaves open, run so
that the comparison it feeds stays fair and recorded so that a reader sees what
the search found, not only the value it chose. It is not a default step: it runs
only when the experimental deliberation judged it worthwhile and the protocol
declares it.

**What it receives and what it hands on.** It receives the protocol's declared
search as `<Name>/hpo/plan.json` and, for the estimate, the timing probe's
`Results/timing.json` (schema 1 or 2). It hands the dashboard, per arm and outer
fold, `Results/hpo/<study>/summary.json` with importance, contour and
optimization-history figures.

**What it needs first.** The CLI is stdlib-only. The studies run with Optuna,
which, with matplotlib, is installed in the **target's own venv** and nowhere
else: `report` runs under that interpreter and refuses `optuna-missing` when it
cannot import them.

**The stages it declares.** Read from `OBJECTIVE_FLOW` in `scripts/hpo_cli.py`.

| Stage | What it establishes |
|---|---|
| `planned` | `plan` accepts the plan: one trial budget for every arm, a seeded sampler, a search nested inside each outer fold, nothing the experiments test tuned, the importance evaluator named |
| `searched` | one study per arm and outer fold, `<arm>-fold<k>`, ran into `<Name>/hpo/studies.db` |
| `reported` | `report` wrote every study's summary and figures, and `status` read them back |

**Two stops are a person's:** whether to search at all, which the deliberation
decides, and the launch, which goes through `remote-execution` behind the
operator's consent and gate like any full run.

**The verbs.** `python3 skills/hyperparameter-search/scripts/hpo_cli.py`
`plan` (validates the plan; with `--timing`, estimates its cost per host or, on a
schema 2 record, per candidate), `report` and `status`.

**What it never does.** It never launches a search, never tunes what the
experiments test, and never reads importance or contours as a hypothesis test:
they describe the search, and the experiments' own significance tests stay the
only evidence.

---

### 16. `remote-parallelism` — where a stage runs, decided by measurement

**What it is for.** Splitting a campaign over several remote accounts is not
free: every session pays a setup, every account has a weekly quota and a session
limit, and every extra machine is one more place the numerics can drift. This
skill answers, with **measured** numbers and a stated threshold, whether a split
is worth it, where a proof of concept or a full experiment should run —local or
cloud, CPU or GPU, how many processes or accounts, which batch and loader
settings— and how a project's remote steps line up.

**What it receives and what it hands on.** It receives the target's
`Results/timing.json`, written by its own timing probe, and the team's accounts
(`smith team list`). It hands the operator a verdict or a plan, and it hands
`remote-execution generate-jobs --from-schedule` a `schedule` output. It reuses
`remote-execution`'s placement and launch gate and **never places, generates or
launches anything**: a verdict here is never launch authorization.

**What it needs first.** Python 3.10+ and the standard library: no network, no
credentials. The timing probe, `scripts/timing_probe.py`, runs under the
target's own interpreter.

**The stages it declares.** Read from `OBJECTIVE_FLOW` in
`scripts/parallelism_cli.py`.

| Stage | What it establishes |
|---|---|
| `measured` | per-unit duration comes from a pilot, setup from a rehearsal, and the accounts' limits and quota are recorded with their date |
| `assessed` | `assess` turned those measurements into a verdict with its threshold stated, recorded in the tree it concerns |
| `planned` | every reproducibility checklist item holds for the split the verdict calls for |

**Two stops are a person's:** the launch, and which owners take part —one
account per person per service, each attested with `smith team add --attest`.

**The verbs.** `python3 skills/remote-parallelism/scripts/parallelism_cli.py <verb>`:

| Verb | What it answers |
|---|---|
| `assess` | is one campaign worth splitting? `split-first`, `do-not-mix`, `parallelize` (more than one eligible owner, a speed-up of at least 1.5, at least 30 saved minutes and no account over quota) or `single-account`, with every threshold in the output |
| `estimate` | how long each stage (`poc`, `full`) takes per host, as a ±20% range from the timing probe; a stage over 20 local minutes runs on a cloud host, and a proof of concept fits 5 hours where it runs |
| `plan` | where and how to run a stage: every measured candidate competes, and the pick is the smallest makespan upper bound, then the fewest accelerator hours, then the CPU, then local |
| `schedule` | which service each remote step runs on and how its units spread over that service's accounts, honouring `requires`, for the smallest makespan |
| `checklist`, `stamp-fields` | the reproducibility checklist and the shard stamp fields a split declares |

**The timing probe.** One epoch per candidate and setting —batch size, loader
workers, pin memory, prefetch, threads, dtype, raw or cached data— with
`local-cpu-<N>` timed as N concurrent processes, each epoch split into load and
compute time, and each candidate capped in time (300 s by default). It writes
only `Results/timing.json` as **schema 2**: a `candidate` per measurement, its
settings, `loadSeconds`/`computeSeconds`, and per-host `cpuCount`, `ramGB`,
`mps`, `cuda`. Schema 1 records keep loading with unchanged outputs. A candidate
of another host is refused before anything runs, and the probe never picks a
device: a target reads it from the plan's measured recommendation.

**A GPU is never the default.** An accelerator is recommended only when it beat
a measured CPU option on makespan, and `reason` names that CPU. With no CPU
measured, or every measured CPU faster, the stage reads `status:
needs-measurement`, recommends nothing, shows the leader as `provisional` and
lists the CPU candidates to measure under `measureFirst`, each with its probe
command. Every candidate the record lacks is listed as `unmeasured`, never
extrapolated from another host, and `representationAdvice` recommends a cached
data form when waiting on data takes more than 40% of an epoch.

**Sessions, quota weeks and queues.** A unit plus its setup must end inside 80%
of a session's limit. `plan --resumable --checkpoint-minutes <minutes>` (and a
resumable step in `schedule`) costs a longer unit as chained sessions on the
same account, each paying the setup again. `schedule` and `plan` spend each
account's weekly quota as they place units: a session that would overrun it
waits for the next reset, and `quotaWeeks` and `quotaWaitMinutes`
(`quotaWaitSeconds` in `plan`) report the wait. Both also report the **queues**
`remote-execution distribute` launches —one `{account, slot, units, sessions,
minutes}` per slot, in the launch's place order— and `queueMakespanMinutes`.

**What it never does.** It never submits, generates a job or reads a
credential, never pools timing across machines, and never splits a campaign by
arm.

**Diagram.**

```mermaid
flowchart TD
    A["timing_probe.py under the target's interpreter"] --> B["Results/timing.json (schema 2)"]
    B --> C["estimate: a range per stage and host"]
    B --> D["plan: every measured candidate competes"]
    D --> E{"Was a CPU measured and beaten?"}
    E -- No --> F["needs-measurement: measureFirst lists the probes"]
    E -- Yes --> G["recommended option, with its reason"]
    B --> H["schedule: one service per step, queues per slot"]
    H --> I["remote-execution generate-jobs --from-schedule"]
    G --> J["the operator authorizes the launch"]
    I --> J
```

---

### 17. `math-tutor` — understanding the mathematics, checked

**What it is for.** The dashboard's math panel shows a paper's equations; it does
not make anyone understand them. This tutor works with the reader's own
hand-written pages —a diagram, a derivation— and leads them, one question at a
time, to where they can justify the paper's novelty with the mathematics.

**What it receives and what it hands on.** It reads the equations and novelty
card the panel shows (`GET /api/model/math`: the latest proposal revision's
display blocks, or `.papersmith/model_spec.json`), the thread so far and the
images attached to the turn. It hands back one structured turn: the image read
back as LaTeX, a hint, one question, an assessment and the link to the novelty.

**How it runs.** From the dashboard's *Mapa Conceptual & Modelo* tab, where each
turn runs the `math-tutor` agent headless with read-only tools, or from any
harness as `/math-tutor`. Each turn rates understanding on a fixed 0–4 scale
(`reconoce`, `explica`, `deriva`, `justifica`) with evidence quoted from the
reader. The thread and the uploaded pages live in `.papersmith/math-tutor/`,
which the workspace's `.gitignore` ignores: they are the reader's own.

**What it never does.** It never writes to the workspace, never invents the
paper's mathematics when there is none, and never grades without evidence quoted
from the reader's own words or drawing.

---

### 18. `experiments-tutor` — each experiment decision, questioned before a reviewer does

**What it is for.** The Experimentos tab shows what was planned and what was
measured; it does not say whether the plan holds. This tutor works through one
decision at a time —network architecture, hyperparameters and their search,
ablations, significance tests, the toy set's purpose, training strategies, upper
bounds (*techos*), the methods compared and their implementation, validation and
leakage, compute budget, reproducibility— until the operator can defend each
choice.

**What it receives and what it hands on.** Before it speaks it reads a
size-capped digest of the experiments (`GET /api/experiments`: the latest
protocol and, per product, its kind, significance rows, search summaries, table
headers, timing, run counts and diagrams, plus the datasets registry) and the
files that digest names: the protocol, each `AGREED.md` and
`Experimental_AGREED.md`, and the target's `src/`. It hands back one turn: a
hint, one question, an assessment of the design on a fixed 0–4 scale
(`declarada`, `justificada`, `controlada`, `defendible`) with quoted evidence,
the paths it read and the risks it sees. A change of decision comes back as a
draft for `/experimental-deliberation`, which holds the gate; the dashboard's
**Deliberar este cambio** types it into the CLI assistant without pressing Enter. It can
also explain and question a product's results discussion (verdicts, tests, novelty,
qualitative readings) without inventing numbers.

**How it runs.** From the Experimentos tab, where each turn runs the
`experiments-tutor` agent headless with only `Read`, `Glob` and `Grep`, or from
any harness as `/experiments-tutor`. The thread lives in
`.papersmith/experiments-tutor/`, which the workspace's `.gitignore` ignores.

**The safeguards.** Numbers are measured, never supplied: with no result on
disk the tutor says "nothing measured yet". It never reads a credential store,
`.papersmith/team.json`, a `.remote-execution/` file or a token; in the
dashboard the headless run also carries those places as `Read(...)` deny rules,
so the CLI itself refuses the read.

**What it never does.** It never edits the protocol, an approval, the code or a
result, and never decides a change on the operator's behalf.

**Diagram.**

```mermaid
flowchart TD
    A["Operator: a decision area, a mode, a question"] --> B["Digest of the experiments, size-capped"]
    B --> C["experiments-tutor agent: Read, Glob, Grep only"]
    C --> D["One turn: hint, one question, assessment 0-4, evidence, risks"]
    D --> E{"Should a decision change?"}
    E -- No --> A
    E -- Yes --> F["Draft for /experimental-deliberation"]
    F --> G["The deliberation's gate: the operator decides"]
```

---

### 19. `journal-finder` — a journal chosen on evidence, a template adapted on approval

**What it is for.** A paper is ready to leave the lab when its text is settled;
where it goes is a separate decision, and a hunch is a poor basis for it. This
skill turns the paper's own title, abstract, keywords and references into a
ranked shortlist of journals that already publish work like it, in a quartile
range the operator chooses, and lets an agent read what each journal says about
its own scope. `--scope national` (the PDF tab's International / National
selector) ranks Colombian journals of the bundled Publindex IBN 2026 list
instead (`data/publindex-ibn.json`): only categories A1, A2 and B, each with its
measured submission-to-publication time read from the journal's own site and
the languages it receives; a Spanish-only journal points to the `translate`
step of `paper-writing`. International quartiles come from the bundled SCImago
2025 snapshot. Nothing is ever submitted and no editor is contacted.

**What it receives and what it hands on.** It reads `paper/main.tex` (`\title`,
the `abstract` environment, `\keywords` or a keywords block; else the title and
abstract files under `paper/sections/`) and `paper/refs.bib`, and asks OpenAlex
for works like the paper (when OpenAlex cannot answer, free Crossref, Europe PMC
and DOAJ calls take its place). It hands back `paper/journal-candidates.json` (schema
1) and, after the agent reads each journal's aims-and-scope page,
`paper/journal-candidates.md`. The chosen journal then passes to the `venue`
verbs of `paper-writing` (section 9), which adapt the manuscript to its template
under `paper/venues/<slug>/`.

**How it runs.** `/journal-finder Q1-Q2 [--oa-only] [--max-apc <usd>]
[--max-review-days N] [--limit N] [--source auto|asta|openalex|crossref]
[--include-unknown-quartile]`, or from the dashboard's *Previsualización
PDF* tab: the *Revistas sugeridas* block takes the quartile range, the
open-access, APC, review-time and limit filters, a source selector (Auto,
OpenAlex, Crossref) and a toggle to include journals of unknown quartile, and
either runs the search (*Buscar revistas*, `POST /api/journals/search`, whose
body carries `source` and `include_unknown_quartile`; *Forzar actualización*
adds `no_cache` so that one search skips the response cache) or types the same
command into the CLI assistant (*Analizar con agente*). After a search the
block shows which providers answered, a banner with the reason when the
fallback chain was used, the count of journals excluded for an unknown
quartile, and a source badge per row. The range is a single
quartile or an ascending contiguous one, case-insensitive; the default
`--limit` is 15, the maximum 50. The routes behind the block are in
[cli.md](cli.md#smith-ui-dir).

**The verbs** of `skills/journal-finder/scripts/journal_cli.py` (standard library
only, one JSON object on stdout):

| Verb | What it does |
|---|---|
| `search --workspace <dir> --quartiles <range> [--oa-only] [--max-apc N] [--max-review-days N] [--limit N] [--source auto\|openalex\|crossref] [--include-unknown-quartile] [--sjr <csv>] [--out <path>] [--no-cache]` | Reads the paper, searches OpenAlex (or, per `--source` and availability, the free fallback providers) for works like it, keeps the journals they appeared in (and those the paper cites), fetches each journal's record, scores the fit, attaches the quartile and the review-time estimate, filters, ranks and writes `paper/journal-candidates.json` |
| `sjr-import --file <path> [--year YYYY]` | Validates a SCImago "Download data" CSV (semicolon or comma delimited, decimal commas; the columns `Title`, `Issn`, `SJR`, `SJR Best Quartile`, `Categories`, `Publisher`) and stores it as `~/.cache/papersmith/sjr/scimagojr-<year>.csv` |
| `status --workspace <dir>` | Read-only: the candidates file's summary and the SJR file in use, or none |

**The inputs.** The paper's title or abstract (without either, `PAPER_ABSENT`);
the quartile range; optionally an SJR file; optionally a contact email, an
OpenAlex key and a Semantic Scholar key.

**The providers and the fallback chain.** OpenAlex now requires a free API key
for real use; keyless calls are a small demo allowance. With the operator's Asta
key (Ai2; smith ui's Doctor → API keys or `smith keys set asta`), Asta's relevance
search picks the works like the paper first (`query.search_mode: asta-relevance`)
and OpenAlex then describes their journals; `--source asta` requires that key. `--source` chooses what
answers:

- `auto` (the default) asks OpenAlex first. When it is unavailable (no
  response, a `429` for a spent quota, a `401`/`403` because a key is required,
  a 5xx, a network error, or no journal record fetched) the search continues
  with the fallback chain instead of refusing and says so:
  `fallback: {used: true, code: "openalex-unavailable", reason}` and a note
  that points to the OpenAlex key. A bad request or the total deadline is still
  a refusal.
- `openalex` keeps the old behaviour: `NETWORK_UNAVAILABLE` when OpenAlex is
  unavailable.
- `crossref` skips OpenAlex (`fallback.code` is `requested`).

The chain, per signal:

- *Similar works.* Crossref `/works` with a quoted-phrase query per facet,
  journal articles of the last six years, in the polite pool (the contact email
  travels as `mailto`; at most three list requests per second). Europe PMC
  `/search` is queried and merged into the same aggregate when the paper looks
  biomedical: a keyword, or a phrase of the application facet, contains a
  biomedical word (EEG, clinical, disease, neuro..., brain, cancer, ...); the
  method facet and the abstract never trigger it, and `query.fallback.europepmc`
  reports `queried`, the `matched` words and the rule. Semantic Scholar
  `/graph/v1/paper/search` (venues with an ISSN) is queried only when
  `SEMANTIC_SCHOLAR_API_KEY` is set, sent in the `x-api-key` header and never
  stored or cached. A work found by several providers or facets counts once (by
  DOI, else title and year); journals aggregate by normalised ISSN, else by
  normalised container title; journal articles only, up to three examples each.
- *Cited venues.* The DOIs of `paper/refs.bib` resolve through Crossref
  `/works/<doi>`; a reference that names a journal matches, by normalised
  title, a journal the search already found. A name never creates a journal.
- *Journal record.* The imported SJR file (publisher, h-index, quartile,
  categories); DOAJ for open-access state, APC (`doaj.has_apc`, `doaj.apc_max`
  with every price and currency, `apc_usd` only for a USD price, `0` when DOAJ
  lists the journal without APC), review process and subjects; Crossref
  `/journals/<issn>` for a publisher nobody else named. A journal absent from
  DOAJ reads `is_in_doaj: false`, `is_oa: null`, `apc_usd: null` (absence proves
  nothing about access); if DOAJ itself failed, `is_in_doaj` is `null`. So
  `--oa-only` drops journals DOAJ does not list.
- *Topic overlap.* Without OpenAlex topics the signal compares the content words
  of the paper's keywords and facet phrases with the journal's SJR categories
  and DOAJ subjects (`query.scoring.topic_overlap_basis` is `"subjects"`, against
  `"openalex-topics"` on the OpenAlex path). A journal with neither scores 0, and
  the signal drops out when it is 0 for every journal, as usual.

What the fallback lacks: OpenAlex topics, `mean_citedness_2yr`, the proxy
quartile and the OpenAlex budget line. Every output says so, and nothing from the
fallback is presented as OpenAlex.

**The fit score.** Three signals, each normalised to 0..1 over the journals
evaluated and exposed per candidate as `fit`:
`fit_score = 0.45 * similar_works + 0.3 * cited_in_paper + 0.25 * topic_overlap`.
`similar_works` counts works like the paper that the journal published (one
OpenAlex query of quoted key phrases joined by `OR`, last six years);
`cited_in_paper` counts the paper's references published there; `topic_overlap`
compares the paper's OpenAlex topic distribution with the journal's. A signal
that is zero for every journal drops out and the other weights are rescaled;
`query.scoring` records the formula, the weights in force and the components
that are `active`, so every `fit_score` that carries no gate can be rebuilt as
`round(sum(weights[k] * fit[k]), 4)`.

**The facets and the application gate.** A paper that applies a method to a
domain must not be ranked by the method alone. The application is the title's
tail after its first ` for `, ` applied to `, ` towards ` or ` toward `
(`query.facets.tail`); each key phrase belongs to the application facet when it
shares a word with that tail (or comes from a keyword that does) and to the
method facet otherwise. With both facets present each gets its own `OR` query of
at most five phrases and half of the works budget (`query.facets.queries`).
Every candidate reports `facets`: `method` and `application` (the distinct works
each facet found there), `application_topic_overlap` and `gate`. A journal none
of whose similar works matched an application phrase and whose topics overlap
the application works' topics by less than 0.05 has its `fit_score` multiplied
by 0.5 (`gate: 0.5`, `query.scoring.facet_gate`) and the flag
`no-application-evidence`; it still appears. A title without such a marker has
one facet and no gate. The other flags are `apc-unknown` (an APC limit was set
and the journal's APC is unknown) and `review-time-unknown` (a review-time limit
was set and the journal has no public data).

**The OpenAlex key and its budget.** Keyless OpenAlex is a demo allowance of
USD 0.10 per day, shared by everyone behind one IP address. A free key (checked
against OpenAlex's help pages on 2026-10-31) takes an account at
<https://openalex.org/signup> with a verified email, then the key from
<https://openalex.org/settings/api-key>, saved in smith ui's Doctor → API keys or with
`smith keys set openalex` (an exported `OPENALEX_API_KEY` still wins); it gives
USD 1 per day of usage, ten times the keyless budget. The skill never asks for
the key on the operator's behalf and never prints it. OpenAlex prices: fetching
a record by id is free, a list with a filter costs USD 0.10 per 1,000 requests
and a search USD 1 per 1,000, so a day is roughly 1,000 searches or 10,000
filtered lists. Rate limits: 30 requests per second with a key (10 without),
and 5 per second for searches with more than 5 boolean operators. The budget
resets at midnight UTC, a refused request costs nothing, and the data is CC0.
The finder's cost per search is an estimate from its call pattern, not a
measurement: about two search-priced calls for similar works, up to 15 more when
references name journals without a DOI, up to 4 DOI-batch lists and, for each
journal without an SJR row, two filtered lists for the proxy quartile (up to
about 130), which is roughly USD 0.01 to 0.04, less with an imported SJR file.
`api_calls.budget` reports what OpenAlex says is left.

**Calls and the cache.** A search spends part of that budget. Successful answers
of every service are kept in
`~/.cache/papersmith/journal-finder/http/` (`PAPERSMITH_JOURNAL_CACHE_DIR`
overrides the directory), keyed by the request without credentials or contact
email: a request with a `search` or `term` parameter is reused for one day, any
other lookup for seven. Errors are never stored, a cache that cannot be read or
written is just a miss, and `--no-cache` neither reads nor writes it.
`api_calls` in the output reports `made` and `cached` in total and per service
(`openalex`, `crossref`, `pubmed`, `europepmc`, `doaj`, `semanticscholar`), `cache` (`enabled`, `dir`) and `budget`:
`state` is `ok` (the answers carried `x-ratelimit-remaining-usd`), `exhausted`
or `unknown`, with `remaining_usd`, `limit_usd` and `retry_after_seconds` when
known. A `429` that asks for a wait of more than 60 seconds is a spent quota,
not a burst: the CLI does not retry it. On the first search `--source openalex`
refuses with `NETWORK_UNAVAILABLE` and a message that names the wait and
`OPENALEX_API_KEY`, while `auto` continues with the fallback chain; later in a
search that step degrades with a note and `budget.state` reads `exhausted`.

**Where the quartile comes from.** `sjr`: the SCImago file the operator imported,
matched by any ISSN, never by title. scimagojr.com sits behind a browser
challenge, so the forge never scrapes it: the operator downloads the CSV once
from <https://www.scimagojr.com/journalrank.php> and imports it with
`sjr-import` or the panel's upload; the latest imported year is used, and a file
older than two years adds a note. `openalex-proxy`: with no SJR file, or for a
journal not in it, the share of OpenAlex journals of the same field with a
higher 2-year mean citedness maps to Q1..Q4, provided OpenAlex answered. It
approximates a citation percentile, is **not** an SJR quartile, and travels
labelled with every row. `unknown`: no SJR row and no proxy, which is every
journal outside the SJR file when OpenAlex did not answer, because no other free
source gives a quartile. Then `quartile` is `null`, `quartile_source` is
`"unknown"`, and a note names `sjr-import` and `OPENALEX_API_KEY` as the two ways
out. The quartile range filter excludes those journals by default and counts
them in `excluded_count` and `excluded_reasons.quartile_unknown`;
`--include-unknown-quartile` keeps them, flagged `quartile-unknown`, ignoring
the range for them.

**The review-time estimate.** Per candidate, `review_time`: the median and
quartiles of the days between `received` and `accepted` over the journal's
latest 40 research articles of the last three years. The chain is Crossref
`assertion` entries, then PubMed `esummary` history, then `source: "none"`;
fewer than five dated articles also reads as `none`, with `n` kept. It
estimates submission-to-acceptance, revision rounds included, not the time to
first decision, and a failing source degrades to `none` rather than failing the
search. The journal's own declared time to first decision may be added by the
agent to the markdown only with the page URL and labelled "declared by the
journal", never in place of the computed one.

**The refusals.** One JSON object `{"ok": false, "error": CODE, "message": ...}`,
exit 2, nothing written:

| Code | When |
|---|---|
| `QUARTILE_RANGE_INVALID` | the range is not `Q1`, `Q2-Q3`, `Q1-Q4`... ascending and contiguous |
| `PAPER_ABSENT` | no title and no abstract can be read |
| `NETWORK_UNAVAILABLE` | `--source openalex`: OpenAlex cannot be reached within the bounded retries and deadline, or its daily quota is spent (a `429` with `Retry-After` over 60 s; the message names `OPENALEX_API_KEY`). `auto` and `crossref`: the fallback providers could not be reached either, or the total deadline passed |
| `SJR_FILE_INVALID` | the CSV lacks a required column, is empty, or has no year |
| `FILTER_INVALID` | `--limit`, `--max-apc` or `--max-review-days` is not a valid number |
| `WORKSPACE_ABSENT` | `--workspace` is not a directory |
| `CANDIDATES_UNREADABLE` | `status` found a `journal-candidates.json` that is not valid |
| `USAGE` | a flag or verb the CLI does not know |

**The outputs.** `paper/journal-candidates.json`: `generated_at`, `source`,
`providers` (`similar_works`, `cited_venues` and `metadata`, each the list of
providers that answered, in the order openalex, crossref, europepmc,
semanticscholar, sjr, doaj; and `quartile`: `sjr` when any candidate has an SJR
quartile, else `openalex-proxy` when any has a proxy, else `unknown`),
`fallback` (`used`, `code`: `openalex-unavailable` or `requested`, `reason`),
`query` (title, keywords, terms, phrases, `search_mode`, `facets`, `topics`,
`cited`, `fallback`, `scoring`), `quartiles`, `filters`
(`include_unknown_quartile` among them), `quartile_source_summary`, `sjr`
(`file`, `year`, or null), `candidates`, `excluded_count`, `excluded_reasons`
(`record_unavailable`, `quartile_unknown`, `quartile_range`, `not_oa`,
`apc_above_max`, `review_time_above_max`), `notes` and `api_calls`. Each
candidate carries `rank`, `fit_score`, `fit` (`similar_works`, `cited_in_paper`,
`topic_overlap`), `facets`, `similar_works_count`, `similar_works` (up to three
examples with title, year and DOI), `cited_in_paper_count`, `topics`,
`quartile` (`null` when unknown), `quartile_source`, `sjr` (value, year, best
quartile, and the categories as `{name, quartile}`) or `proxy`, `is_oa`,
`is_in_doaj`, `apc_usd`, `doaj` (`has_apc`, `apc_max` as `{currency, price}`,
`review_process`, `subjects`), `h_index`, `mean_citedness_2yr`, `review_time`,
`sources` (the providers that contributed that journal) and `flags`
(`quartile-unknown` joins the others).
`paper/journal-candidates.md`, written by the agent: per journal, why it fits
(quoting the paper and the journal's scope), scope risks, OA and APC, the
quartile with its source and the review time; it never changes the CLI's
numbers.

**Environment variables.**

| Variable | Effect |
|---|---|
| `PAPERSMITH_CONTACT_EMAIL` | Optional polite `mailto` (Crossref's polite pool), User-Agent and NCBI `email`; never hard-coded and sent only when set |
| `OPENALEX_API_KEY` | Sent to OpenAlex only when set. Keyless calls are a demo allowance (USD 0.10 per IP per day); a free key from openalex.org/settings/api gives USD 1 per day. The quota refusal and the fallback note name this variable |
| `SEMANTIC_SCHOLAR_API_KEY` | Enables Semantic Scholar in the fallback chain; without it that provider is not queried at all. Sent in the `x-api-key` header, never cached or printed |
| `ASTA_API_KEY` | Ai2's Asta: with it (or the same key saved with `smith keys set asta` / smith ui), Asta's relevance search picks the works like the paper and joins the fallback chain first; without it Asta is not queried at all. Sent only in the `x-api-key` header, never in a URL, the cache or the output |
| `PAPERSMITH_ASTA_URL`, `PAPERSMITH_ASTA_DEADLINE` | The Asta endpoint (tests point it at a stand-in) and the wall-time bound of one Asta call, 60 s by default (its keep-alive pings never end a stalled call on their own) |
| `PAPERSMITH_JOURNAL_CACHE_DIR` | The response cache's directory (default `~/.cache/papersmith/journal-finder/http`) |
| `NCBI_API_KEY` | Sent to PubMed only when set (the CLI stays under three requests per second either way) |
| `PAPERSMITH_SJR_DIR` | The directory of the imported SJR files (default `~/.cache/papersmith/sjr`) |
| `PAPERSMITH_OPENALEX_URL`, `PAPERSMITH_CROSSREF_URL`, `PAPERSMITH_PUBMED_URL`, `PAPERSMITH_EUROPEPMC_URL`, `PAPERSMITH_DOAJ_URL`, `PAPERSMITH_SEMANTICSCHOLAR_URL` | Override the base URLs (the tests point them at local fakes) |
| `PAPERSMITH_HTTP_TIMEOUT`, `PAPERSMITH_HTTP_RETRIES`, `PAPERSMITH_HTTP_BACKOFF` | Per-request seconds (default 15), retries on 429/5xx/transport errors (default 3), first backoff in seconds (default 0.5, doubling) |
| `PAPERSMITH_JOURNAL_DEADLINE`, `PAPERSMITH_JOURNAL_MAX_WORKS` | Total seconds for one search (default 300) and works read from OpenAlex (default 200) |
| `PAPERSMITH_OPENALEX_MIN_INTERVAL` | Seconds between OpenAlex calls (default 0.11) |

**What it never does.** It never submits a manuscript, fills a form or contacts
an editor; never asks for an API key on the operator's behalf; never invents a quartile, an impact factor, an APC or an acceptance
rate (no impact factor is reported at all: none of its sources publishes it);
never presents the proxy as SJR; never changes the ranking numbers or hand-edits
`journal-candidates.json`; never scrapes scimagojr.com; and never edits the
paper. Adapting the manuscript to the chosen journal is the `venue` verbs' job
(section 9), behind the operator's approval.

**Diagram.**

```mermaid
flowchart TD
    A["Operator: a quartile range, filters, source"] --> B["journal_cli.py search: OpenAlex works like the paper, else Crossref, Europe PMC, DOAJ"]
    S["SJR CSV the operator imported (optional)"] --> B
    B --> C["paper/journal-candidates.json: ranked, quartile labelled by source, review time"]
    C --> D["Agent reads each journal's aims and scope"]
    D --> E["paper/journal-candidates.md"]
    E --> F{"Operator chooses a journal"}
    F --> G["venue select, requirements, acquire, diff"]
    G --> H{"Blocker findings?"}
    H -- No --> K["venue build: paper/venues/slug/main.tex"]
    H -- Yes --> I["venue-adapter proposes a plan"]
    I --> J["Operator approves the plan, bound to its sha256"]
    J --> L["Text changes through the write loop, one block at a time"]
    L --> G
    J --> K
```

---

### 20. `ui-github` — the dashboard, read-only, on GitHub Pages

**What it is for.** `smith ui` serves a live dashboard on the operator's
machine; a co-author or reader without the workspace cannot see it. This skill
publishes a static snapshot of it to `https://<owner>.github.io/<repo>/`:
every panel's read-only data as files, nothing that runs (no server, no
terminal, no agent, no phase execution).

**What it runs.** `smith ui . --publish-pages --yes [--no-ai-history]
[--snapshot-lang en,es] [--pages-branch gh-pages] [--pages-remote origin]`,
whose steps `docs/cli.md` lists: a fresh snapshot exported outside the
workspace, one orphan commit force-pushed to the Pages branch without touching
the workspace's tree, index or branch, and Pages enabled or repointed with
`gh api`. `$ARGUMENTS` pass through as flags.

**What it asks first.** The site is PUBLIC even for a private repository, so
the skill confirms with the operator the public URL and whether to include the
masked AI history (default yes; `--no-ai-history` leaves it out) before it adds
`--yes`. The paper PDF and figures are published as they are, and the PDF also
opens at `<site>/paper.pdf`.

**What it refuses.** A workspace without the remote, a remote that is not on
github.com, a failed export, and a non-interactive run without `--yes`; each
exits non-zero with nothing pushed.

### 21. `systematic-review` — a review paper on an accepted method, with every number on record

**When.** Only in a review workspace (`smith init --kind review`): the paper is
a systematic review, with no proposal and no experiments, reported after the
PRISMA 2020 statement (Page et al., 2021, doi:10.1136/bmj.n71). An
experimental workspace never receives this skill.

**How it runs.** `/systematic-review` drives
`skills/systematic-review/scripts/review_cli.py` (standard library only; every
verb prints one JSON object and a refusal exits 2) through the stages, each
leaving its record under `review/`:

| Verb | Writes | PRISMA 2020 items |
|---|---|---|
| `scope --query` | `review/scope.json`: existing reviews (OpenAlex, `type:review`) | 3 |
| `init`, `protocol check\|approve\|amend` | `review/protocol.json`, `review/protocol.lock.json` (G-PROTOCOL, amendments) | 4, 5, 7, 10, 24 |
| `search --source openalex\|crossref\|europepmc`, `import --file --source --query` | `review/searches.jsonl`, `review/records.jsonl` | 6, 7, 16 |
| `dedupe` | `duplicate_of` on `review/records.jsonl` | 16 |
| `queue`, `screen`, `conflicts`, `kappa` (stages `ta`, `ft`) | `review/screening.jsonl` | 8, 16 |
| `appraise`, `extract` | `review/appraisal.jsonl`, `review/extraction.jsonl` | 9, 11, 17, 18 |
| `prisma`, `flow`, `biblio` | `review/prisma.json`, `paper/Figures/prisma-flow.svg`, `review/biblio.json` | 16 |
| `prioritize [--floor 100 --cap 200 --other-references N] [--apply --criterion E<n> --reviewer <name>]` | `review/prioritization.json`; with `--apply`, final full-text exclusions in `review/screening.jsonl` | 5, 16 |
| `signoff --gate screening\|synthesis --by <operator> [--note]` | `review/signoffs.json`: the operator's screening sign-off (G-SCREENING) or synthesis acceptance (G-SYNTHESIS), with the hash of what was signed | 8, 16 |
| `checklist`, `status` | nothing; reports the 27 items and the records (`status` also the sign-offs) | all |

**Human gates.** The operator approves the protocol before any search and
records every amendment with its reason; the operator is always one of the two
screeners and settles conflicts (`screen --final`), signs the screening off
once every record is decided without conflict and accepts the synthesis once
its PRISMA counts and flow diagram exist (`signoff`, refused before then:
`SCREENING_PENDING`, `SCREENING_CONFLICTS`, `SCREENING_EMPTY` while nothing has
been screened yet, `SYNTHESIS_INCOMPLETE`; a sign-off is current only while
what it signed is unchanged, `SIGNOFF_UNCHANGED` otherwise). The dashboard
(`smith ui`) shows these gates on the review line's ten steps. The agent may be the other
screener and extracts data with the quote that holds each value.

**Writing.** The review section contracts (`sections-review/` in the kit,
served at `sections/` in a review workspace) are written with `/paper-writing`;
they require the `review-registration` declaration and copy every count from
`review/prisma.json`. They add a Background section (definitions, evolution,
open problems) and write the results as a comparative thematic synthesis: one
subsection per theme, sub-themes with a bold label that compare several studies
along one dimension, a closing sentence on what the evidence supports, and one
comparison table per theme. The introduction tells the review's idea, novelty
and key points in one proposal paragraph before the agenda (no RQ labels or
short contribution items), the open problems and the discussion's challenges
are linked paragraphs of six to eight lines with citations, never bold items,
and the methods draw the protocol as a topic-adapted flow diagram
(`protocol-flow`, by `diagram-author`) instead of a table. The paper cites 100
to 200 references, cut with `prioritize` when the search yields more. Their
house style and disqualifiers are measured
on the group's MDPI review A029; the experimental contracts are untouched.

**What it refuses.** A search or a decision on an unapproved or silently
changed protocol, a source the protocol does not name, a full-text exclusion
without a protocol criterion, a decision on a duplicate or a record the
previous stage excluded, an incomplete appraisal, and an extracted value
without its quote.

### 22. `pixelrag` — a figure that ingestion extracted, described as evidence

**When.** After `paper-ingestion`, as a separate pass over an already-ingested
paper (`/pixelrag <ingested paper folder>`). Ingestion writes each figure as an
image file the Markdown references; until pixelrag runs, nothing downstream can
read, cite or reason about what a figure shows.

**Keyless and local.** Like `paper-ingestion`, it calls no model and no network
(decision L8 of #13). The session's own agent looks at the image and writes the
description; `skills/pixelrag/scripts/pixelrag_cli.py` (standard library only;
every verb prints one JSON object and a refusal exits 2) makes it evidence:

| Verb | Does |
| --- | --- |
| `facts --figure <image>` | path, sha256, pixel size, page, the caption and figure number from the ingested Markdown, the text ingestion extracted around it; says when the page has no text layer and that it runs no OCR |
| `record --figure <image> --sha256 <hex> --description <text\|@file> [--markdown]` | refuses a description that is empty, too short or long, speculative, carries Markdown markers, or names a figure number the caption contradicts, and an image whose sha256 changed since `facts`; stores `<image>.pixelrag.json` beside the image |
| `status --paper <folder>` | each referenced figure `current`, `missing` or `stale` |

**Where the description lives.** Beside the image, always, bound to the image's
sha256, so a re-extracted figure reads as stale instead of inheriting a
description of a different picture. With `--markdown` it is also written as a
marker-delimited, idempotent block right under the image reference, and the
`.json` page map's character offsets are shifted so `pdf_fragment.py` keeps
answering with the right text. The full contract is
[`skills/pixelrag/SKILL.md`](../skills/pixelrag/SKILL.md).

### 23. `prompt-gate` — the prompt each skill receives, measured before it runs

**When.** Before every skill above acts on its text: each projected slash
command (`.claude/commands`, `.opencode/commands`, `.pi/prompts`) and the
Antigravity rules (`.agents/AGENTS.md`) tell the agent to score `$ARGUMENTS`
with `prompt_gate check --skill <name>` first; on a pass the skill runs with the
text unchanged, and only on a failure (or when the check cannot run) does the
agent read `skills/prompt-gate/SKILL.md` and continue from its first step. It
can also be called on its own,
`/prompt-gate /<skill> <prompt>`, to debug a prompt before sending it.

**Measure, then judge.** `python -m skills._core.command_center.prompt_gate check
--skill <name>` (standard library; the prompt on stdin or `--text`; one JSON
object) scores the prompt 0-100 from a generic rubric (empty, vague, leftover
example or `<placeholder>`, too short) and the input contract of that skill
(two sentences with the problem and the proposal for `/plausibility`, a path or
URL for `/paper-ingestion`, a figure id for `/figure-review`, a target for the
implementations...). A `critical` issue or a score under 60 fails. On a failure
the agent judges the prompt against a rubric drawn from Anthropic's prompting
best practices, The Prompt Report (arXiv 2406.06608), Google's and OpenAI's
prompting guides, and either **improves** it (an alert, the improved prompt,
the requirements it keeps, and Approve / Edit / Launch as is / Cancel) or
**clarifies** it (up to four questions with options; the answers build the
prompt, which then launches). It never invents a requirement and runs one round.

**In the dashboard.** Each phase box scores its prompt on every launch
(`POST /api/prompt/check`); a failed prompt is held in the box with the alert
and the headless `prompt-reviewer` agent's suggestion or questions
(`POST /api/prompt/review`, through `claude -p`, else `agy`, else `pi`). What the
box launches after the operator's decision carries `[prompt-gate: approved]`, so
the agent does not gate it again. If the check cannot be reached, the box
launches as before and the agent's own gate still applies. The full contract is
[`skills/prompt-gate/SKILL.md`](../skills/prompt-gate/SKILL.md).


### 24. `observational-measurement` — a study of the operator's own data, routed to the records that hold it

**When.** Only in an observational-measurement workspace (`smith init --kind
observational-measurement`, or `smith kind set observational-measurement`
after `/paper-type`): an observational study, a diagnostic or clinical
validation, or a measurement instrument (index, scale, questionnaire), with
no intervention assigned. An experimental or review workspace never receives
this skill.

**How it runs.** `/observational-measurement` owns no script and no record. It
reads the agreed variant (`agreed_variant` in `.papersmith/paper_type.json`)
and its reporting checklist in the catalogue (`observational` → `strobe`,
`diagnostic-validation` → `stard-2015`, `measurement-instrument` → `cosmin`),
then either reports the study's status or runs one stage. The status overview
is assembled from the shared modules' own JSON: `study_cli.py status`
(protocol lock, ethics, registration), `analysis_cli.py status` (runs and
their computed labels), `flow_cli.py status` (participant flow and sign-off),
`datasets_cli.py status` (own data, dictionary, QC, de-identification) and
`checklist_cli.py check --guideline <the variant's checklist>`; it names the
first stage not done and the command that does it. The stages (protocol,
ethics, registration, data, analysis, participant flow, writing, checklist and
final judge) are the line's flow, stated in the workspace's `CLAUDE.md`.

**What it never does.** It never generates, simulates, imputes or edits a
measurement, a datum or a flow count; it never records an ethics approval, a
consent route, a registration, a data-use statement, a de-identification, a
protocol approval or amendment, or a sign-off on the operator's behalf; it
never chooses or changes the primary outcome; and it never relabels an
exploratory analysis or marks a `needs-judgment` checklist item satisfied.

### 25. `hardware` — a device or instrument, its signed specifications and its measured performance

**When.** Only in a hardware workspace (`smith init --kind hardware`, or `smith
kind set hardware` after `/paper-type`): a device, sensor or instrument the
operator designs, builds and validates against a reference device, written in
the HardwareX article template. Any other workspace never receives this skill.

**How it runs.** `/hardware` owns no script and no record. The catalogue type
has no variants, so its checklist is the family's (`hardwarex`, read with
`registry.checklist_for`), and every uncertainty is also checked against
`gum-reporting`. The status overview is assembled from the shared modules' own
JSON: `study_cli.py status` (the protocol lock, ethics, registration),
`measure_cli.py status` (instruments, registered raw files, uncertainty
budgets, agreement), `flow_cli.py status` and the two checklists. The gates
follow the catalogue's stages: G-SPEC is the study protocol's lock (the
protocol, deliberated with `/study-protocol-deliberation`, holds the
requirements and specifications, the primary performance outcome with its
acceptance criterion and the validation design; the operator's `protocol
approve --by` signs them), G-CALIBRATION the instruments calibrated and not
past due with every uncertainty budget current, G-AGREEMENT the agreement with
the reference device computed from registered files; ethics, registration and
the participant flow apply only when people take part in the validation. The
section contracts (`sections-hardware/`) follow the HardwareX sections:
specifications table, hardware in context, hardware description, design
files, bill of materials, build and operation instructions, and validation and
characterization, whose blocks transcribe `study/instruments.json`,
`study/uncertainty/` and `study/agreement.json`. The final judge uses the
`measurement-science` rubric.

**What it never does.** It never generates, simulates or edits a measurement,
a reading, a price or a participant count; it never records an instrument, a
calibration, a registered file, a protocol approval or amendment, an ethics
approval, a consent route, a registration or a sign-off on the operator's
behalf; it never chooses or changes the primary performance outcome; and it
never reports a stale budget or marks a `needs-judgment` checklist item
satisfied.

### 26. `lab-simulation` — a laboratory or simulation study, every value with its uncertainty

**When.** Only in a lab-simulation workspace (`smith init --kind lab-simulation`, or `smith kind set lab-simulation` after `/paper-type`): a materials study (synthesis, deposition or processing and characterization) or a modelling-simulation study (a model, its solver, parameters and convergence). Other workspaces never receive this skill.

**How it runs.** `/lab-simulation` owns no script and no record. It reads `agreed_variant` (`materials` or `modelling-simulation`; both report on `gum-reporting`), then reports status or runs one stage. The overview comes from `study_cli.py status`, `measure_cli.py status` (instruments and calibration state, registered files, budgets current or stale), `analysis_cli.py status` and `checklist_cli.py check --guideline gum-reporting`. The stages are the sample matrix or model; the protocol (G-STUDY-PROTOCOL; the primary observable, and replicates or a parameter grid as the sample size); calibration against known values (G-CALIBRATION); data registration; GUM uncertainty budgets; the labelled analysis log; open data and code; writing; the checklist and the `measurement-science` final judge.

**What it never does.** It never generates, imputes or edits a measured value, simulated output or raw file. It never records an instrument, calibration, data registration, ethics record, protocol approval or past-due override on the operator's behalf. It never chooses the primary observable, sample matrix, model or parameter grid. It never relabels an exploratory analysis or marks a `needs-judgment` item satisfied.

### 27. `data-resource` — a corpus, dataset or benchmark, documented and deposited by the operator

**When.** Only in a data-resource workspace (`smith init --kind data-resource`, or `smith kind set data-resource` after `/paper-type`): a corpus, dataset or benchmark the operator collected and releases as the contribution, written as a data descriptor (background and summary, methods, data records, technical validation, usage notes, code availability). Other workspaces never receive this skill.

**How it runs.** `/data-resource` owns no script and no record; the type has no variants and reports on `datasheets` (Datasheets for Datasets). The overview comes from `study_cli.py status`, `datasets_cli.py --root . status` (own-data statement or licence decision, dictionary, quality report, de-identification and the deposit record, current or stale), `analysis_cli.py status` and `checklist_cli.py check --guideline datasheets`. The stages are the collection protocol (G-STUDY-PROTOCOL; the primary outcome is the variable or label the resource is built to measure); ethics, consent and licence (G-ETHICS: `study_cli.py ethics record`, and `datasets_cli.py own` or `license`); curation and documentation (`datasets_cli.py dictionary init|check`); quality checks (G-DATA-QC: `datasets_cli.py qc`, and `deidentify --by` when the dictionary flags personal data); baselines in the labelled analysis log (exploratory unless the locked protocol names them); the deposit the operator made, recorded with `datasets_cli.py deposit --by` (G-DEPOSIT: repository, persistent identifier, licence, bound to the sha256 of the files); writing; the checklist and the `data-descriptor` final judge.

**What it never does.** It never generates, labels or alters data, never annotates on the annotators' behalf and never lets a toy set stand in for the resource. It never collects data, contacts participants, deposits or uploads: collection, consent, licence and deposit stay human. It never records an ethics approval, own-data statement, licence decision, de-identification, protocol approval or deposit on the operator's behalf, never chooses the primary outcome, sources, annotation scheme or licence, never relabels an exploratory baseline and never marks a `needs-judgment` item satisfied.

### 28. `experiment-intervention` — a trial with people or a field, crop or animal experiment

**When.** Only in an experiment-intervention workspace (`smith init --kind experiment-intervention`, or `smith kind set experiment-intervention` after `/paper-type`): a study that assigns a treatment and measures its effect against a control. Other workspaces never receive this skill.

**How it runs.** `/experiment-intervention` owns no script and no record; the agreed variant chooses the checklist: `human-trial` reports on `consort-2025` (CONSORT 2025), `field-experiment` on `arrive-2` (ARRIVE 2.0; a plot or crop experiment uses its design and analysis items where they apply). The overview comes from `study_cli.py status`, `study_cli.py allocation status`, `datasets_cli.py --root . status`, `analysis_cli.py status`, `flow_cli.py status` and `checklist_cli.py check --guideline <id>`. The stages are the protocol (G-STUDY-PROTOCOL) and its registration (`study_cli.py registration record --first-enrolment`; G-REGISTRATION requires a prospective registration for a trial with people, and a retrospective one is stated with its reason); ethics and consent (G-ETHICS); the allocation the operator generated and concealed with their own tool, recorded with `study_cli.py allocation record --by` and bound to the list's sha256 and the protocol lock (G-ALLOCATION); intervention and follow-up with the operator's data (`datasets_cli.py own`, `dictionary`, `qc`, `deidentify`; G-DATA-QC); the pre-specified analysis in the labelled analysis log; the flow of units (`flow_cli.py template consort-2025 --arm`, `check`, `render`, `signoff --by`; G-FLOW, required for a trial with people, while a field experiment may report a table of its experimental units); writing from the CONSORT 2025-shaped contracts, whose randomisation block reads the allocation record and never the list; the checklist and the `empirical-study` final judge.

**What it never does.** It never generates measurements or data and never generates, reads out or alters the allocation sequence: it never opens the allocation list or prints an assignment. It never enrols participants, delivers the intervention or collects data: ethics, consent, data collection and the choice of primary outcome stay human. It never records a protocol approval, registration, ethics record, allocation, own-data statement, de-identification or flow sign-off on the operator's behalf, never presents a retrospective registration as prospective, never relabels an exploratory analysis and never marks a `needs-judgment` item satisfied.

### 29. `qualitative-participatory` — a qualitative, participatory or consensus study, quoted verbatim

**When.** Only in a qualitative-participatory workspace (`smith init --kind qualitative-participatory`, or `smith kind set qualitative-participatory` after `/paper-type`): a study built on people's accounts and judgement. Other workspaces never receive this skill.

**How it runs.** `/qualitative-participatory` owns no script and no record; the agreed variant chooses the checklist: `qualitative-mixed` reports on `srqr` (SRQR), or on `coreq` (COREQ) for a study of interviews or focus groups, `consensus-foresight` on `accord` (ACCORD), and `experience-report` has none. The overview comes from `study_cli.py status`, `qual_cli.py status`, `consensus_cli.py status`, `consensus_cli.py round status`, `consensus_cli.py micmac status` and `checklist_cli.py check --guideline <id>`. The stages are the case, panel or experience and its framework (G-STUDY-PROTOCOL, optional for an experience report; a consensus study records its plan, threshold and rounds against the lock with `consensus_cli.py plan record --by`); ethics and consent (G-ETHICS, not applicable allowed for an experience report without participant data); fieldwork, rounds or implementation (`qual_cli.py transcripts add --by`, G-TRANSCRIPTS; `consensus_cli.py panel add` and `round record --by`, G-ROUNDS); coding, consensus or reflection (`qual_cli.py codebook record` and `themes signoff --by`, G-ANALYSIS; `consensus_cli.py round status` and `micmac compute --by`); integration with prior work; writing from the SRQR-shaped contracts, every participant quote written `\pquote{<code>}{<text>}`; `qual_cli.py quotes check`, `paper_cli.py verify` (`quote-not-verbatim`), the checklist and the `qualitative-study` final judge.

**What it never does.** It never generates data, never writes or edits a transcript, never invents or polishes a quote and never enters a rating: it never transcribes, prints a transcript or a member's comment, or writes a quote that is not the transcript's own words. It never recruits participants or panel members or collects material: ethics, consent, data collection and the analytic sign-off stay human. It never records a protocol approval, consensus plan, ethics record, transcript registration, panel member, round, codebook version, theme sign-off or MICMAC computation on the operator's behalf, never presents an item below the pre-specified threshold as consensus, never claims an effect for an experience report and never marks a `needs-judgment` item satisfied.

### 30. `paper-type` — which kind of paper the idea becomes, agreed with the operator

**When.** Right after the operator accepts the plausibility report (plausibility
hands over here), or whenever the operator asks which kind of paper to build
(`/paper-type`). It ships to every workspace.

**How it runs.** It records the accepted idea in `.papersmith/plausibility.json`
(`paper_type_cli.py accept --by`, which also scores it; without `--idea-file` it
records the approved English idea brief draft, and it refuses an idea or a
`--by` that reads as Spanish prose with `IDEA_NOT_ENGLISH` or
`OPERATOR_NOT_ENGLISH`, writing nothing) or scores it again
(`paper_type_cli.py score`): a deterministic 0-100 match per type of the
catalogue (`skills/_core/paper_types/paper_types.json`, eight types: applied
AI, review, observational and measurement, experiment or intervention,
qualitative and participatory, hardware, laboratory and simulation, data
resource), counted from the words that signal each type in the idea and the
plausibility artifacts, with no model call. The `paper-type-advisor` agent then
relates every type to the idea (`strong`, `partial`, `weak` or `none`, one
sentence each) and proposes a type and variant; the variant chooses the
reporting checklist. The operator agrees with `paper_type_cli.py agree --type
--variant --by --rationale`, and the record in `.papersmith/paper_type.json`
says what the workspace does next (`layout`): `current` (its line already
fits), `switch:<line>` (`smith kind set <type> --by <name>` moves it, or a new
workspace starts with `smith init --kind <line>`) or `planned` (no flow yet).
The dashboard's *Tipo de paper* tab shows the same scores and agreement
(`GET /api/paper-type`, `POST /api/paper-type/score`, `POST
/api/paper-type/agree`). When the idea changes after an agreement, `score`
marks it `agreed_stale`.

**What it never does.** It never agrees on the operator's behalf (a
non-interactive run records and scores, never agrees), never suggests a type
for words the idea does not contain, and never runs `smith kind set` or
changes the workspace layout itself. The full contract is
[`skills/paper-type/SKILL.md`](../skills/paper-type/SKILL.md).

### 31. `study-protocol-deliberation` — the protocol of an empirical study, fixed before its data exist

**When.** In a workspace of an empirical line (observational-measurement,
experiment-intervention, qualitative-participatory, hardware, lab-simulation,
data-resource), at the protocol stage of its flow, and for every later
amendment. It is not for the applied-AI line (`/experimental-deliberation`)
nor for the review line (`/systematic-review`'s G-PROTOCOL).

**How it runs.** It is the shared deliberation engine's third domain profile,
beside `proposal-deliberation` and `experimental-deliberation`, with the same
scaffold: resolve a locus, patch it, preview, acknowledge, publish. It keeps
the protocol as managed revisions `protocol/study-protocol-<slug>-vNN.md` of
labelled fields (research question, exactly one primary outcome, secondary
outcomes, design, eligibility, sample size and its justification, analysis
plan) and refuses a revision with zero or several primary outcomes, a sample
size without justification, an analysis plan without a primary model, or a
field that states a result. The operator then approves a published revision
with `study_cli.py protocol approve --by`, which locks it by its hash
(G-STUDY-PROTOCOL; the hardware line calls the same lock G-SPEC), and a later
revision is an amendment (`protocol amend --by --reason`). The details are in
*Study protocol* and *Operator records* below.

**What it never does.** It never picks the primary outcome, never invents
data, a pilot result, an effect size, a variance or a dropout rate, and never
computes a sample size from data it has not seen; accepting a change and
authorizing publication stay the operator's. The full contract is
[`skills/study-protocol-deliberation/SKILL.md`](../skills/study-protocol-deliberation/SKILL.md).

### 32. `idea-shaping` — a vague idea shaped into two sentences, before plausibility

**When.** Before `/plausibility`, when the operator has only a vague idea and
asks for guidance (`/idea-shaping`, `smith idea` in a terminal, or the
dashboard's *Idea* tab). It is optional: lane 2a of phase 2, with no phase of
its own, and it locks nothing. It ships to every workspace.

**How it runs.** Six steps, each recorded in `.papersmith/idea_brief.json` by
the engine in `skills/_core/idea/` (`smith idea <verb>`, or `python
skills/_core/idea/idea_cli.py <verb>`), never by hand. (1) Sources, the
operator's decision: `banco-lia` (managed by smith, probed when chosen, with
the reason shown when unreachable), another bank MCP (one of the workspace's
`.mcp.json` servers smith does not manage, or one added with `smith idea bank
--add`; probed with `tools/list`, it is compatible when it exposes
`search_bank` and is then searched like banco-lia, and otherwise usable only
through the agent's own `mcp__<server>__*` tools), or none (no bank is
queried). (2) Profile: an ORCID iD, an OpenAlex author, or a Google Scholar
link used only to find the author in OpenAlex or ORCID (Scholar is never
scraped); the author's works are summarised into topics. (3) Experience:
level, methods, data and equipment access, time. (4) Interests: keywords,
application domain, an admired paper; in the Idea tab this step also carries
the bank's thematic help (*Ask the bank*). (5) Topics: the engine proposes
three candidates deterministically from the interests, the profile and the
chosen bank's hits, with OpenAlex volume counts of the last four years, and
records them; the skill delegates to the `idea-guide` agent, which suggests
three topics of its own with their rationale and evidence, and a draft. The
guide's topics are shown in the conversation and never recorded; the operator
picks or combines the engine's topics (`topics --choose`), with the angle of a
guide suggestion as the pick's note when they want it.
(6) Draft: at least two sentences naming a problem and a proposal, checked
live by the prompt gate with the plausibility rules; `approve` refuses while
the gate fails, and `handoff` prints `/plausibility <draft>`. The questions
are asked one at a time, with the agent's native question tool when it has
one.

**What it never does.** It never queries a bank the operator did not choose,
never presents a topic without naming where its evidence came from, never
scrapes Google Scholar, never hand-edits the brief, and never runs
`/plausibility` on the operator's behalf: typing it, or pressing *Launch
plausibility* in the Idea tab, is the operator's decision. The conversation
follows the operator's language; the brief stays English. The full contract
is [`skills/idea-shaping/SKILL.md`](../skills/idea-shaping/SKILL.md).

### 33. `restructure` — a base draft rebuilt around its problem tree, hypotheses and experiments

**When.** Only in a restructure workspace (`smith init --kind restructure`): a draft the operator already wrote, reconstructed by `draft-evaluation`. Other workspaces never receive this skill.

**How it runs.** The stages are `read` (the reconstruction exists and every element has a quote or an `unclear` entry), `rebuilt` (the sections `04-problem-tree.md`, `05-hypotheses.md`, `06-methods.md` and `07-results.md` of `sections-restructure/` are written, each element with its quote; `python -m skills._core.command_center.restructure_rebuild --root <dir> rebuild-check` must print `ok: true`) and `approved` (the operator approves each section, and only then is it archived). A refused element goes back to the reconstruction, never into a section. The judgement of the draft's style, AI use and approval stays with `draft-evaluation`. Details in [skills/restructure/SKILL.md](../skills/restructure/SKILL.md).

### 34. `revision-cycle` — journal reviews per round, judged against the final judge

**When.** After submission, whenever journal reviews arrive, in any workspace that has a manuscript and a final judge's round.

**How it runs.** Reviews are ingested per round (1, 2 or 3) from the Revisions tab or `python -m skills._core.command_center.revision_cycle --root <dir>`; PDF, MD and TXT are accepted, every upload is a new version, and a missing extraction tool or a failed extraction returns a typed status, never an empty text. The stages are `ingested`, `judged` (the `revision-analyst` agent writes one verdict per observation, `covered`, `partly covered`, `new` or `not a concern`, each with a reason and a quote that appears word for word in the text; `semantic-packet`, `semantic-check`; a verdict for an older judge round is stale) and `approved` (`plan-generate`, `plan-revise`, `plan-approve`, then `submit` once). Approval creates a new iteration and keeps every earlier one. A coauthor's annotated PDF follows its own path, with no judge: `coauthor-import` reads each comment with its page, marked text and block, and `coauthor-set` records whether it is done, declined or a question. Details in [skills/revision-cycle/SKILL.md](../skills/revision-cycle/SKILL.md).

### 35. `draft-evaluation` — a base draft judged on style, AI use and approval

**When.** When a base draft (paper, thesis or document, PDF, TEX, MD or DOCX) is uploaded and must be judged before it is revised.

**How it runs.** The `draft-judge` agent scores the draft on style (higher is better), AI use (likelihood of model-written passages, higher is riskier) and approval (higher is better), each with a reason and a quote the draft contains, and gives a final verdict (approve, revise or reject). `draft_judgment` validates the scores, rejects a quote that is not in the draft, and adds the improvements to the revision plan the operator approves. Scores for an older draft are stale. Details in [skills/draft-evaluation/SKILL.md](../skills/draft-evaluation/SKILL.md).

### Shared empirical modules (for the empirical paper lines)

These modules live under `skills/_core/` and serve the empirical lines of the
paper-type catalogue: the observational and measurement, hardware,
lab-simulation, data-resource, experiment-intervention and
qualitative-participatory lines. No applied-AI or review flow calls them.

**Participant flow** (`skills/_core/participant_flow/`, `flow_cli.py template|check|render|signoff|status`): the operator enters the counts of a CONSORT 2025, STROBE or STARD 2015 flow in `study/flow.json`; `check` validates the arithmetic (each stage equals the previous one minus its exclusions, arms sum to the randomised total, analysed never exceeds followed); `render` draws `paper/Figures/participant-flow.svg` only from valid counts; `signoff --by <operator>` records in `study/flow-signoffs.json` a sign-off bound to the hash of the counts and the figure, stale after any edit. An agent never enters a count or signs.

**Qualitative core** (`skills/_core/qualitative/qual_cli.py`): the operator registers each de-identified transcript or field note (`transcripts add --by --participant <code> --consent --deidentified [--kind]`), bound by sha256 and character count in `study/transcripts.json` (G-TRANSCRIPTS: at least one, every one current); records codebook versions (`codebook record --by`); and signs off the themes (`themes signoff --by`, G-ANALYSIS), bound to the codebook version and every transcript's hash, stale when any changes or a transcript is added. `quotes check` finds every `\pquote{<code>}{<text>}` in the paper and requires it verbatim (whitespace, quote marks and LaTeX-escaped characters normalised) within one turn of that participant (lines labelled `<code>:`; a focus-group file must label its turns) in a current transcript; `paper_cli.py verify` reports a failure as `quote-not-verbatim` in workspaces with a transcripts register. The assistant never writes or edits a transcript, and no output shows one.

**Consensus rounds and MICMAC** (`skills/_core/qualitative/consensus_cli.py`, gate G-ROUNDS): panel members by anonymised codes, a consensus plan (rounds, threshold, scale, agree-from) bound to the study protocol lock, each round's response file bound by sha256, per-item agreement, median, IQR (Hyndman-Fan type 7) and consensus computed from the files with the change from the previous round, and MICMAC direct and indirect influence and dependence from the operator's influence matrix (raised until the rankings are stable, at most M^10) with each variable's quadrant; every result goes stale when its file, the plan or the protocol changes. The assistant never enters or edits a rating, and no output carries a comment. MACTOR and scenarios stay narrative.

**Reporting checklists** (`skills/_core/checklists/`, `checklist_cli.py list|show|check`): each reporting guideline is a data file (`guidelines/<id>.json`: item number, a short paraphrased topic, the blocks or sections that report it per paper line, deterministic evidence rules and a judgment question; never the guideline's item text). `check --guideline <id> --root . [--json]` answers per item `satisfied`, `missing` or `needs-judgment`, with the evidence used: blocks written, records on file, declarations recorded, a count in the text equal to its record, a term in a block. An item that needs a reader stays `needs-judgment`; the engine never marks it satisfied. It ships PRISMA 2020 (27 items; their presence verdicts equal `review_cli.py checklist`), STROBE (22), STARD 2015 (30) and the COSMIN Reporting Guideline 2.0 for measurement-property studies of PROMs (68 items, every one a judgment question), used by the measurement-instrument variant. The engine also ships `hardwarex` (31 items following the HardwareX article template, Version 2, June 2021, on the hardware line's sections) and `gum-reporting` (18 items paraphrasing JCGM 100:2008 clause 7 on reporting a measurement uncertainty, for the lab-simulation and hardware lines); every item is a reader's judgment question, never satisfied automatically. The data-resource line reports against `datasheets`, 50 paraphrased judgment questions from Datasheets for Datasets (Gebru et al., Commun ACM 2021) in its seven sections, targeting the data-descriptor contracts; no item is ever satisfied automatically. The experiment-intervention line reports a human trial against `consort-2025` (30 items in the CONSORT 2025 statement's numbering, its open-science items on methods and back matter) and a field experiment against `arrive-2` (ARRIVE 2.0's Essential 10 and Recommended Set, 21 items, also used for plot or crop trials where its design and analysis items apply); every item is a judgment question, never satisfied automatically. The qualitative-participatory line reports a qualitative or mixed-methods study against `srqr` (SRQR, 21 items) or, for interview and focus-group studies, `coreq` (COREQ, 32 items), and a consensus or foresight study against `accord` (ACCORD, 35 items); an experience report has no checklist. Every item is a judgment question, never satisfied automatically. A target the workspace's `sections/` does not have is reported missing with the reason. See its README for the predicates, the schema and how to add a guideline.

**Study protocol** (`skills/study-protocol-deliberation/`, `/study-protocol-deliberation`): the deliberation engine's third profile keeps an empirical study's protocol as managed revisions `protocol/study-protocol-<slug>-vNN.md` of labelled fields (research question, exactly one primary outcome `O<n> -- measure; time point`, secondary outcomes or `none`, design, eligibility, sample size and its justification, primary model, covariates, missing data, multiplicity). It refuses a revision with zero or several primary outcomes, a sample size without justification, an analysis plan without a primary model, or a research question or outcome field that states a result (planning fields may cite thresholds and pilot estimates); changing the primary outcome is a lost atom the operator acknowledges. The choice of the primary outcome, every datum and every sample-size input stay human. The operator approves a published revision with the operator records below (G-STUDY-PROTOCOL).

**Operator records** (`skills/_core/empirical/`, `study_cli.py protocol approve|amend|status`, `ethics record`, `registration record`, `status`): `protocol approve --by <operator>` passes gate G-STUDY-PROTOCOL by pinning the latest managed revision `protocol/study-protocol-<slug>-vNN.md` (or `--revision`) by its sha256 in `study/protocol.lock.json`; a newer revision leaves the lock `changed` until `protocol amend --by <operator> --reason <why>` moves it and records the amendment. `ethics record` (committee, approval code, date, consent route, or `--not-applicable --reason`) and `registration record` (registry, id, date, optional first-enrolment date; a registration after the first enrolment is flagged `retrospective`, ICMJE) refuse until the protocol is approved and current, and are bound to the lock's hash: an amendment marks them stale, a warning in `status`, until the operator records them again. Every record names the operator with `--by`; an agent never approves, amends or records. An experience report with no protocol at all may record its `ethics record --not-applicable --reason` without a lock; it stays current until a protocol exists. `study_cli.py allocation record --by <operator> --file <list> --method <simple|block|stratified|minimisation|cluster> [--block-size <n>] [--strata <factors>] --concealment <how>` records gate G-ALLOCATION for an intervention study: the operator generates the allocation list with their own tool or service, and the record binds its sha256, its row count and the protocol lock's sha256; it goes stale when the list changes or is removed, or when the protocol is amended (`allocation status`). The assistant never generates, reads out or alters the sequence.

**Analysis log** (`skills/_core/empirical/analysis_cli.py run|record|status`): every analysis of a study is an entry of the append-only, hash-chained `analysis/log.jsonl`. `run --outcome <id> [--plan <entry>] --input <data> --output <result> -- <command>` hashes the script, the inputs (with the `datasets` QC hash of a registered file) and the protocol lock before running, then the exit code, duration, stdout, stderr and outputs (the captured streams under `analysis/streams/`, which the workspace's `.gitignore` keeps out of git); `record --by <operator> --tool <name>` is the operator's attested entry for a GUI tool. A wrapped run writes a `run-started` entry before the command and the `run` entry after it, so an interrupted run leaves a trace (`status` lists it); a torn final line refuses (`ANALYSIS_LOG_TORN`) until `repair --by <operator>` moves the torn bytes aside and records the repair; `run` writes `analysis/.gitignore` (`streams/`) when absent. The label is computed, never passed: `confirmatory` only when the lock is current and the outcome (and plan entry) is in the locked protocol, read by the study protocol's parser; anything else, including every run before the lock, is `exploratory`, and only an amendment makes a later run confirmatory. In a study workspace `paper_cli.py verify` reports a `study` key: `primary-outcome-switch` fails when the `outcomes` fact's primary differs from the locked one and no amendment declared the switch; `exploratory-as-confirmatory`, `outcome-not-in-protocol` and `protocol-outcome-not-analysed` are warnings.

**Measurement core** (`skills/_core/measurement/measure_cli.py`, shared by the hardware and lab-simulation lines): the operator records instruments (`instrument add --by`: model, serial, resolution, stated uncertainty with its distribution and coverage factor, calibration certificate, calibration and due dates; history kept) and registers the raw CSV files they produced (`data register --by`: quantity, unit, instrument, replicate column, conditions; bound by sha256, never written to). `uncertainty compute --quantity <q>` evaluates a JCGM 100:2008 budget (type A from the replicates, type B from the instrument's stated uncertainty and resolution, sensitivity coefficients, Welch-Satterthwaite effective degrees of freedom, expanded uncertainty with k from the t distribution at `--level` or a declared `--coverage-k`) into `study/uncertainty/<q>.json`, and refuses a past-due calibration unless the operator overrides it with `--allow-past-due --by --reason`. `agreement compute` gives Bland-Altman bias and 95 % limits of agreement and ICC(2,1) absolute agreement against a reference device (`study/agreement.json`). Each computation is bound to its input hashes; `status` reports it as stale once a file or an instrument record changes. The assistant never enters, edits or generates a measured value.

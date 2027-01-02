---
{
  "section": "results-and-discussion",
  "position": 7,
  "mode": {
    "value": "argument",
    "source": {
      "file": "sections/03-results-and-discussion.md",
      "quote": "The discussion is inferential by default and assertive by exception."
    }
  },
  "blocks": [
    {
      "id": "rd-illustrative",
      "requires_facts": [
        {
          "value": "results",
          "source": {
            "file": "sections/03-results-and-discussion.md",
            "quote": "The illustrative records — per-term loss histories, representative predictions with their comparators and bands, representation snapshots, embeddings"
          }
        }
      ],
      "requires_declarations": [],
      "citations": "resolution",
      "after": [
        {
          "target": "materials-and-methods.mm-proposal",
          "source": {
            "file": "sections/03-results-and-discussion.md",
            "quote": "what the novelty does at its basic stages"
          }
        }
      ]
    },
    {
      "id": "rd-general-task",
      "requires_facts": [
        {
          "value": "results",
          "source": {
            "file": "sections/03-results-and-discussion.md",
            "quote": "The results — the main runs, against the baselines"
          }
        }
      ],
      "requires_declarations": [],
      "citations": "resolution",
      "after": [
        {
          "target": "results-and-discussion.rd-illustrative",
          "source": {
            "file": "sections/03-results-and-discussion.md",
            "quote": "Before any aggregate performance artefact (error, R², accuracy and the like), the Results show what the novelty does at its basic stages"
          }
        }
      ]
    },
    {
      "id": "rd-contribution-blocks",
      "requires_facts": [
        {
          "value": "contributions",
          "source": {
            "file": "sections/03-results-and-discussion.md",
            "quote": "The property a contribution promised, and the instrument the setup named for it"
          }
        },
        {
          "value": "results",
          "source": {
            "file": "sections/03-results-and-discussion.md",
            "quote": "Input the results of the experiments"
          }
        }
      ],
      "requires_declarations": [],
      "citations": "resolution",
      "after": [
        {
          "target": "results-and-discussion.rd-general-task",
          "source": {
            "file": "sections/03-results-and-discussion.md",
            "quote": "A mechanism block opens by naming the previous block's result as the question it comes to answer."
          }
        },
        {
          "target": "materials-and-methods.mm-proposal",
          "source": {
            "file": "sections/03-results-and-discussion.md",
            "quote": "The property a contribution promised, and the instrument the setup named for it"
          }
        }
      ]
    },
    {
      "id": "rd-cost",
      "requires_facts": [
        {
          "value": "results",
          "source": {
            "file": "sections/03-results-and-discussion.md",
            "quote": "Input the results of the experiments"
          }
        },
        {
          "value": "implementation",
          "source": {
            "file": "sections/03-results-and-discussion.md",
            "quote": "The implementation — the most demanding configuration, and the hardware declared in the setup"
          }
        }
      ],
      "requires_declarations": [],
      "citations": "none",
      "optional": true,
      "after": [
        {
          "target": "results-and-discussion.rd-contribution-blocks",
          "source": {
            "file": "sections/03-results-and-discussion.md",
            "quote": "A mechanism block opens by naming the previous block's result as the question it comes to answer."
          }
        }
      ]
    }
  ]
}
---
# Results and Discussion

**Extent** 1170–4150 words · three to six content blocks, plus limitations last · at least as many figures as tables
**Input** the results of the experiments
**Carries** 3–12 figures and 0–8 tables — the artefact-densest section of the paper
**Does not carry** a preamble, a closing artefact, or a single numbered equation

## One section, never two

The discussion is not a block. There is no separate stretch of discussion prose: the
discussion is **the third beat of every artefact reading, in the same paragraph as
the number it explains**. That is why the two are one section and why they cannot be
split.

## Nothing is introduced here

**Every scenario, split, metric, baseline, statistical test, ablation variant,
sensitivity sweep and interpretability measure read in this section was declared in
the experimental setup.** This section applies the protocol and reads what it
produced; it never chooses a test, adds a baseline, or improvises an ablation after
seeing the numbers.

## The blocks

Each block is present when the setup declared what it reads, and only then — the
order below holds for any kind of paper, whatever its domain.

**0. The controlled scenario**, when the setup declared one. First: the proposal on
data whose ground truth is known — synthetic or simulated — showing the property the
problem names under conditions where it can be checked. It is short, and it is what
makes the real-data blocks credible.

**Then the illustrative results**, always (`rd-illustrative`), before the general task
and before any other block that reports a metric.

**Illustrative results before performance.** Before any aggregate performance artefact (error, R², accuracy and the like), the Results show what the novelty does at its basic stages: (a) the improved representation: for a physics-informed network, a transformer or a new architecture, imshow maps or plots of the relevant internal quantities on representative examples; (b) for a new or modified loss or regularizer, how it converges and how its terms interact during training; (c) for time series, regression and similar tasks, prediction examples on the toy set and on the most relevant real or semi-synthetic dataset, showing the input window and the estimated output against the target and the most relevant state-of-the-art comparators, with a confidence or variability band when the model provides one or Monte Carlo or Monte Carlo dropout can estimate it; (d) for classification, clustering and similar tasks, latent spaces at key points of the architecture (UMAP, t-SNE or similar) that show representation and separability or grouping, plus confusion matrices and ROC curves where they apply.

The block carries each item from (a) to (d) that the novelty and the task admit, and
names the ones that do not apply in the experimental setup, never here. It reads only
the illustrative instruments the setup declared — the representative examples, the
comparators, the band method (model-native, Monte Carlo or Monte Carlo dropout) and the
embedding method with the points of the architecture it is taken at — and the records
the runs kept for them. **These figures show behaviour, not superiority**: each is read
with the three-beat move, its mechanism tied to the component of the proposal it
illustrates, and no aggregate number appears in it. It takes 15% to 25% of the section.

**1. The general task.** The evidence that the proposal works on the task it was
built for: the main metric, on the main data, against the baselines. This block
carries the bulk of the section — 35% to 55% of it — and closes on the statistical
test the setup declared.

**2. One block per contribution.** Each validates the property that contribution
promised, using the instrument the experimental setup named for it, in the order the
contributions were defined. **An interpretability contribution is read twice**: what
its explanations show — maps, filters, weights, recovered structure — and how faithful
they are, by the measure the setup declared against the competing explanation
methods. A qualitative reading alone is an illustration, not evidence.

**3. Ablation and sensitivity**, when the setup declared them. One reading per
ablation variant, in the setup's order, each stating what removing that contribution
costs; then each sweep, stating where the proposal is stable and where it is not. This
is the block that shows each contribution earns its place.

**4. Cost, when cost is claimed.** One or two paragraphs, one figure. Measured on the
most demanding configuration, and stated as such so the estimate reads as
conservative.

**5. Limitations.** Last, always, under its own contract.

**A block may close on one synthesis paragraph** — *Taken together*, *Overall* — that
states what the block established and points to its artefacts. The section itself
never closes on one; that is the conclusions' job.

### Organizing by scenario instead

When the work has dissimilar experimental scenarios — different domains, different
data regimes — the blocks may be organized one per scenario, each walking
performance-then-mechanism internally. **The correspondence to the contributions is
still stated**, so the reader knows which block validates which contribution.
Organizing by scenario without saying that is what loses the correspondence.

## The chain that ends here

> **problem *i* → contribution *i* → property *i* → instrument *i* → evidence *i***

The problem was declared in the problem statement, the gap said nobody had resolved
it, the contribution answers it, the setup named the instrument that measures it, and
this section is where the evidence appears. **The property carries the same name
through all five links** — not a synonym, the same words.

The obligation runs both ways:

- **every contribution has a block here**, and
- **every block here belongs to a contribution or to the general task.**

The illustrative block belongs to the contributions: it shows each one at work before
the general task measures it. A block belonging to neither is a measurement nobody
asked for.

## How a result is presented

The form is the same for a figure and for a table. Two syntactic positions:

**The artefact as grammatical subject**, followed by a reading verb and what it
shows.

**The artefact as a pointer inside the claim** — the form used whenever there is a
value:

> **[the claim in words] + [the value in parentheses] + [the pointer to the artefact]**

**The pointer resolves to the exact sub-element, not to the artefact as a whole.**
When an artefact has parts — panels, columns, row bands, sides, shaded regions — the
pointer names the part. Sending the reader to a whole artefact to find one number is
sending them to look for it.

**The reading verbs are a closed set with a gradient.** Neutral ones say the artefact
displays something: *presents, shows, illustrates, depicts, provides*. Assertive ones
say it establishes something: *reveals, demonstrates, confirms, identifies*. Use the
assertive form only when the artefact settles the point.

## Every artefact is referenced before it appears

Any numbered object — figure, table, or panel — is referenced in the body **before**
it appears. Without exception.

The diagnostic value is the point: **an artefact that appears with no prior reference
is either misplaced or dead.** Applying this rule is how a figure that nothing in the
paper points at gets found.

## The three-beat move

Per artefact: **point at it → read it in numbers → give the mechanism.** All three, in
that order, in the same paragraph. The third beat is what separates reporting from
explaining.

**A number in prose comes with its pointer.** Prose never introduces a value that no
artefact shows.

## The discussion: three registers

The third beat comes in three registers, and they are not interchangeable.

| Register | Share | Form | When |
|---|---|---|---|
| **Inferential** | ~57% | *indicates, suggests, is consistent with, reflects* | the mechanism is inferred from the pattern |
| **Assertive** | ~30% | *because, due to, stems from, is attributed to* | the mechanism is a known property of the formulation or of the data, not an inference from the result |
| **Corroborative** | ~13% | *confirms, reinforces* | the result agrees with an earlier block or with established behaviour |

**The discussion is inferential by default and assertive by exception.** Two out of
three explanations say what the number is *consistent with*, not what *caused* it. A
discussion written entirely in the assertive register is claiming causal knowledge
the experiment did not produce.

**The forms are a range, not a refrain.** Each register lists several forms so the
discussion can vary them: no form opens or links two explanations in a row, and
*because* — the bluntest assertive form — is used at most once per paragraph, never
stacked (*because …, and because …*). An assertive explanation can also be carried by
a verb (*stems from*, *follows from*) or by a colon that introduces the mechanism; an
inferential one can make the evaluation its own sentence rather than a trailing
*, which indicates …*.

**It is anchored.** The explanation sits in the same paragraph as the number it
explains. It never floats.

**It chains between blocks.** A mechanism block opens by naming the previous block's
result as the question it comes to answer.

**The concession belongs to the discussion.** Where a competitor wins a sub-criterion,
say so, and say what the loss buys.

**Three things the discussion does not do:** introduce a claim no artefact supports;
restate the number in words without adding a mechanism; or jump to implications for
practice — that belongs to the conclusions.

## When a contribution has no competitor

Some contributions have nothing to be compared against, because nothing else does
that thing. Three moves, in order:

1. **Project down to a shared space where comparison is possible**, and show
   **parity** there — parity, not superiority. If the contribution operates over more
   dimensions than any competitor, reduce it to the dimension they share and show it
   holds up.
2. **Show what only this contribution produces** — the part no competitor can be
   measured on. There is no comparison there because there is nothing to compare
   with, and that absence is the argument.
3. **If the parity is in fact a loss, concede it and state what is bought with it.**

**The guard:** a conceded loss is paired with a **measured** gain, not an asserted
one. Both point at an artefact. *We lose here but we are better there* holds only if
*there* has its own reported cell. Without this guard, any unfavourable result can be
recycled as a virtue.

**And the deficiency still goes to limitations as an item.** Justified here it reads
defensive; declared there it reads honest, and only there can it earn a future-work
direction.

## The artefact type follows the claim

A comparison, a distribution, a trend, an effect with its interval, and a spatial,
temporal, or spectral pattern are figures: dot-and-whisker or forest plots against the
baselines, grouped bars, violin or box plots over the runs, lines over a sweep, heat
maps over a grid of conditions. A grid of numbers stays a table only when a reader
must look up each value exactly, or when the venue requires one. This is not a
stylistic preference: a block whose claim is a pattern takes figures and may carry no
table, and a block whose claim is a comparison across cells takes its figure first and
a table only for the exact values beside it.

## Citations

Never for a result: the paper's own numbers carry no citation. A citation here
credits **an instrument** used to read the data, or **supports an idea the discussion
relies on**, and those ideas are cited where the section first uses them:

- an **interpretive** explanation — the mechanism a result is *consistent with* or
  *due to* — cites the work that established that mechanism or that behaviour;
- an analysis of a **baseline** method — why a competitor wins, loses or fails under
  a condition — cites the source of the property it invokes (the baseline's own paper
  or the work that characterized it);
- a **qualitative** interpretability argument — that an attribution map, a saliency
  pattern or a learned structure is plausible — cites the domain knowledge it is
  checked against (physiology, physics, the application's literature).

**Each source once per section, and in at most three sections.** The citation goes
where the section first uses the source. A later sentence on the same work refers
back in words (*that study*, *the same network*) or points to the section that
introduced it, without the marker, and is not an uncited claim. Citations inside
tables and figures do not count. `verify` reports the rest (`repeated-citation`).

The corroborative register always carries its citation: what the result *confirms*
is named with its source. The citation attaches to the idea it supports, inside the
sentence that states it.

## Tables stay inside the text block

A table prints inside `\textwidth` at a legible size, by the same rule as a figure
(labels, ticks, legends and annotations included): **every text in a table or a
figure prints between 0.70 and 1.00 times the body font size** (7 to 10 pt in a 10 pt
document): never smaller, and never larger than the body size.

- **Rules are `booktabs`** — `\toprule`, `\midrule`, `\bottomrule` — with no vertical
  rules; a column of prose is a `tabularx` `X` column, so the table takes the text width
  instead of running past it.
- **The table runs below the body size, inside the range.** `\footnotesize` fits it
  at 10, 11 and 12 pt; `\small` at any body size; `\normalsize`, the default when the table declares no size,
  sits exactly at the cap and is allowed, never `\large` or larger; `\scriptsize`
  and `\tiny` never when they fall below the floor (`\scriptsize` meets it only at
  10 pt).
- **A table is never scaled to fit.** No `\resizebox`, `\scalebox` or `adjustbox`
  below a factor of 0.85, and no `width=\textwidth` scaling of a `tabular`: scaling
  shrinks the text with the box.
- **A table wider than `\textwidth` is split, transposed, or moved** to a `table*` or
  a landscape page when the venue allows either — never shrunk below the floor.
- **The caption goes above the table.**
- **A table has at least three columns and three rows.** A table of two
  columns (a label and one value) or of two rows (a header and one record, or
  two records) is a grid with nothing to cross: explore first whether a chart
  reads better. Counts or measures across categories become a bar chart; the
  shares of one whole, with at most six parts, become a pie chart; one or two
  values go in the sentence. The chart is drawn by a script from the recorded
  values, its provenance recorded with `paper_cli.py figure provenance`, and
  placed with `paper_cli.py place`. Keep such a small table only when its
  cells are words no chart can carry.
- Figures over tables. In Methods and Results, present comparisons, distributions, trends, effects with their intervals and time series as data figures (line, bar, dot-and-whisker or forest, violin or box plots, heat maps) or diagrams. Keep a table only for values a reader must look up exactly (settings, hyperparameters, dataset, participant or hardware characteristics, metadata) or when the venue requires one. Among the floats of Methods and Results, aim at about 60 % figures and 40 % tables.
- A figure or table caption is at most four lines: a title that says what the float shows, plus the one definition a reader needs to read it. Notation and further definitions go in a table note below the table or in the text.
- A table or figure note is at most three lines: it decodes the units, abbreviations and marks the float prints and nothing else. A test value, a robustness check or a reading goes in the paragraph that discusses the float. An abbreviated unit is spelled out where the text first uses it and in every float that prints it (*percentage points (pp)*). An empty cell carries a dash, and the note or the caption says what the dash means.
- **A table or figure with a statistical test reads alone.** Its values are labelled *$p$-value*, never a bare *$p$*; the header, the caption or the note says against which method each paired test runs (*$p$-value vs. the proposal*, *Wilcoxon signed-rank test of the proposal against each row*), and the note gives the level (*a $p$-value below 0.05 marks a significant difference*) and the correction for several comparisons when there is one. `verify` reports what is missing (`unexplained-p-value`).
- **A rank or a count is checkable in the float the sentence cites.** *Fifth of eight* needs a table that lists the eight; *lower in 18 of 28* needs the rows that add to 18, or the reason they add to another number.

## LIA house style

Measured on the group's ten Q1 method papers of 2025–2026 (SJR 2025), Elsevier first and MDPI after: items A008, A017, A018, A003, A006, A007, A009, A021, A022 and A026 of the lab's bank of articles. Ranges are minimum–median–maximum across the papers that have the section; a typeset line is about 12 words in a single-column layout. The ranges describe how the group writes; the extent at the top of this contract stays the target.

**Measured size.** 5–17–45 paragraphs; about 1080–2890–5750 words; 0–4–7
subsections; no displayed equations; 1–5–31 citations, used only to anchor an
interpretation; 2–6–12 figures and 0–2–8 tables.

**Subsections, one per analysis, in this order when present:** the controlled or
synthetic scenario; comparison with the state of the art (mean ± standard deviation
over the repetitions) closed by its significance test; one block per contribution,
interpretability included; ablation and sensitivity; limitations, last. Eight of ten
merge results and discussion; six open on a controlled scenario; seven report a
significance test and seven an interpretability analysis, but only two an explicit
ablation. Subsections close on a *Taken together* synthesis; no section closes on one.
A subsection holds at least three paragraphs: two analyses that would leave one or two
paragraphs each share a subsection, which opens on what joins them and still names the
contribution each one validates.

**Writing.**

- **Sentences average 21–27 words.** Long enough to carry one claim and its qualifier, never a chain of three clauses.
- **One voice for the whole paper.** First person plural (*we propose*) or impersonal (*this work introduces*), chosen once; procedures that were run go in the passive past (*was evaluated using*).
- **Transitions come from the relation between claims, not from a list.** Name the relation first (contrast, cause, consequence, elaboration, example) and carry it with the sentence's own content: a clause (*yet*, *so*, *although*), a subject that points back (*that gap*, *this cost*), or no connector at all when the order of the sentences already says it. A stock connector (*However*, *Moreover*, *Notably*, *Specifically*, *In particular*, *Overall*, *Taken together*) is the exception: never the same one twice within five sentences, never most of a paragraph's openings, and a synthesis opener (*Overall*, *Taken together*) at most once per section (here, once per subsection: the synthesis that closes it).
- ***because* and *where* keep their jobs.** *because* states a cause the method or the data establish, at most once every few sentences and never stacked (*because …, and because …*); *where* opens the clause after an equation that defines its symbols, and nowhere else in prose (use *in which*, *when*, or two sentences). An evaluation is its own sentence, not a trailing *, which indicates …*.
- **The method has one name.** Expanded with its acronym at first use in each of the abstract and the body, then *the proposed* followed by the acronym.
- **Results are in the past tense, their reading in the present.** *The proposed
  model reached*; *this suggests that*.
- **Interpretation is hedged, never superlative.** *Suggests*, *indicates*, *is
  consistent with*; not *remarkable*, *perfect*, *cementing*.
- **Numbers are inline**: `80.9 \pm 1.7\%`, with the same decimals across a table and
  its text.
- **The best value of each column is in bold, and the caption says so**: *Bold marks
  the best result for each metric.*
- **A figure or table is the subject of its sentence** (*Table 4 compares*, *As shown
  in Figure 5,*), and its caption is a noun phrase followed by the one sentence a
  reader needs to read the panels, colours or bold — at most four lines, about 60
  words; further abbreviations go in a table note below the table or in the text.

## Inputs

### External inputs

| Input | Unblocks |
|---|---|
| The **illustrative records** — per-term loss histories, representative predictions with their comparators and bands, representation snapshots, embeddings with their labels, confusion counts and ROC points | `rd-illustrative` |
| The **results** — the main runs, against the baselines | `rd-general-task` |
| The **implementation** — the most demanding configuration, and the hardware declared in the setup | `rd-cost` |

### Internal chain

| Block | Depends on |
|---|---|
| `results-and-discussion.rd-illustrative` — what the novelty does at its basic stages | `materials-and-methods.mm-proposal` — the components of the proposal each illustration shows at work |
| `results-and-discussion.rd-general-task` — before any aggregate performance artefact, the Results show what the novelty does at its basic stages | `results-and-discussion.rd-illustrative` — the illustrative results, the block immediately before it |
| `results-and-discussion.rd-contribution-blocks` — a mechanism block opens by naming the previous block's result as the question it comes to answer | `results-and-discussion.rd-general-task` — the general task's evidence, the block immediately before it |
| `results-and-discussion.rd-contribution-blocks` — The property a contribution promised, and the instrument the setup named for it | `materials-and-methods.mm-proposal` — the enumerated contributions each property traces to |
| `results-and-discussion.rd-cost` — a mechanism block opens by naming the previous block's result as the question it comes to answer | `results-and-discussion.rd-contribution-blocks` — the per-contribution validation, the block immediately before cost |

### Structural decisions

- **Each artefact** depends on the runs, and the experimental setup's closing
  diagram must be able to locate it — a rule cutting across every block here,
  not a dependency on one specific block.
- **The third beat** (the mechanistic explanation) draws on the formulation,
  or on a property of the data — again cutting across every block, not
  naming one.
- **Limitations** lives in its own section, under its own contract — it is
  not a block of this section and carries no dependency on it.

## Disqualifiers

- The proposal referred to by anything but its acronym once the methods define it — a generic noun such as the model, the hybrid or our method, or its full name again — or a table or figure that reports it under another label.
- Aggregate performance shown before any illustrative result of the novelty.
- A table of two columns or two rows whose values a bar or pie chart, or the sentence, could carry.
- An interpretive mechanism, a baseline analysis or a qualitative-interpretability
  argument stated without a citation that supports it.
- A numbered equation.
- A preamble, or a closing summary artefact.
- A block that opens on prose with no artefact reference.
- An artefact that appears before any reference to it, or that nothing references at
  all.
- A pointer to a whole artefact when the value is in one of its parts.
- A number in prose that appears in no artefact.
- An artefact that cannot be located in the experimental setup's closing diagram —
  a reported cell the design never declared.
- A claim of improvement without the baseline it improves on, in the same artefact.
- A contribution with no block here.
- A block belonging to neither a contribution nor the general task.
- A property named here under a different name than the problem statement, the
  contribution, or the instrument gave it.
- A block organized by scenario without stating which contribution it validates.
- An artefact reading with no third beat — the number stated and never explained.
- A discussion written entirely in the assertive register.
- An explanation placed in a different paragraph from the number it explains.
- A conceded loss paired with an asserted gain instead of a measured one.
- A deficiency or restriction developed here instead of in the limitations section.
- A hypothesis verdict — supported, partially supported, not supported, inconclusive — stated instead of the measured result it rests on.
- An unfavourable result left out of the text and the tables, or told without its number and interval.
- A source cited more than once in the block, tables and figures apart. A later
  mention that names a work already cited is not an uncited claim.
- A citation credited to a result.
- A table used for a pattern, or a table used for a comparison a figure could carry when no reader must look up its values exactly.
- Limitations placed anywhere but last.
- Interpretation of a result no artefact contains.
- A comparison against the baselines with no statistical significance test.
- A scenario, split, metric, baseline, test, ablation variant, sweep, or
  interpretability measure that the experimental setup did not declare.
- An ablation variant or sweep declared in the setup with no reading here.
- An interpretability contribution read only qualitatively when the setup declared a
  faithfulness measure for it.
- The section closing on a synthesis paragraph.
- A table with values in bold whose caption does not say what the bold marks.
- A table with dashes in place of values whose note and caption do not say what the dash means.
- A table or figure that labels a test value *p* instead of *p-value*, that does not say
  against which method a paired test runs, or that does not say below which value a
  difference is significant.
- A rank or a count that the float it cites does not let the reader check: the float omits
  one of the cases compared, or shows another number with no reason given.
- A table that runs past `\textwidth`, or whose text prints below 0.70 or above 1.00
  times the body font size.
- A table scaled with `\resizebox`, `\scalebox` or `adjustbox` below 0.85, or scaled
  to `\textwidth`.
- A table with vertical rules, or a table whose caption sits below it.
- A round, attempt, pilot run, proof of concept or superseded experiment narrated or
  discussed: only the final, approved experiments and their results appear.
- The main comparison read over more than one evaluation window: the methods are compared on
  one evaluation window, or one held-out set, and another period enters only for an
  analysis the setup declared.
- A comparison closed without its outcome (*no claim is made*, *exploratory*): say which
  method had the better value, by how much and with which test value; when the test does not
  separate two methods, one sentence says so. What limits the comparison goes once, in the
  limitations.
- An `itemize` or `enumerate` list where a paragraph carries the same content.
- An idea, model or result discussed that no figure or table of the paper shows.
- A paragraph that serves no stated problem or contribution and that no block of this
  contract requires: it moves to the supplement or goes.
- An ablation or simpler arm that equals or beats the proposal on a reported metric,
  with no sentence that says what the full method measurably adds, or that it adds
  nothing measured.
- A gain credited to learning parts jointly, or within one model, with no result that
  compares the joint model with its parts.
- The word *hypothesis* for this work's own plan, or a rule, criterion or threshold of the plan reported as met or not met, instead of the measured result.

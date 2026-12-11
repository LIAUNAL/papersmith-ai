### The report contract, and why `verify` reads the document too

Every other check in this skill asks whether the run was sound. None of them asks
whether the document a human reads says what the run says — and a sound run with a
report that contradicts it is worse than no report, because the contradiction
arrives with the run's authority.

So the benchmark package declares its report alongside its arms, and `verify`
checks the notebooks against that declaration. It is a declaration and not a list
of names in the skill, and that is the whole point: nothing here may learn what a
metric is called in somebody's field.

```python
"report": {
    "renderers":       ["tables.render", "tables.render_summary"],
    "conclusions":     ["tables.conclusion", "tables.conclusion_scale"],
    "conclusionEntry": "tables.conclusions",
    "objectiveEntry":  "tables.objective",
    "figures":         ["figures.curves", "figures.grid"],
    "dimensions":      {"accuracy": "higher", "seconds": "lower"},
    "components":      {"terms": ["fit", "penalty"], "share": "penaltyShare"},
    "selections":      {"SEEDS": "the pilot, a prefix of FULL_SEEDS"},
    "record":          "tables.json",
    "records":         ["Results/summary.json", "Results/Benchmark", "Results/figures"],
}
```

Every module name above is invented, and invented from exactly two: `tables` and
`figures`, the two the kit's own declaration already uses. That is a rule and not
a habit — a worked example is the one place a reader most readily mistakes an
illustration for a practice, so an example that reached into somebody's
repository for a module name would be teaching that repository's layout as
everybody's. The suite holds this example to those two names.

What that buys, and each one is a way a report goes wrong while every number
behind it is right:

- **No measurement typed into prose.** A number written by hand cannot be
  recomputed, so it survives the run that contradicts it. This is the sharpest of
  the checks: it catches a conclusion written by hand, a caption left from an
  earlier campaign, and a sentence the figure beside it already disagrees with.
- **One measurement, one place.** Two renderings of one number are two things that
  can drift apart, and the reader cannot tell which one moved. The cell that
  writes the record is exempt — the record is supposed to hold everything.
- **Framing before, conclusion after.** What is measured, why, and which direction
  wins; then a conclusion that comes from a function. A reader should not have to
  reverse-engineer the direction of a column, and a conclusion typed by hand is
  the first failure wearing a sentence.
- **Selections computed, or declared with the rule that fixed them.** A constant
  naming a subset of another constant is a choice somebody made. It is legitimate
  when the rule looks at no outcome — and that is a claim a human makes, so it is
  stated where it can be argued with rather than inferred from the shape of a list.
- **A conclusion must be able to come out different.** `conclusionEntry` is run
  over the record and over the same record with its numbers permuted; identical
  text means the conclusion is tied to nothing. This is `trivialAssertions` pointed
  at the report — a conclusion that cannot come out wrong is measuring nothing, for
  exactly the reason an assertion that cannot fail proves nothing.
- **A cell that shows nothing showed nothing.** Every check above reads the code a
  cell contains. Three failures live only in what it *emitted*, and all three
  survive every reading of the source: a measurement computed and never displayed,
  a figure that came out as a *description of a figure*, and a rendering that came
  out as a *sentence*. The second hides well —
  displaying a figure object where the runtime never registered an image formatter
  emits a line of text like `<Figure size 640x480>`. The cell ran, raised nothing,
  produced an output, and anything reading `execution_count` and the error list
  calls it green. `verify` reports these as `unrendered` and `describedNotShown`.

  The third hides best of all, and it was measured rather than argued: in one real
  report, of 57 rendered outputs 6 carried a table and 21 explained why they had
  nothing to show. Each of those cells called a declared rendering, ran clean,
  emitted markdown, states its aim and carries a conclusion — so every check above
  stays quiet and the reader is told the document is fine. `verify` reports it as
  `statedNotShown`, and it is judged by the **structure** of what the cell emitted
  — a mime the runtime rendered as something other than prose, a markdown table's
  rule, a measurement, rows of values — and never by what the words say. Matching
  sentences would write one repository's prose, in one language, into a forge that
  is not allowed to know whose repository it is, and would go quiet on the next
  one. It is reported and never refused: a rendering legitimately has nothing to
  show before the run that fills it, and what is wrong today is only that the
  absence is invisible. Named and counted, the reader judges.
- **A term's share, not just its magnitude.** A term correctly implemented and
  multiplied by something tiny produces a column of near-zeros that reads like a
  result, and the numerator alone cannot tell *the term commanded nothing* from
  *the term was scaled to nothing* — both print small. `components` names the
  terms the arms combine and the dimension carrying their share; `verify` reports
  a declared term the record never carries as `componentsNotRecorded`, and more
  than one term with no share — or no declaration at all — as
  `componentsWithoutShare`. This one was measured rather than argued: a repository
  shipped `contribution` without its denominator and every other check was green,
  and what the ratio then showed on the first run was the two families optimizing
  objectives balanced an order of magnitude apart.

  It is a declaration and not a list here for the same reason the metric names
  are: nothing in this skill may learn what a term of somebody's objective is
  called. The check asks whether each declared component is recorded, never what
  it means.
- **A conclusion that restates its table has not concluded.** `restated` crosses
  from a rendering to the sentence written about it — the one direction every other
  duplication check is blind to, because the second copy is not a rendering. It is
  answerable only from what the two cells *emitted*: the number appears in neither
  source. A conclusion may name the value it rests on; past two it has stopped
  saying what the table cannot and started saying the table again. This one was
  also measured rather than argued: five conclusions in a real report were
  enumerating their own tables, one of them twenty-one numbers deep, with every
  other check clean.
- **And neither is a record nobody declared.** Every check above fires only on
  something somebody wrote down, so the repository running an experiment nobody
  accounted for is exactly the one where they all stay quiet. `records` names what
  a run leaves under `Results/`; anything else there comes back as
  `undeclaredRecords`. What it catches is a second experiment arriving as a file —
  its own scale, its own material role, its output feeding every later run — while
  the contract describes only the first.

  Format-agnostic, deliberately: filtering to `.json` would hand a silent pass to
  every repository that records in `.csv`, `.parquet` or `.npz`, and silent is the
  failure this exists to prevent. A repository that archives figures under
  `Results/` declares the directory once, and that declaration shows in the echo,
  so opting out of file-by-file accounting is a visible decision and not a gap.

  Scoped to `Results/` and not to the whole product, because `Models/` holds one
  artefact per checkpoint by this layout's own design; reporting sixty manifests
  as undeclared would be a finding nobody reads.

  Two outputs arrive after the run and belong in `records` too:
  `Results/discussion.json` and `Results/qualitative`, the closing discussion
  described in [After the pilot](#after-the-pilot-the-results-discussion).

  It says a file is unaccounted for. It cannot say the file is a second
  experiment — what it does is force the question, which is where somebody has to
  write down what the thing is.
- **A picture nobody declared is a contract that is short.** `undeclaredDrawings`
  names a cell that showed an image through no declared call. Without it the two
  findings above would be a courtesy rather than a net: they can only fire on a
  drawing call somebody wrote down, and the repository most likely to ship a figure
  that never rendered is exactly the one that never wrote one down — there the
  check goes silent and the report comes out clean. This was not an argument, it
  was measured: the first run of these checks against a real repository passed with
  `figures` empty and three cells drawing.

Two entries here are declarations and not lists in this skill, for the same reason
the metric names are not: `conclusionEntry`, because a check that has to guess at
signatures ends up reporting *could not exercise*, and that reads as a pass; and
`figures`, because asking whether a picture was shown must not require knowing how
anybody draws. A check that guessed at plotting libraries would go silent the
moment a repository used a different one. Declaring no drawing calls is not the
same as drawing nothing, so the echo of the contract shows the key even when it is
empty — and `undeclaredDrawings` is what makes the empty case cost something.

Two things do not need the declaration at all, because they read the *shape of the
output* instead of the code. An output the runtime could render only as plain text,
whose payload is an object's repr, is a description of the thing where the thing
belongs — no library is named to see that. It is judged per output and never per
cell: a rich rendering stores its repr *beside* itself, so a displayed Markdown
block carries `<IPython…Markdown object>` next to its `text/markdown`, and reading
the cell as a whole calls every heading in the notebook a figure that never drew.

**Every one of these is read off what a cell emitted, so on a stale notebook it
describes the run that happened and not the code that is there now.** A finding
whose notebook no longer matches the tree carries `fromStaleNotebook`. Without
it the two halves sit in one output two keys apart and nobody crosses them: the
finding says a conclusion restates its table, the notebook list says that
notebook is `stale-sources`, and the reader concludes the code is defective. It
was observed doing exactly that — a session proposed correcting a conclusion
that had already been corrected hours earlier, which risks a second, different
correction of the same thing. Re-run first; a finding that survives the re-run
is the one about the code.

`verify` reports this as `report`, beside `structure`, `fidelity`, `audit` and
`validation`. **A report in drift is reason not to offer the full run** — `probe`
answers `report-first` instead of `benchmark`. A campaign measured in hours can
otherwise print a wrong conclusion with the authority of thirty repetitions, and
correcting it afterwards costs the campaign rather than the sentence.

### Writing the report, not only checking it

A rule that exists only as a check is paid for with a campaign: the notebook is
written wrong, the grid runs, and the defect surfaces after the machine time is
spent. So the conventions below govern how the report is written, and the checks
above catch what slipped. None of them can be verified mechanically — that is why
they are here and not in the contract.

- **A figure is shown, never merely filed.** A cell that writes a picture and
  prints its path has reported a filename. The reader has to open something else
  to see what the cell claims to have produced, and a report that requires opening
  something else is not reporting. *Merely* is the whole of the rule: the archived
  copy stays, and stays vector — the notebook shows the picture inline **and** the
  cell writes the file a paper is built from. Both, and neither instead of the
  other. Nothing in `describedNotShown` or `undeclaredDrawings` reads what a cell
  wrote to disk, so keeping the archived figure can never be the reason a check
  turns red.
- **The framing is a paragraph, not a form.** What is being measured and how, what
  for, and what value would count as the good one. A reader should not have to
  reassemble the point from three bolded labels, and a template invites filling the
  slots rather than saying the thing.
- **A direction is not a target, and the target is computed.** "Higher is better"
  says which way to look and nothing about where good stops; a reader who does not
  already know the metric learns nothing from it. What they need is the landmark —
  a chance level, a bound, an agreement across runs — and that landmark is a
  number, so typing it into the prose ages exactly as a measurement typed into the
  prose does: the day a constant moves, the sentence goes on naming the old one.
  So the framing has a written half and a computed one. `objectiveEntry` is the
  package's call that states, for a dimension, the value being aimed at;
  `verify` reports a section that never states one as `unaimed`, and reports a
  package that declares no entry at all with that absence as the reason rather
  than passing it in silence.

  **What this must never become is a list of kinds of objective.** A check that
  could tell a chance level from a unit interval would have learned somebody's
  field and would go quiet in the next repository that measures something else.
  The skill asks only whether the section states its objective; what the objective
  *is* belongs to the package, exactly as the metric names do.
- **What the framing carries, the figure does not repeat.** No title restating the
  heading directly above it. No caption restating bounds the notebook already
  stated. Stating them twice is the duplication rule again, in two media.
- **A figure that may reach the paper is saved for print.** Copy
  `skills/experimental-implementation/assets/kit/ps_figures.py` beside the
  drawing code and use `apply_style(body_pt, printed_width_fraction)` and
  `save_figure(fig, path_pdf)`: a vector PDF with embedded text, tight and
  transparent, no in-figure title (the caption carries it), and every label,
  tick and legend between 0.70 and 1.00 x the manuscript body at its printed
  size.
  `paper_cli.py place` refuses a figure that breaks any of these.
- **Decoration appears once.** Axis labels shared by every panel collapse into one
  for the whole figure; tick labels stay at the border. But whether an axis really
  is shared is a claim about the data, so the drawing code **measures it** and
  collapses only what it found — a grid whose panels quietly differ in range, drawn
  as if they shared one, is a figure that lies in the direction of tidiness.
- **The picture qualifies, the table quantifies, and that is the order.** The
  figure shows the shape; the table that puts numbers on that shape reads better
  after it than before it.
- **The stamp is stated once, computed, and binds everything under it.** Bounds
  repeated on every table train the reader to skip them, which is the opposite of
  what they are for. The line describing a table and the stamp that bounds the run
  belong to the framing, not to the renderer's output.
- **The conclusion names who.** Not a description of the distribution — who is
  ahead, on what evidence, and plainly when the evidence does not reach far enough
  to call it. That last clause is not a hedge: below the declared floor of
  repetitions there is no verdict to give, and a conclusion that names a winner
  anyway is reading noise out loud.
- **A table reports the extreme only where the extreme is the unflattering side.**
  The best of N repetitions grows with the method's own dispersion, so printing it
  beside a mean flatters the noisiest arm — the same reason the median artefact is
  kept and never the best. A worst case is the other direction and informs.

### The record a later session reads

That summary is the record, and it is the only one. A later session reads it to learn
that a run happened, under which reduction, and against which revision — nothing is
stored outside the repository, so nothing can fall out of sync.

Three properties make it usable rather than merely present:

- **It lives where the verification looks.** A correct record at a path nobody opens
  protects nothing.
- **Its revision declares it stale by inspection**, with no bookkeeping anywhere else.
- **The readable summary beside it is generated, never written by hand.** It is emitted
  by the notebook along with the results, carrying the revision, the protocol read from
  the configuration, the arms and the numbers. Regenerated on every run, it cannot
  drift from what it describes, because it *is* what it describes. A hand-written
  summary is a second source of truth: it goes stale in silence and is believed anyway,
  which is the same failure as a notebook that exists and never ran.

The method's own package declares, in `__implementation__`, **which revision the
whole implementation is built against**, and the benchmark package declares
**which sections and equations each arm exercises**. Neither carries
`__provenance__` — the benchmark implements no equation — but without the two
together nobody can answer the question a new revision immediately raises: does
this change oblige the bench to change? Together, the drift report names the
arms a changed section reaches.

**And `__implementation__` declares its own premises beside `revision`**: what
kind of prediction the protocol assumes, over which statistical unit, by which
metric and in which direction. Those are what a change of reach destroys — a
formulation that moves from deciding a class to estimating a quantity leaves
every arm intact and every dimension meaningless. Nothing can rule on that
automatically, and nothing should try. What the tool can do is put the
premises beside what changed, so the question *is this still the same
experiment* gets asked with them in view instead of not getting asked at all.

### What has to survive the session, and what cannot be recovered later

- **Two phases, two notebooks: one trains and measures, the other loads and analyses.**
  The split is what makes a later question cheap — anything computable from weights and
  data can be added whenever it occurs to somebody. It comes with a consequence that
  has to be said out loud rather than discovered: **whatever exists only while training
  runs must be recorded now or it is gone.** Loss trajectories, per-epoch measurements,
  what a quantity did on its way to its final value — none of that can be recovered
  from a checkpoint, and re-running the campaign is the only way back.
- **A manifest with explicit indices beside every kept artefact.** Rebuilding the
  material by re-running the draw depends on every library involved producing the same
  permutation it produced the first time, which nobody promises across versions. Write
  down which inputs went where. A model that travels without its material can only be
  measured on something else.
- **The formulation's preconditions are guaranteed by the sampler.** Where the
  mathematics requires a non-empty index set, a positive trace, a class present on both
  sides, the pipeline arranges it by construction. The code that raises is right to
  raise; the mistake is letting a draw provoke it in the middle of an epoch and reading
  the crash as a defect of the method.

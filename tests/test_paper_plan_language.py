"""The manuscript reports results, never the plan's hypotheses or a failed plan.

A hypothesis, its code and its verdict are the workspace's instruments. The
paper states what was measured; what bounds a result is written once, as scope,
in the limitations, and the improvement it opens is future work. `write`,
`write --precheck` and `humanize --apply` refuse the word
(`DRAFT_HYPOTHESIS_WORDING`) and a plan reported as unmet
(`DRAFT_UNMET_PLAN`); `verify` reports the whole manuscript under
`plan-language`. The lines whose reporting guidelines ask for prespecified
hypotheses, and the restructure line, are exempt.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "skills" / "paper-writing" / "scripts"))

import paper_cli  # noqa: E402
import paper_coherence  # noqa: E402
import paper_verdicts  # noqa: E402
import paper_write  # noqa: E402
from impl_refusals import Refused  # noqa: E402

WORDING = ("Four hypotheses are tested.", "The hypothesis concerns the horizon.",
           "We hypothesize that the skip lowers the error.", "The null hypothesis is equal ranks.")
UNMET = ("The confirmation rule was not met.", "The inputs did not meet the rule fixed beforehand.",
         "The criterion is not satisfied at four quarters.", "The reading failed to reach the threshold.",
         "The difference between the groups is not established, 0.07 [-0.08, 0.21].")
FREE = ("The two errors differ by 0.006 points, with an interval from -0.055 to 0.042.",
        "Recordings that did not meet the inclusion criteria were left out.",
        "The configuration was chosen with the results of 2023 to 2025 known.",
        "A hypothetical city serves as the example.")


def workspace(test: unittest.TestCase, kind: str | None = None) -> Path:
    tmp = tempfile.TemporaryDirectory()
    test.addCleanup(tmp.cleanup)
    root = Path(tmp.name)
    (root / "paper").mkdir()
    if kind is not None:
        (root / ".papersmith").mkdir()
        (root / ".papersmith" / "config.json").write_text(json.dumps({"paper_kind": kind}), encoding="utf-8")
    return root / "paper"


class ScanTests(unittest.TestCase):
    def test_the_word_is_found_in_every_form(self) -> None:
        for text in WORDING:
            with self.subTest(text=text):
                self.assertEqual(len(paper_verdicts.scan_wording(text)), 1)

    def test_an_unmet_plan_is_found(self) -> None:
        for text in UNMET:
            with self.subTest(text=text):
                self.assertEqual(len(paper_verdicts.scan_unmet(text)), 1)

    def test_measured_results_and_scope_are_free(self) -> None:
        for text in FREE:
            with self.subTest(text=text):
                self.assertEqual(paper_verdicts.scan_wording(text) + paper_verdicts.scan_unmet(text), [])

    def test_a_hypothesis_of_the_cited_literature_is_free(self) -> None:
        for text in ("The natural-rate hypothesis of Phelps et al.~\\cite{phelps1967} predicts no trade-off.",
                     "Pruned networks follow the lottery ticket hypothesis \\citep{frankle2019}."):
            with self.subTest(text=text):
                self.assertEqual(paper_verdicts.scan_wording(text), [])

    def test_keys_labels_comments_and_math_are_not_read(self) -> None:
        self.assertEqual(paper_verdicts.scan_wording(
            "See Table~\\ref{tab:hypotheses}. % the hypothesis\nIt follows \\cite{hypothesis2026class}."), [])

    def test_a_hit_names_its_line(self) -> None:
        self.assertEqual(paper_verdicts.scan_wording("Fine sentence.\nThe hypothesis holds.")[0]["line"], 2)


class RefusalTests(unittest.TestCase):
    def refused(self, block: str, latex: str, kind: str | None = None) -> str | None:
        try:
            paper_write.check_plan_language(workspace(self, kind), block, latex)
        except Refused as refusal:
            return refusal.code
        return None

    def test_the_word_is_refused_in_every_section(self) -> None:
        for block in ("abstract.slot-1", "introduction.block-5", "experimental-setup.es-dataset",
                      "results-and-discussion.rd-x", "limitations.lim-x", "conclusions.concl-block-4"):
            with self.subTest(block=block):
                self.assertEqual(self.refused(block, WORDING[0]), "DRAFT_HYPOTHESIS_WORDING")

    def test_an_unmet_plan_is_refused_where_results_are_told(self) -> None:
        for block in ("abstract.slot-6", "results-and-discussion.rd-x", "limitations.lim-x",
                      "conclusions.concl-block-2"):
            with self.subTest(block=block):
                self.assertEqual(self.refused(block, UNMET[0]), "DRAFT_UNMET_PLAN")
        self.assertIsNone(self.refused("materials-and-methods.mm-x", UNMET[0]))

    def test_lines_that_report_prespecified_hypotheses_are_exempt(self) -> None:
        for kind in ("experiment-intervention", "observational-measurement", "lab-simulation",
                     "qualitative-participatory", "restructure"):
            with self.subTest(kind=kind):
                self.assertIsNone(self.refused("results-and-discussion.rd-x", WORDING[0] + " " + UNMET[0], kind))
        for kind in ("experimental", "review", "hardware", "data-resource"):
            with self.subTest(kind=kind):
                self.assertEqual(self.refused("introduction.block-5", WORDING[0], kind), "DRAFT_HYPOTHESIS_WORDING")

    def test_the_refusals_are_classified_and_shared(self) -> None:
        for code in ("DRAFT_HYPOTHESIS_WORDING", "DRAFT_UNMET_PLAN"):
            self.assertEqual(paper_cli.REFUSAL_CLASSIFICATION[code], paper_cli.WORK_STATE)
        source = (REPO / "skills/paper-writing/scripts/paper_cli.py").read_text(encoding="utf-8")
        self.assertIn("paper_write.check_plan_language(paper_dir, args.block, draft_body)", source)


class VerifyTests(unittest.TestCase):
    TEX = ("\\documentclass{article}\\begin{document}\n\\section{Results}\nThe rule was not met.\n"
           "\\section{Conclusions}\nFour hypotheses are tested. The error fell.\n\\end{document}\n")

    def entry(self, **kwargs) -> dict:
        report = paper_coherence.run(self.TEX.encode(), **kwargs)
        return next(e for e in report if e["check"] == "plan-language")

    def test_the_whole_manuscript_is_read(self) -> None:
        entry = self.entry()
        self.assertEqual(entry["verdict"], "warn")
        self.assertEqual(len(entry["findings"]), 2)

    def test_an_exempt_line_is_unmeasured(self) -> None:
        entry = self.entry(plan_language=False)
        self.assertEqual((entry["verdict"], entry["unmeasured_reason"]), ("unmeasured", "LINE_REPORTS_HYPOTHESES"))

    def test_the_patterns_are_restated_equal(self) -> None:
        self.assertEqual(paper_coherence.PLAN_WORD_PATTERN, paper_verdicts.WORD_PATTERN)
        self.assertEqual(paper_coherence.PLAN_UNMET_PATTERN, paper_verdicts.UNMET_PATTERN)
        self.assertEqual(paper_coherence.PLAN_END_PATTERN, paper_verdicts.END_PATTERN)
        self.assertEqual(paper_coherence.PLAN_UNMET_SECTIONS, paper_verdicts.UNMET_SECTIONS)


class ContractAndAgentTests(unittest.TestCase):
    BULLET = "- The word *hypothesis* for this work's own plan, or a rule, criterion or threshold of the plan reported as met or not met, instead of the measured result."

    def test_the_contracts_carry_the_disqualifier(self) -> None:
        for name in ("02-experimental-setup", "03-results-and-discussion", "04-limitations", "06-introduction",
                     "07-conclusions", "08-abstract"):
            with self.subTest(contract=name):
                self.assertIn(self.BULLET, (REPO / f"sections/{name}.md").read_text(encoding="utf-8"))

    def test_an_unfavourable_number_is_never_dropped(self) -> None:
        for rel in ("sections/04-limitations.md", ".claude/agents/redactor.md", "skills/paper-writing/SKILL.md"):
            with self.subTest(file=rel):
                self.assertIn("unfavourable number", (REPO / rel).read_text(encoding="utf-8"))

    def test_the_judge_never_asks_for_a_verdict_in_the_paper(self) -> None:
        text = (REPO / ".claude/agents/paper-reviewer.md").read_text(encoding="utf-8")
        self.assertIn("Never ask the paper to print a hypothesis", text)


if __name__ == "__main__":
    unittest.main()

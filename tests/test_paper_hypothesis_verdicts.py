"""The results and the conclusions state no hypothesis verdict.

A manuscript's Results-and-Discussion and Conclusions report the concepts and
the measured results, what is new and its contrast with the comparators; a
hypothesis declared supported, not supported or inconclusive belongs to none of
them, and a restriction belongs to the limitations section. `write --precheck`,
`write` and `humanize --apply` refuse such a draft (`DRAFT_HYPOTHESIS_VERDICT`)
in those two sections only; `test_paper_plan_language.py` holds the word itself
out of every section.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "skills" / "paper-writing" / "scripts"))
sys.path.insert(0, str(REPO / "tests"))
import test_paper_writing as tpw  # noqa: E402

import paper_cli  # noqa: E402
import paper_verdicts  # noqa: E402
import paper_write  # noqa: E402
from impl_refusals import Refused  # noqa: E402

VERDICT = "Its confirmatory hypothesis, that it beats the comparators, was inconclusive."
NOT_SUPPORTED = "The second hypothesis was not supported at the longest horizon."


class ScanTests(unittest.TestCase):
    def test_flags_a_hypothesis_paired_with_a_verdict_term(self) -> None:
        for term in ("supported", "unsupported", "partially supported", "not supported", "inconclusive",
                     "rejected", "confirmed", "refuted", "falsified"):
            with self.subTest(term=term):
                hits = paper_verdicts.scan(f"The hypothesis was {term} by the data.")
                self.assertEqual(len(hits), 1)
                self.assertEqual(hits[0]["line"], 1)

    def test_the_plural_and_the_noun_verdict(self) -> None:
        self.assertEqual(len(paper_verdicts.scan("The hypotheses received a mixed verdict.")), 1)

    def test_a_result_without_a_hypothesis_word_is_free(self) -> None:
        self.assertEqual(paper_verdicts.scan("The intervals were conservative and the error fell."), [])

    def test_a_hypothesis_without_a_verdict_is_free(self) -> None:
        self.assertEqual(paper_verdicts.scan("The hypothesis concerns the horizon."), [])

    def test_math_comments_and_reference_arguments_are_not_read(self) -> None:
        latex = ("The effect, $H_0$ rejected, is shown in \\ref{hypothesis-supported}. % hypothesis refuted\n"
                 "See \\cite{hypothesis-confirmed}.")
        self.assertEqual(paper_verdicts.scan(latex), [])

    def test_each_hit_names_line_and_sentence(self) -> None:
        hit = paper_verdicts.scan("Fine sentence.\n" + VERDICT)[0]
        self.assertEqual(hit["line"], 2)
        self.assertIn("inconclusive", hit["text"])


class PrecheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.paper_dir = Path(self._tmp.name) / "paper"

    def _precheck(self, block_id: str, latex: str) -> dict:
        tpw._write_fixture(self.paper_dir, tpw._marker_pair(block_id, b"Old body.\n"))
        contract = tpw._write_contract(block_id=block_id, citations_regime="none", evidence_set=())
        draft = {"latex": latex, "bindings": [{"sentence": latex, "binding": "structural"}]}
        return paper_write.precheck_block(self.paper_dir, contract, draft)

    def test_results_and_conclusions_blocks_refuse_the_verdict(self) -> None:
        for block_id in ("results-and-discussion.rd-findings", "conclusions.concl-block-2"):
            for sentence in (VERDICT, NOT_SUPPORTED):
                with self.subTest(block=block_id, sentence=sentence):
                    with self.assertRaises(Refused) as caught:
                        self._precheck(block_id, sentence)
                    self.assertEqual(caught.exception.code, "DRAFT_HYPOTHESIS_VERDICT")
                    self.assertIn("line 1", caught.exception.detail)
                    self.assertIn("limitations", caught.exception.detail)
                    self.assertIn("comparators", caught.exception.detail)

    def test_other_sections_are_refused_for_the_word_not_the_verdict(self) -> None:
        for block_id in ("experimental-setup.es-hypotheses", "limitations.lim-items",
                         "materials-and-methods.mm-proposal"):
            with self.subTest(block=block_id):
                with self.assertRaises(Refused) as caught:
                    self._precheck(block_id, VERDICT)
                self.assertEqual(caught.exception.code, "DRAFT_HYPOTHESIS_WORDING")

    def test_a_results_sentence_without_a_hypothesis_word_passes(self) -> None:
        result = self._precheck("results-and-discussion.rd-findings", "The intervals were conservative.")
        self.assertEqual(result["status"], "precheck-passed")

    def test_write_refuses_and_spends_no_attempt(self) -> None:
        block_id = "conclusions.concl-block-2"
        tpw._write_fixture(self.paper_dir, tpw._marker_pair(block_id, b"Old body.\n"))
        contract = tpw._write_contract(block_id=block_id, citations_regime="none", evidence_set=())
        draft = {"latex": NOT_SUPPORTED, "bindings": [{"sentence": NOT_SUPPORTED, "binding": "structural"}]}
        with self.assertRaises(Refused) as caught:
            paper_write.write_block(self.paper_dir, contract, draft, tpw._CLEAN_AUDIT)
        self.assertEqual(caught.exception.code, "DRAFT_HYPOTHESIS_VERDICT")
        self.assertFalse(paper_write._ledger_path(self.paper_dir, block_id).exists())


class HumanizeAndClassificationTests(unittest.TestCase):
    def test_the_refusal_is_classified(self) -> None:
        self.assertEqual(paper_cli.REFUSAL_CLASSIFICATION["DRAFT_HYPOTHESIS_VERDICT"], paper_cli.WORK_STATE)

    def test_humanize_apply_shares_the_check(self) -> None:
        source = (REPO / "skills" / "paper-writing" / "scripts" / "paper_cli.py").read_text(encoding="utf-8")
        self.assertIn("paper_write.check_hypothesis_verdicts(args.block, draft_body)", source)

    def test_the_check_refuses_directly_for_a_scoped_block_only(self) -> None:
        with self.assertRaises(Refused) as caught:
            paper_write.check_hypothesis_verdicts("results-and-discussion.rd-x", VERDICT)
        self.assertEqual(caught.exception.code, "DRAFT_HYPOTHESIS_VERDICT")
        paper_write.check_hypothesis_verdicts("limitations.lim-x", VERDICT)


class ContractTests(unittest.TestCase):
    BULLET = ("- A hypothesis verdict — supported, partially supported, not supported, inconclusive — "
              "stated instead of the measured result it rests on.")

    def _text(self, rel: str) -> str:
        return (REPO / rel).read_text(encoding="utf-8")

    def test_both_contracts_carry_the_verdict_disqualifier(self) -> None:
        for rel in ("sections/03-results-and-discussion.md", "sections/07-conclusions.md",
                    "caztor/guides/03-results-and-discussion.md", "caztor/guides/07-conclusions.md"):
            with self.subTest(file=rel):
                self.assertIn(self.BULLET, self._text(rel))

    def test_results_restrictions_belong_to_the_limitations_section(self) -> None:
        bullet = "A deficiency or restriction developed here instead of in the limitations section."
        for rel in ("sections/03-results-and-discussion.md", "caztor/guides/03-results-and-discussion.md"):
            with self.subTest(file=rel):
                self.assertIn(bullet, self._text(rel))
                self.assertNotIn("A deficiency justified here and absent from limitations.", self._text(rel))

    def test_conclusions_findings_are_results_not_verdicts(self) -> None:
        text = self._text("sections/07-conclusions.md")
        self.assertNotIn("one finding per contribution or hypothesis", text)
        self.assertIn("contrast with the comparators", text)


if __name__ == "__main__":
    unittest.main()

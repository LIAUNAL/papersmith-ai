"""The proposal keeps one name from its methods definition onward.

The introduction presents the proposal with its full name and acronym, the
methods define the pair explicitly, and every later section, table and figure
uses the acronym. `write --precheck`, `write` and `humanize --apply` refuse a
draft that refers to it by a generic noun or writes the full name again
(`DRAFT_METHOD_NAME_INCONSISTENT`); `verify` reports the whole manuscript
under the advisory `method-name` coherence check.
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
import paper_coherence  # noqa: E402
import paper_method_name  # noqa: E402
import paper_write  # noqa: E402
from impl_refusals import Refused  # noqa: E402

FULL = "pooled seasonal autoregressive--neural hybrid"
NAME = (FULL, "PSANH")
INTRO = ("This work introduces a pooled seasonal autoregressive--neural hybrid (PSANH) for unemployment. "
         "It improves the error.")


def main_tex(*, methods: str = "", results: str = "", conclusions: str = "", setup: str = "",
             intro: str = INTRO) -> bytes:
    return (
        "\\documentclass{article}\\begin{document}\n"
        f"\\begin{{abstract}}\nA short abstract.\n\\end{{abstract}}\n"
        f"\\section{{Introduction}}\n{intro}\n"
        f"\\section{{Materials and Methods}}\n{methods}\n"
        f"\\section{{Experimental Setup}}\n{setup}\n"
        f"\\section{{Results and Discussion}}\n{results}\n"
        f"\\section{{Conclusions}}\n{conclusions}\n"
        "\\end{document}\n").encode()


GOOD = dict(
    methods=f"We define the {FULL} (PSANH) here. PSANH pools the series.",
    setup="PSANH is trained on every fold.",
    results=("PSANH wins.\n\\begin{table}\\begin{tabular}{ll}PSANH & 0.1\\end{tabular}"
             "\\caption{PSANH against the baselines.}\\end{table}"),
    conclusions="PSANH reduces the error.",
)


def entry(tex: bytes, record: dict | None = None, name=paper_coherence._DERIVE) -> dict:
    return {e["check"]: e for e in paper_coherence.run(tex, record, name)}["method-name"]


class NameTests(unittest.TestCase):
    def test_derived_from_the_introduction_sentence(self) -> None:
        self.assertEqual(paper_method_name.proposal_name(main_tex().decode()), NAME)

    def test_derived_from_the_abstract_when_the_introduction_has_none(self) -> None:
        tex = main_tex(intro="Nothing here.").decode().replace(
            "A short abstract.", "This paper introduces a Hamiltonian neural forecaster (HNF).")
        self.assertEqual(paper_method_name.proposal_name(tex), ("Hamiltonian neural forecaster", "HNF"))

    def test_a_recorded_declaration_wins(self) -> None:
        import paper_region
        body = {"generation": 1, "records": [
            {"kind": "declaration", "id": "method-name", "value": "Dual spectral network (DSN)",
             "fixed": True, "recorded": "x", "generation": 1}]}
        region, _digest = paper_region.build_region_bytes("declarations", body)
        tex = main_tex().decode() + region.decode()
        self.assertEqual(paper_method_name.proposal_name(tex), ("Dual spectral network", "DSN"))

    def test_none_when_nothing_qualifies(self) -> None:
        self.assertIsNone(paper_method_name.proposal_name(main_tex(intro="We study data (A).").decode()))
        self.assertIsNone(paper_method_name.proposal_name(
            main_tex(intro="This work introduces a hybrid (PSANH).").decode()))


class ScanTests(unittest.TestCase):
    def test_generic_reference_without_the_acronym_is_flagged(self) -> None:
        hits = paper_method_name.scan("The proposed forecaster wins.\nThe proposed model also.", NAME)
        self.assertEqual([h["line"] for h in hits], [1, 2])

    def test_the_acronym_after_the_noun_or_alone_is_free(self) -> None:
        self.assertEqual(paper_method_name.scan("The proposed PSANH wins. The proposed model PSANH too.", NAME), [])

    def test_a_second_expansion_is_flagged_in_any_block(self) -> None:
        text = "The pooled seasonal autoregressive-neural hybrid wins."
        self.assertEqual(len(paper_method_name.scan(text, NAME)), 1)
        self.assertEqual(len(paper_method_name.scan(f"The {FULL} (PSANH) wins.", NAME)), 1)

    def test_the_methods_definition_is_allowed(self) -> None:
        self.assertEqual(paper_method_name.scan(f"We define the {FULL} (PSANH) here.", NAME, methods=True), [])
        self.assertEqual(len(paper_method_name.scan(f"The {FULL} is defined here.", NAME, methods=True)), 1)

    def test_math_and_comments_are_not_read(self) -> None:
        self.assertEqual(paper_method_name.scan("% the proposed model\n$the proposed model$", NAME), [])


class WriteTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.paper_dir = Path(self._tmp.name) / "paper"

    def _precheck(self, block_id: str, latex: str, *, intro: bool = True) -> dict:
        body = tpw._marker_pair(block_id, b"Old body.\n")
        head = main_tex().decode() if intro else "\\documentclass{article}\n"
        tpw._write_fixture(self.paper_dir, head.encode() + body)
        contract = tpw._write_contract(block_id=block_id, citations_regime="none", evidence_set=())
        draft = {"latex": latex, "bindings": [{"sentence": latex, "binding": "structural"}]}
        return paper_write.precheck_block(self.paper_dir, contract, draft)

    def test_a_generic_noun_in_results_is_refused(self) -> None:
        with self.assertRaises(Refused) as caught:
            self._precheck("results-and-discussion.rd-findings", "The proposed forecaster wins.")
        self.assertEqual(caught.exception.code, "DRAFT_METHOD_NAME_INCONSISTENT")
        self.assertIn("line 1", caught.exception.detail)
        self.assertIn("Refer to the proposal as PSANH once the methods define it", caught.exception.detail)

    def test_a_re_expanded_name_in_conclusions_is_refused(self) -> None:
        with self.assertRaises(Refused) as caught:
            self._precheck("conclusions.concl-block-2", f"The {FULL} reduces the error.")
        self.assertEqual(caught.exception.code, "DRAFT_METHOD_NAME_INCONSISTENT")

    def test_acronym_use_and_the_methods_definition_pass(self) -> None:
        self.assertEqual(self._precheck("results-and-discussion.rd-findings",
                                        "The proposed PSANH wins.")["status"], "precheck-passed")
        self.assertEqual(self._precheck("materials-and-methods.mm-proposal",
                                        f"We define the {FULL} (PSANH).")["status"], "precheck-passed")

    def test_the_introduction_is_exempt(self) -> None:
        self.assertEqual(self._precheck("introduction.in-open",
                                        "The proposed forecaster wins.")["status"], "precheck-passed")

    def test_no_refusal_when_main_tex_defines_no_name(self) -> None:
        result = self._precheck("results-and-discussion.rd-findings", "The proposed forecaster wins.",
                                intro=False)
        self.assertEqual(result["status"], "precheck-passed")

    def test_a_structural_sentence_may_name_the_proposal(self) -> None:
        latex = "This section sets out PSANH through the subsections."
        result = self._precheck("materials-and-methods.mm-proposal", latex)
        self.assertEqual(result["status"], "precheck-passed")

    def test_a_structural_sentence_still_refuses_an_unrelated_capitalised_name(self) -> None:
        with self.assertRaises(Refused) as caught:
            self._precheck("materials-and-methods.mm-proposal", "This section sets out Zorblax through the subsections.")
        self.assertEqual(caught.exception.code, "STRUCTURAL_CARRIES_CLAIM")

    def test_without_a_name_on_disk_the_acronym_is_still_external(self) -> None:
        with self.assertRaises(Refused) as caught:
            self._precheck("materials-and-methods.mm-proposal", "This section sets out PSANH through the subsections.",
                           intro=False)
        self.assertEqual(caught.exception.code, "STRUCTURAL_CARRIES_CLAIM")

    def test_write_refuses_and_spends_no_attempt(self) -> None:
        block_id = "conclusions.concl-block-2"
        tpw._write_fixture(self.paper_dir, main_tex() + tpw._marker_pair(block_id, b"Old body.\n"))
        contract = tpw._write_contract(block_id=block_id, citations_regime="none", evidence_set=())
        latex = "The proposed model wins."
        draft = {"latex": latex, "bindings": [{"sentence": latex, "binding": "structural"}]}
        with self.assertRaises(Refused) as caught:
            paper_write.write_block(self.paper_dir, contract, draft, tpw._CLEAN_AUDIT)
        self.assertEqual(caught.exception.code, "DRAFT_METHOD_NAME_INCONSISTENT")
        self.assertFalse(paper_write._ledger_path(self.paper_dir, block_id).exists())

    def test_the_refusal_is_classified_and_humanize_shares_the_check(self) -> None:
        self.assertEqual(paper_cli.REFUSAL_CLASSIFICATION["DRAFT_METHOD_NAME_INCONSISTENT"], paper_cli.WORK_STATE)
        source = (REPO / "skills" / "paper-writing" / "scripts" / "paper_cli.py").read_text(encoding="utf-8")
        self.assertIn("paper_write.check_method_name(paper_dir, args.block, draft_body)", source)


class VerifyTests(unittest.TestCase):
    def kinds(self, **sections) -> set[str]:
        e = entry(main_tex(**sections))
        self.assertEqual(e["verdict"], "warn" if e["findings"] else "pass")
        return {f["kind"] for f in e["findings"]}

    def test_a_consistent_manuscript_passes(self) -> None:
        e = entry(main_tex(**GOOD))
        self.assertEqual((e["verdict"], e["findings"]), ("pass", []))

    def test_unmeasured_without_a_name(self) -> None:
        e = entry(main_tex(intro="Nothing here.", **GOOD))
        self.assertEqual((e["verdict"], e["unmeasured_reason"]), ("unmeasured", "NO_PROPOSAL_NAME"))

    def test_definition_missing(self) -> None:
        self.assertIn("definition-missing", self.kinds(**{**GOOD, "methods": "PSANH pools the series."}))

    def test_acronym_unused_in_results_and_conclusions(self) -> None:
        e = entry(main_tex(**{**GOOD, "results": "Results are good.", "conclusions": "It works."}))
        self.assertEqual({(f["section"], f["kind"]) for f in e["findings"] if f["kind"] == "acronym-unused"},
                         {("results-and-discussion", "acronym-unused"), ("conclusions", "acronym-unused")})

    def test_floats_without_the_acronym(self) -> None:
        results = ("PSANH wins.\n\\begin{table}\\begin{tabular}{ll}Model & 0.1\\end{tabular}"
                   "\\caption{Errors.}\\end{table}")
        self.assertIn("floats-without-acronym", self.kinds(**{**GOOD, "results": results}))

    def test_full_name_again(self) -> None:
        self.assertIn("full-name-again", self.kinds(**{**GOOD, "conclusions": f"PSANH, the {FULL}, wins."}))

    def test_generic_head_noun(self) -> None:
        self.assertIn("generic-head-noun", self.kinds(**{**GOOD, "results": GOOD["results"] + " The hybrid wins."}))

    def test_head_noun_continuing_a_declared_name_is_free(self) -> None:
        record = {"facts": {"contributions": ["pooled hybrid forecaster"]}}
        tex = main_tex(**{**GOOD, "results": GOOD["results"] + " The hybrid forecaster wins."})
        self.assertNotIn("generic-head-noun", {f["kind"] for f in entry(tex, record)["findings"]})
        self.assertIn("generic-head-noun", {f["kind"] for f in entry(tex)["findings"]})

    def test_a_declaration_name_is_passed_through(self) -> None:
        e = entry(main_tex(intro="Nothing here.", **GOOD), None, NAME)
        self.assertEqual(e["verdict"], "pass")


class ContractTests(unittest.TestCase):
    METHODS = "The proposal presented without its full name and acronym, or under a name other than the one the introduction gives it."
    LATER = ("The proposal referred to by anything but its acronym once the methods define it — a generic noun "
             "such as the model, the hybrid or our method, or its full name again — or a table or figure that "
             "reports it under another label.")

    def _text(self, rel: str) -> str:
        return (REPO / rel).read_text(encoding="utf-8")

    def test_methods_contract_carries_the_definition_disqualifier(self) -> None:
        for rel in ("sections/01-materials-and-methods.md", "caztor/guides/01-materials-and-methods.md"):
            with self.subTest(file=rel):
                self.assertIn(self.METHODS, self._text(rel))

    def test_later_contracts_carry_the_acronym_disqualifier(self) -> None:
        for name in ("02-experimental-setup", "03-results-and-discussion", "04-limitations", "07-conclusions"):
            for rel in (f"sections/{name}.md", f"caztor/guides/{name}.md"):
                with self.subTest(file=rel):
                    self.assertIn(self.LATER, self._text(rel))


if __name__ == "__main__":
    unittest.main()

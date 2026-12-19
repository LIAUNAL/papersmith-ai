"""The manuscript names no papersmith workflow identifier.

Hypothesis, pillar and experiment codes (H11, P2, E14), the markers of the
bindings (`[exp:...]`), gate names (G-EXP-POC) and the revision tags of the
workflow ("protocol v05") mean nothing to a reader. `write --precheck`,
`write` and `humanize --apply` refuse a draft that carries one
(`DRAFT_WORKFLOW_IDENTIFIER`), and `verify` reports the whole manuscript
under the advisory `workflow-identifiers` coherence check.
"""

from __future__ import annotations

import json
import shutil
import subprocess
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
import paper_identifiers  # noqa: E402
import paper_write  # noqa: E402
from impl_refusals import Refused  # noqa: E402


def tokens(latex: str) -> list[str]:
    return [hit["token"] for hit in paper_identifiers.scan(latex)]


class ScanFlagsTests(unittest.TestCase):
    def test_hypothesis_pillar_and_experiment_codes(self) -> None:
        for code in ("H11", "H7a", "P2", "E14"):
            with self.subTest(code=code):
                self.assertEqual(tokens(f"As {code} held, the error fell."), [code])

    def test_a_hit_names_its_line_and_text(self) -> None:
        hit = paper_identifiers.scan("First line.\nThen H11 held.")[0]
        self.assertEqual((hit["line"], hit["token"]), (2, "H11"))
        self.assertIn("H11", hit["text"])

    def test_papersmith_markers(self) -> None:
        for marker in ("[exp:E3]", "[tests:H1]", "[claims:C2]", "[out-of-scope:x]"):
            with self.subTest(marker=marker):
                self.assertEqual(tokens(f"The result {marker} holds."), [marker])

    def test_gate_names(self) -> None:
        self.assertEqual(tokens("It passed G-EXP-POC and G-NOVELTY."), ["G-EXP-POC", "G-NOVELTY"])

    def test_workflow_revision_tags(self) -> None:
        self.assertEqual(tokens("See protocol v05 and proposal r25."), ["protocol v05", "proposal r25"])


class ScanIgnoresTests(unittest.TestCase):
    def test_arguments_of_references_citations_and_links(self) -> None:
        latex = (r"See \ref{fig:H1}, \eqref{eq:P2}, \autoref{sec:E3}, \cref{tab:H4}, \label{H11}, "
                 r"\citep[p.~3]{H7a}, \citet{E14}, \url{https://x.org/H11}, \href{https://x.org/P2}{the site}, "
                 r"\includegraphics{figs/H11}, \input{E3}, \nolinkurl{H2}.")
        self.assertEqual(tokens(latex), [])

    def test_math_and_comments(self) -> None:
        latex = ("Inline $H_0 = H11$ and \\(P2\\) and \\[ E14 \\] and\n"
                 "\\begin{equation}\nH11 = 1\n\\end{equation}\n% H11 in a comment\nplain text 50\\% done")
        self.assertEqual(tokens(latex), [])

    def test_a_comment_keeps_the_line_before_it(self) -> None:
        self.assertEqual(tokens("Kept H11 % dropped H12"), ["H11"])

    def test_quarters_scores_and_dimensions(self) -> None:
        latex = "In 2022 Q4 and Q1, F1 and L1, L2, R2 reached 2D and 3D, 5 mV, panel (A) and (B)."
        self.assertEqual(tokens(latex), [])

    def test_line_numbers_survive_the_dropped_spans(self) -> None:
        hits = paper_identifiers.scan("$a\nb$\n\\ref{H1}\nThen H11.")
        self.assertEqual([(h["line"], h["token"]) for h in hits], [(4, "H11")])


class PrecheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.paper_dir = Path(self._tmp.name) / "paper"

    def _precheck(self, latex: str) -> dict:
        block_id = "results-and-discussion.rd-findings"
        tpw._write_fixture(self.paper_dir, tpw._marker_pair(block_id, b"Old body.\n"))
        contract = tpw._write_contract(block_id=block_id, citations_regime="none", evidence_set=())
        draft = {"latex": latex, "bindings": [{"sentence": latex, "binding": "structural"}]}
        return paper_write.precheck_block(self.paper_dir, contract, draft)

    def test_a_draft_naming_a_workflow_code_is_refused_with_its_line_and_token(self) -> None:
        with self.assertRaises(Refused) as caught:
            self._precheck("H11 held that the error fell.")
        self.assertEqual(caught.exception.code, "DRAFT_WORKFLOW_IDENTIFIER")
        self.assertIn("H11", caught.exception.detail)
        self.assertIn("line 1", caught.exception.detail)
        self.assertIn("plain words", caught.exception.detail)

    def test_a_clean_draft_still_passes(self) -> None:
        result = self._precheck("This paragraph closes the section.")
        self.assertEqual(result["status"], "precheck-passed")

    def test_write_refuses_the_same_draft_and_spends_no_attempt(self) -> None:
        block_id = "results-and-discussion.rd-findings"
        tpw._write_fixture(self.paper_dir, tpw._marker_pair(block_id, b"Old body.\n"))
        contract = tpw._write_contract(block_id=block_id, citations_regime="none", evidence_set=())
        latex = "Experiment E14 shows the error fell."
        draft = {"latex": latex, "bindings": [{"sentence": latex, "binding": "structural"}]}
        with self.assertRaises(Refused) as caught:
            paper_write.write_block(self.paper_dir, contract, draft, tpw._CLEAN_AUDIT)
        self.assertEqual(caught.exception.code, "DRAFT_WORKFLOW_IDENTIFIER")
        self.assertFalse(paper_write._ledger_path(self.paper_dir, block_id).exists())

    def test_the_refusal_is_classified(self) -> None:
        self.assertEqual(paper_cli.REFUSAL_CLASSIFICATION["DRAFT_WORKFLOW_IDENTIFIER"], paper_cli.WORK_STATE)

    def test_humanize_apply_shares_the_check(self) -> None:
        source = (REPO / "skills" / "paper-writing" / "scripts" / "paper_cli.py").read_text(encoding="utf-8")
        self.assertIn("paper_write.check_workflow_identifiers(args.block, draft_body)", source)


class VerifyTests(unittest.TestCase):
    def setUp(self) -> None:
        (REPO / ".scratch").mkdir(exist_ok=True)
        self.root = Path(tempfile.mkdtemp(prefix=".paper-ident-", dir=REPO / ".scratch"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.paper_dir = self.root / "paper"
        self.sections_dir = self.root / "sections"
        tpw._build_coupling_paper(self.paper_dir, self.sections_dir)
        self.tex = self.paper_dir / "main.tex"

    def entry(self) -> dict:
        proc = subprocess.run(
            [sys.executable, str(tpw.CLI), "verify", "--paper", str(self.paper_dir),
             "--sections", str(self.sections_dir)], capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return {e["check"]: e for e in json.loads(proc.stdout)["coherence"]}["workflow-identifiers"]

    def test_prose_naming_a_hypothesis_code_warns(self) -> None:
        text = self.tex.read_text(encoding="utf-8")
        extra = "\nThe fit improved because H9 held across folds.\n"
        if "\\end{document}" in text:
            text = text.replace("\\end{document}", extra + "\\end{document}", 1)
        else:
            text += extra
        self.tex.write_text(text, encoding="utf-8")
        entry = self.entry()
        self.assertEqual((entry["verdict"], entry["severity"]), ("warn", "warning"))
        self.assertEqual(entry["findings"][0]["token"], "H9")
        self.assertIn("H9", entry["findings"][0]["sentence"])

    def test_a_manuscript_without_them_passes(self) -> None:
        entry = self.entry()
        self.assertEqual((entry["verdict"], entry["findings"]), ("pass", []))


class RestatedPatternTests(unittest.TestCase):
    def test_coherence_restates_the_scanner_patterns(self) -> None:
        self.assertEqual(paper_coherence.WORKFLOW_IDENTIFIER_PATTERNS, paper_identifiers.PATTERNS)
        self.assertEqual(paper_coherence.WORKFLOW_NON_PROSE, paper_identifiers.DROPS)


if __name__ == "__main__":
    unittest.main()

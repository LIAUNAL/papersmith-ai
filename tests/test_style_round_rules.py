"""Rules a full style round of a manuscript settled: a title without commas, one
list only, no word echoed through consecutive sentences, works named in the
synthesis table, diagrams that are not tables, and the paper at a short address."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

FORGE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(FORGE_ROOT / "src"))
from test_paper_editorial import check, doc  # noqa: E402

from papersmith.core import pages  # noqa: E402

ITEMS = "\\begin{itemize}\\item One.\\item Two.\\end{itemize}"


class TitleCommaTests(unittest.TestCase):
    def verdict(self, title: str) -> tuple:
        entry = check("title-comma", doc(head=title))
        return entry["verdict"], entry["unmeasured_reason"]

    def test_a_comma_in_the_title_is_reported(self) -> None:
        entry = check("title-comma", doc(head="\\title{Stable Models, Local Maps, and Bands for Yield Forecasting}"))
        self.assertEqual((entry["verdict"], entry["findings"][0]["commas"]), ("warn", 2))

    def test_a_title_without_commas_passes(self) -> None:
        for title in ("\\title{Stable Pooled Forecasting of Yield with Local Maps}",
                      "\\title[Short, form]{Stable {Pooled} Forecasting of Yield\\thanks{Funded by A, B and C.}}",
                      "% \\title{Old, title}\n\\title{Stable Forecasting of Yield}",
                      "\\title{}\n\\title{Stable Forecasting of Yield}"):
            with self.subTest(title):
                self.assertEqual(self.verdict(title), ("pass", None))

    def test_no_title_is_unmeasured(self) -> None:
        self.assertEqual(self.verdict(""), ("unmeasured", "TITLE_UNREAD"))


class ListOutsideContributionsTests(unittest.TestCase):
    def sections(self, **parts) -> list:
        return [f["section"] for f in check("list-outside-contributions", doc(**parts))["findings"]]

    def test_the_contribution_list_and_one_methods_roster_pass(self) -> None:
        self.assertEqual(self.sections(intro=f"The contributions are: {ITEMS}", methods=ITEMS), [])

    def test_lists_elsewhere_and_a_second_introduction_list_are_reported(self) -> None:
        found = self.sections(intro=f"{ITEMS} The contributions are: {ITEMS}", setup=ITEMS, results=ITEMS, conclusions=ITEMS)
        self.assertEqual(len(found), 4)
        self.assertEqual(found[0], "introduction")

    def test_back_matter_lists_pass(self) -> None:
        self.assertEqual(self.sections(back=ITEMS), [])


class WordEchoTests(unittest.TestCase):
    ECHO = ("The seasonal start sets the seasonal levels of each site. Its seasonal pattern follows the season of the "
            "group. A seasonal penalty keeps the pattern small.")

    def test_a_word_five_times_in_three_sentences_is_reported_once(self) -> None:
        entry = check("word-echo", doc(intro=self.ECHO))
        self.assertEqual([(f["section"], f["times"]) for f in entry["findings"]], [("introduction", 5)])
        self.assertEqual(entry["findings"][0]["forms"], ["season", "seasonal"])

    def test_spread_out_uses_and_pointers_pass(self) -> None:
        roadmap = " ".join(f"Section~\\ref{{s{n}}} gives part {n} of the section." for n in range(6))
        apart = "The seasonal start is set. " + "Yields were read by plot. " * 3
        self.assertEqual(check("word-echo", doc(intro=roadmap, conclusions=apart * 5))["findings"], [])

    def test_the_methods_may_repeat_a_defined_term(self) -> None:
        self.assertEqual(check("word-echo", doc(methods=self.ECHO, setup=self.ECHO))["findings"], [])


class CitationOnlyCellTests(unittest.TestCase):
    def rows(self, body: str) -> list:
        table = f"\\begin{{tabular}}{{llc}}\\toprule Family & Work & Panel \\\\ \\midrule {body} \\bottomrule\\end{{tabular}}"
        return check("citation-only-cell", doc(related=table))["findings"]

    def test_a_cell_that_holds_only_a_citation_is_reported(self) -> None:
        found = self.rows("Trees & \\cite{a2020} & \\checkmark \\\\ & ~\\citep{b2021,c2022} & -- \\\\")
        self.assertEqual([f["cites"] for f in found], ["a2020", "b2021,c2022"])

    def test_a_name_beside_the_citation_passes(self) -> None:
        self.assertEqual(self.rows("Trees & Honest forest~\\cite{a2020} & \\checkmark \\\\"), [])

    def test_other_sections_are_not_read(self) -> None:
        table = "\\begin{tabular}{ll}TMC & \\cite{a2020} \\\\\\end{tabular}"
        self.assertEqual(check("citation-only-cell", doc(setup=table))["findings"], [])


class DiagramIsATableTests(unittest.TestCase):
    MATRIX = ("\\begin{document}\\begin{tikzpicture}\n\\node[draw] (input) {Inputs};\n"
              "\\matrix (design) [matrix of nodes, below=of input] { Question & Methods & Measures \\\\ A & B & C \\\\ };\n")

    def verdict(self, tex: str) -> str:
        return check("diagram-is-a-table", doc(), diagrams={"Figures/f.tex": tex})["verdict"]

    def test_a_text_matrix_with_almost_no_arrows_is_reported(self) -> None:
        self.assertEqual(self.verdict(self.MATRIX + "\\draw[->] (input) -- (design);\n"), "warn")

    def test_a_matrix_whose_cells_are_connected_passes(self) -> None:
        self.assertEqual(self.verdict(self.MATRIX + "\\draw[->] (a) -- (b);\n" * 4), "pass")

    def test_a_flow_without_a_matrix_passes(self) -> None:
        self.assertEqual(self.verdict("\\begin{tikzpicture}\\node[draw] (a) {A};\\end{tikzpicture}"), "pass")


class ShortAddressTests(unittest.TestCase):
    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.site = Path(holder.name)

    def test_the_snapshot_pdf_is_served_at_the_root(self) -> None:
        pdf = self.site / "snapshot" / "en" / "api" / "pdf.pdf"
        pdf.parent.mkdir(parents=True)
        pdf.write_bytes(b"%PDF-1.7 paper")
        self.assertTrue(pages.add_short_pdf(self.site))
        self.assertEqual((self.site / "paper.pdf").read_bytes(), b"%PDF-1.7 paper")

    def test_a_snapshot_without_a_pdf_adds_nothing(self) -> None:
        self.assertFalse(pages.add_short_pdf(self.site))
        self.assertEqual(list(self.site.iterdir()), [])


class ContractTests(unittest.TestCase):
    RULES = {
        "01-materials-and-methods": ["one per contribution, up to four"],
        "02-experimental-setup": ["reads as a table"],
        "03-results-and-discussion": ["one evaluation window"],
        "05-related-work": ["opens with the name or key concept of the work"],
        "06-introduction": ["restates the paragraph"],
        "09-title-and-keywords": ["No comma"],
        "10-back-matter": ["every model"],
    }

    def test_each_rule_is_in_the_contract_and_in_the_guide(self) -> None:
        for name, phrases in self.RULES.items():
            for rel in (f"sections/{name}.md", f"caztor/guides/{name}.md"):
                text = " ".join((FORGE_ROOT / rel).read_text(encoding="utf-8").split())
                for phrase in phrases:
                    with self.subTest(rel=rel, phrase=phrase):
                        self.assertIn(phrase, text)


if __name__ == "__main__":
    unittest.main()

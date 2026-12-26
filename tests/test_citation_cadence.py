"""The citation cadence: a source once per section and in at most three
sections, and no uncited paragraph where the paper speaks about the field."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

FORGE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_paper_editorial import check, doc  # noqa: E402

LONG = ("Counting cells by hand is slow and depends on the reader, so clinics ask for a stable count that two "
        "readers would repeat on another day with the same slide{}.")


class RepeatedCitationTests(unittest.TestCase):
    def findings(self, **parts) -> list:
        return check("repeated-citation", doc(**parts))["findings"]

    def test_a_source_twice_in_one_paragraph_is_reported(self) -> None:
        found = self.findings(intro="Trees count~\\cite{a2020}. They also fail~\\citep[p.~2]{b2021, a2020}.")
        self.assertEqual([(f["section"], f["key"], f["times"]) for f in found], [("introduction", "a2020", 2)])

    def test_a_source_twice_in_one_section_is_reported_across_paragraphs(self) -> None:
        found = self.findings(related="Trees count~\\cite{a2020}.\n\nTrees fail~\\cite{a2020}.")
        self.assertEqual([(f["section"], f["times"]) for f in found], [("related-work", 2)])

    def test_three_sections_pass_and_a_fourth_is_reported(self) -> None:
        cite = "Trees count~\\cite{a2020}."
        self.assertEqual(self.findings(intro=cite, related=cite, methods=cite), [])
        found = self.findings(intro=cite, related=cite, methods=cite, results=cite)
        self.assertEqual([(f["key"], len(f["sections"])) for f in found], [("a2020", 4)])

    def test_tables_figures_and_hidden_text_do_not_count(self) -> None:
        related = ("Trees count~\\cite{a2020}.\n% \\cite{a2020}\n\\iffalse \\cite{a2020} \\fi\n"
                   "\\begin{table}\\caption{Of~\\cite{a2020}.}\\begin{tabular}{l}Trees~\\cite{a2020}\\\\\\end{tabular}\\end{table}"
                   "\\begin{figure*}\\caption{After~\\cite{a2020}.}\\end{figure*}")
        self.assertEqual(self.findings(related=related), [])

    def test_the_back_matter_is_not_read(self) -> None:
        self.assertEqual(self.findings(back="A~\\cite{a2020}. B~\\cite{a2020}."), [])


class UncitedParagraphTests(unittest.TestCase):
    def findings(self, **parts) -> list:
        return [f["section"] for f in check("uncited-paragraph", doc(**parts))["findings"]]

    def test_an_introduction_paragraph_with_no_citation_is_reported(self) -> None:
        cited = LONG.format("~\\cite{a2020}")
        self.assertEqual(self.findings(intro=f"{cited}\n\n{LONG.format('')}"), ["introduction"])
        self.assertEqual(self.findings(intro=f"{cited}\n\n{cited}"), [])

    def test_the_proposal_its_list_and_the_roadmap_pass(self) -> None:
        proposal = (LONG.format("") + " The main contributions are as follows:\n\n\\begin{itemize}\n\\item "
                    + LONG.format("") + "\n\n\\item " + LONG.format("") + "\n\\end{itemize}")
        roadmap = ("The remainder of this paper is organized as follows: Section~\\ref{a} reviews the related work, "
                   "Section~\\ref{b} presents the methods, and Section~\\ref{c} draws the concluding remarks of the study.")
        self.assertEqual(self.findings(intro=f"{proposal}\n\n{roadmap}"), [])

    def test_only_the_opening_the_closing_and_a_table_lead_in_of_related_work_pass(self) -> None:
        plain, cited = LONG.format(""), LONG.format("~\\cite{a2020}")
        table = ("Table~\\ref{t} sets the works of the review beside the method of this paper on the four properties "
                 "it declares, one row for each work and one column for each property.")
        self.assertEqual(self.findings(related=f"{plain}\n\n{cited}\n\n{plain}\n\n{table}"), [])
        self.assertEqual(self.findings(related=f"{plain}\n\n\\subsection{{Trees}}\n{plain}\n\n{cited}\n\n{plain}"),
                         ["related-work"])

    def test_other_sections_may_have_uncited_paragraphs(self) -> None:
        plain = LONG.format("")
        self.assertEqual(self.findings(methods=plain, setup=plain, results=plain, conclusions=plain), [])

    def test_a_citation_only_in_a_float_does_not_cite_the_paragraph(self) -> None:
        intro = LONG.format("") + "\n\\begin{figure}\\caption{From~\\cite{a2020}.}\\end{figure}"
        self.assertEqual(self.findings(intro=intro), ["introduction"])


class ContractTests(unittest.TestCase):
    CITING = ("01-materials-and-methods", "02-experimental-setup", "03-results-and-discussion", "04-limitations",
              "05-related-work", "06-introduction")

    def test_every_citing_contract_and_guide_carries_the_rule(self) -> None:
        for folder in ("sections", "caztor/guides"):
            for name in self.CITING:
                with self.subTest(f"{folder}/{name}"):
                    text = (FORGE_ROOT / folder / f"{name}.md").read_text(encoding="utf-8")
                    self.assertIn("**Each source once per section, and in at most three sections.**", text)
                    self.assertIn("- A source cited more than once in the block, tables and figures apart.", text)

    def test_the_contracts_carry_the_p_value_and_subsection_rules(self) -> None:
        for folder in ("sections", "caztor/guides"):
            with self.subTest(folder):
                results = (FORGE_ROOT / folder / "03-results-and-discussion.md").read_text(encoding="utf-8")
                self.assertIn("against which method each paired test runs", results)
                for name in self.CITING[:2]:
                    text = (FORGE_ROOT / folder / f"{name}.md").read_text(encoding="utf-8")
                    self.assertIn("at least three paragraphs", " ".join(text.split()))

    def test_block_5_of_the_introduction_cites_what_it_names(self) -> None:
        text = (FORGE_ROOT / "sections/06-introduction.md").read_text(encoding="utf-8")
        self.assertNotIn("No citation appears in this block", text)
        self.assertIn("- [block: block-5] A block 5 with no citation.", text)


class LongFloatNoteTests(unittest.TestCase):
    def findings(self, note: str, env: str = "table") -> list:
        body = f"\\begin{{{env}}}\\caption{{Error.}}\\label{{tab:e}}\\par\\textit{{Note:}} {note}\\end{{{env}}}"
        return [(f["float"], f["words"]) for f in check("long-float-note", doc(results=body))["findings"]]

    def test_a_note_over_the_bound_is_reported_and_one_at_the_bound_passes(self) -> None:
        self.assertEqual(self.findings(" ".join(["word"] * 60)), [])
        self.assertEqual(self.findings(" ".join(["word"] * 61)), [("tab:e", 61)])
        self.assertEqual(self.findings(" ".join(["word"] * 61), "figure"), [("tab:e", 61)])

    def test_a_float_with_no_note_passes(self) -> None:
        long = " ".join(["word"] * 80)
        body = f"\\begin{{table}}\\caption{{{long}}}\\end{{table}}"
        self.assertEqual(check("long-float-note", doc(results=body))["findings"], [])


class RelatedWorkHeadingsTests(unittest.TestCase):
    def findings(self, **parts) -> list:
        return [(f["kind"], f["title"]) for f in check("related-work-headings", doc(**parts))["findings"]]

    def test_every_heading_and_run_in_label_is_reported(self) -> None:
        plain = LONG.format("")
        text = (f"{plain}\n\n\\subsection{{Trees}}\\label{{s}}\n{plain}\n\n\\subsubsection*{{Forests}}\n{plain}\n\n"
                f"\\paragraph{{Boosting.}} {plain}\n\n\\textbf{{Networks.}} {plain}\n\n\\noindent\\emph{{Hybrids:}} {plain}")
        self.assertEqual(self.findings(related=text), [("subsection", "Trees"), ("subsubsection", "Forests"), ("paragraph", "Boosting."),
                                                       ("run-in label", "Networks."), ("run-in label", "Hybrids:")])

    def test_connected_paragraphs_pass_and_so_does_a_stressed_word(self) -> None:
        plain = LONG.format("")
        self.assertEqual(self.findings(related=f"{plain}\n\n{plain}\n\n\\emph{{Hybrid}} models follow. {plain}"), [])

    def test_only_the_related_work_is_read(self) -> None:
        one = f"\\subsection{{One}}\n{LONG.format('')}"
        self.assertEqual(self.findings(intro=one, methods=one, results=one), [])

    def test_the_contract_and_the_agent_ask_for_one_body(self) -> None:
        for name in ("sections/05-related-work.md", ".claude/agents/redactor.md", "skills/paper-writing/references/drafting-standards.md"):
            text = (FORGE_ROOT / name).read_text(encoding="utf-8")
            with self.subTest(name=name):
                self.assertNotIn("edicated subsection", text)
                self.assertIn("one body of connected prose", " ".join(text.split()))


class ShortSubsectionTests(unittest.TestCase):
    def findings(self, **parts) -> list:
        return [(f["subsection"], f["paragraphs"]) for f in check("short-subsection", doc(**parts))["findings"]]

    def test_one_or_two_paragraphs_are_reported_and_three_pass(self) -> None:
        plain = LONG.format("")
        text = (f"\\subsection{{One}}\n{plain}\n\n\\subsection{{Two}}\n{plain}\n\n{plain}\n\n"
                f"\\subsection{{Three}}\\label{{s}}\n{plain}\n\n{plain}\n\n{plain}")
        self.assertEqual(self.findings(results=text), [("One", 1), ("Two", 2)])

    def test_a_float_is_not_a_paragraph(self) -> None:
        plain = LONG.format("")
        table = f"\\begin{{table}}\\caption{{{plain}}}\\end{{table}}"
        self.assertEqual(self.findings(results=f"\\subsection{{Two}}\n{plain}\n\n{table}\n\n{plain}"), [("Two", 2)])

    def test_the_methods_and_the_setup_are_read_and_the_other_sections_are_not(self) -> None:
        one = f"\\subsection{{One}}\n{LONG.format('')}"
        self.assertEqual(self.findings(methods=one), [("One", 1)])
        self.assertEqual(self.findings(setup=one), [("One", 1)])
        self.assertEqual(self.findings(intro=one, related=one, limits=one, conclusions=one), [])


class UnexplainedPValueTests(unittest.TestCase):
    TOLD = "Wilcoxon $p$-values against Trees; below 0.05 the difference is significant."

    def findings(self, header: str, note: str = "", cells: str = "Trees & 0.3 & 0.012 \\\\") -> list:
        body = (f"\\begin{{table}}\\caption{{Error.}}\\label{{tab:e}}\\begin{{tabular}}{{lrr}}Model & Error & {header} \\\\ {cells}"
                f"\\end{{tabular}}\\par\\textit{{Note:}} {note}\\end{{table}}")
        found = check("unexplained-p-value", doc(results=body))["findings"]
        self.assertTrue(all(f["float"] == "tab:e" for f in found))
        return [f["missing"] for f in found]

    def test_a_bare_p_is_reported_and_the_full_label_passes(self) -> None:
        self.assertEqual(self.findings("$p$", self.TOLD), ["the label p-value"])
        self.assertEqual(self.findings("Wilcoxon $p$", self.TOLD), ["the label p-value"])
        for label in ("$p$-value", "p-value", "$p$ value", "\\textit{p}-value", "$p$-values", "$p$-valor"):
            with self.subTest(label):
                self.assertEqual(self.findings(label, self.TOLD), [])

    def test_a_paired_test_names_what_it_compares(self) -> None:
        note = "Paired Wilcoxon tests; a $p$-value below 0.05 is significant."
        self.assertEqual(self.findings("$p$-value", note), ["what the test compares"])
        self.assertEqual(self.findings("$p$-value vs.\\ Trees", note), [])
        self.assertEqual(self.findings("$p$-value", "Friedman test; a $p$-value below 0.05 is significant."), [])

    def test_the_significance_level_is_stated(self) -> None:
        self.assertEqual(self.findings("$p$-value", "Wilcoxon test against Trees, 95\\% intervals."), ["the significance level"])
        for level in ("significant when below 0.05", "significant at the 5\\% level", "$p<0.05$ is significant", "$\\alpha=0.05$"):
            with self.subTest(level):
                self.assertEqual(self.findings("$p$-value", f"Wilcoxon test against Trees, {level}."), [])

    def test_a_value_in_a_cell_does_not_state_the_level(self) -> None:
        self.assertEqual(self.findings("$p$-value", "Wilcoxon test against Trees.", "A & 1 & $<0.001$ \\\\"), ["the significance level"])

    def test_a_float_without_a_test_and_a_quantity_called_p_pass(self) -> None:
        self.assertEqual(self.findings("MAE"), [])
        self.assertEqual(self.findings("$p_i$", "The share $p$ of layer $i$."), [])



class UnexplainedDashTests(unittest.TestCase):
    def findings(self, cells: str, note: str = "") -> list:
        body = (f"\\begin{{table}}\\caption{{Error.}}\\label{{tab:e}}\\begin{{tabular}}{{lrr}}{cells}\\end{{tabular}}"
                f"\\par\\textit{{Note:}} {note}\\end{{table}}")
        return [(f["float"], f["cells"]) for f in check("unexplained-dash", doc(results=body))["findings"]]

    def test_a_dash_cell_needs_a_word_on_what_it_means(self) -> None:
        cells = "A & 1 & -- \\\\ B & --- & 2 \\\\"
        self.assertEqual(self.findings(cells), [("tab:e", 2)])
        self.assertEqual(self.findings(cells, "A dash marks a method that was not run."), [])
        self.assertEqual(self.findings(cells, "--: not run."), [])

    def test_ranges_and_negative_numbers_are_not_dash_cells(self) -> None:
        self.assertEqual(self.findings("A, 2008--09 & $-0.1$ & 2--3 \\\\"), [])


class UndefinedUnitTests(unittest.TestCase):
    def findings(self, **parts) -> list:
        return [(f["section"], f.get("float")) for f in check("undefined-unit", doc(**parts))["findings"]]

    def test_the_first_use_spells_the_unit(self) -> None:
        self.assertEqual(self.findings(methods="The floor is 0.1~pp.", results="It fell 2 percentage points (pp)."),
                         [("materials-and-methods", None)])
        self.assertEqual(self.findings(methods="The floor is 0.1 percentage points (pp).", results="It fell 2~pp."), [])

    def test_every_float_spells_it_again(self) -> None:
        told = "It fell 2 percentage points (pp)."
        for caption, expected in (("Error (pp).", [("results", "fig:e")]), ("Error, percentage points (pp).", [])):
            body = f"\\begin{{figure}}\\caption{{{caption}}}\\label{{fig:e}}\\end{{figure}}"
            self.assertEqual([(s.split("-")[0], f) for s, f in self.findings(methods=told, results=body)], expected)

    def test_a_page_range_is_not_the_unit(self) -> None:
        self.assertEqual(self.findings(intro="Trees count~\\cite[pp.~3--4]{a2020}, pp. 12."), [])


class ConclusionParagraphTests(unittest.TestCase):
    def test_five_paragraphs_pass_and_six_are_reported(self) -> None:
        plain = LONG.format("")
        for count, expected in ((4, []), (5, []), (6, [6])):
            found = check("conclusion-paragraphs", doc(conclusions="\n\n".join([plain] * count)))["findings"]
            self.assertEqual([f["paragraphs"] for f in found], expected)


if __name__ == "__main__":
    unittest.main()

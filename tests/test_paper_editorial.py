"""`verify`'s editorial checks: what a reader outside the project sees, each
through `paper_editorial.run`, and the whole set through `paper_cli.py verify`."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FORGE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_paper_writing import CLI, _build_coupling_paper  # noqa: E402

SCRIPTS = FORGE_ROOT / "skills" / "paper-writing" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import paper_couplings  # noqa: E402
import paper_editorial as pe  # noqa: E402
import paper_verify  # noqa: E402
from impl_refusals import Refused  # noqa: E402


def doc(head: str = "", intro: str = "", related: str = "", methods: str = "", setup: str = "", results: str = "",
        limits: str | None = None, conclusions: str = "", back: str = "") -> bytes:
    limitations = "" if limits is None else f"\n\\section{{Limitations}}\n{limits}"
    return (f"{head}\\begin{{document}}\n\\section{{Introduction}}\n{intro}\n\\section{{Related Work}}\n{related}"
            f"\n\\section{{Materials and methods}}\n{methods}\n\\section{{Experimental set-up}}\n{setup}"
            f"\n\\section{{Results}}\n{results}{limitations}\n\\section{{Conclusions}}\n{conclusions}"
            f"\n\\section{{Acknowledgments}}\n{back}\n\\end{{document}}\n").encode()


def check(name: str, tex: bytes, **inputs) -> dict:
    return next(e for e in pe.run(tex, inputs) if e["check"] == name)


class ComparedNotReviewedTests(unittest.TestCase):
    ENTITIES = {"methods": [{"name": "RGMVF", "own": True}, {"name": "TMC"}]}

    def entry(self, **parts) -> dict:
        return check("compared-not-reviewed", doc(**parts), entities=self.ENTITIES)

    def test_a_published_method_needs_a_citation_before_the_results(self) -> None:
        entry = self.entry(methods="We propose RGMVF and compare TMC.", results="RGMVF beat TMC.")
        self.assertEqual([(f["method"], f["missing"]) for f in entry["findings"]],
                         [("TMC", "a citation before the results")])

    def test_cited_in_the_text_or_in_a_table_row_passes(self) -> None:
        for related in ("TMC fuses opinions~\\cite{han2021}.",
                        "\\begin{tabular}{ll}Method & Source \\\\ TMC & \\cite{han2021} \\\\\\end{tabular}"):
            with self.subTest(related):
                entry = self.entry(related=related, methods="RGMVF is new.", results="RGMVF beat TMC.")
                self.assertEqual((entry["verdict"], entry["findings"]), ("pass", []))

    def test_a_method_first_seen_in_a_results_table_is_reported(self) -> None:
        entry = self.entry(related="TMC~\\cite{han2021} is one.",
                           results="\\begin{table}\\begin{tabular}{l}RGMVF \\\\ TMC \\\\\\end{tabular}\\end{table}")
        self.assertEqual([(f["method"], f["missing"]) for f in entry["findings"]],
                         [("RGMVF", "a mention before the results")])

    def test_a_declared_method_absent_from_the_results_passes(self) -> None:
        self.assertEqual(self.entry(methods="RGMVF is new.", results="RGMVF works.")["verdict"], "pass")

    def test_a_section_the_classifier_does_not_know_counts_when_it_stands_first(self) -> None:
        tex = (b"\\begin{document}\n\\section{Baselines}\nRGMVF is new. TMC~\\cite{han2021} is a baseline.\n"
               b"\\section{Results}\nRGMVF beat TMC.\n\\end{document}\n")
        self.assertEqual(check("compared-not-reviewed", tex, entities=self.ENTITIES)["verdict"], "pass")

    def test_without_declared_methods_it_is_unmeasured(self) -> None:
        self.assertEqual(check("compared-not-reviewed", doc(results="TMC"))["unmeasured_reason"], "NO_DECLARED_METHODS")


class CodeStyleNameTests(unittest.TestCase):
    def names(self, tex: bytes, **inputs) -> list:
        return [f["name"] for f in check("code-style-name", tex, **inputs)["findings"]]

    def test_a_name_with_an_underscore_is_reported_wherever_it_prints(self) -> None:
        entry = check("code-style-name", doc(results="The \\texttt{consensus\\_mreg} arm."),
                      companions={"supplementary/s.tex": "late\\_avg"}, figures={"Figures/r.pdf": "poe_agree"})
        self.assertEqual([(f["name"], f["where"]) for f in entry["findings"]],
                         [("consensus_mreg", ["results-and-discussion"]), ("late_avg", ["supplementary/s.tex"]),
                          ("poe_agree", ["Figures/r.pdf"])])

    def test_math_labels_paths_and_files_pass(self) -> None:
        for text in ("$x_n$ and \\(y_k\\)", "Table~\\ref{tab:rd_ranks}", "\\url{https://a.org/some_page}",
                     "\\includegraphics{Figures/my_plot}", "\\begin{equation}a_b\\end{equation}", "run src/my_tool/x",
                     "the file data_facts.json", "\\cite{lee_2020}", "john_doe@univ.edu", "\\begin{verbatim}\nmy_call\n\\end{verbatim}"):
            with self.subTest(text):
                self.assertEqual(self.names(doc(results=text)), [])

    def test_a_declared_name_and_the_back_matter_pass(self) -> None:
        self.assertEqual(self.names(doc(results="late\\_avg"), entities={"methods": [{"name": "late_avg"}]}), [])
        self.assertEqual(self.names(doc(back="the repo\\_name repository")), [])


class SpellingVariantTests(unittest.TestCase):
    def entry(self, tex: bytes, **inputs) -> dict:
        return check("spelling-variant", tex, **inputs)

    def test_a_mixed_paper_is_reported_on_its_rarer_side(self) -> None:
        entry = self.entry(doc(intro="The color and the behavior.", results="The grey line."))
        self.assertEqual([(f["word"], f["suggest"]) for f in entry["findings"]], [("grey", "gray")])

    def test_one_variant_throughout_passes(self) -> None:
        self.assertEqual(self.entry(doc(intro="Breeding programmes use colour."))["verdict"], "pass")
        self.assertEqual(self.entry(doc(intro="Breeding programs use color."))["verdict"], "pass")

    def test_the_declared_variant_wins_over_babel_and_over_the_count(self) -> None:
        british = doc(head="\\usepackage[british]{babel}\n", intro="Breeding programmes use colour.")
        self.assertEqual(self.entry(british)["verdict"], "pass")
        self.assertEqual([f["suggest"] for f in self.entry(british, spelling="american")["findings"]],
                         ["color", "programs"])
        american = doc(head="\\usepackage[spanish,american]{babel}\n", intro="A grey line.")
        self.assertEqual([f["word"] for f in self.entry(american)["findings"]], ["grey"])

    def test_a_commented_babel_line_declares_nothing(self) -> None:
        head = "% \\usepackage[british]{babel}\n\\usepackage[american]{babel}\n"
        self.assertEqual([f["word"] for f in self.entry(doc(head=head, intro="Grey lines."))["findings"]], ["grey"])

    def test_words_both_variants_write_are_no_evidence(self) -> None:
        self.assertEqual(self.entry(doc(intro="While the learned colour stays, whilst tokenised."))["verdict"], "pass")

    def test_quotations_and_proper_names_pass(self) -> None:
        tex = doc(intro="The color. The Maize Centre calls it ``grey''. Their Labour Office agrees.")
        self.assertEqual(self.entry(tex)["verdict"], "pass")

    def test_the_ise_ending_is_british_and_ize_is_neither(self) -> None:
        self.assertEqual(self.entry(doc(intro="We normalize the colour."))["verdict"], "pass")
        entry = self.entry(doc(intro="We normalised the color and its behavior."))
        self.assertEqual([(f["word"], f["suggest"]) for f in entry["findings"]], [("normalised", "normalized")])


class MissingLimitationTests(unittest.TestCase):
    POINTER = "Components were computed across all folds, a transductive step reported among the limitations."

    def test_a_clause_pointing_to_an_absent_limitation_is_reported(self) -> None:
        entry = check("missing-limitation", doc(setup=self.POINTER, limits="Only three trials were used."))
        self.assertEqual([f["compromise"] for f in entry["findings"]], ["transductive"])

    def test_the_same_clause_passes_once_the_limitation_is_written(self) -> None:
        entry = check("missing-limitation", doc(setup=self.POINTER, limits="The genomic step was transductive."))
        self.assertEqual((entry["verdict"], entry["findings"]), ("pass", []))

    def test_a_declared_compromise_must_be_named(self) -> None:
        declared = [{"id": "label cuts", "terms": ["discretiz", "cut point"]}]
        missing = check("missing-limitation", doc(limits="Three trials."), compromises=declared)
        self.assertEqual([f["compromise"] for f in missing["findings"]], ["label cuts"])
        named = check("missing-limitation", doc(limits="Discretizing the score loses order."), compromises=declared)
        self.assertEqual(named["verdict"], "pass")

    def test_a_limitations_subsection_is_read(self) -> None:
        nested = "Good.\n\\subsection{Limitations}\nThe genomic step was %s.\n\\subsection{Cost}\nLow."
        for word, verdict in (("transductive", "pass"), ("small", "warn")):
            self.assertEqual(check("missing-limitation", doc(setup=self.POINTER, results=nested % word))["verdict"], verdict)

    def test_a_sentence_that_only_points_to_the_section_passes(self) -> None:
        for text in ("We discuss this in the limitations section.", "With our limitations in mind, we proceed.",
                     "The gain is small, as shown in our limitations.", "Further details are discussed in the limitations."):
            with self.subTest(text):
                self.assertEqual(check("missing-limitation", doc(setup=text, limits="Few trials."))["findings"], [])

    def test_without_a_limitations_section_it_is_unmeasured(self) -> None:
        self.assertEqual(check("missing-limitation", doc())["unmeasured_reason"], "LIMITATIONS_SECTION_ABSENT")


class FigureLoadTests(unittest.TestCase):
    HEAD = ("\\tikzset{box/.style={draw=black, fill=white}, stage/.style={box, fill=gray},\n"
            " flow/.style={line width=1pt, -{Stealth[length=2mm]}}}\n\\begin{tikzpicture}\n")

    def load(self, body: str) -> dict:
        return pe.diagram_load(self.HEAD + body + "\n\\end{tikzpicture}")

    def test_styles_loops_and_rectangles_are_counted(self) -> None:
        body = ("\\node[stage] (a) at (0,0) {A};\n\\node (t) {plain text};\n\\node[box] (e) {};\n"
                "\\foreach \\i in {1,2,3} {\\draw[flow] (a) -- (b\\i);}\n\\draw[->] (a) -- (c);\n"
                "\\draw[thick] (a) -- (c);\n\\draw[black] (0,0) rectangle (1,1);\n% \\draw[flow] (a) -- (z);")
        self.assertEqual(self.load(body), {"arrows": 4, "boxes": 2})

    def test_ranges_edges_and_the_old_node_form_are_counted(self) -> None:
        for body, arrows, boxes in (
                ("\\foreach \\i in {1,...,20} {\\draw[->] (a) -- (b\\i);}", 20, 0),
                ("\\foreach \\i in {0,2,...,8} {\\draw[->] (a) -- (b\\i);}", 5, 0),
                ("\\path (a) edge[->] (b) edge[thick] (c);", 1, 0), ("\\path[->] (a) edge (b) edge node {x} (c);", 2, 0),
                ("\\draw (a) edge[flow] (b);", 1, 0), ("\\node (n) [draw] {A};", 0, 1)):
            with self.subTest(body):
                self.assertEqual(self.load(body), {"arrows": arrows, "boxes": boxes})

    def test_the_ceiling_is_fifteen(self) -> None:
        for count, verdict in ((15, "pass"), (16, "warn")):
            tex = self.HEAD + "\\draw[flow] (a) -- (b);\n" * count
            entry = check("figure-load", doc(), diagrams={"Figures/f.tex": tex})
            self.assertEqual((entry["verdict"], entry["evidence"]["measured"]["Figures/f.tex"]["arrows"]), (verdict, count))

    def test_without_a_diagram_it_is_unmeasured(self) -> None:
        self.assertEqual(check("figure-load", doc())["unmeasured_reason"], "NO_PRINTED_DIAGRAM")


class DefinitionNearUseTests(unittest.TestCase):
    LOSS = "\\begin{equation}\\label{eq:vd}\n\\mathcal{L}_{\\mathrm{vd}}=-\\log p\n\\end{equation}\n"
    TOTAL = "\\begin{equation}\\label{eq:total}\n\\mathcal{L}=\\mathcal{L}_{\\mathrm{vd}}+1\n\\end{equation}\n"

    def entry(self, methods: str) -> dict:
        return check("definition-near-use", doc(methods=methods))

    def test_a_term_used_only_in_a_later_subsection_is_reported(self) -> None:
        entry = self.entry(f"\\subsection{{Fusion}}\n{self.LOSS}\\subsection{{Explanation}}\n{self.TOTAL}")
        self.assertEqual([(f["term"], f["defined_in"], f["used_in"], f["first_use"]) for f in entry["findings"]],
                         [("\\mathcal{L}_{\\mathrm{vd}}", "Fusion", "Explanation", "eq:total")])

    def test_a_term_used_in_its_own_subsection_passes(self) -> None:
        entry = self.entry(f"\\subsection{{Fusion}}\n{self.LOSS}{self.TOTAL}\\subsection{{Explanation}}\n{self.TOTAL}")
        self.assertEqual((entry["verdict"], entry["findings"]), ("pass", []))


class ResultsFollowContributionsTests(unittest.TestCase):
    DECLARED = ["gated fusion", "failed-view detection"]

    def entry(self, results: str, declared=None) -> dict:
        return check("results-follow-contributions", doc(results=results), contributions=declared or self.DECLARED)

    def test_titles_out_of_order_are_reported(self) -> None:
        entry = self.entry("\\subsection{Failed-view detection}\nA.\n\\subsection{Gated fusion}\nB.")
        self.assertEqual(entry["findings"][0]["order"], ["failed-view detection", "gated fusion"])

    def test_an_opening_that_takes_up_the_second_contribution_first_is_reported(self) -> None:
        entry = self.entry("Figure 4 illustrates failed-view detection.\n\\subsection{Gated fusion}\nB."
                           "\n\\subsection{Failed-view detection}\nA.")
        self.assertEqual(entry["verdict"], "warn")

    def test_a_passing_mention_under_another_title_does_not_count(self) -> None:
        entry = self.entry("The results follow gated fusion and failed-view detection.\n\\subsection{Accuracy}\n"
                           "AUROC measures failed-view detection.\n\\subsection{Gated fusion}\nB."
                           "\n\\subsection{Failed-view detection}\nA.")
        self.assertEqual((entry["verdict"], entry["evidence"]["order"]), ("pass", self.DECLARED))

    def test_without_titles_the_paragraphs_decide(self) -> None:
        self.assertEqual(self.entry("On failed-view detection, A.\n\nOn gated fusion, B.")["verdict"], "warn")
        self.assertEqual(self.entry("On gated fusion, B.\n\nOn failed-view detection, A.")["verdict"], "pass")

    def test_fewer_than_two_contributions_are_unmeasured(self) -> None:
        self.assertEqual(self.entry("B.", ["gated fusion"])["unmeasured_reason"], "NO_DECLARED_CONTRIBUTIONS")


class AuthorNamesTests(unittest.TestCase):
    BLOCK = ("\\author{}\n\\title{T}\n\\author{Ada Lovelace$^{1}$, Alan Turing$^{1}$ \\\\ $^{1}$Lab \\\\ "
             "ORCID: Lovelace 0000-0001-2345-6789%s}\n")

    def test_an_author_without_an_orcid_is_named(self) -> None:
        entry = check("author-names", doc(head=self.BLOCK % ""))
        self.assertEqual([f["author"] for f in entry["findings"]], ["Alan Turing"])

    def test_every_author_with_an_orcid_passes(self) -> None:
        entry = check("author-names", doc(head=self.BLOCK % "; Turing 0000-0002-2345-6789"))
        self.assertEqual((entry["verdict"], entry["findings"]), ("pass", []))

    def test_an_explicit_none_in_a_comment_passes(self) -> None:
        head = self.BLOCK % "" + "% no ORCID: Turing\n"
        self.assertEqual(check("author-names", doc(head=head))["verdict"], "pass")

    def test_a_suffix_a_placeholder_and_an_unreadable_block(self) -> None:
        junior = "\\title{T}\n\\author{Ana Perez Jr.}\n"
        self.assertEqual(check("author-names", doc(head=junior))["verdict"], "warn")
        self.assertEqual(check("author-names", doc(head=junior + "% no ORCID: Perez\n"))["verdict"], "pass")
        self.assertEqual(check("author-names", doc(head="\\author{Anonymous}\n"))["verdict"], "pass")
        for head in ("", "\\author{Ana Perez\\thanks{ORCID 0000-0001-2345-6789}}\n"):
            self.assertEqual(check("author-names", doc(head=head))["unmeasured_reason"], "TITLE_BLOCK_UNREAD")

    def test_a_cited_surname_keeps_its_particle(self) -> None:
        bib = {"a": {"author": "Tom De Swaef and Peter Lootens"}, "b": {"author": "van der Berg, Jan"},
               "c": {"author": "Anna Smith"}}
        entry = check("author-names", doc(related="Swaef et al.~\\cite{a} and Berg and Roe~\\cite{b}. Smith et al."),
                      bibliography=bib)
        self.assertEqual([(f["surname"], f["expected"]) for f in entry["findings"]],
                         [("Swaef", "De Swaef"), ("Berg", "van der Berg")])
        entry = check("author-names", doc(related="De~Swaef et~al.~\\cite{a} and Van der Berg and Roe~\\cite{b}."),
                      bibliography=bib)
        self.assertEqual(entry["findings"], [])


class PipelineVoiceTests(unittest.TestCase):
    def entry(self, **parts) -> dict:
        return check("pipeline-voice", doc(**parts))

    def test_the_writing_pipeline_is_reported_outside_the_declaration(self) -> None:
        for text in ("The implementation and the runs were produced and executed by AI agents.",
                     "The scripts were written with Claude Code.", "An AI assistant drafted this text of the manuscript.",
                     "ChatGPT generated the code.", "We used ChatGPT to write the code.",
                     "We built the pipeline with Claude Code.", "This paper was written by AI.",
                     "Code generation was performed by GPT-4.", "The manuscript was polished with ChatGPT."):
            with self.subTest(text):
                self.assertEqual(len(self.entry(setup=text)["findings"]), 1)
                self.assertEqual(self.entry(back=text)["verdict"], "pass")

    def test_a_paper_about_language_models_passes(self) -> None:
        for text in ("Large language models generate text from a prompt.",
                     "We evaluate AI agents that call tools on three benchmarks.",
                     "The experiments were run with five seeds.",
                     "Our agent is built on a large language model.",
                     "Our agent implemented the code using GPT-4, and the experiments were run with language models.",
                     "All experiments were conducted using language models fine-tuned on news.",
                     "The pipeline is run through a language model that scores each answer.",
                     "The results were produced by running the language model on the benchmark.",
                     "Detectors flag text generated by ChatGPT.",
                     "Claude Shannon wrote the paper that founded information theory."):
            with self.subTest(text):
                self.assertEqual(self.entry(methods=text)["findings"], [])


    def test_the_declaration_of_a_file_without_markers_is_exempt(self) -> None:
        tex = doc(back="Thanks.\n\\section*{Declaration of generative AI and AI-assisted technologies}\n"
                       "The code was written by AI agents.")
        self.assertEqual(check("pipeline-voice", tex)["verdict"], "pass")


class CitationCommandTests(unittest.TestCase):
    TEX = doc(related="\\citet{lee2020} fuse views. % \\citet{old}\n", back="\\bibliographystyle{%s}")

    def entry(self, style: str, **inputs) -> dict:
        return check("citation-command-fits-style", self.TEX.replace(b"%s", style.encode()), **inputs)

    def test_a_textual_citation_under_a_style_without_names_is_reported(self) -> None:
        entry = self.entry("elsarticle-num")
        self.assertEqual([(f["where"], f["citations"]) for f in entry["findings"]], [("main.tex", ["\\citet{lee2020}"])])

    def test_a_style_with_names_passes_until_a_venue_drops_them(self) -> None:
        self.assertEqual(self.entry("plainnat")["verdict"], "pass")
        entry = self.entry("plainnat", venue_styles={"venues/kbs": "elsarticle-num"})
        self.assertEqual([f["where"] for f in entry["findings"]], ["venues/kbs"])


class DeclarationTests(unittest.TestCase):
    def refused(self, **record) -> None:
        with self.assertRaises(Refused) as ctx:
            paper_couplings.validate_couplings_shape({"blocks": {"a": {}}, **record})
        self.assertEqual(ctx.exception.code, "COUPLINGS_RECORD_MALFORMED")

    def test_the_new_fields_are_validated(self) -> None:
        paper_couplings.validate_couplings_shape({
            "blocks": {"a": {}}, "spelling": "british", "compromises": [{"id": "cuts", "terms": ["cut"]}],
            "entities": {"methods": [{"name": "RGMVF", "own": True}]}})
        self.refused(spelling="canadian")
        self.refused(compromises={"id": "cuts"})
        self.refused(compromises=[{"terms": ["cut"]}])
        self.refused(compromises=[{"id": "cuts"}])
        self.refused(compromises=[{"id": "cuts", "terms": [" "]}])
        self.refused(entities={"methods": [{"name": "RGMVF", "own": "yes"}]})


class ContributionCaveatTests(unittest.TestCase):
    LIST = "\\begin{itemize}\\item %s\\item Plain weights.\\end{itemize}"

    def entry(self, item: str) -> dict:
        return check("contribution-caveat", doc(intro="However, sensors fail.\n" + self.LIST % item))

    def test_a_concession_inside_an_item_is_reported(self) -> None:
        entry = self.entry("Gated fusion, though it led only on one trial.")
        self.assertEqual([(f["item"], f["words"]) for f in entry["findings"]], [(1, ["though"])])

    def test_prose_outside_the_items_and_not_only_but_also_pass(self) -> None:
        for item in ("Gated fusion of every view.", "A score that ranks not only sensors but also whole views.",
                     "A score shown only on synthetic data.", "A rule not yet used elsewhere."):
            with self.subTest(item):
                self.assertEqual(self.entry(item)["verdict"], "pass")

    def test_the_contribution_blocks_decide_when_the_file_has_markers(self) -> None:
        tex = ("\\begin{document}\n%% paper-writing block introduction.block-4b begin sha256=0\n"
               "\\begin{enumerate}\\item Fusion, but slow.\\end{enumerate}\n%% paper-writing block introduction.block-4b end\n"
               "%% paper-writing block introduction.block-5 begin sha256=0\n"
               "\\begin{itemize}\\item However, this list is the outline.\\end{itemize}\n"
               "%% paper-writing block introduction.block-5 end\n\\end{document}\n").encode()
        entry = check("contribution-caveat", tex)
        self.assertEqual([f["words"] for f in entry["findings"]], [["but"]])

    def test_inline_items_and_the_list_the_contributions_announce_are_read(self) -> None:
        inline = check("contribution-caveat", doc(intro="Our contributions are: (i) a gate; (ii) a score, although slow."))
        self.assertEqual([(f["item"], f["words"]) for f in inline["findings"]], [(2, ["although"])])
        listed = ("The contributions follow. \\begin{itemize}\\item A gate, but slow.\\end{itemize} "
                  + "The paper is organized as follows. " * 20 + "\\begin{itemize}\\item Section 2.\\end{itemize}")
        self.assertEqual([f["words"] for f in check("contribution-caveat", doc(intro=listed))["findings"]], [["but"]])

    def test_an_introduction_with_no_items_is_unmeasured(self) -> None:
        self.assertEqual(check("contribution-caveat", doc(intro="Sensors fail."))["unmeasured_reason"],
                         "NO_CONTRIBUTION_ITEMS")


class AbstractNamesTests(unittest.TestCase):
    ENTITIES = {"methods": [{"name": "TMC"}, {"name": "RGMVF", "own": True}, {"name": "late_avg", "own": True}],
                "datasets": [{"name": "Forage"}, {"name": "WBMD", "aliases": ["Wheat Breeding Multimodal Dataset"]}]}

    def entry(self, abstract: str, **inputs) -> dict:
        tex = doc(head="").replace(b"\\section{Introduction}",
                                   f"\\begin{{abstract}}\n{abstract}\n\\end{{abstract}}\n\\section{{Introduction}}".encode(), 1)
        return check("abstract-names", tex, **{"entities": self.ENTITIES, **inputs})

    def test_the_proposal_and_every_dataset_are_named(self) -> None:
        entry = self.entry("A gate is tested on a grass trial and the Wheat Breeding Multimodal Dataset.")
        self.assertEqual([(f["kind"], f["name"]) for f in entry["findings"]], [("method", "RGMVF"), ("dataset", "Forage")])

    def test_a_declared_alias_counts(self) -> None:
        self.assertEqual(self.entry("RGMVF is tested on Forage and the Wheat Breeding Multimodal Dataset.")["verdict"], "pass")

    def test_without_names_or_without_an_abstract_it_is_unmeasured(self) -> None:
        self.assertEqual(self.entry("RGMVF.", entities={})["unmeasured_reason"], "NO_DECLARED_ENTITIES")
        self.assertEqual(check("abstract-names", doc(), entities=self.ENTITIES)["unmeasured_reason"], "ABSTRACT_ABSENT")


class ConstantRationaleTests(unittest.TestCase):
    EQUATION = "\\begin{equation}\\label{eq:z}z=\\max(-50,\\,0.5\\,x_{3}^{4})+\\tfrac{1}{2}\\end{equation}"

    def entry(self, prose: str) -> dict:
        return check("constant-rationale", doc(methods=self.EQUATION + "\n" + prose))

    def test_a_number_the_text_never_explains_is_reported(self) -> None:
        entry = self.entry("The slope is $0.5$.")
        self.assertEqual([(f["value"], f["equation"], f["problem"]) for f in entry["findings"]],
                         [("50", "eq:z", "never mentioned in the text"), ("0.5", "eq:z", "stated with no reason")])

    def test_a_reason_or_a_citation_clears_it(self) -> None:
        entry = self.entry("The floor $-50$ keeps the exponential finite, chosen so that it stays above underflow. "
                           "The slope $0.5$ is that of the original loss~\\cite{han2021}.")
        self.assertEqual((entry["verdict"], entry["findings"]), ("pass", []))

    def test_indices_exponents_sizes_and_trivial_numbers_are_not_constants(self) -> None:
        self.assertEqual([c["value"] for c in self.entry("x")["evidence"]["constants"]], ["50", "0.5"])

    def test_the_same_number_in_another_form_is_the_same_constant(self) -> None:
        tex = doc(methods="\\begin{equation*}s=0.7b+10{,}000+\\sqrt[3]{c}+10^{-3}\\end{equation*} The slope 0.70, the cap "
                          "10,000 and the offset 0.001 were chosen on the development split.")
        entry = check("constant-rationale", tex)
        self.assertEqual((entry["verdict"], [c["value"] for c in entry["evidence"]["constants"]]),
                         ("pass", ["1e-3", "0.7", "10000"]))

    def test_a_date_is_not_a_reason(self) -> None:
        self.assertEqual(self.entry("Since 2019 the slope $0.5$ has served.")["findings"][1]["problem"], "stated with no reason")

    def test_a_power_of_ten_is_one_value(self) -> None:
        tex = doc(methods="\\begin{equation}s=x+10^{-6}\\end{equation} The offset $10^{-6}$ avoids a division by zero.")
        entry = check("constant-rationale", tex)
        self.assertEqual((entry["verdict"], [c["value"] for c in entry["evidence"]["constants"]]), ("pass", ["1e-6"]))


class InputsListedTests(unittest.TestCase):
    INPUTS = {"entities": {"datasets": [{"name": "Forage", "slug": "forage"}]},
              "facts": {"forage": {"views": {"RGB": 3, "excess_green": 4, "thermal": 2}}}}

    def entry(self, setup: str, figures: dict | None = None) -> dict:
        return check("inputs-listed", doc(setup=setup), **self.INPUTS, figures=figures or {})

    def test_a_view_the_data_description_omits_is_reported(self) -> None:
        entry = self.entry("Forage has an RGB view and an excess-green view.")
        self.assertEqual([(f["where"], f["missing_views"]) for f in entry["findings"]], [("text", ["thermal"])])

    def test_a_figure_that_shows_some_of_the_views_is_reported(self) -> None:
        text = "Forage has RGB, excess green and thermal views."
        entry = self.entry(text, {"Figures/data.pdf": "Forage RGB thermal", "Figures/bars.pdf": "Forage thermal"})
        self.assertEqual([(f["where"], f["missing_views"]) for f in entry["findings"]],
                         [("Figures/data.pdf", ["excess_green"])])

    def test_without_measured_views_it_is_unmeasured(self) -> None:
        self.assertEqual(check("inputs-listed", doc(), entities=self.INPUTS["entities"])["unmeasured_reason"],
                         "NO_MEASURED_VIEWS")


class SimplerVariantTests(unittest.TestCase):
    ENTITIES = {"methods": [{"name": "RGMVF", "own": True}, {"name": "TMC"}]}
    ROWS = ("\\begin{table}\\caption{Results on Forage.}\\begin{tabular}{lcc}Arm & Accuracy & Error $\\downarrow$ \\\\ "
            "RGMVF & 0.80 & 0.20 \\\\ w/o gate & %s & %s \\\\ TMC & 0.90 & 0.10 \\\\\\end{tabular}\\end{table}")

    def entry(self, results: str, **parts) -> dict:
        return check("simpler-variant-discussed", doc(results=results, **parts), entities=self.ENTITIES)

    def test_an_ablation_that_ties_or_wins_and_is_not_discussed_is_reported(self) -> None:
        entry = self.entry(self.ROWS % ("0.80", "0.25"), intro="The parts are learned jointly.")
        self.assertEqual([(f["arm"], f["where"]) for f in entry["findings"]], [("w/o gate", ["Accuracy: 0.8 against 0.8"])])
        self.assertEqual([c["section"] for c in entry["evidence"]["joint_claims"]], ["introduction"])

    def test_a_worse_ablation_and_a_published_rival_pass(self) -> None:
        self.assertEqual(self.entry(self.ROWS % ("0.70", "0.25"))["verdict"], "pass")

    def test_a_sentence_that_names_both_clears_it_and_the_evidence_stays(self) -> None:
        entry = self.entry(self.ROWS % ("0.85", "0.15") + " RGMVF adds detection, which the arm w/o gate lacks.")
        self.assertEqual((entry["verdict"], list(entry["evidence"]["equalled_or_beaten_by"])), ("pass", ["w/o gate"]))

    def test_arms_in_columns_are_read_and_bold_decides_when_the_measure_is_unknown(self) -> None:
        entry = self.entry("\\begin{table}\\caption{Scores.}\\begin{tabular}{lcc}Task & RGMVF & Linear \\\\ "
                           "A & 0.8 & \\textbf{0.9} \\\\ B & \\textbf{0.8} & 0.7 \\\\\\end{tabular}\\end{table}")
        self.assertEqual([(f["arm"], f["where"]) for f in entry["findings"]], [("Linear", ["A: 0.9 against 0.8"])])

    def test_an_ablation_named_after_the_proposal_is_an_arm(self) -> None:
        rows = ("\\begin{tabular}{lc}Arm & Accuracy \\\\ RGMVF (ours) & 0.80 \\\\ RGMVF w/o gate & 0.85 \\\\\\end{tabular} "
                "RGMVF ranks views.")
        self.assertEqual([f["arm"] for f in self.entry(rows)["findings"]], ["RGMVF w/o gate"])
        for said in ("RGMVF without the gate scored higher.", "Removing the gate raised accuracy, and RGMVF adds detection."):
            with self.subTest(said):
                self.assertEqual(self.entry(rows + said)["verdict"], "pass")

    def test_a_row_that_compares_two_arms_is_not_an_arm(self) -> None:
        entry = self.entry("\\begin{tabular}{lc}Comparison & Accuracy gain \\\\ RGMVF vs. Linear & 0.01 \\\\ "
                           "RGMVF vs. Deep & 0.02 \\\\\\end{tabular}")
        self.assertEqual(entry["verdict"], "pass")

    def test_thousands_and_ranges_are_not_read_as_their_first_digits(self) -> None:
        entry = self.entry("\\begin{tabular}{lcc}Arm & Params & Accuracy \\\\ RGMVF & 1,200 & 0.90 \\\\ "
                           "Linear & 1,900 & 0.9--0.95 \\\\\\end{tabular}")
        self.assertEqual(entry["evidence"]["equalled_or_beaten_by"], {})

    def test_without_an_own_method_it_is_unmeasured(self) -> None:
        self.assertEqual(check("simpler-variant-discussed", doc(results="x"), entities={})["unmeasured_reason"],
                         "NO_DECLARED_PROPOSAL")


class VerifyTests(unittest.TestCase):
    """Through the real `paper_cli.py verify`."""

    def setUp(self) -> None:
        (FORGE_ROOT / ".scratch").mkdir(exist_ok=True)
        self.root = Path(tempfile.mkdtemp(prefix=".paper-editorial-", dir=FORGE_ROOT / ".scratch"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.paper = self.root / "paper"
        _build_coupling_paper(self.paper, self.root / "sections")

    def verify(self) -> dict:
        proc = subprocess.run([sys.executable, str(CLI), "verify", "--paper", str(self.paper), "--sections",
                               str(self.root / "sections")], capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return json.loads(proc.stdout)

    def test_the_workspace_records_reach_the_checks_and_never_the_verdict(self) -> None:
        before = self.verify()
        self.assertEqual([e["check"] for e in before["editorial"]], list(pe.EDITORIAL_CHECKS))
        self.assertEqual(paper_verify.EDITORIAL_CHECKS, pe.EDITORIAL_CHECKS)
        (self.paper / "Figures").mkdir(exist_ok=True)
        (self.paper / "Figures" / "flow.tex").write_text("\\draw[->] (a) -- (b);\n" * 20, encoding="utf-8")
        venue = self.paper / "venues" / "kbs"
        venue.mkdir(parents=True)
        (venue / "requirements.json").write_text('{"reference_style": {"bst": "elsarticle-num"}}', encoding="utf-8")
        record = json.loads((self.paper / "couplings.json").read_text(encoding="utf-8"))
        paper_couplings.write_couplings(self.paper, {
            **record, "spelling": "american", "compromises": [{"id": "cuts", "terms": ["cut point"]}],
            "entities": {"methods": [{"name": "TMC"}]}})
        tex = self.paper / "main.tex"
        extra = ("\\section{Results}\nTMC draws a grey line in \\texttt{late\\_avg}. \\includegraphics{Figures/flow}\n"
                 "The code was written by AI agents.\n\\section{Limitations}\nFew trials.\n")
        tex.write_text(tex.read_text(encoding="utf-8") + extra, encoding="utf-8")
        report = self.verify()
        verdicts = {e["check"]: e["verdict"] for e in report["editorial"]}
        for name in ("compared-not-reviewed", "code-style-name", "spelling-variant", "missing-limitation", "figure-load",
                     "pipeline-voice"):
            self.assertEqual(verdicts[name], "warn", name)
        self.assertEqual(next(
            e for e in report["editorial"] if e["check"] == "citation-command-fits-style")["evidence"]["styles"]["venues/kbs"], "elsarticle-num")
        self.assertEqual((report["clean"], report["fails"]), (before["clean"], before["fails"]))

    def test_a_check_that_raises_reads_unmeasured(self) -> None:
        entry = check("spelling-variant", doc(intro="grey"), companions=3)
        self.assertEqual((entry["verdict"], entry["unmeasured_reason"]), ("unmeasured", "CHECK_FAILED"))


class NumberDenseParagraphTests(unittest.TestCase):
    def entry(self, results: str) -> dict:
        return check("number-dense-paragraph", doc(results=results))

    def test_a_paragraph_with_more_than_eight_numbers_is_reported(self) -> None:
        dense = "Accuracy was " + ", ".join(f"{n}.5" for n in range(70, 79)) + " on the nine folds."
        entry = self.entry("The gate led.\n\n" + dense)
        self.assertEqual([(f["numbers"], f["text"][:12]) for f in entry["findings"]], [(9, "Accuracy was")])

    def test_eight_numbers_pointers_tables_and_subscripts_pass(self) -> None:
        eight = "Accuracy was " + ", ".join(f"{n}.5" for n in range(70, 78)) + " in Table~\\ref{tab:a1} and Section 5.2 for $r_1$."
        table = "\\begin{table}\\begin{tabular}{ll}" + " & ".join(map(str, range(20))) + "\\end{tabular}\\end{table}"
        self.assertEqual(self.entry(eight + "\n\n" + table)["verdict"], "pass")

    def test_without_results_it_is_unmeasured(self) -> None:
        self.assertEqual(self.entry("")["unmeasured_reason"], "RESULTS_SECTION_ABSENT")


class ConclusionRepeatsResultsTests(unittest.TestCase):
    RESULTS = "Accuracy was 81.2 on Forage, 74.5 on WBMD and 69.3 on CIMMYT, with a detection AUROC of 92.4."

    def entry(self, conclusions: str) -> dict:
        return check("conclusion-repeats-results", doc(results=self.RESULTS, conclusions=conclusions))

    def test_a_conclusion_made_of_the_results_numbers_is_reported(self) -> None:
        entry = self.entry("The gate reached 81.2, 74.5 and 69.3 on the three trials and detected failures at 92.4.")
        self.assertEqual(entry["findings"], [{"shared": ["69.3", "74.5", "81.2", "92.4"], "numbers": 4}])

    def test_one_headline_number_or_new_ones_pass(self) -> None:
        for text in ("The gate flags failed views with an AUROC of 92.4.", "It costs 1.5 ms, 2.5 MB, 3.5 J and 81.2 points."):
            with self.subTest(text):
                self.assertEqual(self.entry(text)["verdict"], "pass")


class PointerHoldsTheNumberTests(unittest.TestCase):
    TABLES = ("\\begin{table}\\caption{A.}\\label{tab:a}\\begin{tabular}{lc}RGMVF & 81.25 \\\\ TMC & 74.50 \\\\\\end{tabular}\\end{table}"
              "\\begin{table}\\caption{B.}\\label{tab:b}\\begin{tabular}{lc}RGMVF & 92.40 \\\\ TMC & 61.75 \\\\\\end{tabular}\\end{table}")

    def entry(self, text: str, **inputs) -> dict:
        return check("pointer-holds-the-number", doc(results=self.TABLES + "\n\n" + text), **inputs)

    def test_a_number_printed_by_another_artifact_is_reported(self) -> None:
        entry = self.entry("RGMVF reached 92.4 against 61.75 (Table~\\ref{tab:a}).")
        self.assertEqual([(f["cites"], f["numbers"], f["printed_by"]) for f in entry["findings"]],
                         [(["tab:a"], ["61.75", "92.4"], ["tab:b"])])

    def test_a_held_a_derived_and_a_doubly_cited_number_pass(self) -> None:
        for text in ("RGMVF reached 81.25 against 74.5 (Table~\\ref{tab:a}).", "The gain was 6.75 points (Table~\\ref{tab:a}).",
                     "RGMVF reached 92.4 and 61.75 (Tables~\\ref{tab:a} and~\\ref{tab:b})."):
            with self.subTest(text):
                self.assertEqual(self.entry(text)["verdict"], "pass")

    def test_the_text_of_a_printed_figure_is_read(self) -> None:
        figure = "\\begin{figure}\\includegraphics{Figures/bars}\\caption{C.}\\label{fig:c}\\end{figure}\n\n"
        entry = self.entry(figure + "It reached 55.12 and 48.31 (Table~\\ref{tab:a}).", figures={"Figures/bars.pdf": "55.12 48.31"})
        self.assertEqual([f["printed_by"] for f in entry["findings"]], [["fig:c"]])

    def test_a_ranking_with_no_comparator_set_is_reported(self) -> None:
        entry = self.entry("RGMVF ranked first in 10 of 15. It led 4 of the 6 datasets and won in 3 out of 5 comparisons.")
        self.assertEqual([f["ranking"] for f in entry["findings"]], ["10 of 15"])


if __name__ == "__main__":
    unittest.main()

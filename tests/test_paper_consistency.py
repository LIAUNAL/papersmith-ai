"""`verify`'s consistency checks: the manuscript against its data, its cited
sources, its declared names and its own symbols; and the `write` gate that
refuses a sentence copied from the source it cites."""
from __future__ import annotations

import ast
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

FORGE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_paper_writing import CLI, _build_coupling_paper  # noqa: E402

SCRIPTS = FORGE_ROOT / "skills" / "paper-writing" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import paper_consistency as pc  # noqa: E402
import paper_couplings  # noqa: E402

SOURCE = ("# Yield of maize\n\nThe fusion of thermal and multispectral features improved the yield prediction "
          "of maize under drought in one trial.\n")
COPIED = "The fusion of thermal and multispectral features improved the yield estimates~\\cite{lee2023maize}."
ENTITIES = {"datasets": [{"name": "Forage", "slug": "forage"}, {"name": "WBMD", "slug": "wbmd"},
                         {"name": "CIMMYT", "slug": "cimmyt"}],
            "methods": [{"name": "M-GCECDL", "aliases": ["mgcecdl"]},
                        {"name": "Consensus", "aliases": ["consensus_mreg"]}]}
FACTS = {"cimmyt": {"rows": 19379, "groups": 9596, "classes": 3, "features": 59,
                    "views": {"early": 8, "mid": 8, "late": 8, "thermal": 2, "agronomic": 3, "genomic": 30}}}


def doc(methods: str = "", setup: str = "", results: str = "", back: str = "") -> bytes:
    return ("\\begin{document}\n\\section{Materials and methods}\n" + methods
            + "\n\\section{Experimental set-up}\n" + setup + "\n\\section{Results}\n" + results
            + "\n\\section{Acknowledgments}\n" + back + "\n\\end{document}\n").encode()


def check(name: str, tex: bytes, **inputs) -> dict:
    return next(e for e in pc.run(tex, inputs) if e["check"] == name)


class CitedSourceOverlapTests(unittest.TestCase):
    def overlap(self, text: str, **extra) -> dict:
        return check("cited-source-overlap", doc(results=text), sources={"lee2023maize": SOURCE}, **extra)

    def test_a_run_of_seven_words_from_the_cited_source_fails(self) -> None:
        entry = self.overlap(COPIED)
        self.assertEqual((entry["verdict"], entry["severity"]), ("fail", "error"))
        self.assertEqual(entry["findings"][0]["cite_key"], "lee2023maize")
        self.assertEqual(entry["findings"][0]["span"],
                         "the fusion of thermal and multispectral features improved the yield")

    def test_six_shared_words_pass(self) -> None:
        entry = self.overlap("We add the fusion of thermal and multispectral inputs~\\cite{lee2023maize}.")
        self.assertEqual((entry["verdict"], entry["findings"]), ("pass", []))

    def test_the_same_words_citing_another_source_pass(self) -> None:
        self.assertEqual(self.overlap(COPIED.replace("lee2023maize", "other2020"))["verdict"], "pass")

    def test_a_quotation_passes(self) -> None:
        text = "Lee et al. report that ``the fusion of thermal and multispectral features improved the yield''~\\cite{lee2023maize}."
        self.assertEqual(self.overlap(text)["verdict"], "pass")

    def test_every_quotation_form_passes(self) -> None:
        run = "the fusion of thermal and multispectral features improved the yield"
        cite = "~\\cite{lee2023maize}."
        for text in (f'Lee et al. state "{run}"{cite}', f"Lee et al. state `{run}'{cite}",
                     f"Lee et al. state \\enquote{{{run}}}{cite}",
                     f"Lee et al. state:\n\\begin{{quote}}\n{run}{cite}\n\\end{{quote}}\n",
                     f"They write: ``Drought is costly. Then {run}.''{cite}"):
            with self.subTest(text=text):
                self.assertEqual(self.overlap(text)["verdict"], "pass")

    def test_a_quotation_does_not_hide_the_copy_beside_it(self) -> None:
        for text in ('The word "drought" is theirs. ' + COPIED, "The crop's yield and the plants' water. " + COPIED,
                     'A 5" sensor helps; ' + COPIED[:-1] + '; a 6" lens does not.'):
            with self.subTest(text=text):
                self.assertEqual(self.overlap(text)["verdict"], "fail")

    def test_a_run_of_numbers_is_not_a_copied_sentence(self) -> None:
        entry = check("cited-source-overlap", doc(results="We used the seeds 0 1 2 3 4 5 6 and 7~\\cite{a}."),
                      sources={"a": "They ran seeds 0 1 2 3 4 5 6 and 7 twice."})
        self.assertEqual(entry["verdict"], "pass")

    def test_without_a_stored_title_the_first_heading_is_the_title(self) -> None:
        source = "# Fusion of thermal and multispectral features improves the yield\n\nText.\n"
        text = "In Fusion of thermal and multispectral features improves the yield, Lee et al. fuse~\\cite{a}."
        self.assertEqual(check("cited-source-overlap", doc(results=text), sources={"a": source})["verdict"], "pass")

    def test_malformed_entities_do_not_switch_the_check_off(self) -> None:
        for bad in ({"methods": [{"name": "A", "aliases": 5}]}, {"methods": [{"name": "--", "aliases": [None, "!!"]}]}):
            with self.subTest(bad=bad):
                self.assertEqual(self.overlap(COPIED, entities=bad)["verdict"], "fail")
                self.assertEqual(check("entity-registry", doc(results="Plain -- text."), entities=bad)["findings"], [])

    def test_the_source_title_and_declared_names_do_not_count(self) -> None:
        title = "Fusion of thermal and multispectral features improved the yield"
        self.assertEqual(self.overlap(COPIED.replace("The fusion", "Our fusion"),
                                      titles={"lee2023maize": title})["verdict"], "pass")
        names = {"methods": [{"name": "fusion of thermal and multispectral features"}]}
        self.assertEqual(self.overlap(COPIED, entities=names)["verdict"], "pass")

    def test_the_back_matter_is_exempt(self) -> None:
        entry = check("cited-source-overlap", doc(back=COPIED), sources={"lee2023maize": SOURCE})
        self.assertEqual(entry["verdict"], "pass")


class DataFactsTests(unittest.TestCase):
    def facts(self, text: str, entities=ENTITIES, facts=FACTS) -> dict:
        return check("data-facts", doc(setup=text), entities=entities, facts=facts)

    def test_a_wrong_count_in_a_table_cell_is_flagged_through_its_header(self) -> None:
        table = ("\\begin{tabular}{llll}Dataset & Samples & Views (features) & Classes\\\\\\midrule\n"
                 "CIMMYT trial & 19379 plots & 6: early, mid, late, thermal, agronomic, genomic (69) & 3 tertiles\\\\\\end{tabular}")
        entry = self.facts(table)
        self.assertEqual(entry["verdict"], "warn")
        self.assertEqual([(f["dataset"], f["quantity"], f["written"], f["measured"]) for f in entry["findings"]],
                         [("CIMMYT", "features", 69, 59)])

    def test_a_wrong_count_in_a_sentence_is_flagged(self) -> None:
        entry = self.facts("The CIMMYT trial holds 19\\,379 plots in five views.")
        self.assertEqual([(f["quantity"], f["written"]) for f in entry["findings"]], [("views", 5)])

    def test_measured_counts_and_the_size_of_one_view_pass(self) -> None:
        entry = self.facts("CIMMYT holds 19{,}379 samples with 6 views, 59 features and 3 ordered classes. "
                           "The genomic view of CIMMYT has 30 features. CIMMYT kept 400 test samples per fold. "
                           "One view of CIMMYT failed, and 3 of the 6 views stayed. The CIMMYT 2018 plots were sown late. "
                           "At least two views of CIMMYT agree.")
        self.assertEqual((entry["verdict"], entry["findings"]), ("pass", []))

    def test_the_measured_number_of_groups_is_a_count_of_the_data(self) -> None:
        self.assertEqual(self.facts("CIMMYT holds 19,379 samples from 9,596 plots.")["verdict"], "pass")

    def test_an_unmeasured_quantity_is_never_judged(self) -> None:
        facts = {"cimmyt": {"rows": 19379, "features": None, "views": None, "classes": 3}}
        self.assertEqual(self.facts("CIMMYT has 12 features.", facts=facts)["findings"], [])

    def test_without_declarations_or_facts_it_is_unmeasured(self) -> None:
        self.assertEqual(self.facts("CIMMYT", entities={})["unmeasured_reason"], "NO_DECLARED_DATASETS")
        self.assertEqual(self.facts("CIMMYT", facts={})["unmeasured_reason"], "DATA_FACTS_ABSENT")


class EntityRegistryTests(unittest.TestCase):
    def names(self, results: str = "", **extra) -> dict:
        return check("entity-registry", doc(results=results), entities=ENTITIES, **extra)

    def test_forbidden_and_respelled_names_are_flagged(self) -> None:
        entry = self.names("The arm \\texttt{consensus\\_mreg} beat \\texttt{mgcecdl} and MGCECDL on Wbmd.")
        self.assertEqual(entry["verdict"], "warn")
        self.assertEqual({(f["name"], f["variant"]) for f in entry["findings"]},
                         {("Consensus", "consensus_mreg"), ("M-GCECDL", "mgcecdl"), ("M-GCECDL", "MGCECDL"),
                          ("WBMD", "Wbmd")})

    def test_the_declared_names_and_common_words_pass(self) -> None:
        entry = self.names("On Forage, WBMD and CIMMYT, M-GCECDL trailed Consensus. The forage plants reached consensus. "
                           "See \\ref{fig:mgcecdl} and \\includegraphics{Figures/consensus_mreg.pdf}.")
        self.assertEqual((entry["verdict"], entry["findings"]), ("pass", []))

    def test_another_order_is_flagged_in_text_tables_supplement_and_figures(self) -> None:
        wrong = "CIMMYT, Forage and WBMD"
        for where, entry in {
            "text": self.names(f"The gain was 1, 2 and 3 on {wrong}."),
            "table": self.names("\\begin{tabular}{ll}Dataset & A\\\\CIMMYT & 1\\\\Forage & 2\\\\WBMD & 3\\\\\\end{tabular}"),
            "supplement": self.names(companions={"supplementary.tex": f"Panels: {wrong}."}),
            "figure": self.names(figures={"rd-ranks.pdf": "CIMMYT   Forage   WBMD"}),
        }.items():
            with self.subTest(where=where):
                self.assertEqual(entry["verdict"], "warn", entry)
                self.assertEqual(entry["findings"][0]["order"], ["CIMMYT", "Forage", "WBMD"])

    def test_naming_only_some_datasets_in_any_order_passes(self) -> None:
        self.assertEqual(self.names("The gap was wider on CIMMYT and Forage.")["verdict"], "pass")

    def test_undeclared_is_unmeasured(self) -> None:
        entry = check("entity-registry", doc(), entities={})
        self.assertEqual(entry["unmeasured_reason"], "NO_DECLARED_ENTITIES")


class FigureTextTests(unittest.TestCase):
    def test_only_the_figures_the_paper_prints_are_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, \
                unittest.mock.patch.object(pc.paper_latex, "pdf_text", return_value="mgcecdl") as run:
            paper = Path(tmp) / "paper"
            (paper / "Figures").mkdir(parents=True)
            for name in ("shown.pdf", "left-over.pdf"):
                (paper / "Figures" / name).write_bytes(b"%PDF")
            (paper / "main.tex").write_text("\\includegraphics[width=1cm]{Figures/shown}\n% \\includegraphics{Figures/left-over}\n",
                                            encoding="utf-8")
            self.assertEqual(pc.gather(paper)["figures"], {"Figures/shown.pdf": "mgcecdl"})
            self.assertEqual(run.call_count, 1)

    def test_without_pdftotext_the_limit_is_said(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, \
                unittest.mock.patch.object(pc.paper_latex.shutil, "which", return_value=None):
            paper = Path(tmp) / "paper"
            (paper / "Figures").mkdir(parents=True)
            (paper / "Figures" / "shown.pdf").write_bytes(b"%PDF")
            (paper / "main.tex").write_text("\\includegraphics{Figures/shown.pdf}", encoding="utf-8")
            inputs = pc.gather(paper)
        self.assertEqual(inputs["figures"], {})
        self.assertIn("pdftotext", inputs["limits"][0])


class SymbolClashTests(unittest.TestCase):
    def test_an_index_letter_reused_for_a_quantity_is_flagged(self) -> None:
        tex = ("Layers are $q=1,\\dots,Q$. The relevance weights are $\\mathbf{q}\\in\\mathcal{Q}$, "
               "for samples $n=1,\\dots,N$ with noise $\\mathcal{N}(0,1)$ and views $m=1,\\dots,M$.")
        entry = check("symbol-clash", doc(methods=tex))
        self.assertEqual(entry["verdict"], "warn")
        self.assertEqual([f["symbols"] for f in entry["findings"]], [["q", "\\mathbf{q}"], ["Q", "\\mathcal{Q}"]])

    def test_one_symbol_defined_twice_with_two_meanings_is_flagged(self) -> None:
        tex = "$\\tau$ denotes the softmax temperature. Later $\\tau$ denotes the learning rate."
        entry = check("symbol-clash", doc(methods=tex))
        self.assertEqual(entry["findings"][0]["meanings"], ["softmax temperature", "learning rate"])

    def test_separate_letters_and_repeated_meanings_pass(self) -> None:
        tex = ("Layers are $j=1,\\dots,J$ and $\\mathbf{q}$ denotes the relevance weights. "
               "The set $\\mathcal{K}=\\{1,\\dots,K\\}$ holds classes $k=1,\\dots,K$. $\\mathbf{q}$ denotes the weights. "
               "Views $m=1,\\dots,M$ are drawn with $m\\in\\mathcal{M}$.")
        entry = check("symbol-clash", doc(methods=tex))
        self.assertEqual((entry["verdict"], entry["findings"]), ("pass", []))


class VerifyTests(unittest.TestCase):
    """Through the real `paper_cli.py verify`."""

    def setUp(self) -> None:
        (FORGE_ROOT / ".scratch").mkdir(exist_ok=True)
        self.root = Path(tempfile.mkdtemp(prefix=".paper-consistency-", dir=FORGE_ROOT / ".scratch"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.paper = self.root / "paper"
        _build_coupling_paper(self.paper, self.root / "sections")

    def verify(self) -> dict:
        proc = subprocess.run([sys.executable, str(CLI), "verify", "--paper", str(self.paper), "--sections",
                               str(self.root / "sections")], capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return json.loads(proc.stdout)

    def test_a_paper_with_no_declaration_keeps_its_verdict(self) -> None:
        report = self.verify()
        self.assertEqual([(e["check"], e["verdict"]) for e in report["consistency"]],
                         [("cited-source-overlap", "pass"), ("data-facts", "unmeasured"),
                          ("entity-registry", "unmeasured"), ("symbol-clash", report["consistency"][3]["verdict"])])

    def test_sources_facts_names_and_supplement_are_read_from_the_workspace(self) -> None:
        source = self.root / "guidance" / "reference-papers" / "lee2023maize"
        source.mkdir(parents=True)
        (source / "lee2023maize.md").write_text(SOURCE, encoding="utf-8")
        facts = self.root / "datasets" / "cimmyt"
        facts.mkdir(parents=True)
        (facts / "data-facts.json").write_text(json.dumps(FACTS["cimmyt"]), encoding="utf-8")
        (self.paper / "supplementary").mkdir()
        (self.paper / "supplementary" / "supplementary.tex").write_text("The mgcecdl arm.\n", encoding="utf-8")
        record = json.loads((self.paper / "couplings.json").read_text(encoding="utf-8"))
        paper_couplings.write_couplings(self.paper, {**record, "entities": ENTITIES})
        tex = self.paper / "main.tex"
        extra = f"\\section{{Results}}\n{COPIED} CIMMYT has 69 features.\n"
        tex.write_text(tex.read_text(encoding="utf-8") + extra, encoding="utf-8")
        report = self.verify()
        entries = {e["check"]: e for e in report["consistency"]}
        self.assertFalse(report["clean"])
        self.assertEqual(entries["cited-source-overlap"]["verdict"], "fail")
        self.assertEqual(entries["data-facts"]["findings"][0]["written"], 69)
        self.assertEqual(entries["entity-registry"]["findings"][0]["where"], "supplementary/supplementary.tex")

    def test_only_the_hard_check_can_unclean_a_report(self) -> None:
        import paper_verify
        entries = pc.run(doc(results="mgcecdl"), {"entities": ENTITIES})
        self.assertTrue(paper_verify.attach_consistency({"clean": True}, entries)["clean"])
        failing = pc.run(doc(results=COPIED), {"sources": {"lee2023maize": SOURCE}})
        self.assertFalse(paper_verify.attach_consistency({"clean": True}, failing)["clean"])
        self.assertEqual(paper_verify.CONSISTENCY_CHECKS, pc.CONSISTENCY_CHECKS)


class WriteGateTests(unittest.TestCase):
    def test_a_draft_copying_its_source_is_refused_and_a_paraphrase_is_not(self) -> None:
        from impl_refusals import Refused
        with tempfile.TemporaryDirectory() as tmp:
            paper = Path(tmp) / "paper"
            paper.mkdir()
            source = Path(tmp) / "guidance" / "reference-papers" / "lee2023maize"
            source.mkdir(parents=True)
            (source / "lee2023maize.md").write_text(SOURCE, encoding="utf-8")
            with self.assertRaises(Refused) as ctx:
                pc.check_draft(paper, COPIED)
            self.assertEqual(ctx.exception.code, "CITED_SOURCE_OVERLAP")
            self.assertIn("lee2023maize", ctx.exception.detail)
            pc.check_draft(paper, "Joining both sensors helped one maize trial~\\cite{lee2023maize}.")

    def test_it_reads_the_draft_as_verify_reads_the_manuscript(self) -> None:
        from impl_refusals import Refused
        with tempfile.TemporaryDirectory() as tmp:
            paper = Path(tmp) / "paper"
            paper.mkdir()
            source = Path(tmp) / "guidance" / "reference-papers" / "lee2023maize"
            source.mkdir(parents=True)
            (source / "lee2023maize.md").write_text(SOURCE, encoding="utf-8")
            (paper / "couplings.json").write_text('{"entities": {"methods": [{"name": "A", "aliases": 5}]}}')
            pc.check_draft(paper, COPIED, section="back-matter")
            pc.check_draft(paper, "% " + COPIED + "\nA short note.")
            with self.assertRaises(Refused):
                pc.check_draft(paper, COPIED, section="introduction")
            with unittest.mock.patch.object(pc.paper_guidance, "ingested_papers", side_effect=PermissionError("no")):
                pc.check_draft(paper, COPIED)
                self.assertIn("guidance", " ".join(pc.gather(paper)["limits"]))

    def test_the_write_pipeline_runs_it_before_any_judge(self) -> None:
        tree = ast.parse((SCRIPTS / "paper_write.py").read_text(encoding="utf-8"))
        stage = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_stage_prose_checks")
        self.assertIn("check_draft", ast.dump(stage))


class CouplingsShapeTests(unittest.TestCase):
    def test_entities_are_validated_before_a_byte_is_written(self) -> None:
        from impl_refusals import Refused
        paper_couplings.validate_couplings_shape({"blocks": {"a": {}}, "entities": ENTITIES})
        for bad in ({"datasets": "Forage"}, {"datasets": [{"slug": "x"}]}, {"plants": []},
                    {"methods": [{"name": "A", "aliases": "b"}]}, {"methods": [{"name": "--"}]},
                    {"methods": [{"name": "A", "aliases": ["!!"]}]}):
            with self.subTest(bad=bad), self.assertRaises(Refused):
                paper_couplings.validate_couplings_shape({"blocks": {"a": {}}, "entities": bad})


if __name__ == "__main__":
    unittest.main()

"""The AI-use declaration always cites the papersmith paper (arXiv:2612.04686).

One record (`paper_framework.REFERENCE`) feeds the packet, `bib build`,
`resolve --references` and `verify`, so the citation works in a workspace that
never ingested the paper. Every fixture sits under the gitignored `.scratch/`
tree and is removed afterward.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

FORGE_ROOT = Path(__file__).resolve().parents[1]
SKILL_SCRIPTS = FORGE_ROOT / "skills" / "paper-writing" / "scripts"
CLI = SKILL_SCRIPTS / "paper_cli.py"
sys.path.insert(0, str(SKILL_SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_ai_usage  # noqa: E402
import paper_bib  # noqa: E402
import paper_cli  # noqa: E402
import paper_framework  # noqa: E402
import paper_resolve  # noqa: E402
import paper_validate  # noqa: E402
from impl_refusals import Refused  # noqa: E402

KEY = "perezrosero2026papersmith"
CITE = "\\cite{perezrosero2026papersmith}"


class FrameworkRecordTests(unittest.TestCase):
    def test_the_reference_record_is_the_papersmith_paper(self) -> None:
        ref = paper_framework.reference()
        self.assertEqual(ref["cite_key"], KEY)
        self.assertEqual(ref["arxiv_id"], "2612.04686")
        self.assertEqual(ref["doi"], "10.48550/arXiv.2612.04686")
        self.assertEqual(ref["year"], 2026)
        self.assertEqual(len(ref["authors"]), 9)
        self.assertTrue(ref["title"].startswith("Papersmith: Agent Tutors"))

    def test_the_packet_framework_record_carries_the_citation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paper = Path(tmp) / "ws" / "paper"
            paper.mkdir(parents=True)
            framework = paper_ai_usage.build(paper, sessions={})["framework"]
        self.assertEqual(framework["name"], "papersmith")
        self.assertEqual(framework["url"], "https://github.com/LIAUNAL/papersmith-ai")
        self.assertEqual(framework["reference"], paper_framework.reference())

    def test_the_contract_and_its_mirror_carry_the_citation(self) -> None:
        for path in (FORGE_ROOT / "sections" / "10-back-matter.md",
                     FORGE_ROOT / "skills/_core/command_center/static/i18n/es/sections/10-back-matter.md"):
            text = path.read_text(encoding="utf-8")
            section = text[text.index("## AI-use declaration") if "## AI-use declaration" in text
                           else text.index("## Declaración de uso de IA"):]
            self.assertIn(CITE, section, path)

    def test_every_venue_wording_carries_the_framework_sentence(self) -> None:
        text = (FORGE_ROOT / "sections" / "10-back-matter.md").read_text(encoding="utf-8")
        section = text[text.index("## AI-use declaration"):text.index("## LIA house style")]
        self.assertGreaterEqual(section.count(CITE), 4)  # the rule, the canonical paragraph, MDPI, other


class _Scratch(unittest.TestCase):
    def setUp(self) -> None:
        self.root = FORGE_ROOT / ".scratch" / f".paper-framework-{os.getpid()}-{uuid.uuid4().hex[:8]}"
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.paper_dir = self.root / "paper"
        self.guidance = self.root / "guidance"
        self.guidance.mkdir(parents=True)
        self.assertEqual(self.run_cli("scaffold", "--paper", str(self.paper_dir)).returncode, 0)

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True, timeout=60)

    def tex(self, body: str) -> None:
        (self.paper_dir / "main.tex").write_text(body, encoding="utf-8")


class BibBuildTests(_Scratch):
    def build(self) -> dict:
        proc = self.run_cli("bib", "build", "--paper", str(self.paper_dir), "--guidance", str(self.guidance))
        self.assertEqual((proc.returncode, proc.stderr), (0, ""), proc.stdout)
        return json.loads(proc.stdout)

    def test_a_cited_framework_key_is_emitted_with_no_evidence_ledger(self) -> None:
        self.tex(f"The agents ran under papersmith~{CITE}.\n")
        out = self.build()
        self.assertEqual(out["entries"], [KEY])
        self.assertEqual(out["reciprocal"], {"cited": [KEY], "entries": [KEY]})
        refs = (self.paper_dir / "refs.bib").read_text(encoding="utf-8")
        for needle in (f"{{{KEY},", "doi = {10.48550/arXiv.2612.04686}", "eprint = {2612.04686}",
                       "archivePrefix = {arXiv}", "primaryClass = {cs.LG}", "year = {2026}",
                       "Papersmith: Agent Tutors and Workspace Orchestration"):
            self.assertIn(needle, refs)
        self.assertNotIn("not rendered", refs)
        self.assertNotIn("warnings", out)  # never the "rendered as the arXiv preprint" warning

    def test_an_uncited_framework_key_is_not_emitted(self) -> None:
        self.tex("Nothing is cited.\n")
        proc = self.run_cli("bib", "build", "--paper", str(self.paper_dir), "--guidance", str(self.guidance))
        self.assertNotIn(KEY, (self.paper_dir / "refs.bib").read_text(encoding="utf-8")
                         if (self.paper_dir / "refs.bib").is_file() else "")
        self.assertNotIn(KEY, proc.stdout)

    def test_another_unsourced_key_still_refuses(self) -> None:
        self.tex(f"See \\cite{{jones2023}} and papersmith {CITE}.\n")
        refs = self.paper_dir / "refs.bib"
        refs.write_text("@article{jones2023,\n  title = {X},\n}\n", encoding="utf-8")
        before = refs.read_bytes()
        proc = self.run_cli("bib", "build", "--paper", str(self.paper_dir), "--guidance", str(self.guidance))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("ENTRY_UNSOURCED", proc.stdout + proc.stderr)
        self.assertEqual(refs.read_bytes(), before)


class PlacementTests(unittest.TestCase):
    def sentence(self, key: str):
        return paper_validate.Sentence(
            text="x", citations=(paper_validate.Citation(
                text=f"\\cite{{{key}}}", position="mid-sentence", attached_to_object=False,
                is_noun_phrase=False),))

    def test_the_ai_use_block_may_cite_exactly_the_framework(self) -> None:
        ok = paper_validate.validate_placement("none", self.sentence(KEY), block_id="bm-ai-use-declaration")
        self.assertEqual(ok["result"], "pass")
        with self.assertRaises(Refused) as ctx:
            paper_validate.validate_placement("none", self.sentence("jones2023"), block_id="bm-ai-use-declaration")
        self.assertEqual(ctx.exception.code, "CITATION_UNDER_NONE_REGIME")

    def test_any_other_none_block_still_refuses_the_framework_key(self) -> None:
        for block in ("bm-funding", None):
            with self.assertRaises(Refused) as ctx:
                paper_validate.validate_placement("none", self.sentence(KEY), block_id=block)
            self.assertEqual(ctx.exception.code, "CITATION_UNDER_NONE_REGIME")


class ReferencesTests(_Scratch):
    def test_resolve_references_records_the_framework_offline_without_a_request(self) -> None:
        self.tex(f"papersmith {CITE}.\n")
        (self.paper_dir / "refs.bib").write_text("", encoding="utf-8")
        with mock.patch.object(paper_resolve, "OPENER", side_effect=AssertionError("network")):
            summary = paper_bib.resolve_references(
                self.paper_dir, f"papersmith {CITE}.".encode(), b"",
                config={"paper_writing": {"contact": "", "roles": {
                    "resolution": ["openalex"], "full-text": [], "discovery": []}}})
        record = paper_bib.read_references(self.paper_dir)[KEY]
        self.assertEqual((record["status"], record["resolver"]), ("resolved", "papersmith"))
        self.assertEqual(record["title"], paper_framework.REFERENCE["title"])
        self.assertEqual(record["link"], "https://arxiv.org/abs/2612.04686")
        self.assertEqual(summary["resolved"], 1)

    def test_verify_does_not_flag_the_framework_key(self) -> None:
        from test_paper_writing import _build_coupling_paper  # noqa: PLC0415
        sections = self.root / "sections"
        paper = self.root / "vpaper"
        _build_coupling_paper(paper, sections)
        tex = paper / "main.tex"
        tex.write_bytes(tex.read_bytes() + f"\n% {CITE}\n".encode())
        refs = paper / "refs.bib"
        refs.write_bytes(refs.read_bytes() + b"\n@misc{perezrosero2026papersmith,\n  title = {x},\n}\n")
        proc = self.run_cli("verify", "--paper", str(paper), "--sections", str(sections))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        checks = {c["check"]: c for c in report["checks"]}
        self.assertNotIn(KEY, checks["references"]["evidence"]["missing"])
        self.assertNotIn(KEY, checks["references"]["evidence"]["without_abstract"])
        self.assertNotIn(KEY, checks["citations"]["evidence"]["dangling"])
        flagged = [k for w in report.get("warnings", []) for k in w["keys"]]
        self.assertNotIn(KEY, flagged)


if __name__ == "__main__":
    unittest.main()

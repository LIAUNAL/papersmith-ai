"""A bibliography entry carries its volume, issue and pages when a connector
answered them.

The connectors read the locators off the response actually received, never
guessed; `resolve --references` keeps them in its sidecar; `bib build` writes
them from the cached resolution of the entry or, when that one predates them,
from the sidecar record of the same DOI. Fixtures are offline.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

FORGE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FORGE_ROOT / "skills" / "paper-writing" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_bib  # noqa: E402
import paper_resolve  # noqa: E402
from test_paper_bib_published import _Paper, _digest  # noqa: E402

DOI = "10.1103/PhysRevB.99.064401"


def _journal(**over) -> dict:
    metadata = {
        "identifier": DOI, "resolver": "openalex", "metadata_digest": _digest(7),
        "title": "Skyrmions in nanodisks", "doi": DOI, "year": 2019,
        "authors": ["Ada Smith"], "venue": "Physical Review B",
    }
    metadata.update(over)
    return metadata


def _sidecar_record(**over) -> dict:
    record = {
        "status": "resolved", "resolver": "openalex", "identifier": DOI,
        "title": "Skyrmions in nanodisks", "abstract": "An abstract.", "year": 2019,
        "venue": "Physical Review B", "link": f"https://doi.org/{DOI}", "digest": _digest(8),
        "retrieved": "2026-01-01T00:00:00Z", "volume": "99", "issue": "6", "pages": "064401",
    }
    record.update(over)
    return record


class ParserTests(unittest.TestCase):
    def test_openalex_reads_volume_issue_and_page_range(self) -> None:
        raw = json.dumps({"title": "T", "biblio": {
            "volume": "642", "issue": "2", "first_page": "173916", "last_page": "173925"}}).encode()
        parsed = paper_resolve._parse_openalex(raw)
        self.assertEqual((parsed["volume"], parsed["issue"], parsed["pages"]),
                         ("642", "2", "173916--173925"))

    def test_openalex_single_page_and_missing_biblio(self) -> None:
        one = paper_resolve._parse_openalex(json.dumps(
            {"biblio": {"volume": "9", "first_page": "e12", "last_page": "e12"}}).encode())
        self.assertEqual((one["volume"], one["issue"], one["pages"]), ("9", None, "e12"))
        none = paper_resolve._parse_openalex(json.dumps({"title": "T"}).encode())
        self.assertEqual((none["volume"], none["issue"], none["pages"]), (None, None, None))

    def test_crossref_reads_volume_issue_and_page(self) -> None:
        raw = json.dumps({"message": {"title": ["T"], "volume": "18", "issue": "7",
                                      "page": "123-130"}}).encode()
        parsed = paper_resolve._parse_crossref(raw)
        self.assertEqual((parsed["volume"], parsed["issue"], parsed["pages"]), ("18", "7", "123--130"))

    def test_semantic_scholar_reads_the_journal_locators(self) -> None:
        raw = json.dumps({"title": "T", "journal": {"name": "PRB", "volume": " 99", "pages": "064401 "}}).encode()
        parsed = paper_resolve._parse_semantic_scholar(raw)
        self.assertEqual((parsed["volume"], parsed["issue"], parsed["pages"]), ("99", None, "064401"))

    def test_arxiv_has_no_locators(self) -> None:
        feed = (b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>T</title>'
                b"<summary>S.</summary></entry></feed>")
        parsed = paper_resolve._parse_arxiv(feed)
        self.assertEqual((parsed.get("volume"), parsed.get("issue"), parsed.get("pages")), (None, None, None))


class _Case(unittest.TestCase):
    def setUp(self) -> None:
        root = Path(tempfile.mkdtemp(prefix="paper-bib-locators-"))
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self.paper = _Paper(root)


class BuildTests(_Case):
    def test_the_cached_resolution_s_locators_are_written(self) -> None:
        self.paper.cite("smith2019", _journal(volume="99", issue="6", pages="064401"))

        self.paper.build()

        self.assertEqual(self.paper.refs(), (
            f"% resolver=openalex; metadata_digest={_digest(7)}\n"
            "@article{smith2019,\n"
            "  author = {Ada Smith},\n"
            "  title = {Skyrmions in nanodisks},\n"
            "  journal = {Physical Review B},\n"
            "  volume = {99},\n"
            "  number = {6},\n"
            "  pages = {064401},\n"
            f"  doi = {{{DOI}}},\n"
            "  year = {2019},\n"
            "}\n"
        ))

    def test_a_resolution_without_locators_takes_them_from_the_sidecar_of_the_same_doi(self) -> None:
        self.paper.cite("smith2019", _journal())
        self.paper.sidecar({"smith2019": _sidecar_record(identifier=DOI.lower())})

        result = self.paper.build()

        refs = self.paper.refs()
        self.assertIn("  volume = {99},\n  number = {6},\n  pages = {064401},\n", refs)
        self.assertIn("% locators: references.json (openalex)\n", refs)
        self.assertEqual(set(result), {"path", "entries"})

    def test_a_sidecar_of_another_doi_lends_no_locators(self) -> None:
        self.paper.cite("smith2019", _journal())
        self.paper.sidecar({"smith2019": _sidecar_record(identifier="10.1000/other",
                                                         link="https://doi.org/10.1000/other")})

        self.paper.build()

        refs = self.paper.refs()
        self.assertNotIn("volume", refs)
        self.assertNotIn("pages", refs)
        self.assertNotIn("% locators", refs)

    def test_latex_special_bytes_in_a_locator_are_escaped(self) -> None:
        self.paper.cite("smith2019", _journal(volume="9_A", pages="1&2"))
        self.paper.build()
        refs = self.paper.refs()
        self.assertIn("  volume = {9\\_A},\n", refs)
        self.assertIn("  pages = {1\\&2},\n", refs)


class SidecarTests(unittest.TestCase):
    def test_resolve_references_keeps_the_locators(self) -> None:
        root = Path(tempfile.mkdtemp(prefix="paper-bib-locators-"))
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        paper_dir = root / "paper"
        paper_dir.mkdir()
        result = {"identifier": DOI, "resolver": "openalex", "metadata_digest": _digest(9),
                  "title": "Skyrmions in nanodisks", "doi": DOI, "year": 2019, "authors": [],
                  "venue": "Physical Review B", "abstract": "An abstract.", "full_text_url": None,
                  "volume": "99", "issue": "6", "pages": "064401"}
        bib = f"@article{{smith2019,\n  title = {{Skyrmions in nanodisks}},\n  doi = {{{DOI}}},\n}}\n"
        with mock.patch.object(paper_resolve, "active_connectors", return_value=["openalex"]), \
                mock.patch.object(paper_resolve, "pause"), \
                mock.patch.object(paper_resolve, "resolve_identifier", return_value=result):
            paper_bib.resolve_references(paper_dir, b"\\cite{smith2019}", bib.encode(), config={})
        record = paper_bib.read_references(paper_dir)["smith2019"]
        self.assertEqual((record["volume"], record["issue"], record["pages"]), ("99", "6", "064401"))

    def _resolve(self, answers: dict, connectors=("asta", "crossref")) -> tuple[dict, list]:
        root = Path(tempfile.mkdtemp(prefix="paper-bib-locators-"))
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        paper_dir = root / "paper"
        paper_dir.mkdir()
        calls = []

        def resolve_identifier(identifier, *, resolver, role, config):
            calls.append(resolver)
            return answers[resolver]

        bib = f"@article{{smith2019,\n  title = {{Skyrmions in nanodisks}},\n  doi = {{{DOI}}},\n}}\n"
        with mock.patch.object(paper_resolve, "active_connectors", return_value=list(connectors)), \
                mock.patch.object(paper_resolve, "pause"), \
                mock.patch.object(paper_resolve, "resolve_identifier", side_effect=resolve_identifier):
            paper_bib.resolve_references(paper_dir, b"\\cite{smith2019}", bib.encode(), config={})
        return paper_bib.read_references(paper_dir)["smith2019"], calls

    def _asta(self) -> dict:
        return {"identifier": DOI, "resolver": "asta", "metadata_digest": _digest(10),
                "title": "Skyrmions in nanodisks", "doi": DOI, "year": 2019, "authors": [],
                "venue": "Physical Review B", "abstract": "An abstract.", "full_text_url": None,
                "volume": None, "issue": None, "pages": None}

    def test_a_record_without_locators_takes_them_from_crossref(self) -> None:
        crossref = {**self._asta(), "resolver": "crossref", "abstract": None, "metadata_digest": _digest(11),
                    "volume": "99", "issue": "6", "pages": "064401"}
        record, calls = self._resolve({"asta": self._asta(), "crossref": crossref})
        self.assertEqual(calls, ["asta", "crossref"])
        self.assertEqual((record["resolver"], record["abstract"], record["digest"]), ("asta", "An abstract.", _digest(10)))
        self.assertEqual((record["volume"], record["issue"], record["pages"], record["locators_resolver"]),
                         ("99", "6", "064401", "crossref"))

    def test_without_crossref_in_the_role_nothing_more_is_asked(self) -> None:
        record, calls = self._resolve({"asta": self._asta()}, connectors=("asta",))
        self.assertEqual(calls, ["asta"])
        self.assertNotIn("volume", record)
        self.assertNotIn("locators_resolver", record)


if __name__ == "__main__":
    unittest.main()

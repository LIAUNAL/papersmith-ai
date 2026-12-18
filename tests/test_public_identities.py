"""Which people a public copy of a workspace masks (`ai_archive.public_identities`).

The GitHub Pages snapshot replaces every declared author with `[author-N]`.
Only real names may become identities: a manuscript with an empty `\\author{}`
or a model specification holding the "No author assigned" default declares
nobody, so ordinary words of the paper ("phase", "transition") stay readable.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from skills._core.command_center import ai_archive

ABSTRACT_AFTER_EMPTY_AUTHOR = (
    "\\documentclass{article}\n\\title{Phase transitions}\n\\author{}\n\\date{}\n"
    "\\begin{document}\n\\maketitle\n\\begin{abstract}\n"
    "Large lattices need parallel computing devices\n"
    "as a phase transition requires, or stays constant\n"
    "as a texture rearrangement predicts.\n\\end{abstract}\n\\end{document}\n")


def _workspace(raw: str, *, tex: str | None = None, model_authors: object = None,
               config_authors: object = None) -> Path:
    root = Path(raw)
    (root / ".papersmith").mkdir(parents=True)
    (root / ".papersmith" / "config.json").write_text(
        json.dumps({"authors": config_authors} if config_authors is not None else {}), encoding="utf-8")
    if model_authors is not None:
        (root / ".papersmith" / "model_spec.json").write_text(json.dumps({"authors": model_authors}),
                                                               encoding="utf-8")
    if tex is not None:
        (root / "paper").mkdir()
        (root / "paper" / "main.tex").write_text(tex, encoding="utf-8")
    return root


class DeclaredAuthorsTests(unittest.TestCase):
    def test_an_empty_author_declares_nobody(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _workspace(raw, tex=ABSTRACT_AFTER_EMPTY_AUTHOR)
            self.assertEqual(ai_archive._manuscript_authors(root), [])

    def test_the_reader_stops_at_the_closing_brace(self) -> None:
        tex = ("\\author{Ada Quintero-Lovelace}\n\\begin{abstract}\n"
               "Parallel computing devices\n\\end{abstract}\n")
        with tempfile.TemporaryDirectory() as raw:
            root = _workspace(raw, tex=tex)
            self.assertEqual(ai_archive._manuscript_authors(root), ["Ada Quintero-Lovelace"])

    def test_names_inside_the_author_block_are_still_read(self) -> None:
        tex = ("\\author{Ada Quintero-Lovelace and Bruno Cifuentes\\\\\n"
               "\\small Universidad Nacional\\\\ ada@example.org}\n\\begin{document}\nPhase text\n")
        with tempfile.TemporaryDirectory() as raw:
            root = _workspace(raw, tex=tex)
            self.assertEqual(ai_archive._manuscript_authors(root),
                             ["Ada Quintero-Lovelace", "Bruno Cifuentes"])

    def test_an_empty_author_before_a_real_one_still_reads_the_name(self) -> None:
        """authblk style: an empty first \\author and the names in later ones
        (verifier probe, 2026-12-18): every name stays masked."""
        tex = ("\\author{}\n\\title{T}\n\\author[1]{Grace Hopper}\n"
               "\\author[2]{Ada Quintero-Lovelace}\n\\begin{document}\nPhase text\n")
        with tempfile.TemporaryDirectory() as raw:
            root = _workspace(raw, tex=tex)
            self.assertEqual(ai_archive._manuscript_authors(root), ["Grace Hopper", "Ada Quintero-Lovelace"])
            identities = ai_archive.public_identities(root)
        self.assertEqual(ai_archive.redact_public("Grace Hopper wrote it.", identities), "[author-1] wrote it.")

    def test_a_placeholder_author_declares_nobody(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _workspace(raw, model_authors="No author assigned")
            self.assertEqual(ai_archive._declared_authors(root), [])

    def test_a_masked_placeholder_declares_nobody_but_a_bracketed_name_does(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _workspace(raw, config_authors=["[author-1]", "[Ada Quintero-Lovelace]"])
            self.assertEqual(ai_archive._declared_authors(root), ["[Ada Quintero-Lovelace]"])

    def test_declared_authors_are_still_masked(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _workspace(raw, config_authors=["Ada Quintero-Lovelace"], model_authors="No author assigned")
            self.assertEqual(ai_archive._declared_authors(root), ["Ada Quintero-Lovelace"])
            identities = ai_archive.public_identities(root)
        masked = ai_archive.redact_public("Ada Quintero-Lovelace studies the phase transition.", identities)
        self.assertEqual(masked, "[author-1] studies the phase transition.")

    def test_ordinary_words_of_the_paper_stay_readable(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = _workspace(raw, tex=ABSTRACT_AFTER_EMPTY_AUTHOR, model_authors="No author assigned")
            identities = ai_archive.public_identities(root)
        text = "Magnetic Phase Transitions need computing devices; no author assigned yet."
        self.assertEqual(ai_archive.redact_public(text, identities), text)


if __name__ == "__main__":
    unittest.main()

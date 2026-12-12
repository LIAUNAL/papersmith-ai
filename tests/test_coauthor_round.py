"""A coauthor's annotated PDF read into a comment table (`coauthor_round`), through the revision-cycle CLI."""

from __future__ import annotations

import json
from pathlib import Path

from skills._core.command_center import coauthor_round as cr
from skills._core.command_center import revision_cycle as rc

LINES = ("The gate weights each view by its reliability score.", "Breeders judge their trials by eye every season.")
MAIN = ("%% paper-writing block abstract.slot-1 begin sha256=x\nBreeders judge their trials by eye every season.\n"
        "%% paper-writing block abstract.slot-1 end\n"
        "%% paper-writing block abstract.slot-3 begin sha256=y\nThe \\textbf{gate} weights each view by its reliability score~\\cite{a}.\n"
        "%% paper-writing block abstract.slot-3 end\n")


def _pdf(path: Path, annotations: list[str]) -> Path:
    """A one-page PDF with LINES at y=700 and y=600 and the given annotation dictionaries."""
    content = "BT /F1 12 Tf 72 700 Td (%s) Tj 0 -100 Td (%s) Tj ET" % LINES
    refs = " ".join(f"{6 + i} 0 R" for i in range(len(annotations)))
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Annots [{refs}] "
               "/Resources << /Font << /F1 5 0 R >> >> >>",
               f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
               "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>", *annotations]
    out, offsets = "%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n"
    table = "".join(f"{offset:010d} 00000 n \n" for offset in offsets)
    out += (f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n{table}trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{len(out)}\n%%EOF\n")
    path.write_bytes(out.encode("latin-1"))
    return path


def _highlight(y: int, comment: str) -> str:
    return (f"<< /Type /Annot /Subtype /Highlight /Rect [70 {y - 4} 500 {y + 12}] /T (Jen) /Contents ({comment}) "
            f"/QuadPoints [70 {y + 12} 500 {y + 12} 70 {y - 4} 500 {y - 4}] >>")


ANNOTATIONS = [_highlight(600, "Too general."), _highlight(700, "What is it?"),
               "<< /Type /Annot /Subtype /Text /Rect [20 100 40 120] /Contents (Check the references.) >>",
               "<< /Type /Annot /Subtype /Link /Rect [70 596 90 610] /Contents (a link) >>"]


def _root(tmp_path: Path) -> Path:
    (tmp_path / "paper").mkdir()
    (tmp_path / "paper" / "main.tex").write_text(MAIN, encoding="utf-8")
    return tmp_path


def _run(root: Path, capsys, *argv: str) -> tuple[int, dict]:
    code = rc.main(["--root", str(root), *argv])
    return code, json.loads(capsys.readouterr().out)


def test_the_comments_come_in_reading_order_with_their_text_and_block(tmp_path, capsys):
    root, pdf = _root(tmp_path), _pdf(tmp_path / "jen.pdf", ANNOTATIONS)
    before = (root / "paper" / "main.tex").read_bytes()
    code, payload = _run(root, capsys, "coauthor-import", str(pdf), "--by", "Jen")
    assert code == 0
    record = payload["result"]
    assert [(c["id"], c["page"], c["kind"], c["marked"], c["comment"], c["block"], c["state"]) for c in record["comments"]] == [
        ("C1", 1, "highlight", LINES[0], "What is it?", "abstract.slot-3", "open"),
        ("C2", 1, "highlight", LINES[1], "Too general.", "abstract.slot-1", "open"),
        ("C3", 1, "note", "", "Check the references.", None, "open")]
    assert (record["by"], record["counts"]) == ("Jen", {"open": 3, "done": 0, "declined": 0, "question": 0})
    folder = root / cr.ROUNDS_DIR
    assert sorted(p.name for p in folder.iterdir()) == ["round-01.json", "round-01.pdf"]
    assert (folder / "round-01.pdf").read_bytes() == pdf.read_bytes()
    assert (root / "paper" / "main.tex").read_bytes() == before


def test_a_comment_is_answered_and_an_answer_is_required(tmp_path, capsys):
    root = _root(tmp_path)
    _run(root, capsys, "coauthor-import", str(_pdf(tmp_path / "jen.pdf", ANNOTATIONS)))
    code, payload = _run(root, capsys, "coauthor-set", "1", "c1", "--state", "done")
    assert (code, payload["code"]) == (2, "ANSWER_REQUIRED")
    code, payload = _run(root, capsys, "coauthor-set", "1", "C3", "--state", "declined", "--answer", "Checked.",
                         "--block", "related-work.rw-preamble")
    assert (code, payload["result"]["state"], payload["result"]["block"]) == (0, "declined", "related-work.rw-preamble")
    _, payload = _run(root, capsys, "coauthor-show")
    assert payload["result"]["counts"] == {"open": 2, "done": 0, "declined": 1, "question": 0}
    assert [c["answer"] for c in payload["result"]["comments"]] == ["", "", "Checked."]


def test_what_cannot_be_imported_is_refused_and_writes_nothing(tmp_path, capsys):
    root = _root(tmp_path)
    plain = _pdf(tmp_path / "plain.pdf", ANNOTATIONS[3:])
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"not a pdf")
    for path, expected in ((plain, "NO_ANNOTATIONS"), (broken, "PDF_UNREADABLE"), (tmp_path / "none.pdf", "PDF_UNREADABLE")):
        code, payload = _run(root, capsys, "coauthor-import", str(path))
        assert (code, payload["code"]) == (2, expected)
    assert not (root / cr.ROUNDS_DIR).exists()
    assert _run(root, capsys, "coauthor-show")[1]["code"] == "ROUND_UNKNOWN"


def test_the_same_pdf_is_one_round_and_another_is_the_next(tmp_path, capsys):
    root, first = _root(tmp_path), _pdf(tmp_path / "jen.pdf", ANNOTATIONS)
    _run(root, capsys, "coauthor-import", str(first))
    assert _run(root, capsys, "coauthor-import", str(first))[1]["code"] == "ALREADY_IMPORTED"
    _, payload = _run(root, capsys, "coauthor-import", str(_pdf(tmp_path / "two.pdf", ANNOTATIONS[:1])))
    assert (payload["result"]["round"], len(payload["result"]["comments"])) == (2, 1)


def test_an_unknown_comment_is_refused(tmp_path, capsys):
    root = _root(tmp_path)
    _run(root, capsys, "coauthor-import", str(_pdf(tmp_path / "jen.pdf", ANNOTATIONS)))
    code, payload = _run(root, capsys, "coauthor-set", "1", "C9", "--state", "open")
    assert (code, payload["code"]) == (2, "COMMENT_UNKNOWN")

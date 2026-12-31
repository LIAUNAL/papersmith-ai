"""The interactive guide on GitHub Pages keeps pointing at things that exist.

`docs/guia/index.html` carries its scenes as one JSON block. These tests read
that block, so a renamed screenshot, a phase nobody explains or a private path
left in a caption fails here instead of on the published page.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GUIDE = REPO / "docs" / "guia"
PAGE = GUIDE / "index.html"
STATIC = REPO / "skills" / "_core" / "command_center" / "static"

#: Dashboard tabs that belong to other paper lines, not to applied AI.
OTHER_LINES = {"review", "study"}


def guide_data() -> dict:
    html = PAGE.read_text(encoding="utf-8")
    block = re.search(r'<script type="application/json" id="guia-data">(.*?)</script>', html, re.S)
    assert block, "the page has no guia-data block"
    return json.loads(block.group(1))


def boxes() -> dict:
    text = (GUIDE / "shots.js").read_text(encoding="utf-8")
    return json.loads(text[text.index("{"):].rstrip().rstrip(";"))


class GuidePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = PAGE.read_text(encoding="utf-8")
        cls.data = guide_data()
        cls.boxes = boxes()
        cls.steps = [(c["id"], n, s) for c in cls.data["chapters"] for n, s in enumerate(c["steps"], 1)]

    def test_direct_questions_carry_both_question_marks(self) -> None:
        titles = [text for c in self.data["chapters"] for text in (c["title"], c["sub"])]
        titles += [t["name"] for t in self.data["tabs"]] + [g["ask"] for g in self.data["gates"]]
        titles += re.findall(r"<h[1-3]>([^<]+)</h[1-3]>", self.html)
        opens = re.compile(r"(?:qué|quién(?:es)?|cómo|cuál(?:es)?|cuándo|cuánt[oa]s?|dónde|por qué)\b", re.I)
        bare = [t for t in titles if opens.match(t) or t.count("¿") != t.count("?")]
        self.assertEqual(bare, [])

    def test_every_step_shows_a_screen_and_says_something(self) -> None:
        for chapter, n, step in self.steps:
            with self.subTest(chapter=chapter, step=n):
                self.assertTrue(step["cap"].strip())
                self.assertTrue(step["who"].strip())
                self.assertTrue(("shot" in step) != ("term" in step), "a step is a capture or a terminal")

    def test_captures_and_marks_exist(self) -> None:
        shots = [(f"{c}:{n}", s["shot"], s.get("mark"), s.get("clip")) for c, n, s in self.steps if "shot" in s]
        shots += [(f"tab {t['tab']}", t["shot"], None, None) for t in self.data["tabs"]]
        for where, shot, mark, clip in shots:
            with self.subTest(where=where, shot=shot):
                self.assertTrue((GUIDE / "shots" / f"{shot}.webp").is_file())
                self.assertIn(shot, self.boxes)
                if mark:
                    self.assertIn(mark, self.boxes[shot])
                if clip:
                    self.assertTrue((GUIDE / "shots" / f"{shot}.webm").is_file())

    def test_no_capture_is_published_unused(self) -> None:
        used = {s["shot"] for _, _, s in self.steps if "shot" in s} | {t["shot"] for t in self.data["tabs"]}
        on_disk = {p.stem for p in (GUIDE / "shots").iterdir()}
        self.assertEqual(on_disk - used, set())

    def test_the_eleven_phases_are_walked_in_order(self) -> None:
        phases = [p for c in self.data["chapters"] for p in c.get("phases", [])]
        self.assertEqual(sorted(set(phases)), list(range(1, 12)))
        self.assertEqual(phases, sorted(phases))

    def test_every_dashboard_tab_of_the_applied_ai_line_is_explained(self) -> None:
        index = (STATIC / "index.html").read_text(encoding="utf-8")
        real = set(re.findall(r'class="tab-nav__btn[^"]*" onclick="navigateTab\(\'([a-z]+)\'\)"', index))
        self.assertTrue(real)
        self.assertEqual({t["tab"] for t in self.data["tabs"]}, real - OTHER_LINES)

    def test_slash_commands_exist(self) -> None:
        known = {p.stem for p in (REPO / ".claude" / "commands").glob("*.md")}
        said = set(re.findall(r'(?<![\w/.~<:])/([a-z]+(?:-[a-z]+)*)(?=[\s"`<.,;)])', json.dumps(self.data, ensure_ascii=False)))
        self.assertTrue(said)
        self.assertEqual(said - known, set())

    def test_nothing_private_is_published(self) -> None:
        text = self.html + (GUIDE / "shots.js").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"/(?:home|Users)/[a-z]", text))
        self.assertIsNone(re.search(r"token=[\w-]{8,}", text))
        self.assertEqual(re.findall(r"[\w.+-]+@[\w-]+(?:\.[A-Za-z]{2,})+", text), [])

    def test_github_is_connected_right_after_the_installation(self) -> None:
        order = [c["id"] for c in self.data["chapters"]]
        self.assertEqual(order[order.index("instalar") + 1], "github")
        steps = next(c["steps"] for c in self.data["chapters"] if c["id"] == "github")
        said = json.dumps(steps, ensure_ascii=False)
        for scope in ("repo", "workflow", "read:org", "gist"):
            self.assertIn(f"`{scope}`", said)
        self.assertIn("gh auth login", [s.get("cmd") for s in steps])

    def test_drawn_screens_are_labelled_as_recreations(self) -> None:
        for chapter, n, step in self.steps:
            with self.subTest(chapter=chapter, step=n):
                self.assertEqual(step.get("shot") in {"gh-form", "gh-scopes", "gh-token"}, step.get("drawn", False))
        self.assertIn("step.term || step.drawn ? 'Recreación' : 'Captura real'", self.html)

    def test_no_github_token_is_published(self) -> None:
        for path in [*GUIDE.glob("*.*"), REPO / "docs" / "github-token.md"]:
            if path.suffix in {".html", ".js", ".mjs", ".json", ".md"}:
                self.assertIsNone(re.search(r"(?:gh[a-z]_|github_pat_)\w{8,}", path.read_text(encoding="utf-8")), path.name)

    def test_the_docs_index_and_readme_link_the_guide(self) -> None:
        self.assertIn("guia/index.html", (REPO / "docs" / "README.md").read_text(encoding="utf-8"))
        for name in ("README.md", "docs/README.md", "docs/github-token.md"):
            self.assertIn("https://liaunal.github.io/papersmith-ai/#github-1", (REPO / name).read_text(encoding="utf-8"), name)

    def test_pages_publishes_only_the_guide(self) -> None:
        flow = (REPO / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
        self.assertIn("path: docs/guia", flow)
        self.assertIn("pages: write", flow)


if __name__ == "__main__":
    unittest.main()

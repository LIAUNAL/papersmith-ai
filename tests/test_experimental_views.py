"""The experimental line's own views under another line.

The concept map, the experiments and novelty tabs, the SOTA constellation and
the novelty graph belong to the experimental board (`data-kinds="experimental"`).
A workspace moved to another line (`smith kind set`) keeps their data, so
`/api/status` reports which of them hold data (`experimental_views`) and the
page shows those under any line; a workspace without the data shows none.
"""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from papersmith.core import init as init_module
from skills._core.command_center import lines, server

REPO = Path(__file__).resolve().parents[1]
PAGE = (REPO / "skills/_core/command_center/static/index.html").read_text(encoding="utf-8")
ALL_VIEWS = ["modelo", "experiments", "novelty", "atlas", "novelty-graph"]


def _status(root: Path) -> dict:
    # /api/status starts the AI-archive sync in the background; it would write
    # into the temporary workspace while it is removed.
    with mock.patch.object(server.ai_archive, "sync_in_background", lambda *args, **kwargs: None):
        app = server.create_app(root, history_store=None, enable_terminal=False)
        return TestClient(app).get("/api/status").json()


class ExperimentalViewsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.holder = tempfile.TemporaryDirectory()
        cls.root = Path(cls.holder.name).resolve() / "lab-ws"
        init_module.initialize(cls.root, run_npm=False, run_env=False, allow_dirty_kit=True,
                               kind="lab-simulation")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.holder.cleanup()

    def test_a_new_workspace_of_another_line_has_none(self) -> None:
        self.assertEqual(lines.experimental_views(self.root), [])
        self.assertEqual(_status(self.root)["experimental_views"], [])
        self.assertEqual(_status(self.root)["paper_kind"], "lab-simulation")

    def test_each_view_appears_with_its_data(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / ".papersmith").mkdir()
            (root / "experiments").mkdir()
            (root / "sota-pool").mkdir()
            (root / ".papersmith" / "model_spec.json").write_text("{}", encoding="utf-8")
            (root / "experiments" / "experiments-a-v01.md").write_text("# a", encoding="utf-8")
            (root / ".papersmith" / "novelty_gate.json").write_text("{}", encoding="utf-8")
            (root / "sota-pool" / "atlas.json").write_text("{}", encoding="utf-8")
            (root / ".papersmith" / "novelty_graph.json").write_text("{}", encoding="utf-8")
            self.assertEqual(lines.experimental_views(root), ALL_VIEWS)
            (root / "sota-pool" / "atlas.json").unlink()
            self.assertNotIn("atlas", lines.experimental_views(root))

    def test_a_proposal_alone_opens_the_concept_map(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "proposals").mkdir()
            (root / "proposals" / "research-concept-x-r01.md").write_text("# x", encoding="utf-8")
            self.assertEqual(lines.experimental_views(root), ["modelo"])


class PageTests(unittest.TestCase):
    def test_every_experimental_only_control_names_its_view(self) -> None:
        tags = re.findall(r"<[^>]*data-kinds=\"experimental\"[^>]*>", PAGE)
        self.assertEqual(len(tags), 8)
        for tag in tags:
            with self.subTest(tag=tag[:60]):
                view = re.search(r'data-view="([a-z-]+)"', tag)
                self.assertIsNotNone(view)
                self.assertIn(view.group(1), ALL_VIEWS)

    def test_the_hiding_rules_spare_a_view_with_data(self) -> None:
        self.assertIn('body[data-paper-kind="review"] [data-kinds="experimental"]:not(.view-available)', PAGE)
        self.assertIn('[data-kinds]:not([data-kinds~="${name}"]):not(.view-available)', PAGE)
        self.assertIn("experimental_views", PAGE)


if __name__ == "__main__":
    unittest.main()

"""A documentation-only protocol revision can carry the findings of an earlier one.

A revision that changes no experiment, threshold, test or result (it only records
definitions as the frozen code ran them) used to supersede every discussion recorded
under the version it revised, so the Novelty & Findings panel showed no hypotheses.
The revision now declares, in its ``## Changes`` section, the line
``**Results carried from:** vNN``; a discussion recorded under that version, or any
later one of the same lineage up to the latest, counts as current.
"""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from skills._core.command_center import manuscript_graph, server
from skills._core.results import discussion, novelty_gate
from tests.test_board_current_protocol import PROTOCOL_V23, V12, V23, _Workspace, _write

V24 = "experiments/experiments-pi5rc-v24.md"

CHANGES_CARRYING_V23 = """
## Changes

**What:** v24 records the encoder width as the frozen code ran it; no experiment changes.

**Why:** v23 named the encoder without its width.

**Results carried from:** v23
"""


class _CarriedWorkspace(_Workspace):
    def publish_v24(self, tail: str) -> None:
        _write(self.root / V24, PROTOCOL_V23.replace("# Protocol v23", "# Protocol v24") + tail)


class CarriedFindingsTests(_CarriedWorkspace):
    def setUp(self) -> None:
        super().setUp()
        self.publish_v24(CHANGES_CARRYING_V23)

    def test_the_overview_counts_the_carried_discussion(self) -> None:
        overview = novelty_gate.get_novelty_overview(self.root)
        self.assertEqual(overview["protocol"], {"current": V24, "version": 24})
        self.assertEqual([(d["product"], d["stage"]) for d in overview["discussions"]], [("pi5rc", "full")])
        self.assertEqual([s["protocol"] for s in overview["superseded"]], [V12])
        self.assertEqual({h["stage"] for h in overview["hypotheses"]}, {"full"})
        self.assertEqual(len(overview["hypotheses"]), 6)
        self.assertEqual([l["text"] for l in overview["limitations"]], ["full limitation"])

    def test_the_route_serves_the_carried_hypotheses(self) -> None:
        client = TestClient(server.create_app(self.root, history_store=None))
        body = client.get("/api/novelty/status").json()
        self.assertEqual(len(body["hypotheses"]), 6)
        self.assertEqual([s["protocol"] for s in body["superseded"]], [V12])

    def test_the_findings_and_statuses_follow_the_carried_discussion(self) -> None:
        current = discussion.current_findings(self.root)
        self.assertEqual(current["protocol"], V24)
        self.assertEqual(current["statuses"]["H11"]["status"], "supported")
        self.assertEqual([s["protocol"] for s in current["superseded"]], [V12])
        graph = manuscript_graph.build_graph(self.root)
        found = {n["id"]: n for n in graph["nodes"] if n["type"] == "finding"}
        self.assertEqual(found["finding:H11"]["verdict"], "supported")
        self.assertEqual(found["finding:novelty"]["source"]["path"],
                         "implementations/pi5rc-v18/pi5rc/Results/discussion.json")

    def test_a_type_judged_on_the_carried_version_is_not_stale(self) -> None:
        self.rewrite(self.full, contribution_type={"type": "General", "why": "Run.", "affinity": {}},
                     contribution_type_protocol=V23)
        overview = novelty_gate.get_novelty_overview(self.root)
        self.assertFalse(overview["contribution_type"]["stale"])

    def test_is_current_reads_the_declaration_only_with_the_root(self) -> None:
        self.assertTrue(discussion.is_current(V23, V24, root=self.root))
        self.assertFalse(discussion.is_current(V23, V24))
        self.assertFalse(discussion.is_current(V12, V24, root=self.root))
        self.assertEqual(discussion.carried_from(self.root, V24), 23)


class CarryBoundaryTests(_CarriedWorkspace):
    def test_without_the_declaration_the_older_discussion_stays_superseded(self) -> None:
        self.publish_v24("\n## Changes\n\n**What:** v24 adds nothing.\n")
        overview = novelty_gate.get_novelty_overview(self.root)
        self.assertEqual(overview["discussions"], [])
        self.assertEqual(overview["hypotheses"], [])
        self.assertEqual(sorted(s["protocol"] for s in overview["superseded"]), [V12, V23])

    def test_a_declaration_outside_the_changes_section_is_ignored(self) -> None:
        self.publish_v24("\n**Results carried from:** v23\n\n## Changes\n\n**What:** nothing.\n")
        self.assertIsNone(discussion.carried_from(self.root, V24))
        self.assertFalse(discussion.is_current(V23, V24, root=self.root))

    def test_another_lineage_is_never_carried(self) -> None:
        self.publish_v24(CHANGES_CARRYING_V23)
        other = "experiments/experiments-other-v23.md"
        self.assertFalse(discussion.is_current(other, V24, root=self.root))

    def test_a_declaration_that_is_not_older_than_the_revision_carries_nothing(self) -> None:
        self.publish_v24(CHANGES_CARRYING_V23.replace("from:** v23", "from:** v24"))
        self.assertIsNone(discussion.carried_from(self.root, V24))
        self.assertFalse(discussion.is_current(V23, V24, root=self.root))

    def test_a_full_filename_is_accepted_as_the_carried_version(self) -> None:
        self.publish_v24(CHANGES_CARRYING_V23.replace("from:** v23", f"from:** {V23}"))
        self.assertEqual(discussion.carried_from(self.root, V24), 23)
        overview = novelty_gate.get_novelty_overview(self.root)
        self.assertEqual(len(overview["hypotheses"]), 6)


if __name__ == "__main__":  # pragma: no cover
    import unittest

    unittest.main()

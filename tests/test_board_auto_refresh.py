"""The board refresh rebuilds what an agent used to rebuild by hand.

"Update board", the ``smith ui`` start-up refresh, ``smith ui --refresh-only``
and the GitHub Pages export run the same steps (``board_refresh.py``). Besides
the derived graphs they now:

- draw the latest proposal revision inside the SOTA sky
  (``proposals/<revision>.graph.html``) when that picture is missing or older
  than its inputs, never replacing it with an overlay that fails the check;
- keep ``.papersmith/novelty_graph.json`` on the specification's current ideas
  (``novelty_sync.py``): idea nodes added, updated and pruned, every other node
  an agent wrote kept;
- run the deterministic SOTA citations check and report what is owed.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from skills._core.command_center import board_refresh, novelty_sync
from tests.test_proposal_sky import atlas, overlay

REPO = Path(__file__).resolve().parents[1]
GRAPH = ".papersmith/novelty_graph.json"
SPEC = ".papersmith/model_spec.json"
REVISION = "research-concept-eeg-r{n:02d}"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class _Workspace(unittest.TestCase):
    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name).resolve() / "ws"
        self.root.mkdir()

    def with_scripts(self) -> None:
        """The workspace's own kit: the refresh runs the scripts it holds."""
        (self.root / "skills").symlink_to(REPO / "skills", target_is_directory=True)

    def write_json(self, rel: str, data: dict) -> Path:
        path = self.root / rel
        _write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        return path

    def read_json(self, rel: str) -> dict:
        return json.loads((self.root / rel).read_text(encoding="utf-8"))

    def revision(self, n: int, sky: dict | None) -> Path:
        name = REVISION.format(n=n)
        _write(self.root / "proposals" / f"{name}.md", "# Proposal\n")
        if sky is not None:
            self.write_json(f"proposals/{name}.sky.json", sky)
        return self.root / "proposals" / f"{name}.graph.html"

    def step(self, artifact: str) -> dict:
        results = board_refresh.refresh_artifacts(self.root)
        return next(item for item in results if item["id"] == artifact)


# --------------------------------------------------------------------------
# the proposal inside the SOTA sky
# --------------------------------------------------------------------------
class ProposalSkyTests(_Workspace):
    def setUp(self) -> None:
        super().setUp()
        self.with_scripts()
        self.write_json("sota-pool/atlas.json", atlas())

    def test_the_latest_overlay_is_drawn_in_the_sota_sky(self) -> None:
        older = self.revision(1, overlay())
        latest = self.revision(2, overlay())

        entry = self.step("proposal_sky")

        self.assertEqual(entry["state"], "ok", entry)
        self.assertIn("r02", entry["detail"])
        self.assertTrue(latest.is_file())
        self.assertIn('id="atlas-data"', latest.read_text(encoding="utf-8"))
        self.assertFalse(older.exists())
        merged = self.read_json("sota-pool/atlas.with-proposal.json")
        self.assertEqual([s["id"] for s in merged["systems"]], ["a", "b", "c", "proposal"])

    def test_an_up_to_date_graph_is_not_drawn_again(self) -> None:
        graph = self.revision(1, overlay())
        self.step("proposal_sky")
        stamp = graph.stat().st_mtime_ns

        entry = self.step("proposal_sky")

        self.assertEqual(entry["state"], "ok")
        self.assertIn("up to date", entry["detail"])
        self.assertEqual(graph.stat().st_mtime_ns, stamp)

    def test_a_newer_overlay_draws_the_graph_again(self) -> None:
        graph = self.revision(1, overlay())
        _write(graph, "old picture")
        os.utime(graph, (1, 1))

        entry = self.step("proposal_sky")

        self.assertEqual(entry["state"], "ok", entry)
        self.assertIn('id="atlas-data"', graph.read_text(encoding="utf-8"))

    def test_an_overlay_that_fails_never_replaces_the_graph(self) -> None:
        broken = overlay(links=[{"from": "proposal-novelty", "to_system": "a", "to": "nowhere",
                                 "rel": "extends"}])
        graph = self.revision(1, broken)
        _write(graph, "old picture")
        os.utime(graph, (1, 1))

        entry = self.step("proposal_sky")

        self.assertEqual(entry["state"], "failed")
        self.assertEqual(graph.read_text(encoding="utf-8"), "old picture")
        self.assertFalse((self.root / "sota-pool" / "atlas.with-proposal.json").exists())

    def test_without_a_published_overlay_it_is_skipped(self) -> None:
        self.revision(1, None)
        entry = self.step("proposal_sky")
        self.assertEqual(entry["state"], "skipped")
        self.assertFalse((self.root / "sota-pool" / "atlas.with-proposal.json").exists())


# --------------------------------------------------------------------------
# the novelty graph follows the specification
# --------------------------------------------------------------------------
SPEC_DATA = {
    "title": "Selective ash classification",
    "executive_summary": "A shallow kernel transformer for ash.",
    "novelty": {
        "problem_statement": "Errors among automatically accepted particles.",
        "problem_tree": {
            "central": "Errors among automatically accepted particles.",
            "causes": [{"id": "DC1", "text": "Quadratic attention costs too much on a small device."},
                       {"id": "DC2", "text": "Confidence scores are unreliable."}],
            "effects": [{"id": "EF1", "text": "Throughput drops.", "caused_by": ["DC1"]}],
        },
        "pillars": [{"id": "C1", "name": "Efficient kernel representation", "summary": "Kernel attention."},
                    {"id": "C2", "name": "Selective classification, renamed", "summary": "Abstain."}],
        "hypotheses": [{"id": "H1", "title": "Efficiency at matched depth", "statement": "H1 holds.",
                        "pillars": ["C1"]},
                       {"id": "H4", "title": "Transfer across volcanoes", "statement": "H4 holds.",
                        "pillars": ["C2"]}],
    },
}


def _node(node_id: str, group: str, label: str, desc: str = "", **extra) -> dict:
    return {"id": node_id, "group": group, "label": label, "category": extra.pop("category", ""),
            "desc": desc, **extra}


AGENT_GRAPH = {
    "title": "Novelty graph",
    "nodes": [
        _node("core", "core", "Selective volcanic ash classification", "Curated core."),
        _node("problem", "problem", "Errors among accepted particles", "Curated problem."),
        _node("DC1", "problem", "Attention cost", "Old cause text.", category="Proposed cause"),
        _node("DC2", "problem", "Unreliable confidence", "Confidence scores are unreliable."),
        _node("C1", "novelty", "Efficient kernel representation", "Kernel attention."),
        _node("C2", "novelty", "Selective classification", "Abstain."),
        _node("H1", "novelty", "Efficiency at matched depth", "H1 holds."),
        _node("H3", "novelty", "A dropped hypothesis", "H3 holds."),
        _node("S05", "sota", "Benet et al. 2024", "A SOTA reference the agent placed."),
    ],
    "links": [
        {"source": "problem", "target": "core", "relation": "motivates"},
        {"source": "DC1", "target": "problem", "relation": "causes"},
        {"source": "C1", "target": "core", "relation": "pillar of"},
        {"source": "H3", "target": "C2", "relation": "tests"},
        {"source": "C1", "target": "S05", "relation": "extends"},
    ],
}


class NoveltySourceTests(_Workspace):
    def test_a_graph_is_built_from_the_specification_when_none_exists(self) -> None:
        self.write_json(SPEC, SPEC_DATA)

        entry = self.step("novelty_source")

        self.assertEqual(entry["state"], "ok", entry)
        graph = self.read_json(GRAPH)
        ids = [node["id"] for node in graph["nodes"]]
        self.assertEqual(ids, ["core", "problem", "DC1", "DC2", "EF1", "C1", "C2", "H1", "H4"])
        core = graph["nodes"][0]
        self.assertEqual(core["label"], "Selective ash classification")
        links = {(l["source"], l["target"], l["relation"]) for l in graph["links"]}
        self.assertIn(("DC1", "problem", "causes"), links)
        self.assertIn(("problem", "EF1", "leads to"), links)
        self.assertIn(("C1", "core", "pillar of"), links)
        self.assertIn(("H4", "C2", "tests"), links)

    def test_the_ideas_follow_the_specification_and_the_agent_nodes_stay(self) -> None:
        self.write_json(SPEC, SPEC_DATA)
        self.write_json(GRAPH, AGENT_GRAPH)

        entry = self.step("novelty_source")

        self.assertEqual(entry["state"], "ok", entry)
        report = entry["report"]
        self.assertEqual(report["added"], ["EF1", "H4"])
        self.assertEqual(report["pruned"], ["H3"])
        self.assertEqual(report["changed"], ["DC1", "C2"])
        graph = self.read_json(GRAPH)
        nodes = {node["id"]: node for node in graph["nodes"]}
        self.assertNotIn("H3", nodes)
        self.assertEqual(nodes["core"]["desc"], "Curated core.")
        self.assertEqual(nodes["S05"]["label"], "Benet et al. 2024")
        # A curated cause label stays; its text follows the specification.
        self.assertEqual(nodes["DC1"]["label"], "Attention cost")
        self.assertEqual(nodes["DC1"]["desc"], "Quadratic attention costs too much on a small device.")
        self.assertEqual(nodes["C2"]["label"], "Selective classification, renamed")
        links = {(l["source"], l["target"], l["relation"]) for l in graph["links"]}
        self.assertNotIn(("H3", "C2", "tests"), links)
        self.assertIn(("C1", "S05", "extends"), links)
        self.assertIn(("H4", "C2", "tests"), links)
        self.assertIn(("problem", "EF1", "leads to"), links)

    def test_a_second_refresh_changes_nothing(self) -> None:
        self.write_json(SPEC, SPEC_DATA)
        self.write_json(GRAPH, AGENT_GRAPH)
        self.step("novelty_source")
        stamp = (self.root / GRAPH).stat().st_mtime_ns

        entry = self.step("novelty_source")

        self.assertEqual(entry["state"], "ok")
        self.assertEqual(entry["report"], {"added": [], "pruned": [], "changed": []})
        self.assertEqual((self.root / GRAPH).stat().st_mtime_ns, stamp)

    def test_without_a_specification_nothing_is_written(self) -> None:
        self.write_json(GRAPH, AGENT_GRAPH)
        before = (self.root / GRAPH).read_text(encoding="utf-8")

        entry = self.step("novelty_source")

        self.assertEqual(entry["state"], "skipped")
        self.assertEqual((self.root / GRAPH).read_text(encoding="utf-8"), before)

    def test_the_pure_sync_reports_without_writing(self) -> None:
        graph, report = novelty_sync.sync_graph(None, SPEC_DATA)
        self.assertEqual(report["added"], ["DC1", "DC2", "EF1", "C1", "C2", "H1", "H4"])
        self.assertFalse((self.root / GRAPH).exists())
        self.assertEqual(graph["nodes"][0]["id"], "core")


# --------------------------------------------------------------------------
# the citations check
# --------------------------------------------------------------------------
class CitationsCheckTests(_Workspace):
    def test_owed_citations_need_attention(self) -> None:
        self.write_json(SPEC, SPEC_DATA)

        entry = self.step("citations")

        self.assertEqual(entry["state"], "attention", entry)
        self.assertIn("owe", entry["detail"])
        self.assertFalse((self.root / ".papersmith" / "citations.json").exists())

    def test_attention_is_listed_in_the_summary_without_a_warning(self) -> None:
        artifacts = [{"id": "citations", "state": "attention", "detail": "2 ideas owe citations"}]
        summary = board_refresh.summarize({"fases": [{"id": "Phase 4", "stage_id": "proposal",
                                                      "status": "ACTIVE"}], "gates": []}, artifacts)
        self.assertEqual(summary["attention"], [{"id": "citations", "detail": "2 ideas owe citations"}])
        self.assertEqual(summary["tone"], "info")

    def test_without_ideas_it_is_skipped(self) -> None:
        self.assertEqual(self.step("citations")["state"], "skipped")


class EmptyWorkspaceTests(_Workspace):
    def test_the_new_steps_write_nothing_in_an_empty_workspace(self) -> None:
        results = board_refresh.refresh_artifacts(self.root)
        by_id = {item["id"]: item["state"] for item in results}
        for artifact in ("proposal_sky", "novelty_source", "citations"):
            self.assertEqual(by_id[artifact], "skipped")
        self.assertEqual(list(self.root.iterdir()), [])


@unittest.skipUnless(__import__("shutil").which("node"), "node is not installed")
class BoardMessageTests(unittest.TestCase):
    def message(self, result: dict) -> str:
        from tests.test_command_center_board_refresh import BoardMessageTests as Base

        return Base.message(self, result)["html"]

    def test_the_message_names_the_new_steps_what_needs_attention_and_the_novelty_sync(self) -> None:
        artifacts = [{"id": "proposal_sky", "state": "ok", "detail": "r02 drawn"},
                     {"id": "novelty_source", "state": "ok", "detail": "",
                      "report": {"added": ["H4"], "pruned": ["H3"], "changed": ["C2"]}},
                     {"id": "citations", "state": "attention", "detail": "2 of 5 ideas owe SOTA citations"}]
        summary = board_refresh.summarize({"fases": [], "gates": []}, artifacts)

        html = self.message({"summary": summary, "artifacts": artifacts})

        self.assertIn("propuesta en el cielo SOTA", html)
        self.assertIn("fuente del grafo de novedad", html)
        self.assertIn("Requiere atención: citas SOTA: 2 of 5 ideas owe SOTA citations", html)
        self.assertIn("Grafo de novedad al día con las ideas: 1 añadidas, 1 retiradas, 1 actualizadas", html)
        self.assertIn("Retiradas (ya no están en la revisión vigente): H3", html)


if __name__ == "__main__":
    unittest.main()

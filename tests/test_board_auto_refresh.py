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

    def test_a_central_problem_written_as_an_object_names_the_problem_hub(self) -> None:
        spec = json.loads(json.dumps(SPEC_DATA))
        spec["novelty"]["problem_tree"]["central"] = {"text": "Errors among accepted particles."}
        spec["novelty"]["problem_statement"] = ""
        graph, _ = novelty_sync.sync_graph(None, spec)
        self.assertEqual(graph["nodes"][1]["desc"], "Errors among accepted particles.")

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


# --------------------------------------------------------------------------
# the phase badge comes from the evidence on disk
# --------------------------------------------------------------------------
class PhaseLabelTests(_Workspace):
    def client(self):
        from fastapi.testclient import TestClient

        from skills._core.command_center import server

        (self.root / "sections").mkdir()
        (self.root / "paper").mkdir()
        return TestClient(server.create_app(self.root, allowed_hosts=["testserver"]))

    def test_the_model_carries_the_computed_phase_and_keeps_the_agent_note(self) -> None:
        self.write_json(SPEC, {**SPEC_DATA, "trl": "Phase 4 in progress (an old note)"})
        client = self.client()

        english = client.get("/api/model").json()
        spanish = client.get("/api/model?lang=es").json()

        self.assertRegex(english["phase_label"], r"^Phase 1\b.* · 0 of \d+ phases passed$")
        self.assertRegex(spanish["phase_label"], r"^Fase 1\b.* · 0 de \d+ fases aprobadas$")
        self.assertEqual(english["trl"], "Phase 4 in progress (an old note)")

    def test_the_concept_map_badge_shows_the_computed_phase(self) -> None:
        page = (REPO / "skills/_core/command_center/static/index.html").read_text(encoding="utf-8")
        self.assertIn("data.phase_label || data.trl", page)


# --------------------------------------------------------------------------
# smith ui --refresh-only, and the export refreshes first
# --------------------------------------------------------------------------
class RefreshOnlyTests(_Workspace):
    def workspace(self) -> None:
        _write(self.root / "papersmith.yaml", "name: ws\n")
        self.write_json(SPEC, SPEC_DATA)

    def main(self, *extra: str) -> tuple[int, str, str]:
        import contextlib
        import io

        from skills._core.command_center import server

        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = server.main(["--root", str(self.root), *extra])
        return code, out.getvalue(), err.getvalue()

    def test_refresh_only_regenerates_and_says_where_the_project_stands(self) -> None:
        self.workspace()

        code, out, _ = self.main("--refresh-only")

        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / GRAPH).is_file())
        self.assertIn("novelty_source: ok", out)
        self.assertIn("citations: attention", out)
        self.assertIn("Current phase: Phase 2: Plausibility", out)
        self.assertIn("missing: 2.1 SOTA Article Discovery", out)
        self.assertIn("phases passed", out)

    def test_refresh_only_refuses_a_folder_that_is_not_a_workspace(self) -> None:
        code, _, err = self.main("--refresh-only")
        self.assertEqual(code, 2)
        self.assertIn("not a papersmith workspace", err)
        self.assertEqual(list(self.root.iterdir()), [])

    def export(self, *extra: str) -> list[str]:
        from unittest import mock

        from skills._core.command_center import server, static_export

        self.workspace()
        done = {"workspace": "ws", "out": "site", "routes": 1, "files": 1, "bytes": 1,
                "excluded": [], "missing": []}
        calls: list[str] = []
        real = server.refresh_workspace
        with mock.patch.object(static_export, "export_snapshot",
                               side_effect=lambda *a, **k: calls.append("export") or done), \
                mock.patch.object(server, "refresh_workspace",
                                  side_effect=lambda root: calls.append("refresh") or real(root)):
            code, _, _ = self.main("--export-snapshot", str(self.root.parent / "site"), *extra)
        self.assertEqual(code, 0)
        return calls

    def test_the_snapshot_export_refreshes_the_board_first(self) -> None:
        self.assertEqual(self.export(), ["refresh", "export"])
        self.assertTrue((self.root / GRAPH).is_file())

    def test_no_refresh_exports_what_is_on_disk(self) -> None:
        self.assertEqual(self.export("--no-refresh"), ["export"])
        self.assertFalse((self.root / GRAPH).exists())

    def test_smith_ui_forwards_refresh_only_and_no_refresh_to_the_backend(self) -> None:
        from papersmith.core import ui as ui_command

        argv = ui_command.build_server_argv(self.root, "127.0.0.1", 8123, no_browser=True,
                                            refresh_only=True)
        self.assertIn("--refresh-only", argv)
        plain = ui_command.build_server_argv(self.root, "127.0.0.1", 8123, no_browser=True)
        self.assertNotIn("--refresh-only", plain)

    def test_smith_ui_refresh_only_runs_the_backend_once_and_serves_nothing(self) -> None:
        import argparse
        from unittest import mock

        from papersmith.core import ui as ui_command

        parser = argparse.ArgumentParser()
        ui_command.register(parser.add_subparsers(dest="command"))
        args = parser.parse_args(["ui", str(self.root), "--refresh-only"])
        with mock.patch.object(ui_command, "command_center_entry"), \
                mock.patch.object(ui_command, "workspace_interpreter", return_value="python3"), \
                mock.patch.object(ui_command, "require_runnable_backend", return_value="python3"), \
                mock.patch.object(ui_command, "_run_child", return_value=0) as child:
            self.assertEqual(ui_command.run_cli(args), 0)
        argv = child.call_args.args[0]
        self.assertIn("--refresh-only", argv)
        self.assertNotIn("--export-snapshot", argv)

    def test_publish_pages_forwards_no_refresh(self) -> None:
        import argparse
        from unittest import mock

        from papersmith.core import ui as ui_command

        parser = argparse.ArgumentParser()
        ui_command.register(parser.add_subparsers(dest="command"))
        args = parser.parse_args(["ui", str(self.root), "--publish-pages", "--no-refresh", "--yes"])
        with mock.patch.object(ui_command, "require_runnable_backend", return_value="python3"), \
                mock.patch("papersmith.core.pages.remote_url", return_value="https://github.com/o/r.git"), \
                mock.patch.object(ui_command, "_run_child", return_value=1) as child:
            with self.assertRaises(Exception):
                ui_command.run_publish_pages(args, self.root, "python3")
        self.assertIn("--no-refresh", child.call_args.args[0])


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

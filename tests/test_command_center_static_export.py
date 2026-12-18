"""`smith ui --export-snapshot`: a read-only, static copy of the dashboard.

The snapshot is meant for a public GitHub Pages site, so these tests pin what
it must never carry (AI conversations, team accounts, credential status,
absolute paths) and that exporting writes nothing into the workspace.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
import unittest

from papersmith.errors import UserError
from pathlib import Path

from papersmith.core import init as init_module
from papersmith.core import ui as ui_command
from skills._core.command_center import server, static_export

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "skills/_core/command_center/static"
PAGE = (STATIC / "index.html").read_text(encoding="utf-8")


def _tree_digest(root: Path) -> dict[str, str]:
    digest = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and not path.is_symlink():
            digest[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
        elif path.is_dir():
            digest[str(path.relative_to(root)) + "/"] = "dir"
    return digest


GHP_TOKEN = "ghp_" + "A1b2C3d4E5" * 4
KAGGLE_KEY = "0123456789abcdef0123456789abcdef"
#: Secrets and people a conversation holds; none may reach the public snapshot.
SESSION_TEXT = (
    "/plausibility An idea for the paper, in two sentences. Write to zed.person@example.org with "
    f"token {GHP_TOKEN}, kaggle KGAT_abcdef123456 and key {KAGGLE_KEY}; the request sent "
    "Authorization: Bearer abcdefghijklmnop from /home/zeduser/projects/x. Ada Quintero-Lovelace "
    "drafts, Bruno Cifuentes runs the GPUs and Carla Debian-Ortiz reviews.")
FORBIDDEN_IN_HISTORY = ["zed.person@example.org", GHP_TOKEN, "KGAT_", KAGGLE_KEY, "Bearer abcdefghijklmnop",
                        "zeduser", "Quintero", "Lovelace", "Cifuentes", "Bruno", "Debian-Ortiz", "Carla",
                        "bcifu", "brunok123", "bruno@example.net"]


def _seed_private_data(workspace: Path) -> None:
    """What a real workspace holds and a public snapshot must not."""
    papersmith = workspace / ".papersmith"
    archive = papersmith / "ai-history"
    archive.mkdir(parents=True, exist_ok=True)
    (archive / "session.md").write_text("private conversation", encoding="utf-8")
    (archive / "claude-code-0123abcd-9f8e7d6c.jsonl").write_text(
        json.dumps({"id": "a1", "ts": "2026-01-01T00:00:00Z", "role": "user", "text": SESSION_TEXT}) + "\n"
        + json.dumps({"id": "a2", "ts": "2026-01-01T00:01:00Z", "role": "assistant",
                      "text": "Done, Bruno Cifuentes and Ada Quintero-Lovelace were told."}) + "\n",
        encoding="utf-8")
    (papersmith / "team.json").write_text(json.dumps({"members": [
        {"owner": "bcifu", "displayName": "Bruno Cifuentes", "email": "alice@example.org",
         "kaggle_username": "alice-k",
         "accounts": {"kaggle": {"username": "brunok123", "email": "bruno@example.net"}}}]}),
        encoding="utf-8")
    config = json.loads((papersmith / "config.json").read_text(encoding="utf-8"))
    config["authors"] = ["Ada Quintero-Lovelace"]
    (papersmith / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(workspace)], check=True)
    subprocess.run(["git", "-C", str(workspace), "config", "user.name", "Carla Debian-Ortiz"], check=True)
    subprocess.run(["git", "-C", str(workspace), "config", "user.email", "carla@example.com"], check=True)
    (papersmith / "anotaciones_pdf.json").write_text(json.dumps(
        {"timestamp": "2026-01-01", "annotations": [{"text": "operator note"}], "applied": {}}),
        encoding="utf-8")


class SnapshotExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.holder = tempfile.TemporaryDirectory()
        base = Path(cls.holder.name).resolve()
        cls.workspace = base / "snapshot-ws"
        init_module.initialize(cls.workspace, run_npm=False, run_env=False, allow_dirty_kit=True)
        _seed_private_data(cls.workspace)
        cls.before = _tree_digest(cls.workspace)
        cls.out = base / "site"
        cls.report = static_export.export_snapshot(cls.workspace, cls.out)
        cls.after = _tree_digest(cls.workspace)
        cls.manifest = json.loads((cls.out / "snapshot" / "manifest.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.holder.cleanup()

    def entries(self) -> dict:
        return self.manifest["entries"]

    def test_the_manifest_holds_the_core_routes_in_both_languages(self) -> None:
        for route in ("/api/status", "/api/model", "/api/experiments", "/api/citations",
                      "/api/novelty/status", "/api/atlas/novelty/view", "/api/flow"):
            with self.subTest(route=route):
                self.assertIn(route, self.entries())
                self.assertIn(f"{route}?lang=es", self.entries())
        for key, entry in self.entries().items():
            with self.subTest(key=key):
                self.assertTrue((self.out / entry["file"]).is_file())
                self.assertTrue(entry["file"].startswith("snapshot/"))

    def test_every_line_s_shared_panels_are_answered(self) -> None:
        """The Idea, Paper Type, Revisions and Translations tabs show on every
        line, so the snapshot answers their reads; a refusal the live backend
        gives (no draft evaluated, no translation) is kept as its answer, so
        the panel shows the same reason."""
        for route in ("/api/idea", "/api/paper-type", "/api/revisions", "/api/revisions/plan"):
            with self.subTest(route=route):
                self.assertIn(route, self.entries())
                self.assertEqual(self.entries()[route]["status"], 200)
        for route in ("/api/revisions/draft-evaluation", "/api/translations?lang=es"):
            with self.subTest(route=route):
                self.assertIn(route, self.entries())

    def test_the_final_judge_and_the_findings_are_answered(self) -> None:
        """The PDF tab's final-judge panel and the concept map's findings read
        GET routes on every line, so the snapshot answers both."""
        for route in ("/api/paper/review", "/api/model/findings"):
            with self.subTest(route=route):
                self.assertIn(route, self.entries())
                self.assertNotIn(route, self.report["missing"])

    def test_another_line_s_panels_are_not_asked_for(self) -> None:
        """An experimental workspace has no Study or Review tab: their routes
        answer 409 here, so they are neither stored nor reported missing."""
        for route in ("/api/study", "/api/study/checklist", "/api/review", "/api/review/checklist"):
            with self.subTest(route=route):
                self.assertNotIn(route, self.entries())
                self.assertNotIn(route, self.report["missing"])

    def test_the_spanish_answers_are_localized(self) -> None:
        en = json.loads((self.out / self.entries()["/api/status"]["file"]).read_text(encoding="utf-8"))
        es = json.loads((self.out / self.entries()["/api/status?lang=es"]["file"]).read_text(encoding="utf-8"))
        self.assertEqual(len(en["fases"]), len(es["fases"]))
        self.assertNotEqual(en["fases"], es["fases"])

    def test_the_request_key_drops_cache_busters_and_english(self) -> None:
        key = static_export.request_key
        self.assertEqual(key("/api/pdf", {"v": "doc", "t": "1"}), "/api/pdf")
        self.assertEqual(key("/api/pdf", {"venue": "a b", "lang": "en"}), "/api/pdf?venue=a%20b")
        self.assertEqual(key("/api/artifact", {"file": "sections/x.md"}),
                         "/api/artifact?path=sections%2Fx.md")
        self.assertEqual(key("/api/x", {"lang": "es", "fresh": "1", "b": "2"}), "/api/x?b=2&lang=es")

    def test_no_file_carries_the_workspace_or_home_path(self) -> None:
        needles = [str(self.workspace).encode(), str(Path.home()).encode()]
        for path in self.out.rglob("*"):
            if not path.is_file() or path.suffix in (".pdf", ".png", ".ico"):
                continue
            data = path.read_bytes()
            for needle in needles:
                with self.subTest(file=str(path.relative_to(self.out)), needle=needle):
                    self.assertNotIn(needle, data)

    def test_no_conversation_team_or_credential_data(self) -> None:
        forbidden = [b"private conversation", b"alice@example.org", b"alice-k", b"operator note",
                     b"token_path", b"kaggle_username", b"accounts_store_present"]
        forbidden += [needle.encode("utf-8") for needle in FORBIDDEN_IN_HISTORY]
        for path in [*(self.out / "snapshot").rglob("*"), self.out / "index.html"]:
            if not path.is_file():
                continue
            data = path.read_bytes()
            for needle in forbidden:
                with self.subTest(file=str(path.relative_to(self.out)), needle=needle):
                    self.assertNotIn(needle, data)

    def test_excluded_routes_are_absent(self) -> None:
        for key in self.entries():
            with self.subTest(key=key):
                self.assertFalse(key.startswith(("/api/terminal", "/api/doctor")))
        annotations = json.loads((self.out / self.entries()["/api/pdf/annotations"]["file"]).read_text())
        self.assertEqual(annotations, {"timestamp": None, "annotations": [], "applied": {}})
        self.assertEqual(self.report["excluded"], ["/api/doctor", "/api/terminal/*"])

    def test_the_ai_history_and_its_sessions_are_exported_by_default(self) -> None:
        self.assertIn("/api/ai-history", self.entries())
        self.assertIn("/api/ai-history?lang=es", self.entries())
        self.assertTrue(self.manifest["ai_history"])
        sessions = [key for key in self.entries() if key.startswith("/api/ai-history/session?")]
        self.assertIn("/api/ai-history/session?ref=claude-code%3A9f8e7d6c", sessions)
        turns = json.loads((self.out / self.entries()["/api/ai-history/session?ref=claude-code%3A9f8e7d6c"]
                            ["file"]).read_text(encoding="utf-8"))["turns"]
        text = " ".join(turn["text"] for turn in turns)
        for needle in FORBIDDEN_IN_HISTORY:
            with self.subTest(needle=needle):
                self.assertNotIn(needle.lower(), text.lower())
        for placeholder in ("[email]", "[secret]", "[author-", "[member-1]", "[user]", "~/projects/x"):
            with self.subTest(placeholder=placeholder):
                self.assertIn(placeholder, text)

    def test_without_ai_history_its_routes_are_left_out(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            report = static_export.export_snapshot(self.workspace, Path(raw) / "site", languages=("en",),
                                                   ai_history=False)
            manifest = json.loads((Path(raw) / "site" / "snapshot" / "manifest.json").read_text())
        self.assertFalse(manifest["ai_history"])
        self.assertEqual([key for key in manifest["entries"] if key.startswith("/api/ai-history")], [])
        self.assertIn("/api/ai-history", report["excluded"])
        self.assertIn("/api/ai-history/session", report["excluded"])

    def test_artifacts_come_only_from_the_allow_list(self) -> None:
        artifacts = [key for key in self.entries() if key.startswith("/api/artifact")]
        self.assertTrue(artifacts, "the status artifacts and section files are exported")
        for key in artifacts:
            with self.subTest(key=key):
                self.assertNotIn("%2F.", key)
                self.assertFalse(key.split("path=", 1)[1].startswith("."))

    def test_the_workspace_is_byte_identical_after_the_export(self) -> None:
        self.assertEqual(self.before, self.after)

    def test_the_archive_sync_is_restored_after_the_export(self) -> None:
        self.assertEqual(server.ai_archive.sync_in_background.__name__, "sync_in_background")

    def test_the_page_loads_the_shim_after_i18n_and_carries_the_manifest(self) -> None:
        page = (self.out / "index.html").read_text(encoding="utf-8")
        order = re.findall(r'<script src="\./([^"?]+)', page)
        self.assertEqual(order.index("snapshot.js"), order.index("i18n.js") + 1)
        self.assertIn("window.PAPERSMITH_SNAPSHOT_MANIFEST", page)
        self.assertIn("window.PAPERSMITH_STATIC", page)
        self.assertLess(page.index("window.PAPERSMITH_SNAPSHOT_MANIFEST"), page.index('src="./snapshot.js'))
        self.assertNotIn('<script src="./cli-console.js', page)
        self.assertNotIn('<script src="./vendor/xterm.js', page)
        # The flow iframe in the markup points at its snapshot file.
        self.assertRegex(page, r'<iframe id="flowIframe"[^>]*src="snapshot/en/api/flow\.html"')
        markup = re.sub(r"<script\b.*?</script>", "", page, flags=re.S)
        self.assertNotRegex(markup, r'\s(?:src|href)="/api/')
        self.assertTrue((self.out / ".nojekyll").is_file())
        self.assertTrue((self.out / "snapshot.js").is_file())
        self.assertTrue((self.out / "vendor" / "pdf.min.js").is_file())

    def test_the_report_counts_what_was_written(self) -> None:
        self.assertEqual(self.report["routes"], len(self.entries()))
        self.assertGreater(self.report["files"], 0)
        self.assertGreater(self.report["bytes"], 0)

    def test_a_non_workspace_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            with self.assertRaises(static_export.SnapshotError) as caught:
                static_export.export_snapshot(Path(raw), Path(raw) / "out")
            self.assertIn("papersmith.yaml", str(caught.exception))
            self.assertFalse((Path(raw) / "out").exists())

    def test_a_failed_export_keeps_the_previous_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            out = Path(raw) / "site"
            static_export.export_snapshot(self.workspace, out, languages=("en",), ai_history=False)
            before = (out / "snapshot" / "manifest.json").read_bytes()
            original = static_export._export_into

            def broken(*args, **kwargs):
                raise RuntimeError("export interrupted")

            static_export._export_into = broken
            self.addCleanup(setattr, static_export, "_export_into", original)
            with self.assertRaises(RuntimeError):
                static_export.export_snapshot(self.workspace, out, languages=("en",))
            self.assertEqual((out / "snapshot" / "manifest.json").read_bytes(), before)
            self.assertEqual(sorted(p.name for p in Path(raw).iterdir()), ["site"])

    def test_a_non_empty_destination_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            out = Path(raw)
            (out / "keep.txt").write_text("mine", encoding="utf-8")
            with self.assertRaises(static_export.SnapshotError):
                static_export.export_snapshot(self.workspace, out)
            self.assertEqual((out / "keep.txt").read_text(encoding="utf-8"), "mine")


class LinePanelsExportTests(unittest.TestCase):
    """A study line's Study tab and the review line's Review tab are answered."""

    def _export(self, kind: str) -> tuple[dict, dict]:
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw).resolve()
            workspace = base / f"{kind}-ws"
            init_module.initialize(workspace, run_npm=False, run_env=False, allow_dirty_kit=True, kind=kind)
            report = static_export.export_snapshot(workspace, base / "site", languages=("en",))
            manifest = json.loads((base / "site" / "snapshot" / "manifest.json").read_text(encoding="utf-8"))
        return manifest["entries"], report

    def test_a_study_line_exports_its_study_tab(self) -> None:
        entries, report = self._export("lab-simulation")
        for route in ("/api/study", "/api/study/checklist", "/api/idea", "/api/paper-type"):
            with self.subTest(route=route):
                self.assertIn(route, entries)
                self.assertEqual(entries[route]["status"], 200)
        self.assertNotIn("/api/review", entries)
        self.assertNotIn("/api/review", report["missing"])

    def test_the_review_line_exports_its_review_tab(self) -> None:
        entries, report = self._export("review")
        for route in ("/api/review", "/api/review/checklist"):
            with self.subTest(route=route):
                self.assertIn(route, entries)
                self.assertEqual(entries[route]["status"], 200)
        self.assertNotIn("/api/study", entries)
        self.assertNotIn("/api/study", report["missing"])


class ExperimentScrubTests(unittest.TestCase):
    def test_team_accounts_and_credentials_are_dropped(self) -> None:
        view = {
            "products": [{"name": "p", "remote_workers": [{"worker": "alice"}],
                          "placement_plan": {"accounts": ["kaggle:alice"]},
                          "runs": {"latest": [{"worker": "alice", "submission_id": "alice/x", "state": "ok"}]},
                          "figures": [{"path": "implementations/p/fig.png"}]}],
            "remote_accounts": {"accounts_store_present": True},
            "remote_mcp": {"token_path": "/home/u/.kaggle/access_token"},
            "remote_colab": {"environment": {"user": "u"}},
            "remote_services": {"team": {"members": [{"email": "a@b.c"}]}},
            "local_environment": {"workspace": {"path": ".micromamba"}},
            "run_options": {"plan_picks": {"full": {"accounts": ["kaggle:alice"]}}},
            "flow": {"poc": 1},
        }
        scrubbed = static_export.scrub_experiments(view)
        text = json.dumps(scrubbed)
        for needle in ("alice", "token_path", "a@b.c", "remote_", "local_environment", "run_options"):
            self.assertNotIn(needle, text)
        self.assertEqual(scrubbed["flow"], {"poc": 1})
        self.assertEqual(scrubbed["products"][0]["figures"], [{"path": "implementations/p/fig.png"}])
        self.assertEqual(scrubbed["products"][0]["runs"]["latest"][0]["state"], "ok")


class PathScrubTests(unittest.TestCase):
    def test_this_and_other_machines_home_paths_are_scrubbed(self) -> None:
        root = Path("/srv/work/paper")
        text = (b'{"a": "/srv/work/paper/sections/x.md", "b": "/Users/teammate/Documents/data", '
                b'"c": "/home/other/.cache/x", "d": "https://example.org/home/page"}')
        scrubbed = static_export._scrub_text(text, static_export._path_replacements(root))
        self.assertEqual(scrubbed, b'{"a": "./sections/x.md", "b": "~/Documents/data", '
                                   b'"c": "~/.cache/x", "d": "https://example.org/home/page"}')

    def test_a_name_followed_by_an_affiliation_mark_is_masked(self) -> None:
        identities = (("Ada Quintero-Lovelace", "[author-1]"), ("Lovelace", "[author-1]"))
        self.assertEqual(static_export._clean("Ada Quintero-Lovelace\u00b3 and Lovelace\u00b9,", [], identities),
                         "[author-1]\u00b3 and [author-1]\u00b9,")

    def test_a_page_with_scripts_keeps_its_code(self) -> None:
        page = b"<script>const token = readToken(); const user = 1;</script><p>a@b.org</p>"
        scrubbed = static_export._scrub_text(page, [], (), code=True)
        self.assertEqual(scrubbed, b"<script>const token = readToken(); const user = 1;</script><p>[email]</p>")
        self.assertIn(b"[secret]", static_export._scrub_text(b"https://h/x?token=abc123", []))

    def test_an_asta_resolved_abstract_never_reaches_the_public_snapshot(self) -> None:
        """Ai2's license does not let a public page redistribute Asta's corpus
        text: the record stays, its abstract is withheld."""
        document = {"candidates": [
            {"identifier": "10.1/a", "resolver": "asta", "title": "T", "abstract": "Corpus words."},
            {"identifier": "10.1/b", "resolver": "openalex", "title": "U", "abstract": "Open words."},
            {"identifier": "10.1/c", "resolver": "asta", "title": "V", "abstract": None}]}
        scrubbed = static_export._scrub_json(document, [], ())
        first, second, third = scrubbed["candidates"]
        self.assertEqual((first["title"], first["abstract"]), ("T", static_export.WITHHELD_ABSTRACT))
        self.assertEqual(second["abstract"], "Open words.")
        self.assertIsNone(third["abstract"])
        self.assertNotIn("Corpus words.", json.dumps(scrubbed))

    def test_guidance_and_dot_folders_are_never_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            for rel in ("guidance/reference-papers/p.md", ".papersmith/team.json", "sections/a.md",
                        "experiments/worker-inbox/log.txt"):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text("x", encoding="utf-8")
            allowed = [rel for rel in ("guidance/reference-papers/p.md", ".papersmith/team.json",
                                       "sections/a.md", "experiments/worker-inbox/log.txt",
                                       "../etc/passwd")
                       if static_export._allowed_artifact(root, rel)]
        self.assertEqual(allowed, ["sections/a.md"])


class ShippedPageTests(unittest.TestCase):
    def test_the_shipped_page_loads_the_inert_shim_right_after_i18n(self) -> None:
        order = re.findall(r'<script src="\./([^"?]+)', PAGE[:PAGE.index("</head>")])
        self.assertEqual(order.index("snapshot.js"), order.index("i18n.js") + 1)
        shim = (STATIC / "snapshot.js").read_text(encoding="utf-8")
        # Without the export's manifest the shim returns before touching anything.
        head = shim[:shim.index("window.fetch =")]
        self.assertRegex(head, r"if \(!manifest[^\n]*\) return;")

    def test_pdf_url_and_the_graph_check_use_the_hooks_only_when_present(self) -> None:
        self.assertIn("window.psRewrite ? window.psRewrite(", PAGE)
        explorer = (STATIC / "paper-explorer-panel.js").read_text(encoding="utf-8")
        self.assertIn("window.psApiPath ? window.psApiPath(", explorer)


class CliTests(unittest.TestCase):
    def test_publish_pages_refuses_an_export_flag_beside_it(self) -> None:
        args = argparse.Namespace(publish_pages=True, export_snapshot="/tmp/x", export_static=None)
        with self.assertRaises(UserError):
            ui_command._refuse_conflicting_publish(args)

    def test_the_server_flag_runs_the_exporter(self) -> None:
        parser = server.build_parser()
        args = parser.parse_args(["--export-snapshot", "/tmp/x", "--snapshot-lang", "en"])
        self.assertEqual(args.export_snapshot, "/tmp/x")
        self.assertEqual(args.snapshot_lang, "en")
        self.assertTrue(args.ai_history)
        self.assertFalse(parser.parse_args(["--export-snapshot", "/tmp/x", "--no-ai-history"]).ai_history)

    def test_smith_ui_forwards_the_snapshot_flags_to_the_workspace_backend(self) -> None:
        argv = ui_command.build_server_argv(Path("/w"), "127.0.0.1", 8080, no_browser=True,
                                            export_snapshot="/tmp/site", snapshot_lang="en,es")
        self.assertIn("--export-snapshot", argv)
        self.assertNotIn("--no-ai-history", argv)
        off = ui_command.build_server_argv(Path("/w"), "127.0.0.1", 8080, no_browser=True,
                                           export_snapshot="/tmp/site", snapshot_ai_history=False)
        self.assertIn("--no-ai-history", off)
        self.assertEqual(argv[argv.index("--export-snapshot") + 1], "/tmp/site")
        self.assertEqual(argv[argv.index("--snapshot-lang") + 1], "en,es")

    def test_smith_ui_spawns_the_backend_for_a_snapshot(self) -> None:
        captured: list[list[str]] = []
        original = ui_command._run_child
        ui_command._run_child = lambda argv, workspace: captured.append(argv) or 0
        self.addCleanup(setattr, ui_command, "_run_child", original)
        backend = ui_command.require_runnable_backend
        ui_command.require_runnable_backend = lambda workspace, interpreter: interpreter
        self.addCleanup(setattr, ui_command, "require_runnable_backend", backend)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            entry = root / ui_command.COMMAND_CENTER_ENTRY
            entry.parent.mkdir(parents=True)
            entry.write_text("", encoding="utf-8")
            args = argparse.Namespace(directory=str(root), host="127.0.0.1", port=8080,
                                      no_browser=False, export_static=None,
                                      export_snapshot=str(root / "site"), snapshot_lang="en",
                                      ai_history=False)
            self.assertEqual(ui_command.run_cli(args), 0)
        self.assertIn("--export-snapshot", captured[0])
        self.assertIn("--no-ai-history", captured[0])
        self.assertNotIn("--export-static", captured[0])

    def test_smith_ui_takes_the_ai_history_flag(self) -> None:
        import argparse as _argparse

        parser = _argparse.ArgumentParser()
        ui_command.register(parser.add_subparsers())
        self.assertIsNone(parser.parse_args(["ui"]).ai_history)
        self.assertFalse(parser.parse_args(["ui", "--no-ai-history"]).ai_history)
        self.assertTrue(parser.parse_args(["ui", "--ai-history"]).ai_history)

    def test_the_server_refuses_a_non_workspace_with_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            code = server.main(["--root", raw, "--export-snapshot", os.path.join(raw, "out")])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()

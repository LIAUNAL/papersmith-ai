"""The paper against the approved plan: `skills/_core/results/plan_check.py`, the
rounds of `paper_cli.py review` that must carry the comparison, the operator's
decisions (`review --decide`), `verify`'s `plan-comparison` and the dashboard."""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from skills._core.command_center import server
from skills._core.results import plan_check
from tests.test_command_center_paper_review import ROUND, render_panel
from tests.test_paper_review_record import CLI, FORGE_ROOT, first_round, second_round

SPEC = {
    "novelty": {
        "problem_tree": {"central": {"text": "Forecasts of the rates contradict each other."},
                         "causes": [{"id": "c1", "text": "Each rate is forecast apart."}],
                         "effects": [{"id": "e1", "text": "Planners cannot use them."}]},
        "pillars": [{"id": "p1", "name": "Coherence", "summary": "One rate is derived from two."}],
        "hypotheses": [{"id": "h1", "title": "Coherent and as accurate", "statement": "The error does not grow."}],
    },
    "conceptual_map": {"layers": [{"name": "Data", "description": "Series and reports.",
                                   "nodes": [{"name": "Reports", "desc": "official texts"}]}]},
}
PROPOSAL = """# Concept

## Economic theory

**Users.** Who decides with the forecast.

```text
## not a heading
```

## Changes

- nothing
"""
PROTOCOL = """# Protocol

## Experiments

### [exp:E1] Accuracy

**Data.** Ten series.
"""
MAIN = r"""\section{Introduction}
Forecasts of the \emph{three rates} contradict each other in most cities~\cite{a2020}. % a comment
The error does not grow when one rate is derived from two.
"""
QUOTE = "Forecasts of the three rates contradict each other"
IDS = ["problem:central", "cause:c1", "effect:e1", "pillar:p1", "hypothesis:h1", "layer:1", "section:economic-theory",
       "experiment:e1"]


def answers(**changes) -> list[dict]:
    out = [{"id": i, "paper": "kept", "experiments": "tested", "quotes": [QUOTE]} for i in IDS]
    for item in out:
        item.update(changes.get(item["id"].split(":")[0], {}))
    return out


class Workspace(unittest.TestCase):
    def setUp(self) -> None:
        self.root = FORGE_ROOT / ".scratch" / f".plan-check-{os.getpid()}-{uuid.uuid4().hex[:8]}"
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        for folder in ("paper", ".papersmith", "proposals", "experiments"):
            (self.root / folder).mkdir(parents=True)
        self.spec(SPEC)
        self.write("proposals/research-concept-x-r01.md", "# Old\n\n## Dropped section\n")
        self.write("proposals/research-concept-x-r02.md", PROPOSAL)
        self.write("experiments/experiments-x-v01.md", PROTOCOL)
        self.write("paper/main.tex", MAIN)

    def write(self, name: str, text: str) -> None:
        (self.root / name).write_text(text, encoding="utf-8")

    def spec(self, value: dict) -> None:
        self.write(".papersmith/model_spec.json", json.dumps(value))

    def cli(self, *args: str) -> tuple[int, dict]:
        proc = subprocess.run([sys.executable, str(CLI), "review", "--paper", str(self.root / "paper"), *args],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.stderr, "")
        return proc.returncode, json.loads(proc.stdout)

    def record(self, data: dict) -> tuple[int, dict]:
        self.write("round.json", json.dumps(data))
        return self.cli("--input", str(self.root / "round.json"))

    def decide(self, *items: str, decision: str = "accept", words: str = "leave it out") -> tuple[int, dict]:
        return self.cli("--decide", *items, "--decision", decision, "--by", "Operator", "--words", words)

    def rounds(self) -> list[dict]:
        path = self.root / ".papersmith" / "paper_review.json"
        return json.loads(path.read_text(encoding="utf-8"))["rounds"] if path.is_file() else []


class PlanItemsTests(Workspace):
    def test_every_piece_of_the_latest_plan_is_an_item(self) -> None:
        found = plan_check.plan(self.root)
        self.assertEqual([i["id"] for i in found["items"]], IDS)
        self.assertEqual(found["sources"]["proposal"], "proposals/research-concept-x-r02.md")
        by_id = {i["id"]: i for i in found["items"]}
        self.assertEqual(by_id["section:economic-theory"]["covers"], ["Users"])
        self.assertEqual(by_id["layer:1"]["covers"], ["Reports: official texts"])
        json.dumps(found)
        for item in found["items"]:
            self.assertEqual(set(item), {"id", "kind", "text", "source", "covers", "digest"})

    def test_the_digest_of_a_section_follows_its_text(self) -> None:
        before = {i["id"]: i["digest"] for i in plan_check.plan(self.root)["items"]}
        self.write("proposals/research-concept-x-r03.md", PROPOSAL.replace("Who decides", "Which office decides"))
        after = {i["id"]: i["digest"] for i in plan_check.plan(self.root)["items"]}
        self.assertEqual([k for k in after if after[k] != before[k]], ["section:economic-theory"])

    def test_a_workspace_without_a_plan_has_no_items(self) -> None:
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(plan_check.plan(Path(empty)), {"sources": {}, "items": []})
            self.assertEqual(plan_check.state(Path(empty))["state"], "no-plan")

    def test_every_state_has_a_sentence(self) -> None:
        base = {"items": 3, "changed": ["a"], "undecided": ["b"], "restore": ["c"], "accepted": []}
        for state in ("no-plan", "not-compared", "stale", "undecided", "restore", "closed", "unreadable"):
            self.assertTrue(plan_check.sentence({**base, "state": state}))


class RecordTests(Workspace):
    def refused(self, data: dict, code: str, *words: str) -> None:
        before = self.rounds()
        status, out = self.record(data)
        self.assertNotEqual(status, 0)
        self.assertEqual(out["code"], code)
        for word in words:
            self.assertIn(word, json.dumps(out))
        self.assertEqual(self.rounds(), before)

    def test_plan_lists_the_items_and_the_state(self) -> None:
        status, out = self.cli("--plan")
        self.assertEqual(status, 0)
        self.assertEqual([i["id"] for i in out["items"]], IDS)
        self.assertEqual(out["comparison"]["state"], "not-compared")

    def test_a_round_without_the_comparison_is_refused(self) -> None:
        self.refused(first_round(), "PLAN_COMPARISON_MISSING", "8 items")

    def test_an_incomplete_or_unfounded_comparison_is_refused(self) -> None:
        cases = {
            "unanswered items: experiment:e1": answers()[:-1],
            "names no item": answers() + [{"id": "pillar:p9"}],
            "answered twice": answers() + answers()[:1],
            "does not hold": answers(pillar={"quotes": ["words that nobody wrote in this paper"]}),
            "at least 5 words": answers(pillar={"quotes": ["three rates"]}),
            "needs a quote": answers(pillar={"quotes": []}),
            "it is not kept": answers(pillar={"absent": ["the derivation"]}),
            "partly needs what is absent": answers(pillar={"paper": "partly", "note": "half"}),
            "a note must give the reason": answers(pillar={"paper": "missing", "quotes": []}),
            "never internal": answers(pillar={"paper": "internal", "note": "bookkeeping"}),
            "cannot be `not needed`": answers(hypothesis={"experiments": "not needed"}),
            "paper must be one of": answers(pillar={"paper": "fine"}),
        }
        for words, plan in cases.items():
            with self.subTest(words):
                self.refused(first_round(plan=plan), "PLAN_COMPARISON_INVALID", words)

    def test_a_full_comparison_without_gaps_is_closed(self) -> None:
        status, out = self.record(first_round(plan=answers()))
        self.assertEqual((status, out["plan"]["state"], out["operator_decisions"]), (0, "closed", []))
        self.assertEqual([i["id"] for i in self.rounds()[0]["plan"]["items"]], IDS)

    def test_a_gap_waits_for_the_operator_and_blocks_the_next_round(self) -> None:
        gap = answers(section={"paper": "missing", "quotes": [], "absent": ["users"], "note": "never written"})
        status, out = self.record(first_round(plan=gap))
        self.assertEqual((status, out["plan"]["state"]), (0, "undecided"))
        self.assertEqual([i["id"] for i in out["operator_decisions"]], ["section:economic-theory"])
        self.refused(second_round(plan=answers()), "PLAN_DECISIONS_OWED", "section:economic-theory")
        status, out = self.decide("section:economic-theory", words="no entra en este artículo")
        self.assertEqual((status, out["comparison"]["state"]), (0, "closed"))
        kept = self.rounds()[0]["plan"]["items"][6]["decision"]
        self.assertEqual((kept["decision"], kept["by"], kept["words"]), ("accept", "Operator", "no entra en este artículo"))
        self.assertEqual(self.record(second_round(plan=gap))[1]["plan"]["state"], "closed")

    def test_an_acceptance_never_covers_a_larger_gap(self) -> None:
        self.record(first_round(plan=answers(pillar={"paper": "partly", "absent": ["one"], "note": "x"})))
        self.decide("pillar:p1")
        larger = answers(pillar={"paper": "partly", "absent": ["one", "two"], "note": "x"})
        self.assertEqual(self.record(second_round(plan=larger))[1]["plan"]["undecided"], ["pillar:p1"])

    def test_what_must_go_back_stays_open_until_no_gap_is_left(self) -> None:
        gap = answers(hypothesis={"experiments": "not tested", "note": "no run"})
        self.record(first_round(plan=gap))
        self.assertEqual(self.decide("hypothesis:h1", decision="restore")[1]["comparison"]["state"], "restore")
        self.assertEqual(self.record(second_round(plan=gap))[1]["plan"]["state"], "restore")
        third = second_round(plan=answers(), items=[{"rank": 1, "verdict": "resolved", "evidence": "quoted"}])
        self.assertEqual(self.record(third)[1]["plan"]["state"], "closed")

    def test_a_decision_needs_a_gap_an_operator_and_their_words(self) -> None:
        self.record(first_round(plan=answers(pillar={"paper": "changed", "note": "other"})))
        for args in (("--decide", "pillar:p1"), ("--decide", "problem:central", "--decision", "accept", "--by", "O", "--words", "w"),
                     ("--decide", "pillar:p1", "--decision", "accept", "--by", "O", "--words", " ")):
            with self.subTest(args):
                status, out = self.cli(*args)
                self.assertNotEqual(status, 0)
                self.assertEqual(out["code"], "PLAN_DECISION_INVALID")
        self.assertIsNone(self.rounds()[0]["plan"]["items"][3]["decision"])

    def test_a_plan_that_changes_makes_the_comparison_stale(self) -> None:
        self.record(first_round(plan=answers()))
        changed = copy.deepcopy(SPEC)
        changed["novelty"]["hypotheses"][0]["statement"] = "The error falls."
        self.spec(changed)
        found = plan_check.state(self.root)
        self.assertEqual((found["state"], found["changed"]), ("stale", ["hypothesis:h1"]))

    def test_an_unreadable_plan_is_refused_and_reported(self) -> None:
        self.write(".papersmith/model_spec.json", "{")
        self.refused(first_round(), "PLAN_UNREADABLE", "model_spec.json")
        self.assertEqual(plan_check.state(self.root)["state"], "unreadable")

    def test_verify_fails_while_a_gap_is_open(self) -> None:
        sys.path.insert(0, str(CLI.parent))
        self.addCleanup(sys.path.remove, str(CLI.parent))
        import paper_verify

        report = {"clean": True}
        def verdict() -> tuple:
            out = paper_verify.attach_plan(report, plan_check.state(self.root), plan_check.sentence)
            return out["plan"][0]["check"], out["plan"][0]["verdict"], out["clean"]
        self.assertEqual(verdict(), ("plan-comparison", "unmeasured", True))
        self.record(first_round(plan=answers(pillar={"paper": "missing", "quotes": [], "note": "lost"})))
        self.assertEqual(verdict(), ("plan-comparison", "fail", False))
        self.decide("pillar:p1")
        self.assertEqual(verdict(), ("plan-comparison", "pass", True))
        self.assertIs(paper_verify.attach_plan(report, {"state": "no-plan"}, plan_check.sentence), report)


class DashboardTests(Workspace):
    def paper_phase(self) -> dict:
        phases = TestClient(server.create_app(self.root)).get("/api/status").json()["fases"]
        return next(p for p in phases if any(s["id"] == "10.5" for s in p.get("subfases", [])))

    def test_the_paper_phase_passes_only_when_the_plan_is_closed(self) -> None:
        (self.root / "paper" / "main.pdf").write_bytes(b"%PDF-1.4\n%%EOF\n")
        self.assertEqual(self.paper_phase()["status"], "ACTIVE")
        self.record(first_round(plan=answers()))
        phase = self.paper_phase()
        self.assertEqual(phase["status"], "PASS")
        self.assertEqual(phase["subfases"][-1]["status"], "PASS")

    def test_the_review_endpoint_answers_the_state(self) -> None:
        self.record(first_round(plan=answers()))
        out = TestClient(server.create_app(self.root)).get("/api/paper/review").json()
        self.assertEqual(out["plan"]["state"], "closed")


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class PanelTests(unittest.TestCase):
    ITEM = {"id": "pillar:p1", "kind": "pillar", "text": "<b>Coherence</b>", "paper": "partly", "experiments": "not tested",
            "quotes": ["q"], "absent": ["the derivation"], "note": "half", "gap": True, "decision": None}

    def panel(self, item: dict, **state) -> str:
        found = {"state": "undecided", "items": 1, "gaps": 1, "undecided": ["pillar:p1"], "changed": [], **state}
        return render_panel({"status": "ok", "rounds": [{**ROUND, "plan": {"items": [item]}}], "plan": found}, clicks=1)["html"]

    def test_a_gap_is_shown_with_its_button(self) -> None:
        html = self.panel(self.ITEM)
        for text in ("launchPlanDecisions", "the derivation", "&lt;b&gt;Coherence", "review.plan.owed", "review.plan.answer.not_tested"):
            self.assertIn(text, html)
        self.assertNotIn("<b>Coherence", html)

    def test_a_decided_gap_shows_the_operators_words(self) -> None:
        decided = {**self.ITEM, "decision": {"decision": "accept", "by": "Operator", "words": "leave it", "date": "2026-01-01"}}
        html = self.panel(decided, state="closed", undecided=[])
        self.assertIn("leave it", html)
        self.assertNotIn("launchPlanDecisions", html)

    def test_without_a_plan_nothing_is_added(self) -> None:
        self.assertNotIn("review-plan", render_panel({"status": "ok", "rounds": [ROUND], "plan": {"state": "no-plan"}})["html"])

    def test_the_judge_is_asked_for_the_comparison(self) -> None:
        text = render_panel({"status": "ok", "rounds": [ROUND]}, clicks=1)["calls"][0][0]
        self.assertIn("review --plan", text)
        self.assertIn("never decide for me", text)

    def test_both_catalogues_carry_the_same_plan_keys(self) -> None:
        import re
        static = Path(server.__file__).parent / "static" / "i18n"
        keys = [set(re.findall(r'"(review\.plan\.[^"]+)":', (static / f).read_text(encoding="utf-8"))) for f in ("en.js", "es.js")]
        self.assertEqual(keys[0], keys[1])
        for value in (*plan_check.PAPER, *plan_check.EXPERIMENTS):
            self.assertIn(f"review.plan.answer.{value.replace(' ', '_')}", keys[0])


if __name__ == "__main__":
    unittest.main()

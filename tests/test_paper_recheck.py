"""`recheck`: the blocks a whole-paper revision left unjudged, and their judgment over the text on disk."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_paper_write_loop import (  # noqa: E402
    BLOCK, BULLETS, CLEAN, CLEAR_ALL, CLI, FIRES, FORGE_ROOT, PROSE, QUALIFIED, SENTENCE, _Paper)

import paper_block  # noqa: E402
import paper_recheck  # noqa: E402

TARGET = ("--section", "back-matter", "--block", BLOCK)


class RecheckTests(_Paper):
    def _run(self, verb: str, *argv: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(CLI), verb, "--paper", str(self.paper), "--sections",
                               str(self.sections), *argv], capture_output=True, text=True, cwd=FORGE_ROOT, timeout=120)

    def recheck(self, *argv: str) -> tuple[int, dict, bool]:
        before = (self.paper / "main.tex").read_bytes()
        proc = self._run("recheck", *argv)
        return proc.returncode, json.loads(proc.stdout.strip().splitlines()[-1]), before == (self.paper / "main.tex").read_bytes()

    def state(self) -> tuple:
        payload = self.recheck()[1]
        return payload["owed"], [(b["block"], b["state"], b.get("changed")) for b in payload["blocks"]]

    def substitute(self, text: str) -> None:
        paper_block.substitute(self.paper, QUALIFIED, new_body=text.encode())

    def test_an_open_empty_block_is_not_owed_and_cannot_be_judged(self) -> None:
        self.assertEqual(self.state(), ([], []))
        self.assertEqual(self.recheck(*TARGET)[1]["code"], "RECHECK_BLOCK_EMPTY")

    def test_a_block_written_by_write_is_judged_until_its_text_or_contract_changes(self) -> None:
        self.assertEqual(self.run_write(CLEAN, CLEAR_ALL)[1]["status"], "written")
        self.assertEqual(self.state(), ([], [(QUALIFIED, "judged", None)]))
        written = paper_recheck.block_text(self.paper, QUALIFIED)[0]
        self.substitute("The authors declare no competing interest.\n")
        self.assertEqual(self.state(), ([QUALIFIED], [(QUALIFIED, "stale", ["text"])]))
        self.substitute(written)
        self.assertEqual(self.state()[0], [], "the judged text is back")
        self.write_contract(PROSE + "- A new rule.\n")
        self.assertEqual(self.state(), ([QUALIFIED], [(QUALIFIED, "stale", ["contract"])]))

    def test_a_substituted_block_is_owed_until_the_judge_clears_it(self) -> None:
        self.substitute(SENTENCE + "\n")
        self.assertEqual(self.state(), ([QUALIFIED], [(QUALIFIED, "unjudged", None)]))
        code, payload, same = self.recheck(*TARGET)
        self.assertEqual((code, payload["outcome"], payload["disqualifiers"], payload["latex"], same),
                         (0, "to-judge", list(BULLETS), SENTENCE + "\n", True))
        self.assertEqual(self.state()[0], [QUALIFIED], "asking what to judge records nothing")
        for verdicts, outcome, owed in ((FIRES, "fired", [QUALIFIED]), (CLEAR_ALL, "judged", [])):
            with self.subTest(outcome):
                code, payload, same = self.recheck(*TARGET, "--audit", str(self._file("audit", {"verdicts": verdicts})))
                self.assertEqual((code, payload["outcome"], payload["evidence"], same), (0, outcome, "not reconciled", True))
                self.assertEqual(self.state()[0], owed)
        self.assertFalse(self.ledger.exists(), "recheck spends no attempt of write's budget")

    def test_an_incomplete_account_or_target_is_refused_and_records_nothing(self) -> None:
        self.substitute(SENTENCE + "\n")
        audit = str(self._file("audit", {"verdicts": CLEAR_ALL[:1]}))
        for argv, expected in (((*TARGET, "--audit", audit), "VERDICT_MISSING"), (("--block", BLOCK), "RECHECK_TARGET_INCOMPLETE"),
                               (("--audit", audit), "RECHECK_TARGET_INCOMPLETE")):
            with self.subTest(expected):
                code, payload, same = self.recheck(*argv)
                self.assertEqual((code, payload["code"], same), (2, expected, True))
        self.assertEqual(self.state()[0], [QUALIFIED])

    def test_a_block_no_contract_declares_is_named_apart(self) -> None:
        paper_block.open_block(self.paper, "back-matter.extra", at_end=True)
        paper_block.substitute(self.paper, "back-matter.extra", new_body=b"Extra.\n")
        self.assertEqual(self.state(), ([], [("back-matter.extra", "undeclared", None)]))


del _Paper

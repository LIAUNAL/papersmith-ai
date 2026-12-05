"""Tests for the H-10 Dockerfile and self-contained minimal reproduction demo."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCKERFILE = ROOT / "Dockerfile"
DOCKERIGNORE = ROOT / ".dockerignore"
DEMO_DIR = ROOT / "examples" / "minimal-repro"
DEMO_SCRIPT = DEMO_DIR / "run_demo.py"


class MinimalReproTests(unittest.TestCase):
    def test_dockerfile_and_demo_files_exist(self) -> None:
        assert DOCKERFILE.is_file()
        assert DOCKERIGNORE.is_file()
        assert (DEMO_DIR / "README.md").is_file()
        assert DEMO_SCRIPT.is_file()

        dockerfile_text = DOCKERFILE.read_text(encoding="utf-8")
        assert "FROM mambaorg/micromamba:" in dockerfile_text
        assert "env/cpu.conda-lock.yml" in dockerfile_text
        assert "AS builder" in dockerfile_text
        assert "AS runtime" in dockerfile_text
        assert "USER papersmith" in dockerfile_text

    def test_repro_script_is_deterministic_across_invocations(self) -> None:
        cmd = [sys.executable, str(DEMO_SCRIPT), "--verify", "--json"]
        first = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False, timeout=30)
        second = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False, timeout=30)
        assert first.returncode == 0, first.stderr
        assert second.returncode == 0, second.stderr
        assert first.stdout == second.stdout

        payload = json.loads(first.stdout)
        assert payload["status"] == "verified"
        assert payload["verified"] is True
        assert payload["drift_count"] == 0
        assert payload["generator_files"] > 0
        assert len(payload["report_sha256"]) == 64


if __name__ == "__main__":
    unittest.main()

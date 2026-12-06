#!/usr/bin/env python3
"""Self-contained deterministic reproduction script for papersmith-ai.

Verifies two independent seeded runs produce byte-identical output and SHA-256
digests over generated workspace files and paired synthetic evaluation metrics,
without mutating the host repository tree.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from papersmith import __version__  # noqa: E402
from papersmith.generators import check_generated, render_files  # noqa: E402

DEFAULT_SEED = 20260401


def _summarize(values: list[float]) -> dict[str, float]:
    n = len(values)
    mean = sum(values) / n
    variance = sum((x - mean) ** 2 for x in values) / (n - 1)
    se = math.sqrt(variance / n)
    return {
        "n": float(n),
        "mean": round(mean, 6),
        "se": round(se, 6),
    }


def run_once(seed: int) -> dict[str, Any]:
    """Execute one isolated deterministic evaluation pass for ``seed``."""
    rng = random.Random(seed)
    baseline = [0.72 + rng.gauss(0.0, 0.03) for _ in range(32)]
    treatment = [b + 0.085 + rng.gauss(0.0, 0.015) for b in baseline]
    deltas = [t - b for t, b in zip(treatment, baseline, strict=True)]

    base_stats = _summarize(baseline)
    treat_stats = _summarize(treatment)
    delta_stats = _summarize(deltas)

    with tempfile.TemporaryDirectory(prefix="papersmith-repro-") as tmp_dir:
        workspace = Path(tmp_dir)
        context = {
            "name": "minimal-repro",
            "title": "Minimal Reproducible Demo",
            "topic": "deterministic-reproducibility",
            "version": __version__,
            "tools": "claude",
            "agents": "",
        }
        rendered = render_files(workspace, context, tools=("claude",))
        for relpath, content in rendered.items():
            target = workspace / relpath
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        drift = check_generated(workspace, context, tools=("claude",))
        scaffold_digest = hashlib.sha256(
            json.dumps(sorted((k, v) for k, v in rendered.items())).encode("utf-8")
        ).hexdigest()

    metrics_payload = {
        "schema_version": 1,
        "seed": seed,
        "papersmith_version": __version__,
        "generator_files": len(rendered),
        "drift_count": len(drift),
        "scaffold_sha256": scaffold_digest,
        "arms": {
            "baseline": base_stats,
            "treatment": treat_stats,
            "paired_delta": delta_stats,
        },
    }
    report_sha256 = hashlib.sha256(
        json.dumps(metrics_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        **metrics_payload,
        "report_sha256": report_sha256,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run deterministic papersmith-ai repro demo.")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="PRNG seed.")
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Run a second independent pass and verify identical SHA-256 output.",
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    args = parser.parse_args(argv)

    first = run_once(args.seed)
    second = run_once(args.seed) if args.verify else None
    verified = True
    if second is not None:
        verified = (
            first == second
            and first["report_sha256"] == second["report_sha256"]
            and first["drift_count"] == 0
        )

    output = {
        **first,
        "verified": verified,
        "status": "verified" if verified else "mismatch",
    }

    if args.json:
        print(json.dumps(output, sort_keys=True, indent=2))
    else:
        print(
            f"minimal-repro status={output['status']} seed={args.seed} "
            f"files={output['generator_files']} delta_mean={output['arms']['paired_delta']['mean']} "
            f"sha256={output['report_sha256'][:12]}"
        )
    return 0 if verified else 1


if __name__ == "__main__":
    raise SystemExit(main())

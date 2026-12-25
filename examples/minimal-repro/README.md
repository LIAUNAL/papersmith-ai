# Minimal Reproducible Demo

Self-contained deterministic reproduction bundle for `papersmith-ai`.

## What it verifies

`run_demo.py` executes two independent in-process seeded runs in isolated temporary directories using zero network calls and zero writes into the repository tree (`experiments/.gitkeep` remains untouched):

1. Renders deterministic managed workspace configuration files through `papersmith.generators.render_files` and verifies them with `papersmith.generators.check_generated`.
2. Runs a synthetic, fixed-seed paired trial (`baseline` vs `treatment`) in pure Python and computes summary means, standard errors, and pairwise delta with fixed precision.
3. Computes a SHA-256 checksum over the canonical sorted JSON report and verifies byte-for-byte identity across repeated executions (`--verify`).

## Usage

Run locally with the project environment or Python 3.11+:

```bash
PYTHONPATH=src python3 examples/minimal-repro/run_demo.py --verify --json
```

Run inside the multi-stage locked Docker image:

```bash
docker build -t papersmith-repro .
docker run --rm papersmith-repro
```

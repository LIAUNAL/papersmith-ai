# syntax=docker/dockerfile:1

# Multi-stage CPU image locked to env/cpu.conda-lock.yml.
FROM mambaorg/micromamba:2.0.5-debian12-slim AS builder

USER root
WORKDIR /build

COPY env/cpu.conda-lock.yml /tmp/cpu.conda-lock.yml
RUN micromamba create -y -p /opt/conda/envs/papersmith -f /tmp/cpu.conda-lock.yml \
    && micromamba clean -a -y \
    && rm -f /tmp/cpu.conda-lock.yml

COPY pyproject.toml README.md LICENSE CLAUDE.md ./
COPY src ./src
COPY scripts/setup_env.py ./scripts/setup_env.py
COPY skills ./skills

RUN /opt/conda/envs/papersmith/bin/pip install --no-cache-dir --no-deps --no-build-isolation .


FROM debian:12-slim AS runtime

ENV PATH="/opt/conda/envs/papersmith/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MAMBA_ROOT_PREFIX="/opt/conda"

RUN groupadd --gid 10001 papersmith \
    && useradd --uid 10001 --gid 10001 --create-home --shell /bin/bash papersmith

WORKDIR /app

COPY --from=builder /opt/conda/envs/papersmith /opt/conda/envs/papersmith
COPY pyproject.toml README.md LICENSE CLAUDE.md ./
COPY src ./src
COPY scripts/setup_env.py ./scripts/setup_env.py
COPY skills ./skills
COPY examples/minimal-repro ./examples/minimal-repro

RUN chown -R papersmith:papersmith /app

USER papersmith

CMD ["python", "examples/minimal-repro/run_demo.py", "--verify", "--json"]

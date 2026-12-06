# Security Policy

## Supported Versions

Security updates target the active release series on `main`:

| Version | Supported |
| --- | --- |
| `0.89.x` (latest minor release on `main`) | Yes |
| `< 0.89.0` | No — upgrade to the latest release |

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues, pull requests, or discussions.**

Report suspected vulnerabilities privately using one of these channels:

1. **GitHub Private Vulnerability Reporting (preferred):**
   [Open a private security advisory](https://github.com/LIAUNAL/papersmith-ai/security/advisories/new) on `LIAUNAL/papersmith-ai`.
2. **Maintainer contact:** Email `amalvarezme@unal.edu.co` (Laboratorio de Inteligencia Artificial UNAL) with:
   - Affected component (`src/papersmith/`, `skills/`, `ui/`, `caztor/`, `scripts/`, or packaging/CI).
   - Minimal reproduction steps or proof of concept.
   - Impact assessment and any suggested mitigation.

Maintainers aim to acknowledge receipt within **5 business days**, assess severity and affected release branches, and coordinate disclosure once a fix is available.

## Security Model and Operational Boundaries

`papersmith-ai` is designed with local isolation and explicit human gates:

- **Per-user credentials:** API keys (`ASTA_API_KEY`, `OPENALEX_API_KEY`) are stored outside project workspaces via `skills/_core/api_keys.py` (`smith keys set --stdin`) with restrictive file permissions (`0600` on POSIX) and must never be committed or passed on command lines.
- **Remote compute credentials:** Kaggle and Colab credentials must remain outside tracked directories; never place secrets in `.env*` files tracked by git or workspace outputs.
- **Command-center LAN binding:** Serving `smith ui --lan` relies on a generated login token (`~/.config/papersmith/terminal-token`); use TLS/SSH tunneling on untrusted networks.
- **No silent ambient context:** The test suite verifies via `scripts/clean_context_gate.py` that gates do not read personal user context files under `HOME`.
- **Fail-closed subprocess bridges:** Python and Node subprocess bridges enforce bounded timeouts, argument lists without shell interpolation, and explicit refusal codes when inputs are missing.

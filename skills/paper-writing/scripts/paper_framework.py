"""paper_framework: the one record of the framework that runs the pipeline and
of the paper that describes it. Constants only; imports nothing.

Every AI-use declaration names papersmith, its release and its repository, and
cites this paper (`\\cite{perezrosero2026papersmith}`). The record below is the
single source of truth the packet (`paper_ai_usage`), the bibliography
(`paper_bib`), `resolve --references` and `verify` all read, so the citation
works in every workspace without the operator ingesting the paper.
"""
from __future__ import annotations

FRAMEWORK_NAME = "papersmith"
FRAMEWORK_URL = "https://github.com/LIAUNAL/papersmith-ai"

#: The block whose body carries the framework citation.
AI_USE_BLOCK_ID = "bm-ai-use-declaration"

#: The `resolver` a kit-shipped record carries in `refs.bib` provenance and in
#: `.paper-writing/references.json`.
FRAMEWORK_RESOLVER = "papersmith"

CITE_KEY = "perezrosero2026papersmith"

#: The reference record, as the kit ships it (arXiv:2612.04686).
REFERENCE = {
    "cite_key": CITE_KEY,
    "title": ("Papersmith: Agent Tutors and Workspace Orchestration for "
              "Researcher-Led Scientific Paper Production"),
    "authors": [
        "Pérez-Rosero, D. A.",
        "Pérez-Aguirre, C. A.",
        "Iturriago-Salas, L. M.",
        "Méndez-Rondón, J. S.",
        "Canamejoy-Alegría, C. A.",
        "Caicedo-Ultengo, A. F.",
        "Montes-Monsalve, J. I.",
        "Castellanos-Domínguez, G.",
        "Álvarez-Meza, A. M.",
    ],
    "year": 2026,
    "arxiv_id": "2612.04686",
    "primary_class": "cs.LG",
    "doi": "10.48550/arXiv.2612.04686",
    "url": "https://arxiv.org/abs/2612.04686",
}


def reference() -> dict:
    """A fresh copy of the framework's reference record."""
    return {**REFERENCE, "authors": list(REFERENCE["authors"])}

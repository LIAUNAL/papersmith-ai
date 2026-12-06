"""The Revisions tab is wired into the dashboard `smith ui` serves (odd/tasks/paper-revision-cycle.md, S3).

The shipped page is skills/_core/command_center/static/index.html. The tab needs its nav button, its pane,
the panel script, and a refresh when it opens; the catalogues must carry its labels in English and Spanish.
"""

from __future__ import annotations

import re
from pathlib import Path

from papersmith import __version__

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "skills/_core/command_center/static"
PAGE = (STATIC / "index.html").read_text(encoding="utf-8")


def test_the_nav_button_opens_the_revisions_tab():
    assert re.search(r"<button[^>]*onclick=\"navigateTab\('revisions'\)\"", PAGE)


def test_the_revisions_pane_hosts_the_panel_container():
    assert 'id="pane-revisions"' in PAGE
    assert 'id="revisionsPanel"' in PAGE


def test_the_page_loads_the_panel_script():
    assert f'./revisions-panel.js?v={__version__}' in PAGE
    assert (STATIC / "revisions-panel.js").is_file()


def test_opening_the_tab_refreshes_the_panel():
    assert "tabId === 'revisions'" in PAGE
    assert "revisions: () => window.refreshRevisionsPanel?.()" in PAGE


def test_the_labels_exist_in_both_catalogues():
    english = (STATIC / "i18n/en.js").read_text(encoding="utf-8")
    spanish = (STATIC / "i18n/es.js").read_text(encoding="utf-8")
    used = (STATIC / "revisions-panel.js").read_text(encoding="utf-8") + PAGE
    keys = set(re.findall(r"""['"](revisions\.[A-Za-z.]+|nav\.revisions)['"]""", used))
    assert len(keys) >= 20, "the panel should use its catalogue labels"
    for key in keys:
        assert f'"{key}"' in english, key
        assert f'"{key}"' in spanish, key

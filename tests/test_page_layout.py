"""The review page works from the HTML alone. «Finish round…» is an ordinary download of the round file; the sidebar
and the main pane scroll on their own; the bars are slimmer; a page still holding the saved comments is not
rebuilt over."""

import re

import pytest

from lienzo.review import static


def _css(html):
    return html[html.index("<style>"):html.index("</style>")]


def _rule(css, sel):
    return re.search(r"\n" + re.escape(sel) + r" \{([^}]*)\}", css).group(1)


def test_save_is_a_plain_download_in_any_browser():
    html = static.PAGE.read_text(encoding="utf-8")
    assert "showDirectoryPicker" not in html and "indexedDB" not in html and "api/embed" not in html
    assert "tg-comments" not in html and "launcher" not in html.lower()
    assert 'new Blob([body], { type: "application/json" })' in html and "a.download = name" in html
    # the file the comments folder keeps, named by round, reviewer and time, so two saves never share a name
    assert "`feedback-${M.round}-${TG.slug(reviewer())}-${stamp()}.json`" in html


def test_sidebar_and_main_pane_scroll_on_their_own():
    css = _css(static.PAGE.read_text(encoding="utf-8"))
    assert "\nbody { overflow: hidden; }" in css
    assert "height: calc(100vh - var(--bar-h))" in _rule(css, ".app")
    assert "overflow-y: auto" in _rule(css, ".sidebar") and "overflow-y: auto" in _rule(css, ".content")


def test_bars_are_slimmer():
    css = _css(static.PAGE.read_text(encoding="utf-8"))
    assert "--bar-h: 40px; --sidebar-w: 176px;" in css          # were 56 and 272; the sidebar 216 until 0.1.9
    assert "height: 32px" in _rule(css, ".row")                  # rows were 44


def test_a_page_with_saved_comments_is_not_rebuilt_over(tmp_path):
    dest = tmp_path / "fr"
    (tmp_path / "out" / "demo").mkdir(parents=True)
    page = static.build(dest, "demo", "26_12_15a", tmp_path / "out")
    held = '<script id="tg-comments" type="application/json">{"format": 1, "rounds": [{"round": "26_12_15a"}], "choices": []}</script>'
    page.write_text(page.read_text(encoding="utf-8").replace("</body>", held + "</body>"), encoding="utf-8")
    before = page.read_bytes()
    with pytest.raises(RuntimeError, match="file them in comments/ first"):
        static.build(dest, "demo", "26_12_15b", tmp_path / "out")
    assert page.read_bytes() == before
    empty = '<script id="tg-comments" type="application/json">{"format": 1, "rounds": [], "choices": []}</script>'
    page.write_text(page.read_text(encoding="utf-8").replace(held, empty), encoding="utf-8")
    assert "tg-comments" not in static.build(dest, "demo", "26_12_15b", tmp_path / "out").read_text(encoding="utf-8")

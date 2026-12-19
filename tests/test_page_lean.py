"""0.1.9: a leaner review page. A menu whose categories filter the figure list (any number on, none on:
no figure); the colour proposals folded under one row, with a preferred palette the page shows first, kept in the
browser and in the round; the figure's title, caption (folded) and preferred version as cards; the versions, single,
compare and resolved controls and the per-version comment gone; zoom on the figure, the comments toggle in the bar."""

import json
import re
import shutil
import subprocess

import pytest

from lienzo.review import static

NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="Node is not installed")
REMOVED = ('id="bStrip"', 'id="vSingle"', 'id="vCompare"', 'id="dAll"', 'id="cVer"', 'id="bInsp"', 'id="catSel"',
           "Show versions", "Hide versions", ">Single<", ">Compare<", "Resolved", "Comment on the version", "Shift+click", "shiftKey", "Compared",   # 0.1.13: no compare
           "sidebar", 'id="tSidebar"', "tg-review-collapsed", ".rail", 'class="skip"',   # 0.1.14: the menu in its place
           'id="pSave"', "Save choice", ">Save<")


def _page():
    return static.PAGE.read_text(encoding="utf-8")


def _model(tmp_path):
    html = _page()
    m = re.search(r'<script id="tg-model">(.*?)</script>', html, re.S).group(1)
    (tmp_path / "tg.js").write_text(m, encoding="utf-8")
    return tmp_path / "tg.js"


def _node(tmp_path, body):
    (tmp_path / "run.js").write_text(f"const TG = require({json.dumps(str(_model(tmp_path)))});\n" + body, encoding="utf-8")
    run = subprocess.run([NODE, str(tmp_path / "run.js")], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_removed_controls_are_gone_and_the_moved_ones_are_where_asked():
    html = _page()
    for gone in REMOVED:
        assert gone not in html, gone
    bar = html[html.index('<header class="bar">'):html.index("</header>")]
    assert 'id="mbtn"' in bar and 'id="tInsp"' in bar                   # the menu's button, the comments toggle
    assert bar.index('id="tInsp"') > bar.index('id="tSave"')
    view = html[html.index('<div class="view'):html.index('<div class="grip"')]
    assert 'class="figbar zoombar"' in view and 'id="zIn"' in view            # zoom on the figure viewer
    notes = html[html.index('<div class="ins-notes">'):]
    assert notes.index('id="cAll"') < notes.index('id="bMark"') < notes.index('id="regions"')   # Resolved's place


def test_figure_cards_in_order_and_the_caption_folded():
    html = _page()
    meta = html[html.index('<div class="ins-meta">'):html.index('<div class="ins-notes">')]
    assert meta.index("${titleCard}") < meta.index('class="card capcard"') < meta.index('class="card pcard"')
    assert '<details class="card capcard" id="capCard"${capOpen[f.id] ? " open" : ""}>' in meta   # folded by default


def test_shortcuts_that_replace_the_buttons_are_listed():
    html = _page()
    keys = html[html.index("<summary>Keyboard shortcuts</summary>"):html.index("Keys do nothing while you type")]
    for k in ("<kbd>V</kbd>", "<kbd>C</kbd>", "<kbd>M</kbd>"):
        assert k in keys, k
    for k in ('k === "v"', 'k === "c"', 'k === "m"', 'k === "escape" && marking'):
        assert k in html, k


def test_the_menu_filters_by_category():
    html = _page()
    assert 'class="cats"' in html and "toggleCategory" in html
    assert "tg-review-cats-" in html and "No category on: no figure is listed." in html


def test_preferred_palette_persists_in_the_browser():
    html = _page()
    assert "const FKEY = () => `tg-review-palette-${M.work}`;" in html
    assert 'store.set(FKEY(), k || "");' in html and "const want = store.get(FKEY());" in html
    assert 'id="pPref"' in html and 'class="pstar"' in html and 'class="row ghead" id="palToggle"' in html


@needs_node
def test_filter_start_version_and_round_field(tmp_path):
    out = _node(tmp_path, r"""
      const figs = [{ id: "a", category: "x" }, { id: "b", category: "y" }, { id: "c", category: "x" }];
      const cats = [{ id: "x" }, { id: "y" }];
      const ids = (on) => TG.shownFigures(figs, cats, new Set(on)).map((f) => f.id);
      const f = { id: "a", newest: "r2", versions: [{ id: "r1" }, { id: "r2" }, { id: "compare-variant_palette-m" }] };
      const fb = TG.blank("all", "26_12_18a", "T");
      const start = { none: TG.startIndex(fb, f, null), pal: TG.startIndex(fb, f, "compare-variant_palette-m"),
                      missing: TG.startIndex(fb, f, "compare-variant_palette-z") };
      const e = TG.ensure(fb, "a", "all"); e.preferred_version = "r1"; e.preferred_source = "chosen";
      start.chosen = TG.startIndex(fb, f, "compare-variant_palette-m");
      const old = { round: "26_12_09a", entries: [{ figure: "a", version: "all", comment: "x", status: "done" }] };
      const n = TG.normalise(old);
      fb.preferred_palette = "m";
      const ex = TG.exported(fb, { figures: [f] });
      process.stdout.write(JSON.stringify({ all: ids(["x", "y"]), x: ids(["x"]), none: ids([]),
        nocats: TG.shownFigures(figs, [], new Set()).map((f) => f.id), start, blank: TG.blank("w", "r").preferred_palette,
        old: n.preferred_palette, kept: n.entries[0].status, oldHas: "preferred_palette" in old, exported: ex.preferred_palette }));""")
    assert out["all"] == ["a", "b", "c"] and out["x"] == ["a", "c"] and out["none"] == []   # none on: no figure
    assert out["nocats"] == ["a", "b", "c"]                                                    # no categories: no filter
    assert out["start"] == {"none": 1, "pal": 2, "missing": 1, "chosen": 0}   # chosen version > palette > newest
    assert out["blank"] is None and out["old"] is None and not out["oldHas"]   # old files read as before, unchanged
    assert out["kept"] == "done" and out["exported"] == "m"                    # a saved status kept; the field saved


def test_built_page_has_none_of_the_removed_controls(tmp_path):
    (tmp_path / "out" / "demo").mkdir(parents=True)
    html = static.build(tmp_path / "fr", "demo", "26_12_18a", tmp_path / "out").read_text(encoding="utf-8")
    for gone in REMOVED:
        assert gone not in html, gone

"""0.1.15: the example menu beside each palette lists every figure that paints it, in Custom as in the proposals: in the
page's order, under its paper, the first shown one the page redraws. A figure the page cannot redraw shows the engine's
build: the proposal's, or in Custom the newest one, if its version says it was drawn in Custom."""

import pytest

from test_page_menu import FIGURES, _draw
from test_page_rail import needs_browser

ROWS = {"demo-f2": 3, "demo-f5": 9, "demo-f10": 20, "demo-f22": 40, "demo-f24": 1}       # painted elements of palette A
LIVE = {"demo-f2", "demo-f5"}
EXAMPLES = {**{i: {"rows": {"A": n}, "live": ["A"] if i in LIVE else [], **({"url": f"{i}.js"} if i in LIVE else {})}
               for i, n in ROWS.items()}, "demo-f3": {"rows": {"B": 4}, "live": []}}
PALETTE = {"demo-f10": "custom", "demo-f22": "earlier"}                                  # f24's build names no palette
DRAWN = [{**f, "versions": [{**f["versions"][0], **({"palette": PALETTE[f["id"]]} if f["id"] in PALETTE else {})}]}
         for f in FIGURES]
DRIVE = r"""<script>
setTimeout(async () => {
  const s = document.querySelector("#exsel-0"), fig = document.querySelector("#exfig-0"), out = {};
  out.papers = [...s.querySelectorAll("optgroup")].map((g) => [g.label, [...g.children].map((o) => [o.value, o.textContent])]);
  out.first = s.value; out.hint = document.querySelector("#exhint-0").textContent;
  out.shows = {};
  for (const o of [...s.options]) {
    s.value = o.value; s.onchange(); await new Promise((r) => setTimeout(r, 50));
    out.shows[o.value] = { img: !!fig.querySelector("img"), svg: !!fig.querySelector("svg"), words: fig.innerText.trim() };
  }
  out.errors = window.__errors;
  document.body.insertAdjacentHTML("beforeend", `<pre id="geom">${JSON.stringify(out).replace(/&/g, "&amp;").replace(/</g, "&lt;")}</pre>`);
}, 800);
</script>"""


@needs_browser
@pytest.mark.parametrize("panel", ["p1", "custom"])
def test_every_figure_that_paints_a_palette_is_in_its_menu(tmp_path, panel):
    for i in LIVE:
        (tmp_path / f"{i}.js").write_text(f'(window.TG_EX = window.TG_EX || {{}})["{i}"] = "<svg viewBox=\'0 0 1 1\'></svg>";',
                                          encoding="utf-8")
    g = _draw(tmp_path, "1280,800", f"#proposal-{panel}", drive=DRIVE, examples=EXAMPLES, figures=DRAWN)
    assert not g["errors"]
    assert [(p, [i for i, _ in fs]) for p, fs in g["papers"]] == [
        ("Paper A", ["demo-f2", "demo-f5", "demo-f10"]), ("Paper B", ["demo-f22", "demo-f24"])]
    built = "(last build)" if panel == "custom" else "(engine build)"
    assert all(words.endswith(built) == (i not in LIVE) for _, fs in g["papers"] for i, words in fs), g["papers"]
    assert g["first"] == "demo-f5" and g["hint"] == "5 figures on this page use this palette."   # redrawn, painting it most
    shows = g["shows"]
    assert all(shows[i]["svg"] and not shows[i]["img"] for i in LIVE)
    assert shows["demo-f10"]["img"] and "not redrawn here" in shows["demo-f10"]["words"]
    for i in ("demo-f22", "demo-f24"):                  # in Custom, never a build drawn in another palette
        assert shows[i]["img"] == (panel != "custom"), shows[i]
    if panel == "custom":
        assert "as it was then" in shows["demo-f10"]["words"] and shows["demo-f22"]["words"].startswith("No build of F22")

"""0.1.10: in the narrowed sidebar (the rail) the folded «Palettes» row's chevron sat on top of its icon, and the 40 px
rows ran under a classic scroll bar. The page is drawn here in a headless Chromium-family browser, at desktop and phone
width (the phone layout at the browser's narrowest window), narrowed and open, with two colour proposals (one preferred) and figures with a preferred version; every row's
parts, as drawn (box shadows and outlines included), must not overlap one another, the other rows or the scroll bar.
The folded row's icon is a stack and the preferred palette's chip has a ring wherever it is listed."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from lienzo.review import static

CANDIDATES = ("msedge", "chrome", "google-chrome", "chromium", "chromium-browser")
WINDOWS = (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
           r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
           r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def _browser():
    if os.environ.get("LIENZO_BROWSER"):
        return os.environ["LIENZO_BROWSER"]
    for name in CANDIDATES:
        if shutil.which(name):
            return shutil.which(name)
    return next((p for p in WINDOWS if Path(p).exists()), None)


BROWSER = _browser()
needs_browser = pytest.mark.skipif(BROWSER is None, reason="no Chromium-family browser found (set LIENZO_BROWSER)")

PROPOSALS = [{"key": f"p{i}", "name": f"Proposal {i}", "character": "synthetic", "version": None, "checks": [],
              "roles": [{"role": "A", "colors": ["#284CAC", "#66BEF9", "#BA832D", "#675392"], "names": ["a", "b", "c", "d"],
                         "source": f"p{i}"}]} for i in (1, 2)]
FIGURES = [{"id": f"demo-f{n}", "short": f"F{n}", "label": f"Figure {n}", "title": f"Figure {n}, a long title", "kind": "manuscript",
            "category": "demo", "versions": [], "newest": None} for n in (1, 9, 15, 17)]

# What the page shows, as drawn, after it has started: every row of the sidebar and, in each, its parts.
MEASURE = r"""<script>
setTimeout(() => {
  const ext = (el) => {                       // the element's box with its box shadows and outline, as painted
    const b = el.getBoundingClientRect(), cs = getComputedStyle(el);
    let [l, t, r, d] = [b.left, b.top, b.right, b.bottom];
    for (const m of (cs.boxShadow === "none" ? "" : cs.boxShadow).matchAll(/(-?[\d.]+)px (-?[\d.]+)px ([\d.]+)px (-?[\d.]+)px(?! *inset)(?=,|$)/g)) {
      const [x, y, , s] = m.slice(1).map(Number);
      l = Math.min(l, b.left + x - s); r = Math.max(r, b.right + x + s); t = Math.min(t, b.top + y - s); d = Math.max(d, b.bottom + y + s);
    }
    const o = cs.outlineStyle !== "none" ? parseFloat(cs.outlineWidth) + parseFloat(cs.outlineOffset) : 0;
    return [l - o, t - o, r + o, d + o];
  };
  const sb = document.querySelector(".sidebar"), sr = sb.getBoundingClientRect();
  const rows = [...sb.querySelectorAll(".row")].filter((e) => e.offsetParent).map((row) => {
    const li = row.closest("li"), star = li && li.querySelector(".pstar");
    const parts = [...row.querySelectorAll(".lead > *, .t, .meta svg"), ...(star && star.offsetParent ? [star] : [])]
      .filter((e) => e.getClientRects().length && getComputedStyle(e).display !== "none")
      .map((e) => ({ what: e.className.baseVal !== undefined ? "svg:" + e.closest("span").className : e.className, box: ext(e) }));
    return { id: row.id || row.getAttribute("href"), box: ext(row), parts, mini: (row.querySelector(".mini") || {}).className || "",
             chips: row.querySelector(".mini") ? [...row.querySelectorAll(".mini i")].filter((i) => i.getBoundingClientRect().width >= 5).length : null };
  });
  const out = { rail: document.getElementById("app").classList.contains("rail"), inner: sr.left + sb.clientLeft + sb.clientWidth,
                left: sr.left, rows, tag: !!document.querySelector(".phead .preftag") };
  document.body.insertAdjacentHTML("beforeend", `<pre id="geom">${JSON.stringify(out)}</pre>`);
}, 600);
</script>"""


def _page(tmp_path, rail):
    (tmp_path / "out" / "demo").mkdir(parents=True, exist_ok=True)
    html = static.build(tmp_path / "fr", "demo", "26_12_19a", tmp_path / "out").read_text(encoding="utf-8")
    m = re.search(r'(<script id="tg-data" type="application/json">)(.*?)(</script>)', html, re.S)
    model = json.loads(m.group(2))
    model.update(proposals=PROPOSALS, figures=FIGURES, categories=[{"id": "demo", "title": "Demo"}])
    draft = {"work": model["work"], "round": model["round"], "entries": [
        {"figure": "demo-f15", "version": "all", "comment": "", "preferred_version": "r1", "preferred_source": "chosen"}]}
    pre = "<script>" + "".join(f"localStorage.setItem({json.dumps(k)}, {json.dumps(v)});" for k, v in {
        "tg-review-reviewer": "Test", "tg-review-collapsed": "1" if rail else "0",
        f"tg-review-palettes-{model['work']}": "1", f"tg-review-palette-{model['work']}": "p2",
        f"tg-review-{model['work']}-{model['round']}": json.dumps(draft)}.items()) + "</script>"
    html = html[:m.start()] + m.group(1) + json.dumps(model).replace("</", "<\\/") + m.group(3) + html[m.end():]
    html = html.replace("<body>", "<body>" + pre, 1).replace("</body>", MEASURE + "</body>")
    page = tmp_path / f"rail-{int(rail)}.html"
    page.write_text(html, encoding="utf-8")
    return page


def draw(tmp_path, rail, size, screenshot=None):
    page = _page(tmp_path, rail)
    args = [BROWSER, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars=false",
            f"--user-data-dir={tmp_path / ('profile-' + str(int(rail)) + '-' + size)}", f"--window-size={size}",
            "--virtual-time-budget=3000", "--allow-file-access-from-files"]
    if screenshot:
        subprocess.run(args + [f"--screenshot={screenshot}", page.as_uri() + "#proposal-p2"], capture_output=True, timeout=120)
    run = subprocess.run(args + ["--dump-dom", page.as_uri() + "#proposal-p2"], capture_output=True, text=True,
                         encoding="utf-8", timeout=120)
    g = re.findall(r'<pre id="geom">(\{.*?)</pre>', run.stdout, re.S)   # the drawn one, not the script's own text
    assert g, run.stderr[-2000:]
    return json.loads(g[-1].replace("&quot;", '"').replace("&amp;", "&"))


def _overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 0.5 and min(a[3], b[3]) - max(a[1], b[1]) > 0.5


@needs_browser
@pytest.mark.parametrize("rail", [True, False], ids=["narrowed", "open"])
@pytest.mark.parametrize("size", ["1280,800", "500,812"], ids=["desktop", "phone"])   # 500: headless Chromium's narrowest
# window; the page's phone layout starts at 700 px
def test_no_part_of_the_sidebar_overlaps_another(tmp_path, rail, size):
    g = draw(tmp_path, rail, size)
    assert g["rail"] is rail and len(g["rows"]) == 1 + len(PROPOSALS) + 1 + len(FIGURES)   # the fold, the proposals, Custom
    for row in g["rows"]:
        assert row["box"][2] <= g["inner"] + 0.5, f"{row['id']} runs under the scroll bar"
        for i, a in enumerate(row["parts"]):
            for b in row["parts"][i + 1:]:
                assert not _overlap(a["box"], b["box"]), f"{row['id']}: {a['what']} {a['box']} overlaps {b['what']} {b['box']}"
    for i, a in enumerate(g["rows"]):
        for b in g["rows"][i + 1:]:
            assert not _overlap(a["box"], b["box"]), f"rows {a['id']} and {b['id']} overlap"


@needs_browser
def test_folded_row_is_a_stack_and_the_preferred_palette_is_ringed(tmp_path):
    g = draw(tmp_path, False, "1280,800")
    rows = {r["id"]: r for r in g["rows"]}
    assert "stack" in rows["palToggle"]["mini"].split()
    assert "prefpal" in rows["#proposal-p2"]["mini"].split() and "prefpal" not in rows["#proposal-p1"]["mini"].split()
    assert [rows[k]["chips"] for k in ("palToggle", "#proposal-p1", "#proposal-p2")] == [4, 4, 4]   # chips show their colours
    assert g["tag"]                                    # its page: «Preferred» by the name
    assert [r["id"] for r in g["rows"]][1] == "#proposal-p2"   # listed first, as in 0.1.9


def test_no_scroll_bar_is_drawn_anywhere():
    """A headless browser hides scroll bars, so this is read from the style (0.1.10, the owner's item 4): no element draws
    one (a classic 15 px bar had left the 52 px rail 37 px for its 40 px rows); the areas keep their overflow, so
    they still scroll."""
    css = static.PAGE.read_text(encoding="utf-8")
    assert "\n* { scrollbar-width: none; }\n*::-webkit-scrollbar { display: none; width: 0; height: 0; }" in css
    assert "scrollbar-width: thin" not in css
    for sel in (".sidebar", ".content", ".inspector", ".versions"):          # every scroll area still scrolls
        rule = re.search(r"\n" + re.escape(sel) + r" \{([^}]*)\}", css).group(1)
        assert re.search(r"overflow(-[xy])?: (auto|scroll)", rule), sel


@needs_browser
def test_the_fold_chevron_has_room_under_the_icon(tmp_path):
    row = {r["id"]: r for r in draw(tmp_path, True, "1280,800")["rows"]}["palToggle"]
    icon = next(p["box"] for p in row["parts"] if "mini" in p["what"])
    chev = next(p["box"] for p in row["parts"] if "chev" in p["what"])
    assert chev[1] - icon[3] >= 8, (icon, chev)

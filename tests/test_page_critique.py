"""0.1.12: fixes from a hard critique of the review page at desktop and phone width. The page is drawn in a headless
Chromium-family browser (as in test_page_rail) with one figure of 28 versions:
- a narrow window (1024 px) put the title, caption and preferred-version cards above the figure and pushed it half off
  the first screen; now only the title card is above it, the other two below;
- on a phone the figure comes before its version strip;
- the version strip went back to its first card at every click, and the version shown (the newest) sat off screen;
  a compare (Shift+click) keeps the strip where the reviewer scrolled it;
- the narrowed sidebar on a phone was one 40 px column down the screen; now its rows sit side by side;
- Enter in the name dialog pressed its hidden Cancel (the form's first submit button)."""

import base64
import json
import re
import subprocess

import pytest

from lienzo.review import static
from test_page_rail import BROWSER, needs_browser

SVG = ("data:image/svg+xml;base64," + base64.b64encode(
    b"<svg xmlns='http://www.w3.org/2000/svg' width='1600' height='1300'><rect width='1600' height='1300' fill='#ccc'/></svg>"
).decode())
VERSIONS = [{"id": f"r{n}", "label": f"r{n} · a label", "url": SVG} for n in range(1, 29)]
FIGURES = [{"id": "demo-f1", "short": "F1", "label": "Figure 1", "title": "Figure 1, a long title", "kind": "manuscript",
            "category": "a", "versions": VERSIONS, "newest": "r28", "pub_caption": "A caption."}] + [
           {"id": f"demo-g{n}", "short": f"F{n}", "label": f"Figure {n}", "title": f"Figure {n}", "kind": "manuscript",
            "category": "a" if n < 12 else "b", "versions": [], "newest": None, "pub_caption": ""} for n in range(2, 16)]

MEASURE = r"""<script>
setTimeout(() => {
  const box = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect();
                       return [b.left, b.top, b.right, b.bottom]; };
  const out = { H: innerHeight, stage: box(".stage"), title: box(".tcard"), cap: box(".capcard"), pref: box(".pcard"),
                strip: box("#versions"), shown: box(".vcard.shown"), sidebar: box(".sidebar"),
                tops: [...document.querySelectorAll('.sidebar a.row[href^="#demo"]')].filter((e) => e.offsetParent)
                        .map((e) => Math.round(e.getBoundingClientRect().top)) };
  const s = document.getElementById("versions");
  s.scrollLeft = 400; out.left0 = s.scrollLeft;
  const q = s.getBoundingClientRect();
  const card = [...s.querySelectorAll(".vcard:not(.shown)")].find((c) => { const b = c.getBoundingClientRect();
    return b.left >= q.left && b.right <= q.right; });
  card.click();
  out.left1 = document.getElementById("versions").scrollLeft;
  out.shownAfter = box(".vcard.shown"); out.stripAfter = box("#versions");
  // Shift+click (compare) with the shown card scrolled out of view: the strip stays where the reviewer put it
  const s2 = document.getElementById("versions"); s2.scrollLeft = s2.scrollWidth; out.left2 = s2.scrollLeft;
  const q2 = s2.getBoundingClientRect();
  const far = [...s2.querySelectorAll(".vcard:not(.shown)")].find((c) => { const b = c.getBoundingClientRect();
    return b.left >= q2.left && b.right <= q2.right; });
  out.shownOut = (() => { const b = s2.querySelector(".vcard.shown").getBoundingClientRect(); return b.left >= q2.right || b.right <= q2.left; })();
  far.dispatchEvent(new MouseEvent("click", { bubbles: true, shiftKey: true }));
  out.left3 = document.getElementById("versions").scrollLeft;
  out.compared = !!document.querySelector(".vcard.compared");
  document.body.insertAdjacentHTML("beforeend", `<pre id="geom">${JSON.stringify(out)}</pre>`);
}, 800);
</script>"""


def _page(tmp_path, rail):
    (tmp_path / "out" / "demo").mkdir(parents=True, exist_ok=True)
    html = static.build(tmp_path / "fr", "demo", "26_12_19a", tmp_path / "out").read_text(encoding="utf-8")
    m = re.search(r'(<script id="tg-data" type="application/json">)(.*?)(</script>)', html, re.S)
    model = json.loads(m.group(2))
    model.update(proposals=[], figures=FIGURES, categories=[{"id": "a", "title": "A"}, {"id": "b", "title": "B"}])
    pre = "<script>" + "".join(f"localStorage.setItem({json.dumps(k)}, {json.dumps(v)});" for k, v in {
        "tg-review-reviewer": "Test", "tg-review-collapsed": "1" if rail else "0"}.items()) + "</script>"
    html = html[:m.start()] + m.group(1) + json.dumps(model).replace("</", "<\\/") + m.group(3) + html[m.end():]
    html = html.replace("<body>", "<body>" + pre, 1).replace("</body>", MEASURE + "</body>")
    page = tmp_path / f"critique-{int(rail)}.html"
    page.write_text(html, encoding="utf-8")
    return page


def draw(tmp_path, rail, size):
    page = _page(tmp_path, rail)
    run = subprocess.run([BROWSER, "--headless=new", "--disable-gpu", "--no-first-run",
                          f"--user-data-dir={tmp_path / ('profile-' + str(int(rail)) + '-' + size)}", f"--window-size={size}",
                          "--virtual-time-budget=4000", "--allow-file-access-from-files", "--dump-dom",
                          page.as_uri() + "#demo-f1"], capture_output=True, text=True, encoding="utf-8", timeout=120)
    g = re.findall(r'<pre id="geom">(\{.*?)</pre>', run.stdout, re.S)
    assert g, run.stderr[-2000:]
    return json.loads(g[-1].replace("&quot;", '"').replace("&amp;", "&"))


def _inside(a, b):
    return a[0] >= b[0] - 0.5 and a[2] <= b[2] + 0.5


@needs_browser
@pytest.mark.parametrize("size", ["1280,800", "1024,768", "500,812"], ids=["desktop", "narrow", "phone"])
def test_the_version_strip_keeps_its_place_and_shows_the_version_shown(tmp_path, size):
    g = draw(tmp_path, False, size)
    assert _inside(g["shown"], g["strip"]), g                  # the newest, shown first, is in view
    assert g["left0"] > 0 and g["left1"] == pytest.approx(g["left0"], abs=1), g   # a click no longer resets the strip
    assert _inside(g["shownAfter"], g["stripAfter"]), g
    assert g["shownOut"] and g["compared"] and g["left3"] == pytest.approx(g["left2"], abs=1), g   # compare keeps the place


@needs_browser
def test_narrow_window_has_only_the_title_above_the_figure(tmp_path):
    g = draw(tmp_path, False, "1024,768")
    assert g["title"][3] <= g["stage"][1] <= g["cap"][1] <= g["pref"][1], g   # title, figure, caption, preferred version
    assert g["stage"][3] <= g["H"], g                                        # the whole figure on the first screen


@needs_browser
def test_on_a_phone_the_figure_comes_before_its_versions(tmp_path):
    g = draw(tmp_path, False, "500,812")
    assert g["stage"][3] <= g["strip"][1], g


@needs_browser
def test_narrowed_sidebar_on_a_phone_puts_its_rows_side_by_side(tmp_path):
    g = draw(tmp_path, True, "500,812")
    assert len(g["tops"]) == len(FIGURES) and len(set(g["tops"])) < len(FIGURES) / 3, g   # several rows per line
    assert g["sidebar"][3] - g["sidebar"][1] < 200, g


def test_dialog_cancel_buttons_do_not_take_the_enter_key():
    html = static.PAGE.read_text(encoding="utf-8")
    for dlg, ok in (("dlgName", "nameOk"), ("dlgAsk", "askOk")):
        form = re.search(rf'<dialog id="{dlg}">(.*?)</dialog>', html, re.S).group(1)
        submit = [b for b in re.findall(r"<button[^>]*>", form) if 'type="button"' not in b]
        assert submit and f'id="{ok}"' in submit[0], (dlg, submit)         # Enter presses OK, never Cancel


def test_rail_separates_categories_and_touch_rules():
    css = static.PAGE.read_text(encoding="utf-8")
    assert ".app.rail .sidebar ul + .ch { display: block; height: 0;" in css and "border-top: 1px solid" in css
    assert '@media (hover: none) { .sidebar .pstar { opacity: 1; } }' in css
    assert re.search(r"@media \(pointer: coarse\) \{[^}]*?select, input\[type=\"text\"\], textarea \{ font-size: 16px; \}", css)
    assert 'class="skip" id="skip" href="#content"' in css and 'id="content" tabindex="-1"' in css

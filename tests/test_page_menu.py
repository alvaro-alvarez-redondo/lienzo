"""0.1.14: a floating menu in place of the sidebar. A button names the figure or palette shown and opens the menu: a
panel under it on a wide window, a sheet from the bottom on a phone. The page is drawn in a headless browser and used
as a reviewer would: open, choose, Esc, a press outside, the filter, the stars, the fold, the F key; what each step
leaves on the screen is read back."""

import json
import re
import subprocess

import pytest

from lienzo.review import static
from test_page_rail import BROWSER, PROPOSALS, needs_browser

FIGURES = [{"id": f"demo-f{n}", "short": f"F{n}", "label": f"Figure {n}", "title": f"Figure {n}", "kind": "manuscript",
            "category": "a" if n < 20 else "b", "versions": [{"id": "r1", "label": "r1", "url": "data:,"}], "newest": "r1",
            "pub_caption": ""} for n in range(1, 27)]
CATEGORIES = [{"id": "a", "title": "Paper A"}, {"id": "b", "title": "Paper B"}]

DRIVE = r"""<script>
setTimeout(() => {
  const q = (s) => document.querySelector(s), all = (s) => [...document.querySelectorAll(s)].filter((e) => e.offsetParent);
  const box = (e) => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
  const key = (k, o) => (document.activeElement || document.body).dispatchEvent(new KeyboardEvent("keydown", { key: k, bubbles: true, cancelable: true, ...o }));
  const press = (e) => { e.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true, cancelable: true })); e.click(); };
  const row = (id) => q(`#index a[href="#${id}"]`), on = (e) => document.activeElement === e;
  const look = () => ({ open: !q("#menu").hidden, said: q("#mbtn").getAttribute("aria-expanded"), button: q("#mbtn").textContent.trim(),
    shown: location.hash.slice(1), focus: on(q("#mbtn")) ? "button" : q("#menu").contains(document.activeElement) ? "menu" : "page" });
  const ask = (s) => { const b = q(s); b.focus(); press(b); document.getAnimations().forEach((a) => a.finish()); };
  const out = { H: innerHeight, W: innerWidth, start: look(), main: box(q("#content")), button: box(q("#mbtn")) };
  ask("#mbtn"); out.opened = look(); out.menu = box(q("#menu")); out.current = box(q('#index [aria-current="page"]')); out.list = box(q("#index"));
  out.inert = q("#content").inert; out.focusRow = on(q('#index [aria-current="page"]'));
  out.notes = all("#index .note").map((e) => e.closest("a").getAttribute("href")); out.stars = all("#index a .star").map((e) => e.closest("a").getAttribute("href"));
  out.words = q("#index").innerText; out.names = all("#index .note, #index a .star").map((e) => e.getAttribute("role") + ":" + e.getAttribute("aria-label"));
  key("ArrowDown"); key("ArrowDown"); out.walked = document.activeElement.getAttribute("href"); key("End"); out.end = document.activeElement.getAttribute("href");
  key("v"); out.quiet = look();                                     // the figure's keys wait while the menu is open
  press(row("demo-f3")); out.chosen = look();
  ask("#mbtn"); key("Escape"); out.esc = look();
  ask("#mbtn"); press(innerWidth > 700 ? q("#content") : q("#scrim")); out.outside = look();
  key("f"); out.f = look(); key("F"); out.f2 = look();
  q("#cAll").focus(); key("f"); out.typing = look(); out.hiddenWhileTyping = getComputedStyle(q("#mbtn")).display === "none";
  q("#cAll").value = "note"; q("#cAll").dispatchEvent(new Event("input", { bubbles: true })); q("#cAll").blur();
  key("f", { ctrlKey: true }); out.ctrl = look();
  ask("#mbtn"); out.noted = !!row("demo-f3").querySelector(".note");
  const cat = (id) => q(`#cats [data-cat="${id}"]`);
  ask('#cats [data-cat="a"]'); out.off = { ...look(), rows: all("#index a.row").length, pressed: cat("a").getAttribute("aria-pressed"), mark: !!cat("a").querySelector("svg"), kept: on(cat("a")) };
  ask('#cats [data-cat="b"]'); out.none = { ...look(), rows: all("#index a.row").length, words: q("#index").innerText };
  ask('#cats [data-cat="a"]'); ask('#cats [data-cat="b"]'); out.back = all("#index a.row").length;
  ask("#palToggle"); out.unfolded = { ...look(), rows: all("#index a.palrow").map((e) => e.getAttribute("href")), kept: on(q("#palToggle")) };
  ask('.pstar[data-key="p2"]'); out.starred = { ...look(), rows: all("#index a.palrow").map((e) => e.getAttribute("href")), pressed: q('.pstar[data-key="p2"]').getAttribute("aria-pressed"), kept: on(q('.pstar[data-key="p2"]')) };
  press(row("proposal-p1")); out.palette = look();
  key("ArrowDown"); out.next = look();
  out.wide = document.documentElement.scrollWidth > innerWidth; out.errors = window.__errors;
  document.body.insertAdjacentHTML("beforeend", `<pre id="geom">${JSON.stringify(out).replace(/&/g, "&amp;").replace(/</g, "&lt;")}</pre>`);
}, 800);
</script>"""


def _draw(tmp_path, size, hash_="#demo-f15", cats_on=None, drive=DRIVE, **over):
    (tmp_path / "out" / "demo").mkdir(parents=True, exist_ok=True)
    html = static.build(tmp_path / "fr", "demo", "26_12_19a", tmp_path / "out").read_text(encoding="utf-8")
    m = re.search(r'(<script id="tg-data" type="application/json">)(.*?)(</script>)', html, re.S)
    model = {**json.loads(m.group(2)), "proposals": PROPOSALS, "figures": FIGURES, "categories": CATEGORIES, **over}
    draft = {"work": model["work"], "round": model["round"], "entries": [
        {"figure": "demo-f2", "version": "all", "comment": "look", "preferred_version": None},
        {"figure": "demo-f4", "version": "all", "comment": "  ", "preferred_version": "r1", "preferred_source": "chosen"},
        {"figure": "demo-f5", "version": "all", "comment": "", "regions": [
            {"id": 1, "version": "r1", "x": 0, "y": 0, "w": 1, "h": 1, "comment": "this corner"}]}]}
    kept = {"tg-review-reviewer": "Test", "tg-review-collapsed": "1", f"tg-review-{model['work']}-{model['round']}": json.dumps(draft)}
    if cats_on is not None:
        kept[f"tg-review-cats-{model['work']}"] = json.dumps(cats_on)
    pre = ("<script>window.__errors = []; addEventListener('error', (e) => __errors.push(e.message));"
           + "".join(f"localStorage.setItem({json.dumps(k)}, {json.dumps(v)});" for k, v in kept.items()) + "</script>")
    html = html[:m.start()] + m.group(1) + json.dumps(model).replace("</", "<\\/") + m.group(3) + html[m.end():]
    page = tmp_path / "menu.html"
    page.write_text(html.replace("<body>", "<body>" + pre, 1).replace("</body>", drive + "</body>"), encoding="utf-8")
    run = subprocess.run([BROWSER, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp_path / 'profile'}",
                          f"--window-size={size}", "--virtual-time-budget=4000", "--allow-file-access-from-files", "--dump-dom",
                          page.as_uri() + hash_], capture_output=True, text=True, encoding="utf-8", timeout=120)
    g = re.findall(r'<pre id="geom">(\{.*?)</pre>', run.stdout, re.S)
    assert g, run.stderr[-2000:]
    return json.loads(g[-1].replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))


SIZES = pytest.mark.parametrize("size", ["1280,800", "500,812"], ids=["desktop", "phone"])
CLOSED, OPEN = {"open": False, "said": "false"}, {"open": True, "said": "true"}


def _has(look, **want):
    return all(look[k] == v for k, v in want.items())


@needs_browser
@SIZES
def test_the_menu_does_what_the_sidebar_did(tmp_path, size):
    g = _draw(tmp_path, size)
    phone = size.startswith("500")
    assert _has(g["start"], **CLOSED, button="Paper A · F15", shown="demo-f15"), g["start"]
    assert g["main"][0] == 0 and g["main"][2] == pytest.approx(g["W"], abs=1), g["main"]   # the figure has the whole width
    if phone:                                                     # at the bottom; the menu a sheet over the page
        assert g["button"][3] <= g["H"] and g["button"][1] > g["H"] - 80 and g["button"][3] - g["button"][1] >= 44
        assert g["menu"][0] == 0 and g["menu"][3] == pytest.approx(g["H"], abs=1) and g["inert"]
    else:                                                         # top left; the menu a panel under it
        assert g["button"][0] < 20 and g["button"][3] <= 40
        assert g["menu"][1] >= g["button"][3] and g["menu"][3] <= g["H"] and not g["inert"]
    # open: the focus on the row shown, which is in view; the button says it is open
    assert _has(g["opened"], **OPEN, focus="menu") and g["focusRow"]
    assert g["list"][1] <= g["current"][1] and g["current"][3] <= g["list"][3], g
    # an icon for a comment in this round (a blank one is none, a region's counts), a star for a chosen version; no number
    assert g["notes"] == ["#demo-f2", "#demo-f5"] and g["stars"] == ["#demo-f4"]
    assert sorted(g["names"]) == ["img:commented", "img:commented", "img:preferred version chosen"]
    assert "comment" not in g["words"]
    # the keys move in the list; nothing behind it changes
    assert g["walked"] == "#demo-f17" and g["end"] == "#demo-f26"
    assert _has(g["quiet"], **OPEN, shown="demo-f15")
    # choosing shows the figure and hides the menu; Esc, a press outside and F hide it and change nothing
    assert _has(g["chosen"], **CLOSED, shown="demo-f3", button="Paper A · F3", focus="button"), g["chosen"]
    for step in ("esc", "f2"):
        assert _has(g[step], **CLOSED, shown="demo-f3", focus="button"), (step, g[step])
    assert _has(g["outside"], **CLOSED, shown="demo-f3"), g["outside"]
    assert _has(g["f"], **OPEN, focus="menu")
    assert _has(g["typing"], **CLOSED) and _has(g["ctrl"], **CLOSED)          # F while typing, or with Ctrl, is not ours
    assert g["hiddenWhileTyping"] is phone
    assert g["noted"]                                                         # the comment just typed has its icon
    # the filter: the list changes, the menu and the figure stay; on is told by a mark too
    assert _has(g["off"], **OPEN, shown="demo-f3", rows=7, pressed="false", mark=False, kept=True), g["off"]
    assert _has(g["none"], **OPEN, shown="demo-f3", rows=0) and "No category on" in g["none"]["words"]
    assert g["back"] == len(FIGURES)
    # the palettes: unfolded, starred (listed first), neither hides the menu; chosen, it hides
    assert _has(g["unfolded"], **OPEN, rows=["#proposal-p1", "#proposal-p2", "#proposal-custom"], kept=True), g["unfolded"]
    assert _has(g["starred"], **OPEN, rows=["#proposal-p2", "#proposal-p1", "#proposal-custom"], pressed="true", kept=True), g["starred"]
    assert _has(g["palette"], **CLOSED, shown="proposal-p1", button="Palettes · Proposal 1", focus="button"), g["palette"]
    assert _has(g["next"], shown="proposal-custom", **CLOSED)                 # closed, the arrows go on through the list
    assert not g["wide"] and g["errors"] == []


READ = r"""<script>setTimeout(() => { document.body.insertAdjacentHTML("beforeend", `<pre id="geom">${JSON.stringify({
  hash: location.hash, button: document.getElementById("mbtn").textContent.trim(), text: document.getElementById("content").innerText.slice(0, 200),
  open: (document.getElementById("mbtn").click(), getComputedStyle(document.getElementById("mhead")).display) })}</pre>`); }, 800);</script>"""


@needs_browser
def test_what_a_page_opens_on_when_categories_are_off(tmp_path):
    asked = _draw(tmp_path, "1280,800", "#demo-f3", cats_on=["b"], drive=READ)
    assert asked["hash"] == "#demo-f3"                            # the address's figure stays, as when its category goes off
    assert _draw(tmp_path, "1280,800", "", cats_on=["b"], drive=READ)["hash"] == "#demo-f20"   # none asked: the first listed
    empty = _draw(tmp_path, "1280,800", "", cats_on=[], drive=READ)
    assert empty["button"] == "Choose a figure or a palette" and "open the menu" in empty["text"], empty


@needs_browser
def test_one_category_has_no_filter_and_no_empty_strip(tmp_path):
    g = _draw(tmp_path, "1280,800", categories=[CATEGORIES[0]], drive=READ)
    assert g["open"] == "none" and g["button"] == "Paper A · F15", g

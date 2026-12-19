"""0.1.13: the history of versions behind a button on the figure, no side-by-side comparison, and a calmer zoom. The
zoom had multiplied by 1.15 at every wheel event whatever its size, so a trackpad's stream of small events shot it up,
and it went down to 50 %. Its code runs here in Node on a stand-in viewer (800 x 600, a figure that fits it at
750 x 600); the history and the bars are read from the page drawn in a headless browser."""

import json
import re
import subprocess

import pytest

from lienzo.review import static
from test_page_critique import FIGURES
from test_page_rail import BROWSER, needs_browser
from test_page_touch import NODE, needs_node

STAGE = r"""
let Z = { z: 1, px: 0, py: 0 }, marking = false, queue = [], drawn = 0;
const requestAnimationFrame = (f) => queue.push(f);
const tick = () => { const q = queue; queue = []; q.forEach((f) => f()); };
const typing = () => false, startRegion = () => {}, drawRegions = () => {};
let barTop = 600;                                        // the viewer's bottom: no bar over it
const $ = (id) => (id === "zBar" ? { getBoundingClientRect: () => ({ top: barTop }) } : null);
const el = (o) => Object.assign({ style: {}, on: {}, classList: { toggle() {}, add() {}, remove() {} },
  addEventListener(t, f) { this.on[t] = f; }, setPointerCapture() {} }, o);
const layer = el({}), img = { naturalWidth: 1500, naturalHeight: 1200 };
const stage = el({ clientWidth: 800, clientHeight: 600, querySelector: (s) => (s === "img" ? img : layer),
  getBoundingClientRect: () => ({ left: 0, top: 0, width: 800, height: 600, bottom: 600 }) });
const document = { querySelectorAll: () => { drawn++; return [stage]; }, activeElement: null };
const ev = (o) => ({ cancelable: true, button: 0, preventDefault() {}, clientX: 400, clientY: 300, ...o });
const wheel = (deltaY, n = 1, o = {}) => { for (let i = 0; i < n; i++) stage.on.wheel(ev({ ctrlKey: true, deltaY, deltaMode: 0, ...o })); tick(); return Z.z; };
const box = () => ["left", "top", "width", "height"].map((k) => parseFloat(layer.style[k]));
const reset = () => { fit(); drawn = 0; };
"""


def _zoom(tmp_path, body):
    html = static.PAGE.read_text(encoding="utf-8")
    code = html[html.index("const ZOOM_MAX"):html.index("function startRegion(")]
    (tmp_path / "z.js").write_text(STAGE + code + "setupStage(stage); applyZoom(); const out = {};" + body
                                   + "process.stdout.write(JSON.stringify(out));", encoding="utf-8")
    run = subprocess.run([NODE, str(tmp_path / "z.js")], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


@needs_node
def test_no_route_zooms_below_the_whole_figure(tmp_path):
    out = _zoom(tmp_path, """
      out.wheel = wheel(120, 20); zoomBy(0.8); tick(); out.button = Z.z;
      const pair = (d) => [{ clientX: 400 - d, clientY: 300 }, { clientX: 400 + d, clientY: 300 }];
      stage.on.touchstart(ev({ touches: pair(200) })); stage.on.touchmove(ev({ touches: pair(40) })); tick(); out.pinch = Z.z;
      stage.on.touchend(ev({ touches: [] }));
      wheel(-100, 5); out.inside = Z.z; wheel(100, 40); out.back = Z.z; out.box = box();""")
    assert out["wheel"] == out["button"] == out["pinch"] == out["back"] == 1 and out["inside"] > 1.5
    assert out["box"] == [25, 0, 750, 600]                                  # at 100 % the figure is centred


@needs_node
def test_the_wheel_zooms_by_how_far_it_turns(tmp_path):
    out = _zoom(tmp_path, """
      out.small = wheel(-2, 60); out.draws = drawn - 1; reset(); out.one = wheel(-2); reset(); out.coarse = wheel(-30, 4); reset();
      out.notch = wheel(-100); reset(); out.big = wheel(-900); reset(); out.lines = wheel(-3, 1, { deltaMode: 1 }); reset();
      out.page = wheel(-1, 1, { deltaMode: 2 });""")
    assert 1.5 < out["small"] < 2.2, out              # 120 px in 60 events; at 15 % an event it was the 12x ceiling
    assert out["small"] == pytest.approx(out["coarse"])   # the same turn in 4 events: the same zoom
    assert 1 < out["one"] < 1.02, out
    assert 1.1 < out["notch"] < 1.3, out              # a mouse wheel's notch still counts
    assert out["big"] == out["page"] == out["notch"] and 1.1 < out["lines"] < 1.3, out   # one event is capped, lines read
    assert out["draws"] <= 1, out                     # sixty events, one drawing in the frame


@needs_node
def test_panning_keeps_the_figure_in_the_viewer(tmp_path):
    out = _zoom(tmp_path, """
      const drag = (dx, dy) => { stage.on.pointerdown(ev({ pointerType: "mouse", pointerId: 1 }));
        stage.onpointermove(ev({ clientX: 400 + dx, clientY: 300 + dy })); tick(); stage.onpointerup(); return box(); };
      zoomBy(2); tick(); out.a = drag(5000, 5000); out.b = drag(-9000, -9000); out.c = drag(50, 0);
      fit(); zoomBy(1.04); tick(); out.narrow = drag(300, 0);""")
    assert out["a"] == [0, 0, 1500, 1200] and out["b"] == [-700, -600, 1500, 1200]   # its edges stop at the viewer's
    assert out["c"][0] == -650                                                       # and it moves between them
    assert out["narrow"][0] == pytest.approx(10)      # 780 px wide in 800: still centred


@needs_node
def test_a_zoomed_figure_can_be_dragged_up_clear_of_the_bars(tmp_path):
    out = _zoom(tmp_path, """
      const drag = (dx, dy) => { stage.on.pointerdown(ev({ pointerType: "mouse", pointerId: 1 }));
        if (stage.onpointermove) { stage.onpointermove(ev({ clientX: 400 + dx, clientY: 300 + dy })); tick(); stage.onpointerup(); } return box(); };
      const bottom = (b) => b[1] + b[3];
      barTop = 548; out.rest = drag(0, -5000);
      zoomBy(2); tick(); out.up = bottom(drag(0, -9000)); out.down = drag(0, 9000)[1]; out.left = drag(9000, 0)[0];
      out.right = (() => { const b = drag(-9000, 0); return b[0] + b[2]; })();
      fit(); zoomBy(1.04); tick(); out.little = bottom(drag(0, -9000)); out.back = (zoomBy(0.5), tick(), box());""")
    assert out["rest"] == out["back"] == [25, 0, 750, 600]       # at 100 %: centred, never moved
    assert out["up"] == pytest.approx(548) and out["little"] == pytest.approx(548), out   # the bottom edge at the bars' top
    assert out["down"] == 0 and out["left"] == 0 and out["right"] == 800, out      # the other edges stop at the viewer


MEASURE = r"""<script>
setTimeout(() => {
  const q = (s) => document.querySelector(s), box = (s) => { const b = q(s).getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
  const look = () => ({ open: !q("#versions").hidden, expanded: q("#bHist").getAttribute("aria-expanded"), stage: box(".stage"),
                        strip: box("#versions"), shown: q(".pane .cap").textContent });
  const key = (k) => document.body.dispatchEvent(new KeyboardEvent("keydown", { key: k, bubbles: true }));
  const out = { H: innerHeight, closed: look(), view: box(".view"), hist: box(".histbar"), zoom: box(".zoombar"),
                heights: [...document.querySelectorAll(".bar .btn")].filter((b) => b.offsetParent).map((b) => b.offsetHeight),
                finish: q("#tSave").textContent };
  key("ArrowLeft"); out.left = look();
  q("#bHist").click(); out.opened = look();
  const card = [...document.querySelectorAll(".vcard")][3];
  card.dispatchEvent(new MouseEvent("click", { bubbles: true, shiftKey: true })); out.shift = look(); out.panes = document.querySelectorAll(".pane").length;
  key("v"); out.again = look();
  for (let i = 0; i < 4; i++) zoomBy(1.25);
  Z.py = -9999; applyZoom(); out.raised = [box(".layer")[3], box(".zoombar")[1]];   // as far up as it goes
  document.body.insertAdjacentHTML("beforeend", `<pre id="geom">${JSON.stringify(out)}</pre>`);
}, 800);
</script>"""


def _draw(tmp_path, size):
    (tmp_path / "out" / "demo").mkdir(parents=True, exist_ok=True)
    html = static.build(tmp_path / "fr", "demo", "26_12_19a", tmp_path / "out").read_text(encoding="utf-8")
    m = re.search(r'(<script id="tg-data" type="application/json">)(.*?)(</script>)', html, re.S)
    model = {**json.loads(m.group(2)), "proposals": [], "figures": FIGURES}
    old = {"tg-review-reviewer": "Test", "tg-review-strip": "1"}                  # a browser that used 0.1.12
    pre = "<script>" + "".join(f"localStorage.setItem({json.dumps(k)}, {json.dumps(v)});" for k, v in old.items()) + "</script>"
    html = html[:m.start()] + m.group(1) + json.dumps(model).replace("</", "<\\/") + m.group(3) + html[m.end():]
    page = tmp_path / "history.html"
    page.write_text(html.replace("<body>", "<body>" + pre, 1).replace("</body>", MEASURE + "</body>"), encoding="utf-8")
    run = subprocess.run([BROWSER, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp_path / 'profile'}",
                          f"--window-size={size}", "--virtual-time-budget=4000", "--allow-file-access-from-files", "--dump-dom",
                          page.as_uri() + "#demo-f1"], capture_output=True, text=True, encoding="utf-8", timeout=120)
    g = re.findall(r'<pre id="geom">(\{.*?)</pre>', run.stdout, re.S)
    assert g, run.stderr[-2000:]
    return json.loads(g[-1].replace("&quot;", '"').replace("&amp;", "&"))


@needs_browser
@pytest.mark.parametrize("size,height", [("1280,800", 30), ("1024,768", 30), ("500,812", 44)], ids=["desktop", "narrow", "phone"])
def test_the_history_opens_below_the_figure(tmp_path, size, height):
    g = _draw(tmp_path, size)
    assert not g["closed"]["open"] and g["closed"]["expanded"] == "false"                # closed at first
    assert g["left"]["shown"].startswith("r27") and not g["left"]["open"]                # the arrows work with it closed
    assert g["opened"]["open"] and g["opened"]["expanded"] == "true"
    assert g["opened"]["strip"][1] >= g["opened"]["stage"][3], g                         # below the figure, never on it
    if height == 30:                                                                      # the viewer gives up the height
        assert g["opened"]["strip"][3] <= g["H"] and g["opened"]["stage"][3] < g["closed"]["stage"][3], g
    assert g["shift"]["shown"].startswith("r4 ") and g["panes"] == 1                     # Shift+click only chooses
    assert not g["again"]["open"]                                                         # V closes it
    v, h, z = g["view"], g["hist"], g["zoom"]
    assert h[0] - v[0] == pytest.approx(v[2] - z[2], abs=1) and h[1::2] == pytest.approx(z[1::2], abs=1), g   # mirrored
    assert g["raised"][0] == pytest.approx(g["raised"][1], abs=1), g                     # zoomed: its bottom clears the bars
    assert set(g["heights"]) == {height} and g["finish"] == "Finish round…", g           # 44 px on the phone layout only

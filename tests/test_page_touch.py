"""On a phone the page would once not scroll when a finger started on a figure, and
each figure sat in a white band about 1,000 px tall. The page's own stage code runs here in Node on stand-in elements,
with the sizes measured on the phone layout (375 px wide: stage 350 px wide, #content 2,514 px tall, image 1600 x 1308)."""

import json
import re
import shutil
import subprocess

import pytest

from lienzo.review import static

NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="Node is not installed")

STUBS = r"""
let Z = { z: 1, px: 0, py: 0 }, marking = false;
const requestAnimationFrame = (f) => f();
const typing = () => false, drawRegions = () => {}, startRegion = () => "region";
function el(extra) { return Object.assign({ style: {}, on: {}, classList: { toggle() {}, add() {}, remove() {} },
  addEventListener(t, f) { this.on[t] = f; }, setPointerCapture() {} }, extra); }
const layer = el({}), img = { naturalWidth: 1600, naturalHeight: 1308 };
const stage = el({ clientWidth: 350, querySelector: (s) => (s === "img" ? img : layer),
  getBoundingClientRect() { return { left: 0, top: 900, width: 350, height: this.clientHeight }; } });
Object.defineProperty(stage, "clientHeight", { get() {        // a set height, else the width through the aspect ratio
  const r = (this.style.aspectRatio || "").split(" / ").map(Number);
  return Math.floor(parseFloat(this.style.height) || (r.length === 2 ? 350 * r[1] / r[0] : 0)); } });
const content = { clientHeight: 2514, scrollTop: 0, getBoundingClientRect: () => ({ top: 0 }) };
let OVERFLOW = "visible";
const getComputedStyle = (e) => (e === content ? { overflowY: OVERFLOW, paddingBottom: "32px" } : {});
const document = { querySelectorAll: () => [stage] };
const $ = (id) => (id === "content" ? content : null);
const ev = (o) => Object.assign({ cancelable: true, button: 0, prevented: false, preventDefault() { this.prevented = true; } }, o);
const t = (x, y) => ({ clientX: x, clientY: y });
"""


def _run(tmp_path, body):
    html = static.PAGE.read_text(encoding="utf-8")
    code = html[html.index("const ZOOM_MAX"):html.index("function startRegion(")]
    (tmp_path / "s.js").write_text(STUBS + code + body, encoding="utf-8")
    run = subprocess.run([NODE, str(tmp_path / "s.js")], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


@needs_node
def test_on_the_phone_the_frame_takes_the_images_own_shape(tmp_path):
    out = _run(tmp_path, """
      stage.style.height = "1581px";                              // what the old code left: 2,514 - 900 - 32 - 1
      sizeStages(); applyZoom();
      const phone = { h: stage.style.height, ar: stage.style.aspectRatio, top: layer.style.top, lh: layer.style.height };
      OVERFLOW = "auto"; sizeStages(); const desk = { h: stage.style.height, ar: stage.style.aspectRatio };
      process.stdout.write(JSON.stringify({ phone, desk }));""")
    assert out["phone"]["h"] == "" and out["phone"]["ar"] == "1600 / 1308"   # the frame takes the image's shape
    assert out["phone"]["top"] == "0px" and out["phone"]["lh"] == "286px"     # 350 x 1308 / 1600: no band above or below
    assert out["desk"] == {"h": f"{2514 - 900 - 32 - 1}px", "ar": ""}         # desktop: down to the pane's padding, as before


@needs_node
def test_one_finger_scrolls_and_two_fingers_zoom(tmp_path):
    out = _run(tmp_path, """
      sizeStages(); setupStage(stage);
      const down = ev({ pointerType: "touch", pointerId: 1 }); stage.on.pointerdown(down);
      const one = ev({ touches: [t(100, 1000)] }); stage.on.touchstart(one); stage.on.touchmove(ev({ touches: [t(100, 900)] }));
      const oneMove = ev({ touches: [t(100, 800)] }); stage.on.touchmove(oneMove);
      const z1 = Z.z;
      stage.on.touchstart(ev({ touches: [t(150, 1000), t(200, 1000)] }));
      const pinch = ev({ touches: [t(100, 1000), t(250, 1000)] }); stage.on.touchmove(pinch);
      const z2 = Z.z; stage.on.touchend(ev({ touches: [t(100, 1000)] }));
      const after = ev({ touches: [t(100, 900)] }); stage.on.touchmove(after);
      const mouse = ev({ pointerType: "mouse", pointerId: 2 }); stage.on.pointerdown(mouse);
      marking = true; const mark = ev({ pointerType: "touch", pointerId: 3 }); stage.on.pointerdown(mark);
      process.stdout.write(JSON.stringify({ down: down.prevented, one: oneMove.prevented, z1, pinch: pinch.prevented, z2,
        after: after.prevented, zEnd: Z.z, mouse: mouse.prevented, mark: mark.prevented }));""")
    assert not out["down"] and not out["one"] and out["z1"] == 1     # a finger on the figure is left to scroll the page
    assert out["pinch"] and out["z2"] == pytest.approx(3.0)            # 50 px apart -> 150 px apart: three times
    assert not out["after"] and out["zEnd"] == pytest.approx(3.0)      # one finger again: scrolls, zoom kept
    assert out["mouse"] and out["mark"]                                # the mouse, and marking a region, as before


def test_the_stage_lets_the_browser_scroll_vertically():
    css = (h := static.PAGE.read_text(encoding="utf-8"))[h.index("<style>"):h.index("</style>")]
    assert re.search(r"\.stage \{[^}]*touch-action: pan-y;", css)
    assert re.search(r"\.stage\.marking \{[^}]*touch-action: none;", css)
    phone = css[css.index("@media (max-width: 700px)"):]
    assert "min-height: 0" in re.search(r"\.stage \{([^}]*)\}", phone).group(1)   # the 300 px floor made a band too
    assert "overscroll-behavior-y: auto" in re.search(r"\.sidebar \{([^}]*)\}", phone).group(1)

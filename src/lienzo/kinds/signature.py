"""The engine's signature (T137, T138; proposal `style_proposal-26_12_10a-en.md`), set by the switch `signature`.
Since T140 (D174) `bold` is the default of every figure and profile: it draws S1-S9 below and B1-B6 further down.
`develop` (S1-S9 only, T137's prototype) and `current` (none of it, the look before T137) remain for comparison.
Nothing here changes a value.

- S1 the 1961 seam: the FAOSTAT years as a faint band behind the data, named once per figure (`faostat_band`);
- S2 ledger-rule panel heads: a hairline in data ink over every panel title, the width of the panel (`head_rule`);
- S3 range frames, joined since T146 (G6): the spines run over the plot's full limits and meet at the corner
  (`range_frame`); T137 had offset them 2.5 pt and cut them at the first and last tick, so an axis whose first tick
  falls after the data's start (1900 in a 1880-2013 plot) began there, apart from the other axis;
- S4 ghost context: the sibling series of a small multiple as context lines behind the panel's own (`ghosts`);
- S5 cut and halo: white hairline cuts between matrix rows (`row_cuts`) and a white halo under text over ink (`halo`);
- S7 margin callouts: italic note, hairline leader and a landing dot on the value it names (`callout`);
- S8 map furniture: a 30-degree graticule inside the globe outline (`graticule`) and disputed areas as a dotted
  outline (`disputed`).

T138 adds `signature=bold`, which keeps S1-S9 and changes what a reader sees first (proposal §6):
- B1 type: one family, ITC Franklin Gothic (installed with Windows/Office; embedding allowed, fsType 8), set by
  role after the figure is drawn (`retype`): Book for text and tabular numerals, Demi for heads, Heavy for panel
  letters, Medium Condensed for dense labels; missing glyphs fall back to Arial, then DejaVu Sans;
- B2 a top rule on every figure: 1.4 pt in data ink across the full width (`masthead`), G8's top gap above the
  highest ink; no title or figure number (T140: the caption carries them);
- B3 panel letters as chips: the bare letter in white Heavy on a data-ink square (`panel_letter`);
- B4 the 1961 seam as a mark: a FAOSTAT-grey bar on the time axis under 1961-2023 (`faostat_bar`) and a cool wash
  over the plot's FAOSTAT years drawn above the fills (`faostat_wash`), so it is never lost under them;
- B5 cool fills: members' light fill and context in one cool blue-grey family (`MEMBER_FILL`); small-multiple
  context as the range of the sibling series (`envelope`), lighter than the T137 ghost lines;
- B6 S10, provisional: evidence states shown in every figure whose layers allow them (`evidence_basis`): printed
  (solid), share-based (hatched, pending n.º 44), no data (plain grey, no hatch), converted (specimen).
"""

from __future__ import annotations

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np

from lienzo import pack, style

FAOSTAT_BAND = "#F1F3F5"      # S1: a cool grey lighter than COVERAGE_FILL, behind every other mark
OFFSET_PT = 0.0               # S3: gap between a range frame and its plot (2.5 pt until T146, G6: none)
HALO_PT = 1.6                 # S5: width of the white halo under a text that crosses ink
GRATICULE = "#E6E6E6"         # S8: graticule lines, lighter than any data or border
DISPUTED_LS = (0, (1.2, 1.2))  # S8: dotted outline of a disputed area


def on() -> bool:
    """True when the run asks for the developed signature (`--set signature=develop`, or `bold`, which builds on it)."""
    return style.switch("signature") in ("develop", "bold")


def bold() -> bool:
    """True for the second round (T138, `--set signature=bold`): the levers below, on top of S1-S9."""
    return style.switch("signature") == "bold"


def _span(ax: plt.Axes, x0: float, x1: float, **kw) -> None:
    """A full-height band from x0 to x1 in the axes' scaled x (after the axis scale, e.g. a split time axis)."""
    from matplotlib.patches import Rectangle

    from lienzo.kinds.axes import scaled_x
    ax.add_patch(Rectangle((x0, 0), x1 - x0, 1, transform=scaled_x(ax), lw=0, **kw))


def faostat_band(ax: plt.Axes, x0: float, x1: float) -> None:
    """S1: the FAOSTAT years (x0 to x1, in the axes' scaled x) as a faint band behind the data."""
    _span(ax, x0, x1, color=FAOSTAT_BAND, zorder=0.2)


def faostat_key(label: str = "FAOSTAT years, 1961-2023 (compressed)"):
    """S1: the band's bottom-legend key (a square with a hairline edge, as the band is near white)."""
    from lienzo.kinds.legend import square
    return square(label, FAOSTAT_BAND, edgecolor="#BDBDBD", linewidth=0.3)


def faostat_label(ax: plt.Axes, x0: float | None = None, x1: float | None = None) -> None:
    """S1: the band's name, once per figure, centred over it just above the plot (x in the axes' scaled x; by
    default the FAOSTAT segment that time_axis recorded)."""
    from lienzo.kinds.axes import scaled_x
    cs = pack.base_profile()  # the pack's base profile (T226)
    if x0 is None or x1 is None:
        x0, x1 = ax._tg_faostat
    ax.text((x0 + x1) / 2, 1.0, "FAOSTAT", transform=scaled_x(ax), ha="center", va="bottom",
            fontsize=cs.PT["note"], color=style.MUTED, fontstyle="italic", clip_on=False)


def head_rule(ax: plt.Axes) -> None:
    """S2: a hairline in data ink over the panel's title row, across the panel; the letter hangs in the margin to
    its left. Every panel opens on the same rule, like a line of a ledger."""
    cs = pack.base_profile()  # the pack's base profile (T226)
    pad = plt.rcParams["axes.titlepad"] + cs.PT["panel"] * 0.75 + 2.5  # 2.5 pt over the letter's cap height
    tr = ax.transAxes + plt.matplotlib.transforms.ScaledTranslation(0, pad / 72, ax.figure.dpi_scale_trans)
    ax.plot([0, 1], [1, 1], transform=tr, color=cs.DATA_INK, lw=cs.LW["rule"], solid_capstyle="butt",
            clip_on=False, zorder=5)


def range_frame(ax: plt.Axes, sides=("left", "bottom")) -> None:
    """S3 since T146 (G6): the spines over the plot's full limits, meeting at the corner (no offset, no bounds).
    T137's frame offset them and bounded them by the first and last tick: wherever the first tick came after the
    plot's edge, the axis line started late and stood apart from the other one (round 26_12_10a)."""
    for s in sides:
        sp = ax.spines[s]
        if sp.get_visible():  # unbounded: the spine follows the final limits (set_bounds would freeze today's)
            sp.set_position(("outward", OFFSET_PT))


def ghosts(ax: plt.Axes, x, series: list) -> None:
    """S4: the sibling series of a small multiple, each a context line behind the panel's own series."""
    cs = pack.base_profile()  # the pack's base profile (T226)
    for y in series:
        ax.plot(x, y, color=cs.CONTEXT_LINE, lw=cs.LW["grid"], zorder=2)


def halo(text) -> None:
    """S5: a white halo under a text that sits on data ink (no outline of its own)."""
    text.set_path_effects([pe.withStroke(linewidth=HALO_PT, foreground="white"), pe.Normal()])


def row_cuts(ax: plt.Axes, n: int) -> None:
    """S5: white hairline cuts between the n rows of a matrix drawn with rows at 0..n-1."""
    cs = pack.base_profile()  # the pack's base profile (T226)
    for k in range(n - 1):
        ax.axhline(k + 0.5, color="white", lw=cs.LW["grid"], zorder=3)


def callout(ax: plt.Axes, xy: tuple, xytext: tuple, text: str, *, ha: str = "left") -> None:
    """S7: a margin note in italic of the figure's one family, joined to the value it names by a hairline leader
    ending on a small landing dot. `xy` and `xytext` are in data units. At most two per panel."""
    cs = pack.base_profile()  # the pack's base profile (T226)
    ax.plot([xy[0]], [xy[1]], "o", ms=1.8, color=cs.DATA_INK, mec="white", mew=0.4, zorder=6)
    t = ax.annotate(text, xy, xytext=xytext, textcoords="data", ha=ha, va="center", fontsize=cs.PT["note"],
                    fontstyle="italic", color=style.TEXT, zorder=6,
                    arrowprops=dict(arrowstyle="-", lw=0.35, color=style.MUTED, shrinkA=1.5, shrinkB=1.2))
    halo(t)


def graticule(ax: plt.Axes, crs, step: int = 30, n: int = 361) -> None:
    """S8: meridians and parallels every `step` degrees, projected to `crs`, behind the land."""
    import geopandas as gpd
    from shapely.geometry import LineString
    lines = [LineString([(lon, lat) for lat in np.linspace(-90, 90, n)]) for lon in range(-180, 181, step)]
    lines += [LineString([(lon, lat) for lon in np.linspace(-180, 180, n)]) for lat in range(-90 + step, 90, step)]
    gpd.GeoSeries(lines, crs=4326).to_crs(crs).plot(ax=ax, color=GRATICULE, lw=0.3, zorder=0.5)


def disputed(ax: plt.Axes, areas) -> None:
    """S8: disputed and breakaway areas (Natural Earth, D173) as a dotted outline over the countries' fills; the
    fill stays the administering country's, so no value moves."""
    areas.boundary.plot(ax=ax, color=style.TEXT, lw=0.45, ls=DISPUTED_LS, zorder=4)


def specimen(ax: plt.Axes, row: dict, title: str, *, width_mm: float, height_mm: float, pt: float) -> None:
    """S9: a specimen card in a diagram: one real row of a table, column names over values in monospace, exactly as
    the layer holds them, on a light card opened by a data-ink bar. `ax` is laid out in millimetres (x right,
    y down) over width_mm x height_mm; the card fills it."""
    from matplotlib.patches import Rectangle

    from lienzo.kinds.diagram import MONO, PT_MM
    cs = pack.base_profile()  # the pack's base profile (T226)
    ax.set_xlim(0, width_mm)
    ax.set_ylim(height_mm, 0)
    ax.set_axis_off()
    ax.add_patch(Rectangle((0, 0), width_mm, height_mm, fc="#F7F7F7", ec="none", zorder=1))
    ax.add_patch(Rectangle((0, 0), 0.9, height_mm, fc=cs.DATA_INK, ec="none", zorder=2))
    line_mm = pt * PT_MM * 1.45
    ax.text(3, 1.2 + line_mm / 2, title, fontsize=pt, fontstyle="italic", color=style.TEXT, va="center",
            ha="left", zorder=3)
    char = pt * PT_MM * 0.60
    x = 3.0
    for name, value in row.items():
        ax.text(x, 1.2 + 1.5 * line_mm, name, fontsize=pt, family=MONO, color=style.MUTED, va="center", ha="left",
                zorder=3)
        ax.text(x, 1.2 + 2.5 * line_mm, value, fontsize=pt, family=MONO, color=style.TEXT, va="center", ha="left",
                zorder=3)
        x += (max(len(name), len(value)) + 2) * char
    if x > width_mm:
        raise ValueError(f"specimen row {x:.0f} mm wide, card {width_mm} mm")


# --- T138: signature=bold -------------------------------------------------------------------------------------------

FONT = {"book": "Franklin Gothic Book", "medium": "Franklin Gothic Medium", "demi": "Franklin Gothic Demi",
        "heavy": "Franklin Gothic Heavy", "cond": "Franklin Gothic Medium Cond"}
FALLBACK = ["Arial", "DejaVu Sans"]
MEMBER_FILL = "#E2E8EE"       # B5: the members' light fill, a cool step of the amount ramp's hue
ENVELOPE = "#C7D1DB"          # B5: range of the sibling series
WASH = "#CFCFCF"              # B4: wash over the FAOSTAT years (neutral, as FAOSTAT's grey), above fills, below lines
WASH_ALPHA = 0.45
BAR_PT = 2.6                  # B4: the FAOSTAT bar on the time axis
RULE_MM_ABOVE = 0.9           # B2: from the rule's centre to the figure's top edge (cut away by the saved box)
RULE_PT = 1.4                 # B2: the top rule's weight
OCEAN = "#EEF2F6"             # B5: the globe's body inside its outline (the whole globe is drawn)


def family(role: str) -> list[str]:
    return [FONT[role], *FALLBACK]


def coverage_fill() -> str:
    """A share's light fill: the cool member fill in bold, else the profile's COVERAGE_FILL."""
    cs = pack.base_profile()  # the pack's base profile (T226)
    return MEMBER_FILL if bold() else cs.COVERAGE_FILL


def evidence_basis(basis: str) -> str:
    """B6 (S10, provisional): in bold, a figure on the default basis shows the share-based figures as their own,
    hatched state («separate»); its numbers stay those of printed values («separate» counts as «exclude»)."""
    return "separate" if bold() and basis == "exclude" else basis


def faostat_bar(ax: plt.Axes, x0: float, x1: float) -> None:
    """B4: a FAOSTAT-grey bar on the x axis under the FAOSTAT years. On a drawn axis line it is centred on the line,
    standing out as much above as below it (round 26_12_10b: «que sobresalga tanto arriba como abajo del eje»);
    with no axis line (matrices) it sits just under the plot, its top edge on the plot's edge."""
    from matplotlib.transforms import ScaledTranslation

    cs = pack.base_profile()  # the pack's base profile (T226)
    from lienzo.kinds.axes import scaled_x
    down = OFFSET_PT if ax.spines["bottom"].get_visible() else OFFSET_PT + BAR_PT / 2
    tr = scaled_x(ax) + ScaledTranslation(0, -down / 72, ax.figure.dpi_scale_trans)
    ax.plot([x0, x1], [0, 0], transform=tr, color=cs.FAOSTAT, lw=BAR_PT, solid_capstyle="butt", clip_on=False,
            zorder=6)


def faostat_wash(ax: plt.Axes, x0: float, x1: float) -> None:
    """B4: a cool wash over the FAOSTAT years (the axes' scaled x), above fills and context, below the data lines."""
    _span(ax, x0, x1, color=WASH, alpha=WASH_ALPHA, zorder=3)


def faostat_bar_key(label: str = "FAOSTAT years, 1961-2023 (compressed; bar and grey wash)"):
    from lienzo.kinds.legend import line
    cs = pack.base_profile()  # the pack's base profile (T226)
    return line(label, cs.FAOSTAT, lw=BAR_PT, solid_capstyle="butt")


def envelope(ax: plt.Axes, x, series: list) -> None:
    """B5: the range (lowest to highest) of the sibling series of a small multiple, as one light band."""
    lo, hi = np.nanmin(np.vstack(series), axis=0), np.nanmax(np.vstack(series), axis=0)
    ax.fill_between(x, lo, hi, color=ENVELOPE, alpha=0.5, lw=0, zorder=2)


def chip(ax: plt.Axes, letter: str, size: float, offset_pt: float, ha: str = "right"):
    """B3: the panel letter as a chip, white Heavy on a data-ink square, `offset_pt` left of the axes (right-aligned
    to the title's start by default). Returns the annotation."""
    cs = pack.base_profile()  # the pack's base profile (T226)
    return ax.annotate(letter, xy=(0, 1), xycoords="axes fraction",
                       xytext=(-offset_pt, plt.rcParams["axes.titlepad"]), textcoords="offset points", ha=ha,
                       va="baseline", fontsize=size, color="white", family=family("heavy"),
                       bbox=dict(boxstyle="square,pad=0.22", fc=cs.DATA_INK, ec="none"), annotation_clip=False,
                       gid="tg-letter")


def retype(fig) -> None:
    """B1: every text of the drawn figure in the family's face for its role (monospace texts kept)."""
    import matplotlib.text as mtext
    from matplotlib.font_manager import weight_dict
    for t in fig.findobj(mtext.Text):
        fam = t.get_fontfamily()
        if not t.get_text() or any("Mono" in f or f in ("Consolas", "Courier New", "monospace") for f in fam):
            continue
        if t.get_gid() == "tg-letter":
            continue
        w = t.get_fontweight()
        w = weight_dict.get(w, 400) if isinstance(w, str) else w
        if w >= 600:
            role = "demi"
        elif t.get_fontstyle() != "normal":  # notes and callouts keep the Book italic
            role = "book"
        elif t.get_fontsize() <= 6.0 and any(c.isalpha() for c in t.get_text()):
            role = "cond"
        else:
            role = "book"
        t.set_fontfamily(family(role))
        t.set_fontweight("normal")


def masthead(fig) -> None:
    """B2 (T140): the figure's top rule, 1.4 pt in data ink across the full width. No title or figure number: the
    caption carries them (2026-12-10). G8 (T168): the rule's lower edge stands `spacing.TOP_GAP_MM` above the
    figure's highest ink, wherever the frozen layout left it, so blank above the content is cut and every figure
    has the same head. The figure's height becomes what that needs (under the stamp's line when there is a stamp);
    axes, legends and texts keep their size and their distance from the lower edge; figure-level texts anchored in
    the band at the top (stamp_mark, draft_mark) stay at the top, above the rule."""
    from lienzo import spacing
    cs = pack.base_profile()  # the pack's base profile (T226)
    w, h = fig.get_size_inches()
    # the band kept free at the top for stamps and notes (stamp_mark, draft_mark): its texts stay above the rule
    base = max(3.0 if getattr(fig, "_tg_stamped", None) else 0.0, getattr(fig, "_tg_bands", {}).get("top", 0.0))
    base = 0.0 if not getattr(fig, "_tg_stamped", None) and not any(t.get_position()[1] > 0.99 for t in fig.texts) \
        else base  # T146, G2: with nothing above it, the rule is the top edge (no reserved band)
    top_y = 1 - base / (h * 25.4) - 1e-9
    band = [t for t in fig.texts if t.get_position()[1] >= top_y]
    ink = spacing.ink_top_in(fig, hide=band)
    rule_in = (h if ink is None else ink) + spacing.TOP_GAP_MM / 25.4 + RULE_PT / 144
    H = rule_in + (RULE_MM_ABOVE + base) / 25.4
    k = h / H
    for ax in fig.axes:
        x, y, ww, hh = ax.get_position().bounds
        ax.set_position([x, y * k, ww, hh * k])
    for leg in fig.legends:
        bb = leg.get_bbox_to_anchor().transformed(fig.transFigure.inverted())
        leg.set_bbox_to_anchor((bb.x0, bb.y0 * k, bb.width, bb.height * k), transform=fig.transFigure)
    for t in fig.texts:
        if t not in band:
            x, y = t.get_position()
            t.set_position((x, y * k))
    fig.set_size_inches(w, H)
    rule = rule_in / H
    ln = plt.Line2D([-1, 2], [rule, rule], transform=fig.transFigure, color=cs.DATA_INK, lw=RULE_PT,
                    solid_capstyle="butt")  # wider than any image: the saved box cuts it at both sides
    ln.set_in_layout(False)  # the box is the content's, plus the rule on top
    fig.add_artist(ln)
    fig._tg_rule = rule  # T146, G2: export crops the image at the rule's top edge (export.save_box)

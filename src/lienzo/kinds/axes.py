"""Axis helpers shared by every kind: year axes, log axes with round ticks, recessive spines."""

from __future__ import annotations

from collections.abc import Sequence

import matplotlib.pyplot as plt
import numpy as np

from lienzo.kinds import signature


def year_axis(ax: plt.Axes, start: int, end: int, ticks: Sequence[int] | None = None, step: int = 50,
              pad: float = 0.5, labels: bool = True) -> None:
    """x axis over the years start..end (cells centred on whole years), ticks on round years."""
    ax.set_xlim(start - pad, end + pad)
    ticks = list(ticks) if ticks is not None else list(range(int(np.ceil(start / step) * step), end + 1, step))
    ax.set_xticks(ticks)
    if not labels:
        ax.tick_params(axis="x", labelbottom=False)


def log_axis(ax: plt.Axes, lo: float, hi: float, candidates: Sequence[float], axis: str = "y",
             pad: float = 0.04) -> list[float]:
    """Log scale between lo and hi (padded by a share of the log range), major ticks at the candidates inside it,
    labelled plainly (no powers of ten), no minor labels. Returns the ticks used."""
    l0, l1 = np.log10(lo), np.log10(hi)
    d = (l1 - l0) * pad
    lim = (10 ** (l0 - d), 10 ** (l1 + d))
    ticks = [t for t in candidates if lim[0] <= t <= lim[1]]
    fmt = plt.FuncFormatter(lambda v, _: f"{v:g}")
    if axis == "y":
        ax.set_yscale("log")
        ax.set_ylim(*lim)
        ax.set_yticks(ticks)
        ax.yaxis.set_major_formatter(fmt)
        ax.yaxis.set_minor_formatter(plt.NullFormatter())
    else:
        ax.set_xscale("log")
        ax.set_xlim(*lim)
        ax.set_xticks(ticks)
        ax.xaxis.set_major_formatter(fmt)
        ax.xaxis.set_minor_formatter(plt.NullFormatter())
    return ticks


def hide(ax: plt.Axes, *sides: str) -> None:
    """Hide spines (and their ticks) on the given sides: left, right, top, bottom."""
    for s in sides:
        ax.spines[s].set_visible(False)
        if s in ("left", "right"):
            ax.tick_params(axis="y", which="both", **{s: False, f"label{s}": False})
        else:
            ax.tick_params(axis="x", which="both", **{s: False, f"label{s}": False})


def hgrid(ax: plt.Axes, color: str = "#E8E8E8", lw: float = 0.35) -> None:
    """Light horizontal grid behind the data."""
    ax.grid(axis="y", color=color, lw=lw)
    ax.set_axisbelow(True)


# --- One time axis (T108, grammar rule 3; T146 G1) ----------------------------------------------------------------
# 1850-2023 with ticks every 25 years and «2023» at the end. Every time axis that crosses 1961 is split there (T146,
# G1, Fig. 1's «/ /» break): the years up to 1960 and from 1961 are two segments of one axis, apart by a blank
# break, with a «/» at each inner end; the FAOSTAT years carry the grey wash and the bar (B4). The break is a
# width on paper in proportion to its panel (G7, T163): GAP_REL of the panel's width, kept within GAP_MM, the same
# rule for every figure; converted to the axis's drawn years from the panel's width (`panel_mm`). Until T163 it was
# GAP_SHARE (3 %) of the axis's drawn years, which on paper ran from 1.5 mm in Fig. 5 to 5 mm in the wide panel of
# vs HYDE (round 26_12_10b: «busca una separación harmoniosa»).
# Where FAOSTAT is not the subject, 1961-2023 is also compressed to about 15 % of the drawn years. Nothing is
# resampled: only the x coordinate of 1961 onwards moves. Two ways in: data already drawn at compress(x) or
# split(x) (a linear axis, used by images), or data drawn in plain years (time_axis then sets a split scale).
BREAK = 1960.5
GAP_REL = 0.015          # G7: the break as a share of its panel's width on paper ...
GAP_MM = (1.4, 2.0)      # ... within these bounds (mm): no narrow panel crowds its «/ /», no wide one gapes
USABLE = 0.92            # share of a gridspec cell the constrained layout leaves to the plot (labels take the rest)


def panel_mm(ax: plt.Axes) -> float:
    """The panel's width on paper (mm), from its gridspec cell before the layout runs: the cell's share of the
    subplot area, times the figure width and USABLE. Panels of one column (shared x) get the same width."""
    fig, sp = ax.figure, ax.figure.subplotpars
    frac = ax.get_position(original=True).width / (sp.right - sp.left)
    return frac * fig.get_figwidth() * 25.4 * USABLE


def gap_mm(ax: plt.Axes) -> float:
    """G7: the break's width on paper for this panel."""
    return float(np.clip(GAP_REL * panel_mm(ax), *GAP_MM))


def compress_factor(y0: int = 1850, y1: int = 2023, share: float = 0.15) -> float:
    l1, l2 = BREAK - (y0 - 0.5), (y1 + 0.5) - BREAK
    return share * l1 / (l2 * (1 - share))


def _k(y0: int, y1: int, compressed: bool, share: float) -> float:
    return compress_factor(y0, y1, share) if compressed else 1.0


def gap_width(y0: int = 1850, y1: int = 2023, *, ax: plt.Axes, compressed: bool = True,
              share: float = 0.15) -> float:
    """The break's width in the drawn years of `ax`'s axis: gap_mm(ax) of the panel's width, from the pre-1961
    span and the post-1961 span as drawn (G1, G7). Zero when the axis does not cross 1961."""
    if not y0 <= 1961 <= y1:
        return 0.0
    drawn = (BREAK - (y0 - 0.5)) + ((y1 + 0.5) - BREAK) * _k(y0, y1, compressed, share)
    f = gap_mm(ax) / panel_mm(ax)
    return f * drawn / (1 - f)


def split(x, y0: int = 1850, y1: int = 2023, *, ax: plt.Axes, compressed: bool = False, share: float = 0.15):
    """x on the split time axis of `ax`: years up to 1960 unchanged; 1961 onwards moved past the break (and
    scaled when compressed)."""
    k, g = _k(y0, y1, compressed, share), gap_width(y0, y1, ax=ax, compressed=compressed, share=share)
    x = np.asarray(x, dtype=float)
    return np.where(x <= BREAK, x, BREAK + g + (x - BREAK) * k)


def compress(x, y0: int = 1850, y1: int = 2023, share: float = 0.15, *, ax: plt.Axes):
    """x on the compressed, split time axis of `ax` (years up to 1960 unchanged; 1961 onwards past the break,
    scaled)."""
    return split(x, y0, y1, ax=ax, compressed=True, share=share)


def post_start(y0: int = 1850, y1: int = 2023, *, ax: plt.Axes, compressed: bool = True, share: float = 0.15) -> float:
    """Where 1961's cell starts on `ax`'s split axis drawn at split()/compress() coordinates."""
    return BREAK + gap_width(y0, y1, ax=ax, compressed=compressed, share=share)


def _unsplit(u, y0, y1, compressed, share, ax):
    k, g = _k(y0, y1, compressed, share), gap_width(y0, y1, ax=ax, compressed=compressed, share=share)
    u = np.asarray(u, dtype=float)
    return np.where(u <= BREAK, u, np.where(u < BREAK + g, BREAK, BREAK + (u - BREAK - g) / k))


def time_axis(ax: plt.Axes, y0: int = 1850, y1: int = 2023, *, compressed: bool = False, rule: bool = True,
              labels: bool = True, share: float = 0.15, step: int = 25, mapped: bool | None = None) -> None:
    """The set's time axis on `ax`. `mapped`: the data are already drawn at split()/compress() coordinates (the
    default when compressed); otherwise they are in plain years and the axis gets a split scale."""
    mapped = compressed if mapped is None else mapped
    crosses = y0 <= 1961 <= y1
    if compressed:
        ticks = [t for t in range(int(np.ceil(y0 / step) * step), 1961, step)] + [y1]
    else:
        ticks = [t for t in range(int(np.ceil(y0 / step) * step), y1 + 1, step)]
        if not ticks:  # a span shorter than the step with no round year in it: its two ends (T190, P11)
            ticks = sorted({y0, y1})
        elif y1 not in ticks and y1 - ticks[-1] >= 0.6 * step:
            ticks.append(y1)
        elif y1 not in ticks and y1 > ticks[-1]:
            ticks[-1] = y1  # «2023» at the end, in place of a round year too close to it
    if crosses and mapped:
        ax.set_xlim(y0 - 0.5, float(split(y1 + 0.5, y0, y1, ax=ax, compressed=compressed, share=share)))
        ax.set_xticks([float(split(t, y0, y1, ax=ax, compressed=compressed, share=share)) for t in ticks],
                      [str(t) for t in ticks])
    else:
        if crosses:  # plain years on a split scale (G1)
            ax.set_xscale("function", functions=(
                lambda x: split(x, y0, y1, ax=ax, compressed=compressed, share=share),
                lambda u: _unsplit(u, y0, y1, compressed, share, ax)))
        ax.set_xlim(y0 - 0.5, y1 + 0.5)
        ax.set_xticks(ticks, [str(t) for t in ticks])
        ax.xaxis.set_minor_locator(plt.NullLocator())
    if not labels:
        ax.tick_params(axis="x", labelbottom=False)
    if signature.on():
        signature.range_frame(ax)
    if not crosses:
        return
    # Everything below is drawn in the axis's scaled x (years up to 1960; the break; then the FAOSTAT years).
    x0 = BREAK + gap_width(y0, y1, ax=ax, compressed=compressed, share=share)
    x1 = float(split(y1 + 0.5, y0, y1, ax=ax, compressed=compressed, share=share))
    ax._tg_faostat = (x0, x1)  # for figure code: the FAOSTAT segment, in the axis's scaled x
    if rule:
        if signature.bold():  # B4: a wash over the FAOSTAT years, above the fills
            signature.faostat_wash(ax, x0, x1)
        elif signature.on():  # S1: the seam as a band
            signature.faostat_band(ax, x0, x1)
        else:  # signature=current (comparison only): the thin 1961 rule
            rule_1961(ax)
    if signature.bold():  # B4: the FAOSTAT bar on the axis, also under matrices
        signature.faostat_bar(ax, x0, x1)
    split_break(ax, BREAK, x0)


def scaled_x(ax: plt.Axes):
    """Transform with x in the axes' scaled coordinates (data after the axis scale) and y in axes fraction."""
    from matplotlib.transforms import blended_transform_factory
    return blended_transform_factory(ax.transLimits + ax.transAxes, ax.transAxes)


SLASH_PT = 5.0      # the «/» marks at the break's ends, at most (Fig. 1's size) ...
SLASH_SHARE = 0.9   # ... else this share of the break, so the two marks stay apart in a narrow one


def split_break(ax: plt.Axes, a: float, b: float) -> None:
    """G1: the break between a and b (scaled x): blank over the plot (nothing is drawn across it), the bottom axis
    line in two segments, and a «/» at each inner end, as in Fig. 1."""
    from matplotlib.patches import Rectangle

    from lienzo import style
    tr = scaled_x(ax)
    ax.add_patch(Rectangle((a, 0), b - a, 1, transform=tr, fc="white", ec="none", lw=0, zorder=5.5))
    # and the antialiased bottom edge of fills, which runs a hair below the plot (T163: a pale line across the break)
    ax.plot([a, b], [0, 0], transform=tr, color="white", lw=1.2, solid_capstyle="butt", clip_on=False, zorder=5.55)
    sp = ax.spines["bottom"]
    if not sp.get_visible():
        return
    lo, hi = sorted(ax.transScale.transform([[v, 0] for v in ax.get_xlim()])[:, 0])
    col, lw = sp.get_edgecolor(), sp.get_linewidth()
    sp.set_visible(False)
    for s, e in ((lo, a), (b, hi)):
        ax.plot([s, e], [0, 0], transform=tr, color=col, lw=lw, solid_capstyle="butt", clip_on=False, zorder=5.6)
    ms = min(SLASH_PT, SLASH_SHARE * gap_mm(ax) / 25.4 * 72)  # G7: the «/ /» in proportion to the break
    ax.plot([a, b], [0, 0], transform=tr, marker=[(-1, -1.6), (1, 1.6)], markersize=ms, ls="none", mec=style.MUTED,
            mew=0.6, clip_on=False, zorder=6.5)


def rule_1961(ax: plt.Axes) -> None:
    """The thin rule between 1960 and 1961 (where the source regime changes), behind the data."""
    from lienzo import style
    ax.axvline(BREAK, color=style.MUTED, lw=0.35, ls=(0, (1, 1.2)), zorder=0.5)


def decade_axis(ax: plt.Axes, decades: Sequence[int], positions: Sequence[float] | None = None,
                every: int = 1) -> None:
    """Decades labelled «1850s», horizontal; with every = 2 only every other label is written."""
    pos = list(positions) if positions is not None else list(decades)
    ax.set_xticks(pos, [f"{d}s" if k % every == 0 else "" for k, d in enumerate(decades)], rotation=0)

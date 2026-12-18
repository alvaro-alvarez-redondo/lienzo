"""Flow (Sankey) diagrams of counts: nodes stacked in columns, bands between them as wide as the count they carry.

The primitive checks conservation before drawing: a node's inflows sum to its value when it has any, and its
outflows sum to its value when it has any. A node may be drawn «not to scale» (capped height with a break mark)
when its count would dwarf the rest; its true value is still the one checked and labelled.
"""

from __future__ import annotations

from dataclasses import dataclass

import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path

from lienzo import style


@dataclass
class Node:
    id: str
    column: int
    value: float
    label: str
    color: str = "#9A9A9A"
    cap: float | None = None      # draw at most this tall (data units), marked «not to scale»
    hatch: str | None = None


class FlowError(ValueError):
    pass


def check(nodes: list[Node], flows: list[tuple[str, str, float]], tol: float = 0.0) -> dict:
    """Conservation at every node. Returns {node id: (in, out)}; raises FlowError on any imbalance."""
    ids = {n.id: n for n in nodes}
    io = {k: [0.0, 0.0, 0, 0] for k in ids}
    for s, d, v in flows:
        if s not in ids or d not in ids:
            raise FlowError(f"flow {s} -> {d}: unknown node")
        if v < 0:
            raise FlowError(f"flow {s} -> {d}: negative value {v}")
        if ids[d].column <= ids[s].column:
            raise FlowError(f"flow {s} -> {d} does not go to a later column")
        io[s][1] += v
        io[s][3] += 1
        io[d][0] += v
        io[d][2] += 1
    for k, (i, o, ni, no) in io.items():
        val = ids[k].value
        if ni and abs(i - val) > tol:
            raise FlowError(f"node {k}: inflows {i:,} != value {val:,}")
        if no and abs(o - val) > tol:
            raise FlowError(f"node {k}: outflows {o:,} != value {val:,}")
    return {k: (v[0], v[1]) for k, v in io.items()}


def _band(ax, x0, y0a, y0b, x1, y1a, y1b, color, alpha):
    """A band from the segment [y0a, y0b] at x0 to [y1a, y1b] at x1, with smooth (cubic) edges."""
    xm = (x0 + x1) / 2
    verts = [(x0, y0a), (xm, y0a), (xm, y1a), (x1, y1a), (x1, y1b), (xm, y1b), (xm, y0b), (x0, y0b), (x0, y0a)]
    codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
             Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), fc=color, ec="none", alpha=alpha, lw=0, zorder=1))


def sankey(ax: plt.Axes, nodes: list[Node], flows: list[tuple[str, str, float]], *, node_w: float = 0.08,
           gap: float | None = None, band_alpha: float = 0.35, band_color: str | None = None,
           label_pt: float | None = None, label_side: dict | None = None, label_box: bool = False, fmt=lambda v: f"{v:,.0f}") -> dict:
    """Draw a Sankey of counts on `ax` (x: columns 0..n-1; y: counts, top down). `label_side` maps node ids to
    'left' or 'right' (default right of the node, left for the last column). Bands take the colour of their source
    node unless band_color is given. Returns {node id: (x, y_top, height_drawn)}."""
    check(nodes, flows)
    by = {n.id: n for n in nodes}
    drawn = {n.id: (min(n.value, n.cap) if n.cap is not None else n.value) for n in nodes}
    # A band out of a capped node shrinks with it; a capped node that has inflows is as tall as their drawn sum.
    scale = {}
    for s, d, v in flows:
        f = 1.0
        if by[s].cap is not None and by[s].value > 0:
            f = min(f, drawn[s] / by[s].value)
        scale[(s, d)] = v * f
    for n in nodes:
        ins = [scale[(s, d)] for s, d, _ in flows if d == n.id]
        if ins and n.cap is not None:
            drawn[n.id] = sum(ins)
    cols = sorted({n.column for n in nodes})
    totals = {c: sum(drawn[n.id] for n in nodes if n.column == c) for c in cols}
    top = max(totals.values())
    gap = gap if gap is not None else top * 0.04
    pos = {}
    for c in cols:
        y = 0.0
        for n in [n for n in nodes if n.column == c]:
            pos[n.id] = (c, y, drawn[n.id])
            y += drawn[n.id] + gap
    height = max(p[1] + p[2] for p in pos.values())
    # Each node stacks its outflows in the order of their targets (top down) and its inflows in the order of their
    # sources, so bands do not cross needlessly.
    start_out, start_in = {}, {}
    for k in pos:
        y = pos[k][1]
        for s, d, v in sorted([f for f in flows if f[0] == k], key=lambda f: (pos[f[1]][1], pos[f[1]][0])):
            start_out[(s, d)] = y
            y += scale[(s, d)]
        y = pos[k][1]
        for s, d, v in sorted([f for f in flows if f[1] == k], key=lambda f: (pos[f[0]][1], pos[f[0]][0])):
            start_in[(s, d)] = y
            y += scale[(s, d)]
    for s, d, v in flows:
        w = scale[(s, d)]
        xs, ys, _ = pos[s]
        xd, yd, _ = pos[d]
        a, b = start_out[(s, d)], start_in[(s, d)]
        _band(ax, xs + node_w / 2, a, a + w, xd - node_w / 2, b, b + w, band_color or by[s].color, band_alpha)
    lp = label_pt or plt.rcParams["font.size"]
    last = cols[-1]
    for n in nodes:
        x, y, h = pos[n.id]
        ax.add_patch(Rectangle((x - node_w / 2, y), node_w, max(h, height * 0.002), fc=n.color, ec="none",
                               hatch=n.hatch, zorder=3))
        if n.cap is not None and n.value > n.cap:  # break mark across the capped node
            yb = y + h * 0.5
            for c, w in (("white", 2.2), (style.TEXT, 0.5)):
                ax.plot([x - node_w * 0.6, x + node_w * 0.6], [yb - height * 0.012, yb + height * 0.012], color=c,
                        lw=w, zorder=4 if c == "white" else 5, solid_capstyle="butt")
        side = (label_side or {}).get(n.id, "left" if n.column == last else "right")
        dx = node_w * 0.9 if side == "right" else -node_w * 0.9
        ax.text(x + dx, y + h / 2, f"{n.label}\n{fmt(n.value)}" + (" (not to scale)" if n.cap is not None
                                                                       and n.value > n.cap else ""),
                ha="left" if side == "right" else "right", va="center", fontsize=lp, color=style.TEXT, zorder=6,
                linespacing=1.15, bbox=dict(fc="white", ec="none", alpha=0.75, pad=0.8) if label_box else None)
    ax.set_ylim(height * 1.01, -height * 0.01)
    ax.set_xlim(cols[0] - 0.1, cols[-1] + 0.1)
    ax.set_axis_off()
    return pos


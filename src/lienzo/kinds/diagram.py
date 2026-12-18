"""Schematic diagrams: boxes with a title and rows, labelled arrows between box sides, and dashed groups around
boxes. Positions are in millimetres from the top-left corner of the axes, so a diagram is laid out at print size.
Reusable for any schema (data models, file layouts, processing steps); nothing here knows about one figure.

A box row is a (kind, content) pair:
- ("head", text): a small bold heading inside the box (e.g. a column group);
- ("text", text): plain text, wrapped to the box width;
- ("code", [names]): names in a monospace face, wrapped as a run separated by commas;
- ("note", text): muted italic text, wrapped.
A name or text ending in the box's `flag` mark (default «†») is drawn in the flag colour (e.g. «to be confirmed»).
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass, field

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

from lienzo import style

PT_MM = 25.4 / 72
MONO = ["Consolas", "DejaVu Sans Mono", "Courier New", "monospace"]


@dataclass
class Box:
    id: str
    x: float                      # mm from the left
    y: float                      # mm from the top
    w: float                      # mm
    title: str
    rows: list = field(default_factory=list)
    subtitle: str | None = None
    head: str = "#EDEDED"         # fill of the title band
    fill: str = "#FFFFFF"
    edge: str = style.TEXT
    dashed: bool = False          # dashed outline: the box as a whole is not fixed yet
    min_h: float = 0.0
    h: float = 0.0                # computed

    def side(self, s: str, f: float = 0.5) -> tuple[float, float]:
        """A point on side s (l, r, t, b) at fraction f along it (from top or left)."""
        if s == "l":
            return self.x, self.y + f * self.h
        if s == "r":
            return self.x + self.w, self.y + f * self.h
        if s == "t":
            return self.x + f * self.w, self.y
        return self.x + f * self.w, self.y + self.h


@dataclass
class Arrow:
    src: str
    dst: str
    label: str | None = None
    src_side: str = "r"
    dst_side: str = "l"
    src_at: float = 0.5
    dst_at: float = 0.5
    bend: float = 0.0             # 0 straight; otherwise the arc's curvature (matplotlib arc3 rad)
    dashed: bool = False
    both: bool = False            # a two-way link
    label_at: float = 0.5         # where along the arrow the label sits
    label_dy: float = 0.0         # mm, shift of the label
    dst_dx: float = 0.0           # mm, shift of the end point (e.g. to stop at a group's border)


@dataclass
class Group:
    ids: list[str]
    label: str
    pad: float = 2.5
    dashed: bool = True


@dataclass
class Layout:
    boxes: dict
    width_mm: float
    height_mm: float


def _wrap_run(names: list[str], chars: int) -> list[list[str]]:
    lines, cur, n = [], [], 0
    for nm in names:
        add = len(nm) + (3 if cur else 0)
        if cur and n + add > chars:
            lines.append(cur)
            cur, n = [], 0
            add = len(nm)
        cur.append(nm)
        n += add
    if cur:
        lines.append(cur)
    return lines


def _lines(box: Box, pt: float) -> list[tuple[str, object]]:
    """Wrap every row to the box width (character estimate at the given size)."""
    inner = box.w - 3.0
    sans = int(inner / (pt * PT_MM * 0.52))
    mono = int(inner / (pt * PT_MM * 0.60))
    out = []
    for kind, content in box.rows:
        if kind == "code":
            out += [("code", ln) for ln in _wrap_run(list(content), mono)]
        elif kind == "head":
            out.append(("head", content))
        else:
            out += [(kind, ln) for ln in textwrap.wrap(content, sans)]
    return out


def diagram(ax: plt.Axes, boxes: list[Box], arrows: list[Arrow] = (), groups: list[Group] = (), *,
            width_mm: float, height_mm: float, pt: float = 6.5, title_pt: float | None = None,
            flag: str = "†", flag_color: str = style.TEXT, line: float = 1.45, lw: float = 0.5,
            flag_hatch: str | None = None, hatch_color: str = "#8C8C8C", ink: str = style.TEXT) -> Layout:
    """Draw boxes, groups and arrows on `ax`, whose data units become millimetres (origin top-left). Box heights
    follow their rows. Rows and names ending in `flag` are «pending»: with flag_hatch the row gets a hatched band
    behind it (one sign for pending across a figure set), otherwise the flag colour. Returns the layout."""
    title_pt = title_pt or pt + 0.5
    row_mm = pt * PT_MM * line
    ax.set_xlim(0, width_mm)
    ax.set_ylim(height_mm, 0)
    ax.set_aspect("equal")
    ax.set_axis_off()
    by_id = {}
    for b in boxes:
        lines = _lines(b, pt)
        head_mm = title_pt * PT_MM * line + (pt * PT_MM * line if b.subtitle else 0) + 1.6
        b.h = max(b.min_h, head_mm + len(lines) * row_mm + 1.6)
        by_id[b.id] = b
        ls = (0, (3, 2)) if b.dashed else "-"
        ax.add_patch(FancyBboxPatch((b.x, b.y), b.w, b.h, boxstyle="square,pad=0", fc=b.fill,
                                    ec=b.edge, lw=lw, ls=ls, zorder=3))
        ax.add_patch(FancyBboxPatch((b.x, b.y), b.w, head_mm, boxstyle="square,pad=0", fc=b.head,
                                    ec="none", zorder=3.1))
        ax.plot([b.x, b.x + b.w], [b.y + head_mm, b.y + head_mm], color=b.edge, lw=lw * 0.6, zorder=3.2)
        ty = b.y + 0.9 + title_pt * PT_MM * 0.5 * line
        ax.text(b.x + 1.5, ty, b.title, fontsize=title_pt, fontweight="bold", va="center", ha="left",
                color=style.TEXT, zorder=4)
        if b.subtitle:
            ax.text(b.x + 1.5, ty + row_mm * 0.95, b.subtitle, fontsize=pt, va="center", ha="left", color=style.MUTED,
                    zorder=4, fontstyle="italic")
        y = b.y + head_mm + 0.8 + row_mm / 2
        for kind, content in lines:
            pending = (content.endswith(flag) if isinstance(content, str)
                       else any(str(n).endswith(flag) for n in content))
            if pending and flag_hatch:
                ax.add_patch(Rectangle((b.x + 0.6, y - row_mm / 2 + 0.15), b.w - 1.2, row_mm - 0.3, fill=False,
                                       hatch=flag_hatch, ec=hatch_color, lw=0, zorder=3.5))
            if kind == "code":
                x = b.x + 1.5
                for k, nm in enumerate(content):
                    txt = (", " if k else "") + nm
                    color = flag_color if nm.endswith(flag) else style.TEXT
                    ax.text(x, y, txt, fontsize=pt, family=MONO, va="center", ha="left", color=color, zorder=4)
                    x += (len(txt) + 1) * pt * PT_MM * 0.60
            else:
                kw = {"head": dict(fontweight="bold", color=style.TEXT),
                      "note": dict(fontstyle="italic", color=style.MUTED),
                      "text": dict(color=style.TEXT)}[kind]
                if content.endswith(flag):
                    kw["color"] = flag_color
                ax.text(b.x + 1.5, y, content, fontsize=pt, va="center", ha="left", zorder=4, **kw)
            y += row_mm
    for g in groups:
        mem = [by_id[i] for i in g.ids]
        x0 = min(b.x for b in mem) - g.pad
        y0 = min(b.y for b in mem) - g.pad - pt * PT_MM * 1.6
        x1 = max(b.x + b.w for b in mem) + g.pad
        y1 = max(b.y + b.h for b in mem) + g.pad
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="square,pad=0", fc="none",
                                    ec=style.MUTED, lw=lw * 0.8, ls=(0, (4, 2)) if g.dashed else "-", zorder=1))
        ax.text(x0 + 1.5, y0 + pt * PT_MM * 0.95, g.label, fontsize=pt + 0.5, fontweight="bold", va="center",
                ha="left", color=style.MUTED, zorder=2)
    for a in arrows:
        p0 = by_id[a.src].side(a.src_side, a.src_at)
        p1 = by_id[a.dst].side(a.dst_side, a.dst_at)
        p1 = (p1[0] + a.dst_dx, p1[1])
        arrowstyle = "<|-|>" if a.both else "-|>"
        ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=arrowstyle, mutation_scale=5, lw=lw, color=ink,
                                     connectionstyle=f"arc3,rad={a.bend}", ls=(0, (3, 2)) if a.dashed else "-",
                                     shrinkA=0.5, shrinkB=0.5, zorder=5))
        if a.label:
            mx = p0[0] + (p1[0] - p0[0]) * a.label_at
            my = p0[1] + (p1[1] - p0[1]) * a.label_at + a.label_dy
            ax.text(mx, my, a.label, fontsize=pt, ha="center", va="center", color=style.TEXT, zorder=6,
                    bbox=dict(fc="white", ec="none", pad=0.6))
    return Layout(by_id, width_mm, height_mm)

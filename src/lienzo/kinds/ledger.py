"""Drill-down ledger: one full-width bar per stage of a process, each split in proportion to its parts. The part
carried forward is joined by thin guide lines to the next bar, which expands it to full width (or to the segment it
becomes, when the next stage adds parts from elsewhere); parts set aside end in labelled stubs below their bar.

Counts are checked before drawing: every bar's parts sum to its total, and the part carried forward equals the
segment it becomes in the next bar. Nothing is drawn to a common scale across bars: each bar is its own 100 %.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import matplotlib.pyplot as plt

from lienzo import style


@dataclass
class Part:
    label: str
    value: float
    color: str
    kind: str = "kept"         # kept (carried forward) | aside (set aside, stub) | added (enters from elsewhere)
    text: str = style.TEXT     # label colour inside the bar
    hatch: str | None = None   # «pending» or «not traced» parts carry the set's one hatch


@dataclass
class Stage:
    title: str                 # e.g. «Extracted observations»
    tag: str                   # e.g. «DD1-DD3»
    parts: list = field(default_factory=list)
    into: int | None = None    # index of the part of the NEXT stage that this stage's kept part becomes

    @property
    def total(self) -> float:
        return sum(p.value for p in self.parts)


class LedgerError(ValueError):
    pass


def check(stages: list[Stage]) -> None:
    for k, s in enumerate(stages):
        kept = [p for p in s.parts if p.kind == "kept"]
        if k < len(stages) - 1:
            if len(kept) != 1:
                raise LedgerError(f"stage {k} ({s.title}): exactly one part must be carried forward")
            target = stages[k + 1].parts[s.into if s.into is not None else 0]
            nxt_total = stages[k + 1].total if s.into is None else target.value
            if abs(kept[0].value - nxt_total) > 1e-9:
                raise LedgerError(f"stage {k} ({s.title}): carried forward {kept[0].value:,} != "
                                  f"{'next total' if s.into is None else target.label} {nxt_total:,}")
        if any(p.value < 0 for p in s.parts):
            raise LedgerError(f"stage {k}: negative part")


def ledger(ax: plt.Axes, stages: list[Stage], *, bar_h: float = 1.0, gap: float = 1.6, label_pt: float | None = None,
           min_inside: float = 0.09, fmt=lambda v: f"{v:,.0f}", stub_drop: float = 0.42) -> dict:
    """Draw the ledger on `ax` (x 0-1 per bar, y top down). Returns {stage index: [(x0, x1) per part]}."""
    check(stages)
    lp = label_pt or plt.rcParams["font.size"]
    spans = {}
    y = 0.0
    for k, s in enumerate(stages):
        tot = s.total
        x = 0.0
        spans[k] = []
        box = dict(fc="white", ec="none", pad=0.6)  # guide lines pass behind the stage titles
        ax.text(0, y - 0.12, s.title, ha="left", va="bottom", fontsize=lp + 0.5, fontweight="bold", color=style.TEXT,
                bbox=box, zorder=4)
        ax.text(1, y - 0.12, f"{s.tag}, {fmt(tot)}", ha="right", va="bottom", fontsize=lp, color=style.MUTED,
                bbox=box, zorder=4)
        stubs = []
        for p in s.parts:
            w = p.value / tot if tot else 0
            ax.add_patch(plt.Rectangle((x, y), w, bar_h, fc=p.color, ec="white", lw=0.6, zorder=2))
            if p.hatch:
                ax.add_patch(plt.Rectangle((x, y), w, bar_h, fc="none", ec="#8C8C8C", lw=0, hatch=p.hatch, zorder=2.1))
            spans[k].append((x, x + w))
            if w >= min_inside:
                ax.text(x + w / 2, y + bar_h / 2, f"{p.label}\n{fmt(p.value)}", ha="center", va="center",
                        fontsize=lp, color=p.text, zorder=3, linespacing=1.1,
                        bbox=dict(fc=p.color, ec="none", pad=1.2) if p.hatch else None)
            else:
                stubs.append((x + w / 2, p))
            x += w
        for xs, p in stubs:  # small parts: a stub below the bar, its label beside it
            yd = y + bar_h + stub_drop
            ax.plot([xs, xs], [y + bar_h, yd], color=style.MUTED, lw=0.5, zorder=1)
            ax.text(xs, yd + 0.04, f"{p.label}: {fmt(p.value)}", ha="right" if xs > 0.6 else "left", va="top",
                    fontsize=lp, color=style.TEXT)
        y += bar_h + gap
    # Guide lines from the kept part of each bar to its expansion in the next one.
    y = 0.0
    for k, s in enumerate(stages[:-1]):
        i = next(i for i, p in enumerate(s.parts) if p.kind == "kept")
        x0, x1 = spans[k][i]
        t0, t1 = (0.0, 1.0) if s.into is None else spans[k + 1][s.into]
        ya, yb = y + bar_h, y + bar_h + gap
        for xa, xb in ((x0, t0), (x1, t1)):
            ax.plot([xa, xb], [ya, yb], color=style.MUTED, lw=0.5, ls=(0, (0.6, 1.4)), zorder=1)  # dotted guides
        y += bar_h + gap
    bottom = len(stages) * bar_h + (len(stages) - 1) * gap
    ax.set_xlim(-0.005, 1.005)
    ax.set_ylim(bottom + stub_drop + 0.45, -0.55)
    ax.set_axis_off()
    return spans

"""Stacked composition over an ordered x (decades, years, periods)."""

from __future__ import annotations

from collections.abc import Sequence

import matplotlib.pyplot as plt
import numpy as np
import polars as pl

from lienzo import style
from lienzo.kinds.marks import add_legend, legend_handles


def stacked_composition(ax: plt.Axes, data: pl.DataFrame, x: str, category: str, value: str, *,
                        order: Sequence[str], colors: Sequence[str], normalize: bool = False, width: float = 0.8,
                        xs: Sequence | None = None, x_labels: Sequence[str] | None = None,
                        legend_title: str | None = None, legend: dict | None = None):
    """Stacked bars, one per x, segments in `order` from the bottom. A category absent at some x adds nothing
    there (no value is invented). normalize=True draws each bar as shares of its total. A category outside
    `order` is an error. Returns the legend handles (top segment first, as stacked)."""
    unknown = set(data[category].unique().to_list()) - set(order)
    if unknown:
        raise ValueError(f"categories not in the order: {sorted(unknown)}")
    if len(colors) < len(order):  # a category without a colour would not be drawn (T190, P11)
        raise ValueError(f"{len(order)} categories but {len(colors)} colours")
    if data.select(x, category).is_duplicated().any():
        raise ValueError(f"duplicate ({x}, {category}) pairs in the data")
    xs = list(xs) if xs is not None else sorted(data[x].unique().to_list())
    xi = {v: i for i, v in enumerate(xs)}
    m = np.zeros((len(order), len(xs)))
    ci = {c: i for i, c in enumerate(order)}
    for xv, cv, vv in data.select(x, category, value).iter_rows():
        if xv in xi:
            m[ci[cv], xi[xv]] = vv
    if normalize:
        tot = m.sum(axis=0)
        m = np.divide(m, tot, out=np.zeros_like(m), where=tot > 0)
    pos = np.arange(len(xs))
    bottom = np.zeros(len(xs))
    for k, col in enumerate(colors[:len(order)]):
        ax.bar(pos, m[k], width, bottom=bottom, color=col, edgecolor=style.EDGE, linewidth=0.3)
        bottom += m[k]
    ax.set_xticks(pos, x_labels if x_labels is not None else [str(v) for v in xs])
    ax.set_xlim(-0.6, len(xs) - 0.4)
    ax.grid(axis="y", color="#E0E0E0", lw=0.4)
    ax.set_axisbelow(True)
    handles = legend_handles(list(order)[::-1], list(colors[:len(order)])[::-1])
    if legend is not None:
        add_legend(ax, handles, legend_title, **legend)
    return handles

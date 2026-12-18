"""Row x column class matrix: presence, coverage share or any value cut into ordered classes."""

from __future__ import annotations

from collections.abc import Sequence

import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from matplotlib.colors import ListedColormap

from lienzo import style
from lienzo.kinds.marks import add_legend, legend_handles


def classify(values: np.ndarray, bins: Sequence[float]) -> np.ndarray:
    """1-based class of each value for right-closed bins (b0, b1], (b1, b2], ... A value outside the bins is an
    error, never clipped."""
    v = np.asarray(values, dtype=float)
    k = np.searchsorted(np.asarray(bins, dtype=float), v, side="left")
    bad = (k < 1) | (k >= len(bins))
    if bad.any():
        raise ValueError(f"{int(bad.sum())} value(s) outside the bins {list(bins)}, e.g. {v[bad][:3].tolist()}")
    return k


def class_matrix(ax: plt.Axes, data: pl.DataFrame, row: str, col: str, value: str | None = None, *,
                 bins: Sequence[float] | None = None, colors: Sequence[str] | None = None,
                 labels: Sequence[str] | None = None, rows: Sequence | None = None, cols: Sequence | None = None,
                 row_labels: dict | None = None, no_data_label: str = "No data", legend_title: str | None = None,
                 legend: dict | None = None):
    """Draw one cell per (row, col) of `data`; cells without a row in `data` take the «No data» class.

    - value None: presence, one class (labels[0], default «Observed»).
    - value with bins: right-closed classes (b0, b1], ...; colors and labels give one entry per class.
    - rows: order of rows, top to bottom (default: sorted). cols: the columns drawn, in order; integer columns
      default to every integer between the data's minimum and maximum, so gaps stay visible.
    - legend: keyword arguments for the legend (loc, bbox_to_anchor, ncol...); None draws no legend.
    Returns the legend handles. (row, col) pairs must be unique."""
    if data.select(row, col).is_duplicated().any():
        raise ValueError(f"duplicate ({row}, {col}) pairs in the data")
    if value is None:
        colors = list(colors or [style.SEQUENTIAL[4]])
        labels = list(labels or ["Observed"])
        klass = np.ones(data.height, dtype=int)
    else:
        if bins is None or colors is None or labels is None:
            raise ValueError("a value matrix needs bins, colors and labels")
        if not (len(colors) == len(labels) == len(bins) - 1):
            raise ValueError("one color and one label per class (len(bins) - 1)")
        klass = classify(data[value].to_numpy(), bins)
    rows = list(rows) if rows is not None else sorted(data[row].unique().to_list())
    if cols is None:
        c = data[col]
        cols = list(range(int(c.min()), int(c.max()) + 1)) if c.dtype.is_integer() else sorted(c.unique().to_list())
    cols = list(cols)
    ri, ci = {r: i for i, r in enumerate(rows)}, {c: j for j, c in enumerate(cols)}
    grid = np.zeros((len(rows), len(cols)), dtype=int)
    for r, c, k in zip(data[row].to_list(), data[col].to_list(), klass):
        if r in ri and c in ci:
            grid[ri[r], ci[c]] = k
    cmap = ListedColormap([style.NO_DATA, *colors])
    numeric = all(isinstance(c, (int, np.integer)) for c in cols) and cols == list(range(cols[0], cols[-1] + 1))
    ext = (cols[0] - 0.5, cols[-1] + 0.5, len(rows) - 0.5, -0.5) if numeric else (-0.5, len(cols) - 0.5,
                                                                                  len(rows) - 0.5, -0.5)
    kw = dict(aspect="auto", interpolation="none", cmap=cmap, vmin=-0.5, vmax=len(colors) + 0.5)
    from lienzo.kinds.axes import SPLIT, post_start, split
    if numeric and SPLIT is not None and cols[0] < SPLIT <= cols[-1]:  # year columns crossing the pack's split year:
        # two images apart by the axis's break, at split coordinates; finish the axis with time_axis(..., mapped=True)
        y0, y1, cut = cols[0], cols[-1], cols.index(SPLIT)
        n = len(rows)
        ax.imshow(grid[:, :cut], extent=(y0 - 0.5, SPLIT - 0.5, n - 0.5, -0.5), **kw)
        ax.imshow(grid[:, cut:], extent=(post_start(y0, y1, ax=ax, compressed=False),
                                         float(split(y1 + 0.5, y0, y1, ax=ax)), n - 0.5, -0.5), **kw)
        ax.set_xlim(y0 - 0.5, float(split(y1 + 0.5, y0, y1, ax=ax)))
    else:
        ax.imshow(grid, extent=ext, **kw)
    ax.set_yticks(range(len(rows)), [row_labels.get(r, r) if row_labels else r for r in rows])
    if not numeric:
        ax.set_xticks(range(len(cols)), cols)
    ax.tick_params(axis="y", length=0)
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)
    handles = legend_handles([*labels, no_data_label], [*colors, style.NO_DATA])
    if legend is not None:
        add_legend(ax, handles, legend_title, **legend)
    return handles


def value_matrix(ax: plt.Axes, values: np.ndarray, x0: float, x1: float, *, cmap, vmin: float = 0,
                 vmax: float = 1, row_breaks: Sequence[int] = (), break_color: str = "#FFFFFF",
                 break_lw: float = 1.2):
    """Continuous row x column matrix (rows top to bottom), each cell centred on its column value from x0 to
    x1 (e.g. years). `row_breaks` are row indices before which a gap line separates groups. Values are drawn as
    given: NaN stays blank. Returns the image."""
    n = values.shape[0]
    im = ax.imshow(values, aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax, interpolation="nearest",
                   extent=(x0 - 0.5, x1 + 0.5, n - 0.5, -0.5))
    for k in row_breaks:
        ax.axhline(k - 0.5, color=break_color, lw=break_lw)
    for s in ax.spines.values():
        s.set_visible(False)
    return im

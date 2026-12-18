"""Categorical choropleth with a «No data» class and optional context land."""

from __future__ import annotations

from collections.abc import Sequence

import matplotlib.pyplot as plt

from lienzo import style
from lienzo.kinds.marks import add_legend, legend_handles


def choropleth_categorical(ax: plt.Axes, gdf, column: str, order: Sequence[str], colors: Sequence[str], *,
                           context=None, extent: tuple | None = None, no_data_label: str = "No data",
                           legend_title: str | None = None, legend: dict | None = None, linewidth: float = 0.3):
    """Fill each shape of `gdf` by its class in `column`; a null class is «No data». A class outside `order` is
    an error. `context` (another GeoDataFrame) is drawn first in a pale fill, for orientation only.
    `extent` = (xmin, xmax, ymin, ymax) in the layer's CRS. Returns the legend handles."""
    known = set(order)
    present = set(gdf[column].dropna())
    if present - known:
        raise ValueError(f"classes not in the order: {sorted(present - known)}")
    if context is not None and len(context):
        context.plot(ax=ax, color=style.CONTEXT, edgecolor="#D4D4D4", linewidth=linewidth)
    nodata = gdf[gdf[column].isna()]
    if len(nodata):
        nodata.plot(ax=ax, color=style.NO_DATA, edgecolor=style.EDGE, linewidth=linewidth)
    for lab, col in zip(order, colors):
        sub = gdf[gdf[column] == lab]
        if len(sub):
            sub.plot(ax=ax, color=col, edgecolor=style.EDGE, linewidth=linewidth)
    if extent:
        ax.set_xlim(extent[0], extent[1])
        ax.set_ylim(extent[2], extent[3])
    ax.set_aspect("equal")
    ax.set_axis_off()
    handles = legend_handles([*order, no_data_label], [*colors, style.NO_DATA])
    if legend is not None:
        add_legend(ax, handles, legend_title, **legend)
    return handles

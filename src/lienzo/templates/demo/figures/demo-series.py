"""One panel per unit, one line per category, from the synthetic demo input; gaps stay gaps."""

import matplotlib.pyplot as plt
import numpy as np
import polars as pl

from lienzo import proposals, style
from lienzo.inputs.synthetic import CATEGORIES
from lienzo.kinds import synthetic_mark

UNITS = ["Unit A", "Unit B", "Unit C"]
# Five colours of Tol's muted palette that pass the required checks as lines on white (colour vision, contrast 3:1)
COLOURS = [proposals.PUBLISHED["Tol muted"][1][i] for i in (0, 1, 3, 5, 7)]


def build(data: dict[str, pl.DataFrame], spec) -> plt.Figure:
    d = data["synthetic_demo"]
    fig, axes = plt.subplots(1, len(UNITS), figsize=style.size(spec.width, spec.height_mm), sharex=True, sharey=True,
                             layout="constrained")
    for ax, unit in zip(axes, UNITS):
        for colour, cat in zip(COLOURS, CATEGORIES):
            s = d.filter((pl.col("unit") == unit) & (pl.col("category") == cat)).sort("year")
            if s.height:
                x, y = s["year"].to_numpy().astype(float), s["value"].to_numpy()
                cut = np.flatnonzero(np.diff(x) > 1) + 1             # a missing year breaks the line
                ax.plot(np.insert(x, cut, np.nan), np.insert(y, cut, np.nan), color=colour, lw=0.8, label=cat)
        ax.set_title(unit, loc="left")
        ax.set_xlabel("Year")
    axes[0].set_ylabel("Value")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=len(CATEGORIES), frameon=False,
               borderpad=0, borderaxespad=0)
    synthetic_mark(fig)
    return fig

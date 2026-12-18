"""Unit x year presence matrix from the synthetic demo input."""

import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from matplotlib.colors import ListedColormap

from lienzo import style
from lienzo.kinds import synthetic_mark


def build(data: dict[str, pl.DataFrame], spec) -> plt.Figure:
    seen = data["synthetic_demo"].select("unit", "year").unique()
    units = sorted(seen["unit"].unique().to_list())
    years = np.arange(1900, 2021)
    grid = np.zeros((len(units), len(years)))
    for unit, y in seen.iter_rows():
        grid[units.index(unit), y - years[0]] = 1
    fig, ax = plt.subplots(figsize=style.size(spec.width, spec.height_mm), layout="constrained")
    ax.imshow(grid, aspect="auto", interpolation="none", cmap=ListedColormap([style.NO_DATA, style.SEQUENTIAL[4]]),
              extent=(years[0] - 0.5, years[-1] + 0.5, len(units) - 0.5, -0.5))
    ax.set_yticks(range(len(units)), units)
    ax.set_xlabel("Year")
    synthetic_mark(fig)
    return fig

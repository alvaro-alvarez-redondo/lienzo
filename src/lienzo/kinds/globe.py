"""A world map frame: the whole globe in Equal Earth, with the signature's ocean, graticule
and dotted disputed areas (S8, B5). Fills are the figure's own; this module draws only the frame around them."""

from __future__ import annotations

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from shapely.geometry import Polygon

from lienzo import geo
from lienzo import style as house
from lienzo.kinds import signature
from lienzo.kinds.legend import line


def sphere(n: int = 721) -> gpd.GeoSeries:
    """The outline of the globe in Equal Earth, so the projection reads as such."""
    lat = np.linspace(-90, 90, n)
    ring = [(-180, y) for y in lat] + [(180, y) for y in lat[::-1]]
    return gpd.GeoSeries([Polygon(ring)], crs=4326).to_crs(geo.EQUAL_EARTH)


def world(admin0) -> gpd.GeoDataFrame:
    """Present-day countries in Equal Earth, Antarctica left out, with `iso3`."""
    w = geo.project(geo.admin0(admin0))
    return w[w["iso3"] != "ATA"].copy()


def frame(ax: plt.Axes) -> gpd.GeoSeries:
    """The globe's body and outline (and the graticule under the signature), before any fill. Returns the outline."""
    outline = sphere()
    bold = signature.bold()
    outline.plot(ax=ax, color=signature.OCEAN if bold else "white", edgecolor=house.MUTED,
                 linewidth=0.5 if bold else 0.35, zorder=0)
    if signature.on():
        signature.graticule(ax, geo.EQUAL_EARTH)
    return outline


def fill(ax: plt.Axes, gdf: gpd.GeoDataFrame, color: str, **kw) -> None:
    """Countries of `gdf` in one colour, with the house border."""
    if len(gdf):
        gdf.plot(ax=ax, color=color, edgecolor=house.EDGE, linewidth=0.2, **kw)


def finish(ax: plt.Axes, outline: gpd.GeoSeries, disputed=None) -> list:
    """Disputed areas over the fills (signature), the whole globe in view, no axes. Returns the legend key the
    disputed areas need (empty without the signature)."""
    keys = []
    if signature.on() and disputed is not None:
        signature.disputed(ax, geo.project(disputed))
        keys.append(line("Disputed or breakaway area (Natural Earth)", house.TEXT, lw=0.45, ls=signature.DISPUTED_LS))
    x0, y0, x1, y1 = outline.total_bounds
    ax.set_xlim(x0 * 1.002, x1 * 1.002)
    ax.set_ylim(y0 * 1.01, y1 * 1.01)
    ax.set_aspect("equal")
    ax.set_axis_off()
    return keys

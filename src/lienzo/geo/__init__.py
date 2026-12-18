"""Cartography: base map, projection, regions and historical entities.

- The base map is the pinned input `basemap_admin0` (Natural Earth admin-0, any scale); `admin0()` normalises
  its columns so a 1:110m or 1:50m file gives the same frame (iso3, name, continent, geometry).
- Regions are defined in config/regions.csv (iso3, name, region, note), one place to change them.
- config/historical_entities.csv places a historical entity on its present-day countries; config/polities.csv
  does the same for other polity labels of the historical layers. Both serve to locate or to assign a region,
  never to split a value between successors.
"""

from __future__ import annotations

from functools import lru_cache

import polars as pl

from lienzo import REPO_ROOT

EQUAL_EARTH = 8857
CONFIG = REPO_ROOT / "config"
PARTIAL = " (partial)"


def _csv(name: str) -> pl.DataFrame:
    return pl.read_csv(CONFIG / name, infer_schema_length=0).fill_null("")


@lru_cache
def regions() -> pl.DataFrame:
    return _csv("regions.csv")


@lru_cache
def historical_entities() -> pl.DataFrame:
    return _csv("historical_entities.csv")


@lru_cache
def polities() -> pl.DataFrame:
    return _csv("polities.csv")


def members(region: str) -> list[str]:
    """ISO3 codes of a region as defined in config/regions.csv, sorted."""
    return sorted(regions().filter(pl.col("region") == region)["iso3"].to_list())


def names() -> dict[str, str]:
    """ISO3 -> short English name, from config/regions.csv."""
    return dict(regions().select("iso3", "name").iter_rows())


def _split(codes: str) -> list[str]:
    return [c for c in codes.split(";") if c]


def successors(entity: str) -> list[str]:
    """Present-day ISO3 codes on which a historical entity is placed; empty when no mapping is safe."""
    row = historical_entities().filter(pl.col("entity") == entity)
    return _split(row["successor_iso3"][0]) if row.height else []


def polity_regions(region: str) -> dict[str, str]:
    """Polity labels of the historical layers that belong to a region: label -> 'full' | 'partial'.

    Historical entities take the region stated in historical_entities.csv ('<region>' or '<region> (partial)').
    Other labels (polities.csv) are 'full' when all their ISO3 codes are in the region and 'partial' when only
    some are. Labels in neither file belong to no region."""
    inside = set(members(region))
    out: dict[str, str] = {}
    for ent, reg in historical_entities().select("entity", "region").iter_rows():
        if reg == region:
            out[ent] = "full"
        elif reg == region + PARTIAL:
            out[ent] = "partial"
    for pol, codes in polities().select("polity", "iso3").iter_rows():
        codes = set(_split(codes))
        share = len(codes & inside)
        if not share:
            continue
        if pol in out:
            raise ValueError(f"'{pol}' is in both historical_entities.csv and polities.csv")
        out[pol] = "full" if share == len(codes) else "partial"
    return out


def admin0(gdf):
    """Normalise a Natural Earth admin-0 layer to iso3, name, continent, geometry (any scale).

    ISO3 is ISO_A3_EH when present, else ISO_A3; '-99' falls back to ADM0_A3 when the layer has it, else None."""
    g = gdf.rename(columns={c: c.lower() for c in gdf.columns if c != "geometry"})
    iso = g["iso_a3_eh"] if "iso_a3_eh" in g else g["iso_a3"]
    if "adm0_a3" in g:
        iso = iso.where(iso != "-99", g["adm0_a3"])
    iso = iso.where(iso != "-99", None)
    name = g["name"] if "name" in g else g.get("admin")
    extra = [c for c in ("region_un", "subregion") if c in g]  # kept when the layer has them (UN regions)
    return g.assign(iso3=iso, name=name)[["iso3", "name", "continent", *extra, "geometry"]]


def project(gdf, crs: int = EQUAL_EARTH):
    return gdf.to_crs(crs)


def extent(gdf, pad: float = 0.03) -> tuple[float, float, float, float]:
    """(xmin, xmax, ymin, ymax) of a layer, padded by a share of its width and height."""
    x0, y0, x1, y1 = gdf.total_bounds
    dx, dy = (x1 - x0) * pad, (y1 - y0) * pad
    return x0 - dx, x1 + dx, y0 - dy, y1 + dy

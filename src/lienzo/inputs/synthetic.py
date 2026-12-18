"""Synthetic inputs (pins with `synthetic: true`), for development and tests. They are random and say nothing about
anything; figures built from them carry a «SYNTHETIC DATA» mark.

The core has one generic stand-in, `synthetic_demo` (units, categories, years and values, with gaps), used by the
demo project. A project adds its own with a `SYNTHETIC` dict {pin name: generator} in its package (T228)."""

from __future__ import annotations

import numpy as np
import polars as pl

UNITS = [f"Unit {c}" for c in "ABCDEFGHIJKL"]
CATEGORIES = ["Category 1", "Category 2", "Category 3", "Category 4", "Category 5"]


def _demo(seed: int = 7) -> pl.DataFrame:
    """(unit, category, year, value) for 1900-2020, each unit starting and stopping at random, with random gaps."""
    rng = np.random.default_rng(seed)
    rows = []
    for unit in UNITS:
        y0, y1 = int(rng.integers(1900, 1960)), int(rng.integers(1990, 2021))
        for cat in CATEGORIES:
            if rng.random() < 0.2:
                continue
            level = rng.uniform(10, 1000)
            for y in range(y0, y1 + 1):
                if rng.random() < 0.03:
                    continue
                rows.append((unit, cat, y, float(level * (1 + 0.01 * (y - 1900)) * rng.lognormal(0, 0.1))))
    return pl.DataFrame(rows, schema={"unit": pl.String, "category": pl.String, "year": pl.Int64,
                                      "value": pl.Float64}, orient="row")


GENERATORS = {"synthetic_demo": _demo}


def generators() -> dict:
    """The core's generators and every project's (`SYNTHETIC`)."""
    from lienzo import projects
    out = dict(GENERATORS)
    for work in projects.names():
        out.update(projects.hook(work, "SYNTHETIC", {}) or {})
    return out


def generate(name: str) -> pl.DataFrame:
    gens = generators()
    if name not in gens:
        raise KeyError(f"no generator for the synthetic input '{name}' (core or a project's SYNTHETIC)")
    return gens[name]()

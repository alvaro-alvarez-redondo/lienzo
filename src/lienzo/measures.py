"""Descriptive measures shared by several figures. They count what is observed; none fills, interpolates,
models or splits a value."""

from __future__ import annotations

import numpy as np
import polars as pl


def group_sum(df: pl.DataFrame, by, value: str) -> pl.DataFrame:
    """Sum of `value` per group of `by`, the same to the last digit on every run (T130). Polars adds a group's
    values in an order that changes from run to run, so float sums differ in the last digits; here the rows are
    sorted by the keys and the value and added in that order. Nulls add nothing. Groups come in key order."""
    by = [by] if isinstance(by, str) else list(by)
    d = df.select(*by, pl.col(value).cast(pl.Float64).fill_null(0.0)).sort(by + [value])
    if d.height == 0:
        return d
    starts = np.flatnonzero(np.diff(d.select(pl.struct(by).rle_id())[:, 0].to_numpy(), prepend=-1))
    return d[starts].select(by).with_columns(pl.Series(value, np.add.reduceat(d[value].to_numpy(), starts)))

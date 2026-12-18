"""The demo project (lienzo demo, T228): two figures on lienzo's generic synthetic input, to try the engine end to end
in a new workspace. The data are random and say nothing about anything."""

from __future__ import annotations

import re

_NUMBER = re.compile(r"^Figure (\d+)$")


def number(spec) -> int | None:
    """N of a spec whose `manuscript` is «Figure N»: the figures the review page shows."""
    m = _NUMBER.match(spec.manuscript or "")
    return int(m.group(1)) if m else None

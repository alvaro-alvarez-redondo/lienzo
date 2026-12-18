"""Engine release names (T164): calendar tags.

The first release of a day is `YYYY.MM.DD`, later ones that day `YYYY.MM.DDa`, `YYYY.MM.DDb`, … (tag and display).
`pyproject.toml` needs a PEP 440 version that sorts the same way (`2026.12.11a` would read as an alpha, before
`2026.12.11`), so the letter becomes a fourth number there: `a` -> `.1`, `b` -> `.2`. PEP 440 also drops leading
zeros (`2026.01.05` is `2026.1.5`). These two functions are the only place that knows the mapping. Tags `v0.1.0` to
`v0.22.0` stay as history and are shown as they are.
"""

from __future__ import annotations

import re
from datetime import date

TAG = re.compile(r"^(\d{4})\.(\d{2})\.(\d{2})([a-z]?)$")
PEP = re.compile(r"^(\d{4})\.(\d{1,2})\.(\d{1,2})(?:\.(\d+))?$")


def to_pep440(tag: str) -> str:
    """`2026.12.11` -> `2026.12.11`; `2026.12.11a` -> `2026.12.11.1`; `2026.01.05b` -> `2026.1.5.2`."""
    m = TAG.match(tag)
    if not m:
        raise ValueError(f"not a calendar tag (YYYY.MM.DD[letter]): {tag!r}")
    y, mo, d, letter = m.groups()
    base = f"{int(y)}.{int(mo)}.{int(d)}"
    return base + (f".{ord(letter) - ord('a') + 1}" if letter else "")


def to_tag(version: str) -> str:
    """The inverse of `to_pep440`; a legacy `0.x.y` version is shown as its tag `v0.x.y`."""
    m = PEP.match(version)
    if not m:
        if re.match(r"^0\.\d+\.\d+$", version):
            return "v" + version
        raise ValueError(f"not an engine version: {version!r}")
    y, mo, d, n = m.groups()
    letter = chr(ord("a") + int(n) - 1) if n else ""
    return f"{int(y):04d}.{int(mo):02d}.{int(d):02d}{letter}"


def next_tag(day: date, existing: list[str]) -> str:
    """The tag of a new release on `day`, given the tags that exist: `YYYY.MM.DD`, then `a`, `b`, …"""
    base = day.strftime("%Y.%m.%d")
    if base not in existing:
        return base
    for letter in "abcdefghijklmnopqrstuvwxyz":
        if base + letter not in existing:
            return base + letter
    raise RuntimeError(f"no release letter left on {base}")


def current() -> str:
    """The release shown with each build and revision: the workspace's own version (`[project] version` of its
    `pyproject.toml`, T228: a user's space released on its own calendar) when it has one, else lienzo's
    (`__version__`)."""
    import tomllib

    from lienzo import REPO_ROOT, __version__
    p = REPO_ROOT / "pyproject.toml"
    version = (tomllib.loads(p.read_text(encoding="utf-8")).get("project", {}).get("version") if p.exists() else None)
    return to_tag(version or __version__)

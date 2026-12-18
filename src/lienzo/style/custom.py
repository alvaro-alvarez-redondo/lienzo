"""Custom (T207, T226): a user's own combination of palettes, one palette per colour role. `compose` builds it from the
pack's choice: each role's palette from the palette the pack chose (through the pack's `palette(key, role)`), then the
pack's own colour changes, each with its old colour and why.

A role with no palette chosen is drawn in greyscale, `grey` (D202): the neutral start of a new pack, so nothing of
anyone's style is taken by default. The greys keep the role's number of colours: categorical roles evenly spaced in
lightness (OKLab L 0.30-0.80, dark to light), ramps from near-white to dark, an accent dark.
"""

from __future__ import annotations

from collections.abc import Callable

CATEGORICAL, RAMP, ACCENT = "categorical", "ramp", "accent"
GREY = "grey"
GREY_NAME = "Greyscale"
GREY_SUBJECT = "Greyscale: no palette chosen for this role (D202)"
_CATEGORICAL_L = (0.30, 0.80)
_RAMP_L = (0.97, 0.32)
_ACCENT_L = 0.25


def _grey_hex(L: float) -> str:
    """The neutral grey of OKLab lightness L (a = b = 0: linear RGB = L³)."""
    lin = L ** 3
    s = 12.92 * lin if lin <= 0.0031308 else 1.055 * lin ** (1 / 2.4) - 0.055
    v = int(round(min(max(s, 0.0), 1.0) * 255))
    return f"#{v:02X}{v:02X}{v:02X}"


def _spread(a: float, b: float, n: int) -> list[float]:
    return [a + (b - a) * i / (n - 1) for i in range(n)] if n > 1 else [a]


def grey(n: int, kind: str = CATEGORICAL) -> list[str]:
    """n neutral greys for a role of `kind` (categorical, ramp or accent)."""
    if kind == ACCENT:
        return [_grey_hex(_ACCENT_L)] * n
    if kind == RAMP:
        return [_grey_hex(L) for L in _spread(*_RAMP_L, n)]
    if kind == CATEGORICAL:
        return [_grey_hex(L) for L in _spread(*_CATEGORICAL_L, n)]
    raise ValueError(f"unknown role kind '{kind}'")


def compose(roles: dict[str, tuple[int, str]], choice: dict[str, str],
            palette: Callable[[str, str], tuple[list[str], list[str]]], name: Callable[[str], str] = str,
            changes: dict | None = None, tuned: set | frozenset = frozenset()) -> dict[str, dict]:
    """{role: {colors, subjects, theme}} of a Custom combination.

    `roles`: {role: (number of colours, kind)}, in order; `choice`: {role: palette key}, a role left out is greyscale;
    `palette(key, role)` -> (colours, subject of each) and `name(key)` -> the palette's name, both the pack's;
    `changes`: {role: [(position from 1, old, new, why)]}, applied after the choice; `tuned`: colours that make a
    palette's theme read «…, tuned» (as a changed role does)."""
    changes = changes or {}
    unknown = set(choice) - set(roles)
    if unknown:
        raise ValueError(f"unknown colour roles: {sorted(unknown)}")
    out = {}
    for role, (n, kind) in roles.items():
        src = choice.get(role)
        if src is None:
            cols, subj, theme = grey(n, kind), [GREY_SUBJECT] * n, GREY_NAME
        else:
            cols, subj = (list(x) for x in palette(src, role))
            theme = name(src)
        for pos, old, new, why in changes.get(role, []):
            if cols[pos - 1] != old:
                raise ValueError(f"{role} {pos}: the change expects {old}, the palette has {cols[pos - 1]}")
            cols[pos - 1], subj[pos - 1] = new, f"Tuned: {why}; was {old}"
        if src is not None and (changes.get(role) or any(c.upper() in tuned for c in cols)):
            theme += ", tuned"
        out[role] = {"colors": cols, "subjects": subj, "theme": theme}
    return out


# ---- A blank pack's Custom (T227, D202): roles of its own, palettes only from lienzo's public library ----

# The colour roles `lienzo pack new` writes into a new pack's custom.py (its owner may change them): {role: (n, kind)}.
# Categories take 7, so Okabe-Ito (the house categorical palette) fits as published.
BLANK_ROLES = {"Categories": (7, CATEGORICAL), "Highlights": (4, CATEGORICAL), "Accent": (1, ACCENT),
               "Amount ramp": (9, RAMP)}


def names(n: int, kind: str, role: str = "") -> list[str]:
    """What each colour of a role stands for, in words (a comment on a colour on the review page quotes it)."""
    if kind == ACCENT:
        return ["accent"] * n
    if kind == RAMP:
        return [f"step {i} of {n}" + (" (lightest)" if i == 1 else " (darkest)" if i == n else "")
                for i in range(1, n + 1)]
    word = "highlight" if role.lower().startswith("highlight") else "colour"
    return [f"{word} {i}" for i in range(1, n + 1)]


def library_fits(name: str, n: int, kind: str) -> bool:
    """Whether the published palette `name` can fill a role of n colours of `kind`, as published: a ramp only from a
    sequential palette of exactly n colours; a categorical role or the accent from a qualitative palette with at
    least n colours (its first n, in the published order)."""
    from lienzo import proposals
    cols = proposals.PUBLISHED[name][1]
    if kind == RAMP:
        return name in proposals.SEQUENTIAL and len(cols) == n
    return name not in proposals.SEQUENTIAL and len(cols) >= n


def library_palette(roles: dict[str, tuple[int, str]]) -> tuple[Callable, Callable]:
    """(palette, name) for `compose`, over lienzo's public library only: palette(key, role) -> (the first n colours
    of the published palette `key`, the subject of each), name(key) -> its name."""
    from lienzo import proposals

    def palette(key: str, role: str) -> tuple[list[str], list[str]]:
        n, kind = roles[role]
        if not library_fits(key, n, kind):
            raise ValueError(f"published palette '{key}' cannot fill {role} ({n} {kind}) as published")
        subject = proposals.SUBJECTS.get(key, f"{key} ({proposals.PUBLISHED[key][0]})")
        return list(proposals.PUBLISHED[key][1][:n]), [subject] * n
    return palette, str


def library_options(roles: dict[str, tuple[int, str]]) -> list[dict]:
    """Every published palette that can fill each role, as Custom offers it on the review page:
    [{key, name, role, theme, colors, subjects, source}], in the library's order."""
    from lienzo import proposals
    palette, _ = library_palette(roles)
    out = []
    for role, (n, kind) in roles.items():
        for name, (src, _) in proposals.PUBLISHED.items():
            if library_fits(name, n, kind):
                cols, subj = palette(name, role)
                out.append({"key": name, "name": name, "role": role, "theme": name, "colors": cols,
                            "subjects": subj, "source": f"{name} ({src})"})
    return out


class Combination:
    """A Custom combination as the core's review page reads it: colours, theme and subjects by role."""

    def __init__(self, composed: dict[str, dict], character: str = "", key: str = "custom", name: str = "Custom"):
        self.key, self.name, self.character = key, name, character
        self._colors = {r: list(v["colors"]) for r, v in composed.items()}
        self.themes = {r: v["theme"] for r, v in composed.items()}
        self.colour_subjects = {r: list(v["subjects"]) for r, v in composed.items()}

    def roles(self) -> dict[str, list[str]]:
        return {r: list(c) for r, c in self._colors.items()}

    def chosen(self, role: str) -> bool:
        """Whether a palette was chosen for `role` (else it is greyscale)."""
        return self.themes[role] != GREY_NAME


def blank(roles: dict[str, tuple[int, str]], choice: dict[str, str], changes: dict | None = None,
          character: str = "Each palette taken from lienzo's public library; a role with none chosen in greyscale"
          ) -> Combination:
    """A blank pack's Custom: `choice` {role: published palette name}; a role left out is greyscale (D202)."""
    palette, name = library_palette(roles)
    return Combination(compose(roles, choice, palette, name, changes), character)

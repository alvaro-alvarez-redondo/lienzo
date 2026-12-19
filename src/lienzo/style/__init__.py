"""House style: palettes, sizes and matplotlib defaults, neutral. Nothing here is specific to one figure
or to one user: style profiles (type scale, palettes, switches) come from the pack in force (`lienzo.pack`),
and the house profile takes its switch defaults from it too."""

from __future__ import annotations

import re

import matplotlib as mpl

from lienzo import pack, setting

MM = 1 / 25.4

# Figure widths in millimetres. Provisional values: check them against the target journal's
# guidelines before a figure is submitted.
WIDTH_MM = {"one_column": 85, "one_and_half": 130, "two_column": 175}

# Okabe-Ito categorical palette (colour-blind safe), black left out for data.
CATEGORICAL = ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7", "#999999"]
SEQUENTIAL = ["#F7F7F5", "#CFE3EC", "#8CBBD5", "#4C8BB8", "#24578C", "#14305A"]
TEXT = "#333333"
MUTED = "#767676"   # secondary text: notes, axis annotations
NO_DATA = "#E6E6E6"  # a unit of the figure without data
CONTEXT = "#F7F7F7"  # land outside the figure's region, drawn for orientation only
EDGE = "#FFFFFF"     # borders between filled shapes

RC = {
    "font.family": "sans-serif",
    "font.size": 7,
    "axes.titlesize": 7,
    "axes.labelsize": 7,
    "xtick.labelsize": 6,
    "ytick.labelsize": 6,
    "legend.fontsize": 6,
    "axes.edgecolor": TEXT,
    "axes.labelcolor": TEXT,
    "text.color": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.5,
    "lines.linewidth": 0.8,
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
    "savefig.dpi": 300,
    "svg.hashsalt": setting("svg_hashsalt", "lienzo"),  # fixed SVG ids: the same SVG on every build (workspace)
}


PROFILES = ("house", *pack.PROFILES)   # the pack's profiles
# The house profile's switches, from the pack (`house_switches`, e.g. a signature).
HOUSE_SWITCHES = pack.HOUSE_SWITCHES
# Bold signature: panel heads (letter chip and title) stand clear of their plot, for every kind.
BOLD_RC = {"axes.titlepad": 11.0}


def _profile(name: str):
    if name not in PROFILES:
        raise ValueError(f"unknown style profile '{name}'; known: {PROFILES}")
    if name == "house":
        return None
    return pack.get_profile(name)


# Panel labels: None (house: a bare letter), "upper" -> «(A) Title», "lower" -> «(a) Title». A profile sets it with
# PANEL_LABELS; apply makes it current, and panel letters, legend keys and captions follow it.
PANEL_FORMATS = (None, "upper", "lower")
panel_format: str | None = None
_REF = re.compile(r"\(([a-lA-L](?:\s*[,\-–]\s*[a-lA-L])*)\)")


def panel_label(letter: str) -> str:
    """The label of panel `letter` in the current format: «(A)», «(a)» or the bare letter."""
    if panel_format == "upper":
        return f"({letter.upper()})"
    if panel_format == "lower":
        return f"({letter.lower()})"
    return letter


def panel_refs(text: str) -> str:
    """Rewrite references to panels written as «(a)», «(a, b)», «(c-f)» or «(b)-(i)» in the current format."""
    if panel_format == "upper":
        return _REF.sub(lambda m: f"({m.group(1).upper()})", text)
    if panel_format == "lower":
        return _REF.sub(lambda m: f"({m.group(1).lower()})", text)
    return text


# Switches: a profile declares SWITCHES (defaults) and SWITCH_VALUES; OVERRIDES holds the values of one run
# (`lienzo build --set key=value`, or tests). switch(name) gives the value in force.
OVERRIDES: dict = {}
_current: str = "house"


def switch(name: str, profile: str | None = None):
    prof = _profile(profile or _current)
    defaults = getattr(prof, "SWITCHES", {}) if prof is not None else HOUSE_SWITCHES
    if name in OVERRIDES:
        return OVERRIDES[name]
    return defaults.get(name)


def set_switches(**kw) -> None:
    """Set run-wide switch values (checked against the values the pack's profiles allow); None clears one."""
    allowed: dict = {}
    for name in PROFILES[1:]:
        for k, vals in getattr(_profile(name), "SWITCH_VALUES", {}).items():
            allowed.setdefault(k, ())
            allowed[k] = (*allowed[k], *(v for v in vals if v not in allowed[k]))
    for k, v in kw.items():
        if v is None:
            OVERRIDES.pop(k, None)
            continue
        if k not in allowed or v not in allowed[k]:
            raise ValueError(f"switch {k}={v}: allowed {allowed.get(k)}")
        OVERRIDES[k] = v


def variant_tag(profile: str | None = None) -> str | None:
    """«<switch>-<value>+<switch>-<value>» (e.g. «palette-engine») for a run whose switches differ from the profile's defaults."""
    prof = _profile(profile or _current)
    defaults = getattr(prof, "SWITCHES", {}) if prof is not None else HOUSE_SWITCHES
    diff = [f"{k}-{v}" for k, v in sorted(OVERRIDES.items()) if defaults.get(k) != v]
    return "+".join(diff) or None


def variant_name(profile: str | None = None) -> str:
    """The run's variant, named as `reference_images.yaml` names it: «palette=earth», several joined by «+» (the
    switches that differ from the profile's defaults), or «default»."""
    prof = _profile(profile or _current)
    defaults = getattr(prof, "SWITCHES", {}) if prof is not None else HOUSE_SWITCHES
    return "+".join(f"{k}={v}" for k, v in sorted(OVERRIDES.items()) if defaults.get(k) != v) or "default"


def apply(profile: str = "house") -> None:
    """Apply the house style, then a profile of the pack on top of it. Keys a profile sets are first reset
    to matplotlib's defaults, so figures built one after another never inherit another profile's settings."""
    touched = set()
    for name in PROFILES[1:]:
        touched |= set(_profile(name).RC)
    touched |= set(BOLD_RC)
    mpl.rcParams.update({k: mpl.rcParamsDefault[k] for k in touched})
    mpl.rcParams.update(RC)
    prof = _profile(profile)
    if prof is not None:
        mpl.rcParams.update(prof.RC)
    # the palette in force: the profile's own, or, for a house figure, the base profile's (`house_switches: {palette}`)
    owner = prof if prof is not None else pack.base_profile() if pack.has_base() else None
    if hasattr(owner, "use_palette") and (palette := switch("palette", profile)):
        owner.use_palette(palette)
    if switch("signature", profile) == "bold":
        mpl.rcParams.update(BOLD_RC)
    global panel_format, _current
    _current = profile
    panel_format = getattr(prof, "PANEL_LABELS", None)
    if prof is not None and switch("journal_style", profile) == "copernicus":
        panel_format = "lower"
    if panel_format not in PANEL_FORMATS:
        raise ValueError(f"PANEL_LABELS must be one of {PANEL_FORMATS}")


def ordinal(n: int, dark_first: bool = True) -> list[str]:
    """N steps of the sequential ramp, spread across it and skipping its near-white end, for ordered classes."""
    ramp = SEQUENTIAL[1:]
    if n > len(ramp):
        raise ValueError(f"at most {len(ramp)} ordinal classes")
    idx = [round(i * (len(ramp) - 1) / max(n - 1, 1)) for i in range(n)]
    steps = [ramp[i] for i in idx]
    return steps[::-1] if dark_first else steps


def size(width: str = "two_column", height_mm: float = 80, profile: str = "house") -> tuple[float, float]:
    """Figure size in inches from a named width (of the house or of a profile) and a height in millimetres."""
    prof = _profile(profile)
    widths = prof.WIDTH_MM if prof is not None else WIDTH_MM
    return widths[width] * MM, height_mm * MM


_YEAR_RANGE = re.compile(r"(?<![\d])(1[89]\d\d|20\d\d)-(\d{4}|\d{2})(?![\d])")
_THOUSANDS = re.compile(r"(?<![\d.])(\d{1,3}(?:,\d{3})+)(?![\d])")


def journal_text(text: str, profile: str | None = None) -> str:
    """Text in the profile's vocabulary (glossary) and, with journal_style = copernicus, Copernicus norms: en-dash
    full-year ranges, thin-space thousands separators for five or more digits, «t ha⁻¹»."""
    prof = _profile(profile or _current)
    if prof is None:
        return text
    if hasattr(prof, "term"):
        text = prof.term(text)
    if switch("journal_style", profile) == "copernicus":
        def yr(m):
            a, b = m.group(1), m.group(2)
            return f"{a}–{a[:2] + b if len(b) == 2 else b}"
        text = _YEAR_RANGE.sub(yr, text)

        def th(m):
            digits = m.group(1).replace(",", "")
            return m.group(1).replace(",", " ") if len(digits) >= 5 else digits
        text = _THOUSANDS.sub(th, text)
        text = text.replace("t/ha", "t ha⁻¹")
    return text


def figure_text(text: str, profile: str | None = None) -> str:
    """Journal_text for a text drawn in a figure. The house fonts (Arial, Franklin Gothic) have no «⁻» (U+207B), so
    «⁻¹» is drawn as a mathtext superscript in the text's own font; captions keep «t ha⁻¹»."""
    text = journal_text(text, profile)
    if "⁻¹" in text and "$" not in text:
        text = text.replace("⁻¹", r"$\mathregular{^{-1}}$")
    return text

"""The style pack in force: `packs/<name>/` of the workspace, named in `config/workspace.yaml`.

A pack holds one user's style and nothing else: style profiles (type scale, weights, palettes and their roles, switch
defaults), the palettes the user made or combined, the Custom combination, and the rules learnt from the user's own
review rounds (`rules.md`). Its modules import as `lienzo.pack.<module>`: this package's path is the pack's folder, so
core and projects reach the pack in force without naming it. Its `pack.yaml` says what it provides:

    name: <name>
    profiles: [<profile>]        # style profiles, each a module packs/<name>/<profile>.py
    base_profile: <profile>      # the profile whose palette roles, type and inks the core's shared furniture reads
                                 # (signature, role tagging, the palette tab); none: the house style only
    proposals: proposals         # module with the pack's colour proposals: PROPOSALS, report, TUNED, INTERPOLATED
    adapted: adapted             # module with the pack's own palettes: ENGINE, ADAPTED, OPTIONS, subject, name
    custom: custom               # module with CUSTOM, ROLES and build(choice): its Custom; absent: no Custom
    house_switches: {signature: bold}   # switch defaults of the house profile

Each module is optional: `optional("proposals")` is None for a pack without one. `lienzo pack new <name>`
writes a blank pack: `pack.yaml`, an empty `rules.md` and a Custom with no palette chosen for any role (greyscale),
offering only lienzo's public library (`lienzo.proposals`). A pack is private to its owner; the
core never stores one. The functions below have names no pack module may take (a submodule's name would hide a
function of the same name).
"""

from __future__ import annotations

from importlib import import_module
from pathlib import Path

import yaml

from lienzo import REPO_ROOT, setting


def _read(path: Path) -> dict:
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}


NAME: str | None = setting("pack")
DIR: Path | None = REPO_ROOT / "packs" / NAME if NAME else None
__path__ = [str(DIR)] if DIR else []
META: dict = _read(DIR / "pack.yaml") if DIR else {}
PROFILES: tuple[str, ...] = tuple(META.get("profiles") or ())
BASE: str | None = META.get("base_profile")
HOUSE_SWITCHES: dict = dict(META.get("house_switches") or {})


def get_profile(name: str):
    """The pack's style profile `name` (a module)."""
    if name not in PROFILES:
        raise ValueError(f"style profile '{name}' is not in pack '{NAME}' (profiles: {PROFILES})")
    return import_module(f"{__name__}.{name}")


def has_base() -> bool:
    """Whether the pack names a base profile (a blank pack has none: the house style only)."""
    return BASE is not None


def base_profile():
    """The pack's base profile: its palette roles, type scale and inks, read by the core's shared furniture."""
    if BASE is None:
        raise RuntimeError(f"pack '{NAME}' names no base_profile")
    return get_profile(BASE)


def optional(kind: str):
    """The pack's module of `kind` (proposals, adapted, custom: its name in pack.yaml), or None when it has none."""
    mod = META.get(kind)
    return import_module(f"{__name__}.{mod}") if mod else None


def custom_palette():
    """The pack's Custom combination, or None when the pack has none."""
    mod = optional("custom")
    return mod.CUSTOM if mod is not None else None


def custom_module():
    """The pack's Custom module (CUSTOM, ROLES, build, and its own rules such as harmony and changes), or None."""
    return optional("custom")


def check_exceptions(figure_id: str) -> list[dict]:
    """The failures of required checks the pack excuses for one figure (`check_exceptions` in pack.yaml: {figure id:
    [{check, value: {variant: failing detail}, why}]}); a variant is named as in `reference_images.yaml`
    (`default`, `palette=earth`, …)."""
    return list((META.get("check_exceptions") or {}).get(figure_id, []))


def excused(figure_id: str, variant: str, check: str, detail: str) -> bool:
    """Whether the pack excuses this exact failure: the check is listed for the figure, the variant in its `value`,
    and the detail found now is the one recorded. Any other failure (a new value, another variant) is not excused."""
    for e in check_exceptions(figure_id):
        if e.get("check") != check:
            continue
        value = e.get("value")
        if not isinstance(value, dict):         # an entry in an older format ({check, value: text}) excuses nothing
            _warn_once(figure_id, check)
            continue
        if value.get(variant) == detail:
            return True
    return False


_WARNED: set = set()


def _warn_once(figure_id: str, check: str) -> None:
    if (figure_id, check) not in _WARNED:
        _WARNED.add((figure_id, check))
        import sys
        print(f"lienzo: pack exception for {figure_id}, «{check}», has no {{variant: detail}} value; it excuses "
              f"nothing", file=sys.stderr)

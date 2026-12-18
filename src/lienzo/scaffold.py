"""`lienzo pack new <name>` (T227, D202): a blank style pack, the neutral start of a new user; `lienzo demo` (T228):
the demo project, two figures on synthetic data, copied into the workspace.

It writes `packs/<name>/` in the workspace with
    pack.yaml   what the pack provides: no style profile yet (figures take the house style) and a Custom;
    rules.md    the pack's rules, none yet;
    custom.py   Custom: one palette per colour role (`style.custom.BLANK_ROLES`, the owner may change them), every role
                left unchosen, so drawn in greyscale; the palettes it may take are lienzo's public library only
                (`lienzo.proposals`: published palettes, as published).
Nothing of any other pack is read or copied. With `use`, the workspace file names the new pack as the pack in force.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from lienzo import REPO_ROOT
from lienzo.style import custom

NAME = re.compile(r"^[a-z][a-z0-9_-]*$")

PACK_YAML = """\
# Style pack «{name}» (lienzo pack new, T227, D202): one user's style, private to its owner. What it provides
# (lienzo.pack):
name: {name}
profiles: []          # style profiles, each a module packs/{name}/<profile>.py; none yet: figures take the house style
custom: custom        # custom.py: Custom, one palette per colour role; none chosen yet, so every role is greyscale
house_switches: {{}}    # switch defaults of the house profile
"""

RULES_MD = """\
# Style rules

None yet. A rule learnt from this pack's own review rounds goes here, with the round and the date it came from.
"""

CUSTOM_PY = '''\
"""Custom of the pack «{name}» (lienzo pack new, T227, D202): one palette per colour role, each taken from lienzo's
public library (`lienzo.proposals`: published palettes only, as published). A role with no palette chosen is drawn in
greyscale, the neutral start. To choose one, name a published palette for the role in CHOICE (the review page lists
those that fit each role); to change a colour of a chosen palette, add it to CHANGES with its old colour and why."""

from __future__ import annotations

from lienzo.style import custom

# The pack's colour roles: {{role: (number of colours, kind)}}, in the review page's order
ROLES = {{
{roles}
}}
# {{role: published palette name}}; a role left out is greyscale
CHOICE: dict[str, str] = {{}}
# {{role: [(position from 1, old colour, new colour, why)]}}, applied after CHOICE
CHANGES: dict[str, list] = {{}}

CUSTOM = custom.blank(ROLES, CHOICE, CHANGES)
OPTIONS = custom.library_options(ROLES)   # the published palettes the review page offers for each role
'''

_KIND = {custom.CATEGORICAL: "custom.CATEGORICAL", custom.RAMP: "custom.RAMP", custom.ACCENT: "custom.ACCENT"}


def new_pack(name: str, root: Path | None = None, use: bool = False) -> Path:
    """Write the blank pack `name` into the workspace `root` (default: lienzo's workspace); returns its folder.
    Refuses a name outside lower-case letters, digits, `_` and `-`, and a pack that exists."""
    if not NAME.match(name):
        raise ValueError(f"pack name {name!r}: lower-case letters, digits, '_' and '-', starting with a letter")
    root = Path(root) if root is not None else REPO_ROOT
    folder = root / "packs" / name
    if folder.exists():
        raise FileExistsError(f"{folder} exists: a pack is never overwritten")
    folder.mkdir(parents=True)
    roles = "\n".join(f"    {role!r}: ({n}, {_KIND[kind]})," for role, (n, kind) in custom.BLANK_ROLES.items())
    (folder / "pack.yaml").write_text(PACK_YAML.format(name=name), encoding="utf-8")
    (folder / "rules.md").write_text(RULES_MD, encoding="utf-8")
    (folder / "custom.py").write_text(CUSTOM_PY.format(name=name, roles=roles.replace("'", '"')), encoding="utf-8")
    if use:
        set_workspace("pack", name, root)
    return folder


def set_workspace(key: str, value: str, root: Path | None = None) -> Path:
    """Set one key of the workspace file `config/workspace.yaml` in place (its other lines and comments kept)."""
    path = (Path(root) if root is not None else REPO_ROOT) / "config" / "workspace.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else [
        "# The workspace (lienzo): the style pack in force (packs/<pack>/) and the default project of the review "
        "commands."]
    line = re.compile(rf"^{re.escape(key)}:(\s*)([^#]*?)(\s*#.*)?$")
    for i, x in enumerate(lines):
        m = line.match(x)
        if m:
            lines[i] = f"{key}: {value}" + (m.group(3) or "")
            break
    else:
        lines.append(f"{key}: {value}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


TEMPLATES = Path(__file__).with_name("templates")


def new_demo(root: Path | None = None, default: bool = True) -> Path:
    """Copy the demo project into `projects/demo/` of the workspace `root`; with `default`, make it the workspace's
    default project when it names none. Refuses a demo that exists."""
    root = Path(root) if root is not None else REPO_ROOT
    folder = root / "projects" / "demo"
    if folder.exists():
        raise FileExistsError(f"{folder} exists: a project is never overwritten")
    shutil.copytree(TEMPLATES / "demo", folder, ignore=shutil.ignore_patterns("__pycache__", "desktop.ini"))
    path = root / "config" / "workspace.yaml"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if default and not re.search(r"^default_project:\s*\S", text, re.M):
        set_workspace("default_project", "demo", root)
    return folder

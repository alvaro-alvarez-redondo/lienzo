"""Stable image paths with the engine's latest version of chosen figures (T130, D170).

config/latest.yaml names, per work, a folder of the thesis and the file name of each numbered figure; the project
says which figures are numbered (its `stable` hook, T226: («», N) for a main figure, («S», N) for a supplement's,
named by `name` and `supplement_name`). «Latest» is the image of the most recent successful real build of the figure: a
build into the spec's own destination, on real inputs only (no synthetic pin), with the default switches. A build
that fails writes nothing, so the stable image keeps the last good build; a test build (`--out`), a variant
(`--set`) or a build on synthetic data never touches it. The image is replaced atomically, and only when its
bytes change, so a viewer never reads half a file and an unchanged figure is never rewritten.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml

from lienzo import REPO_ROOT, inputs, projects, style

CONFIG = REPO_ROOT / "config" / "latest.yaml"


def target(spec) -> Path | None:
    """The stable path of a spec's latest image, or None when the spec has none."""
    conf = ((yaml.safe_load(CONFIG.read_text(encoding="utf-8")) or {}) if CONFIG.exists() else {}).get(spec.work)
    m = projects.hook(spec.work, "stable", lambda s: None)(spec)
    if not conf or not m:
        return None
    name = conf["supplement_name"] if m[0] else conf["name"]  # a supplement figure (T173)
    return inputs.thesis_path(conf["folder"]) / name.format(n=m[1])


def refresh(spec, written: list[Path], fingerprints: dict[str, str], out_root: Path | None = None) -> Path | None:
    """After a successful build: copy its PNG to the spec's stable path when the build is a real one (see the
    module). Returns the path when the image changed, else None."""
    t = target(spec)
    png = next((p for p in written if p.suffix == ".png"), None)
    if (t is None or png is None or out_root is not None or style.variant_tag(spec.style)
            or any(str(v).startswith("synthetic:") for v in fingerprints.values())):
        return None
    data = png.read_bytes()
    if t.exists() and t.read_bytes() == data:
        return None
    t.parent.mkdir(parents=True, exist_ok=True)
    tmp = t.with_name(f".{t.name}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, t)
    return t

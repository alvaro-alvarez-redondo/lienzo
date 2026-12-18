"""Reference images: the pixel signatures a reorganisation of the engine must reproduce.

`freeze(path, works, variants)` builds every figure of `works` once per variant into a temporary folder and writes
their signatures (`revisions.signature`, decoded pixels) to `path`; `compare(path)` builds them again and lists every
figure whose image differs. A variant is a set of switches (`{}`: the defaults). Builds go to a temporary folder,
so neither `out/`, the stable images nor the revisions are touched.

    lienzo reference freeze FILE [--work W...] [--variant KEY=VALUE...]
    lienzo reference check FILE
"""

from __future__ import annotations

import tempfile
from datetime import date
from pathlib import Path

import yaml

from lienzo import registry, revisions, style, versions


def _name(sw: dict) -> str:
    return "+".join(f"{k}={v}" for k, v in sorted(sw.items())) or "default"


def build_all(works: list[str], switches: dict) -> dict[str, str]:
    """{figure id: pixel signature} of every figure of `works` built with `switches`."""
    from lienzo import cli
    out, cache = {}, {}
    style.OVERRIDES.clear()
    style.set_switches(**switches)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            for w in works:
                for spec in registry.all_specs(w):
                    png = next(p for p in cli.build(spec, Path(tmp), cache) if p.suffix == ".png")
                    out[spec.id] = revisions.signature(png)
    finally:
        style.OVERRIDES.clear()
    return out


def freeze(path: Path, works: list[str] | None, variants: list[dict]) -> dict:
    """Freeze `works` (default: every project of the workspace); an empty list is refused."""
    from lienzo import projects
    works = list(works or projects.names())
    if not works or not any(registry.all_specs(w) for w in works):
        raise ValueError("reference freeze: no figure to freeze (no project, or projects without figures)")
    ref = {"frozen": date.today().isoformat(), "engine": versions.current(), "works": works,
           "variants": {_name(v): {"switches": v, "images": build_all(works, v)} for v in variants}}
    head = ("# Reference images: pixel signatures every reorganisation of the engine must reproduce.\n"
            "# Written by `lienzo reference freeze`; checked by `lienzo reference check`.\n")
    path.write_text(head + yaml.safe_dump(ref, sort_keys=False, width=140), encoding="utf-8", newline="\n")
    return ref


def compare(path: Path) -> dict[str, list[str]]:
    """{variant: [figure ids whose image differs from the reference, or that are missing]}."""
    ref = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not any(v["images"] for v in ref["variants"].values()):
        raise ValueError(f"{path}: holds no reference image, so nothing can be checked")
    out = {}
    for name, v in ref["variants"].items():
        now = build_all(ref["works"], v["switches"])
        out[name] = sorted(f for f in set(v["images"]) | set(now) if v["images"].get(f) != now.get(f))
    return out

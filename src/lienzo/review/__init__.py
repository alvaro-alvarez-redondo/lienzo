"""Local review of a work's figures: every version of each figure, and saved feedback per round.

- `manifest(work)`: figures in manuscript order, each with its versions oldest first (outside images the project
  names, e.g. a coauthor's images and builds of each release (`column_version`), the figure's revisions r1, r2, … (`lienzo.revisions`),
  a build not yet recorded as «current», comparison images `out/<work>/compare-<id>-*.png`).
- `server.serve(...)`: a standard-library HTTP server on 127.0.0.1 that serves the page, the images of the
  manifest only, and stores comments in `review/feedback-<round>.json` (atomic writes).
- `static.build(...)`: the same page as a folder that opens with a double click (`lienzo review --static <dir>`).
The page shows the main figures only: specs the project numbers (its `number` hook), in number order, each with `kind` «manuscript», a `short` label (F1, F2…) and `newest`, the
newest version that is not a comparison image: the default preferred version. A relegated figure keeps its
number, labelled «Figure N (relegated)». Proposals, candidates and promoted figures without a
number stay in the engine, buildable, off the page; their saved comments stay in `comments/`.
A revision is a change of the figure's image (decoded pixels); the old engine tags with the same image are its
`aliases`, so a comment that names one resolves on the page. Outside images and the comparison images are never
merged. An engine image built with a palette (the `palette` switch) names it (`palette`).
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from lienzo import REPO_ROOT, inputs, pack, projects, registry, revisions

# Engine versions are figure revisions (lienzo.revisions): r1, r2, … per figure, from
# config/revisions.yaml, images in out/revisions/<id>/. The engine tags - that named versions before are
# the revisions' aliases, so comments that name them still resolve (the legacy «current» of too).
# Variant builds shown beside the current images: out/<work>/variants/<tag>/<id>.png, listed as comparison
# versions (never the default preferred version), so a prototype is judged side by side with today's figure.
# The tags and labels come from the pack's review module (`VARIANTS`), e.g. one build per colour proposal.
VARIANTS: dict[str, str] = dict(getattr(pack.optional("review"), "VARIANTS", {}))
FEEDBACK = REPO_ROOT / "review"
ROUND = re.compile(r"^\d{2}_\d{2}_\d{2}[a-z]$")


def number(spec) -> int | None:
    """The figure's number on the review page, from its project (`number` hook), or
    None for a figure the page leaves out."""
    return projects.hook(spec.work, "number", lambda s: None)(spec)


def column_version(label: str, work: str) -> tuple[str, str] | None:
    """A `before_after` column (an outside image, e.g. a coauthor's build) as a review version (id, label), from the
    work's project (`column_version` hook), or None for a column the page leaves out."""
    return projects.hook(work, "column_version", lambda lab: None)(label)


def _palette(switches) -> dict:
    """{"palette": name} of a build's recorded switches, or {} where they name none."""
    name = switches.get("palette") if isinstance(switches, dict) else None
    return {"palette": name} if name else {}


def manifest(work: str | None = None, out_root: Path | None = None, reg: dict | None = None,
             store: Path | None = None) -> dict:
    """{"figures": [{id, title, label, pub_caption, versions: [{id, label[, title], path[, aliases]}]}]}; only
    existing files. Engine images are the figure's revisions; a build not yet recorded is «current»."""
    from lienzo import export
    work = projects.review_work(work)
    given, out_root = out_root, out_root or REPO_ROOT / "out"
    reg = revisions.load() if reg is None else reg
    store = store or out_root / "revisions"
    cols = inputs.local_paths().get("before_after", {}).get(work, {})
    figures = []
    main = sorted((s for s in registry.all_specs(work) if number(s) is not None), key=lambda s: (number(s), s.id))
    for s in main:
        versions = []
        for label, paths in cols.items():
            col = column_version(label, work)
            src = paths.get(s.id)
            if col and src and inputs.root_path(src).exists():
                versions.append({"id": col[0], "label": col[1], "path": str(inputs.root_path(src))})
        revs = reg.get(s.id, [])
        for r in revs:
            img = revisions.image(s.id, r, store)
            if img.exists():
                versions.append({"id": r["rev"], "label": revisions.label(r), "title": revisions.hover(r),
                                 "path": str(img), **_palette(r.get("switches")),
                                 **({"aliases": list(r["aliases"])} if r.get("aliases") else {})})
        engine = [v["id"] for v in versions if v["id"].startswith("r")]
        cur = export.destination(s, given) / f"{s.id}.png"   # the spec's own folder (its `output:`), as `record`
        if cur.exists() and (not revs or revisions.signature(cur) != revs[-1]["image"]):
            side = cur.with_suffix(".json")
            built = json.loads(side.read_text(encoding="utf-8")) if side.exists() else {}
            versions.append({"id": "current", "label": "Current build (not recorded)",
                             "title": "built after the latest revision; `lienzo record` makes it one", "path": str(cur),
                             **_palette(built.get("switches"))})
            engine.append("current")
        for c in sorted((out_root / work).glob(f"compare-{s.id}-*.png")):
            versions.append({"id": "compare-" + c.stem.split("-", 2)[2], "label": "Comparison: "
                             + c.stem.split("-", 2)[2].replace("_", " "), "path": str(c)})
        for tag, vlabel in VARIANTS.items():
            v = out_root / work / "variants" / tag / f"{s.id}.png"
            if v.exists():
                versions.append({"id": f"compare-variant_{tag}", "label": vlabel, "path": str(v)})
        n = number(s)
        label = f"Figure {n}" + (" (relegated)" if s.review == "relegated" else "")
        newest = engine[-1] if engine else next((v["id"] for v in reversed(versions)
                                                 if not v["id"].startswith("compare-")), None)
        figures.append({"id": s.id, "title": s.title, "label": label, "kind": "manuscript", "short": f"F{n}",
                        "newest": newest, "pub_caption": " ".join((s.pub_caption or s.caption).split()),
                        "versions": versions})
    return {"work": work, "figures": figures}


def manifest_all(out_root: Path | None = None, reg: dict | None = None, store: Path | None = None) -> dict:
    """The combined page's manifest: every category of the workspace (`review.categories`), in order, each with its
    figures as `manifest` lists them for their project (numbers, versions), the category's id and title added."""
    from lienzo.review import categories
    groups = categories.assign()
    per_work: dict[str, dict] = {}
    figures = []
    for c in categories.categories():
        for s in sorted(groups[c["id"]], key=lambda s: (number(s) if number(s) is not None else 10 ** 6, s.id)):
            if s.work not in per_work:
                per_work[s.work] = {f["id"]: f for f in manifest(s.work, out_root, reg, store)["figures"]}
            f = per_work[s.work].get(s.id)
            if f is not None:                        # on the page only if its project numbers it
                figures.append({**f, "work": s.work, "category": c["id"], "label": f"{c['title']} · {f['label']}"})
    return {"work": categories.ALL, "title": categories.title(),
            "categories": [{"id": c["id"], "title": c["title"]} for c in categories.categories()],
            "figures": figures}


def new_round(today: date | None = None, folder: Path = FEEDBACK) -> str:
    """The next unused round name of today: yy_mm_dd plus a letter."""
    d = (today or date.today()).strftime("%y_%m_%d")
    return next_round(d, {p.stem.split("-", 1)[1] for p in folder.glob(f"feedback-{d}*.json")})


def next_round(day: str, used: set) -> str:
    """`day` (yy_mm_dd) plus the first letter whose round is not in `used`."""
    for letter in "abcdefghijklmnopqrstuvwxyz":
        if day + letter not in used:
            return day + letter
    raise RuntimeError("no round letter left for today")

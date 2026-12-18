"""Figure revisions: `r1`, `r2`, … per figure id, a new one only when the figure's image changes.

A change is a change of the decoded pixels (the bytes when an image cannot be decoded), measured against the
figure's latest revision, so two builds with no image change never move the counter. `lienzo record --why TEXT` is the
release step: it compares each figure's current build (`out/<work>/<id>.png`, a real build: real inputs, default
switches) with its latest revision and records the ones that changed.

    config/revisions.yaml           the registry (in git): per figure, its revisions oldest first, each with
                                    rev, date, engine (the release tag), data (the project's data label, or null),
                                    switches, image (pixel signature), why (one line) and aliases (the old
                                    engine tags whose image it is, so comments that name them still resolve)
    out/revisions/<id>/r<N>.png     the revision's image (not in git, like every output)

A reviewer sees `r7 · 11 dic · datos 06-12`, with the engine tag and the why on hover (`label`, `hover`).
Revisions were numbered once from the kept review images `out/review/<tag>/` (`from_tags`).
"""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date
from pathlib import Path

import yaml

from lienzo import REPO_ROOT, export, inputs, registry, versions

REGISTRY = REPO_ROOT / "config" / "revisions.yaml"
STORE = REPO_ROOT / "out" / "revisions"
# Month names in revision labels: the pack's `months` (pack.yaml), else the workspace's, else English.
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def months() -> list[str]:
    from lienzo import pack, setting
    names = pack.META.get("months") or setting("months") or MONTHS_EN
    if len(names) != 12:
        raise ValueError(f"months: twelve names expected, got {len(names)}")
    return list(names)


def signature(p: Path) -> str:
    """What makes two images equal: the decoded pixels (mode, size, data), so a metadata-only difference is
    no change; the bytes when the file cannot be decoded."""
    try:
        from PIL import Image
        with Image.open(p) as im:
            im.load()
            return "px:" + hashlib.sha256(f"{im.mode}{im.size}".encode() + im.tobytes()).hexdigest()
    except (ImportError, OSError):
        return "bytes:" + hashlib.sha256(p.read_bytes()).hexdigest()


def load(path: Path | None = None) -> dict:
    path = path or REGISTRY
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}


def save(reg: dict, path: Path | None = None) -> None:
    path = path or REGISTRY
    head = ("# Figure revisions (README, «Versions»): written by `lienzo record`, never by hand. Per figure id, oldest\n"
            "# first. image: pixel signature of out/revisions/<id>/<rev>.png; aliases: old engine tags with that image.\n")
    body = yaml.safe_dump(dict(sorted(reg.items())), sort_keys=False, allow_unicode=True, width=120)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(head + body, encoding="utf-8", newline="\n")
    tmp.replace(path)


def label(rev: dict) -> str:
    """`r7 · 11 Dec · <data label>` (no data part for a figure that reads no data release); month names from
    `months `."""
    d = date.fromisoformat(str(rev["date"]))
    parts = [rev["rev"], f"{d.day} {months()[d.month - 1]}"] + ([rev["data"]] if rev.get("data") else [])
    return " · ".join(parts)


def hover(rev: dict) -> str:
    """The engine tag and the why, shown on hover."""
    return f"engine {rev['engine']}" + (f" · {rev['why']}" if rev.get("why") else "")


def image(fid: str, rev: dict, store: Path | None = None) -> Path:
    return (store or STORE) / fid / f"{rev['rev']}.png"


def resolve(revs: list[dict], vid: str) -> str | None:
    """A version id of any age as a revision: `r7` as is; an old engine tag (` `) or the legacy «current»
    of through the aliases. None when no revision of the figure has it."""
    for r in revs:
        if vid == r["rev"] or vid in (r.get("aliases") or []):
            return r["rev"]
    return None


def _append(revs: list, fid: str, png: Path, store: Path, **fields) -> dict:
    rev = {"rev": f"r{len(revs) + 1}", **fields, "image": signature(png)}
    rev.setdefault("aliases", [])
    dst = image(fid, rev, store)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(png, dst)
    revs.append(rev)
    return rev


def _real(side: dict) -> bool:
    """A real build: no synthetic input (variants never write to the figure's own folder)."""
    return not any(str(v).startswith("synthetic:") for v in (side.get("inputs") or {}).values())


def record(work: str, why: str, *, today: date | None = None, out_root: Path | None = None,
           path: Path | None = None, store: Path | None = None) -> list[tuple[str, str]]:
    """Record a revision for every figure of `work` whose current build differs from its latest revision.
    Returns [(figure id, new revision)]; also writes the revision into each built figure's sidecar."""
    reg, new = load(path), []
    today = today or date.today()
    store = store or ((out_root / "revisions") if out_root else STORE)
    for spec in registry.all_specs(work):
        png = export.destination(spec, out_root) / f"{spec.id}.png"
        side_p = png.with_suffix(".json")
        if not png.exists():
            continue
        side = json.loads(side_p.read_text(encoding="utf-8")) if side_p.exists() else {}
        if not _real(side):
            continue
        revs = reg.setdefault(spec.id, [])
        if not revs or revs[-1]["image"] != signature(png):
            r = _append(revs, spec.id, png, store, date=today.isoformat(), engine=versions.current(),
                        data=inputs.data_label() if inputs.uses_release(spec) else None,
                        switches=side.get("switches") or "default", why=why)
            new.append((spec.id, r["rev"]))
        if side_p.exists():
            side["revision"] = {"rev": revs[-1]["rev"], "label": label(revs[-1]), "engine": revs[-1]["engine"]}
            side_p.write_text(json.dumps(side, indent=1), encoding="utf-8")
    save(reg, path)
    return new


def current_label(spec, png: Path, reg: dict | None = None) -> str:
    """The label of the revision a built image is, or «not recorded»."""
    revs = (load() if reg is None else reg).get(spec.id, [])
    if revs and png.exists() and revs[-1]["image"] == signature(png):
        return label(revs[-1])
    return "not recorded"


def from_tags(work: str, tags: list[dict], review_root: Path, *, legacy_current: str | None = None,
              out_root: Path | None = None, path: Path | None = None, store: Path | None = None) -> dict:
    """Number the past revisions once, oldest first, from the kept review images `review_root/<tag>/<id>.png`.
    `tags`: [{tag, date, data (release id or None), why}] in release order. A tag whose image equals the figure's
    previous one is an alias of that revision. A figure's current build, when it differs from its last kept
    image, is one more revision (engine: the build's own). `legacy_current`: the tag that the
    comments call «current» . Writes and returns the registry."""
    reg = {}
    store = store or ((out_root / "revisions") if out_root else STORE)
    for spec in registry.all_specs(work):
        revs: list = []
        for t in tags:
            p = review_root / t["tag"] / f"{spec.id}.png"
            if not p.exists():
                continue
            if revs and revs[-1]["image"] == signature(p):
                revs[-1]["aliases"].append(t["tag"])
                continue
            data = inputs.data_label(t["data"], spec.work) if t["data"] and inputs.uses_release(spec) else None
            _append(revs, spec.id, p, store, date=t["date"], engine=t["tag"], data=data, switches="default",
                    why=t["why"], aliases=[t["tag"]])
        cur = export.destination(spec, out_root) / f"{spec.id}.png"
        if cur.exists() and (not revs or revs[-1]["image"] != signature(cur)):
            side = json.loads(cur.with_suffix(".json").read_text(encoding="utf-8"))
            built = str(side.get("built", ""))[:10] or date.today().isoformat()
            _append(revs, spec.id, cur, store, date=built, engine=versions.to_tag(str(side.get("engine"))),
                    data=inputs.data_label() if inputs.uses_release(spec) else None,
                    switches=side.get("switches") or "default", why="build before revisions were recorded (no review image)")
        if legacy_current:
            for r in revs:
                if legacy_current in r["aliases"]:
                    r["aliases"].append("current")
        if revs:
            reg[spec.id] = revs
    save(reg, path)
    return reg


def map_round(data: dict, reg: dict) -> tuple[dict, list[str]]:
    """A comment round with every version id as a revision: `version`, `preferred_version` and the regions'
    `version`. The original is not changed; ids that resolve to no revision (a discarded figure) stay as they are
    and are listed."""
    from lienzo import projects
    out = json.loads(json.dumps(data))
    left = []
    works = [data["work"]] if data.get("work") in projects.names() else projects.names()   # the combined page: all
    outside = ("compare-", *(x for w in works for x in projects.hook(w, "OUTSIDE_VERSIONS", ())))

    def m(fid, vid):
        if vid in (None, "all") or str(vid).startswith(outside):
            return vid
        r = resolve(reg.get(fid, []), vid)
        if r is None:
            left.append(f"{fid}: {vid}")
            return vid
        return r
    for e in out.get("entries", []):
        e["version"] = m(e["figure"], e.get("version"))
        if "preferred_version" in e:
            e["preferred_version"] = m(e["figure"], e["preferred_version"])
        for r in e.get("regions") or []:
            r["version"] = m(e["figure"], r.get("version"))
    out["mapped"] = {"from": "engine tags", "to": "figure revisions"}
    return out, left


def write_latest_index(work: str, reg: dict | None = None) -> Path | None:
    """The stable images' revisions: `versions.md` beside them, one line per numbered figure."""
    from lienzo import latest
    reg = load() if reg is None else reg
    rows = []
    for spec in registry.all_specs(work):
        t = latest.target(spec)
        if t is None:
            continue
        revs = reg.get(spec.id, [])
        if revs and t.exists() and signature(t) == revs[-1]["image"]:
            rows.append((t.name, spec.manuscript, label(revs[-1]), revs[-1]["engine"]))
        else:
            rows.append((t.name, spec.manuscript, "not recorded", ""))
    if not rows:
        return None
    folder = latest.target(next(s for s in registry.all_specs(work) if latest.target(s)))  # type: ignore[arg-type]
    out = folder.parent / "versions.md"
    lines = ["# Revision of each stable image", "",
             "Written by `lienzo record`. Revision · date · data; engine release in the last column.",
             "", "| Image | Figure | Revision | Engine |", "|---|---|---|---|"]
    lines += [f"| `{a}` | {b} | {c} | {d} |" for a, b, c, d in sorted(rows)]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out

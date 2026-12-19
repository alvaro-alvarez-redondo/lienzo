"""The review page as a private Claude artifact for the phone, and the filing of the rounds it stores.

    lienzo review --artifact DIR      writes DIR/index.html and its images, ready for the artifact server's
                                  publish-from-files; a Claude session publishes it (owner only) and declares
                                  `db` with owner-only rules
    lienzo file-rounds DUMP COMMENTS  writes the rounds a session read from the artifact's db (DUMP: db_list's lines)
                                  into COMMENTS (the folder where review rounds are filed)

The page is `page.html` in a third mode, `mode: "artifact"`: the draft round lives in the artifact's db
(`review/draft`) as well as in the browser, so it survives a reload and follows the reviewer to another device;
«Send» stores the round as `sent/<file stem>`, the exact object the desktop page downloads (`TG.exported`). Palette
choices (`palettes-…`), stored apart until 0.1.12, are still filed as before. Nothing checks the db by itself: a
session reads `sent` when the reviewer asks, files each document with `file_rounds`, then marks it with a `filed`
field.

Content: for each main figure its two latest engine versions (`r…` or an unrecorded `current`) and its builds
with each colour proposal; no outside image (a coauthor's) and no other comparison image. Images are WebP, longest side
`MAX_PX`; the colour-proposal examples (`example.js`) go as they are.
"""

from __future__ import annotations

import io
import json
import re
from pathlib import Path

from PIL import Image

from lienzo import inputs, projects, review
from lienzo.review import static

KEEP = 2                                          # engine versions per figure
MAX_PX = 1600
QUALITY = 85
ENGINE = re.compile(r"^(r\d+|current)$")
PROPOSAL = "compare-variant_palette-"


def comments_folder(work: str) -> Path:
    """Where the work's review rounds are filed: its project.yaml `comments` (the combined page: the workspace's
    `review.comments`), read from the root; else `review/comments/` of the workspace."""
    from lienzo import REPO_ROOT, setting
    from lienzo.review import categories
    folder = ((setting("review") or {}).get("comments") if work == categories.ALL
              else projects.config(work).get("comments"))
    return inputs.root_path(folder) if folder else REPO_ROOT / "review" / "comments"


SEARCH = ('<meta name="claude:search" content="A private figure review page for the phone: each figure of the article with '
          'its latest versions and colour proposals, comment boxes, a preferred version and colour comments. The draft '
          'is kept between visits; Send stores the round.">')
STEM = re.compile(r"^(feedback-\d{2}_\d{2}_\d{2}[a-z]-[a-z0-9_]+-\d{2}_\d{2}_\d{2}_\d{4}|palettes-\d{2}_\d{2}_\d{2}_\d{4}-[a-z0-9_]+)$")
ROUND_KEYS = ("round", "work", "round_status", "reviewer", "entries", "proposal_comments")
# The key order of the files the desktop page writes (comments/feedback-<round>-<name>-<yy_mm_dd_hhmm>.json): the db
# hands documents back with their keys sorted, so filing puts them back in this order; unknown keys follow as given.
ORDER = {"round": ("format", "round", "work", "round_status", "reviewer", "created", "updated", "entries",
                   "proposal_comments", "custom_palettes", "preferred_palette", "submitted"),   # 0.1.9
         "entry": ("figure", "version", "comment", "timestamp", "status", "regions", "preferred_version",
                   "preferred_source"),
         "region": ("id", "version", "x", "y", "w", "h", "comment", "timestamp"),
         "colour": ("level", "proposal", "proposal_name", "palette", "palette_source", "position", "hex", "colour_name",
                    "comment", "status", "timestamp", "new_hex"),
         "choice": ("kind", "format", "work", "engine_release", "created", "reviewer", "note", "proposal", "name", "roles",
                    "checks", "selections", "proposal_comments")}


def pick(versions: list[dict], keep: int = KEEP) -> list[dict]:
    """The versions the artifact shows: the `keep` latest engine versions, then the colour-proposal builds."""
    engine = [v for v in versions if ENGINE.match(v["id"])][-keep:]
    return engine + [v for v in versions if v["id"].startswith(PROPOSAL)]


def webp(src: Path, max_px: int = MAX_PX) -> bytes:
    """`src` as WebP, its longest side at most `max_px` (never enlarged)."""
    with Image.open(src) as im:
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
        im.thumbnail((max_px, max_px), Image.LANCZOS)
        out = io.BytesIO()
        im.save(out, "WEBP", quality=QUALITY, method=6)
        return out.getvalue()


def build(dest: Path, work: str | None = None, round_name: str | None = None, out_root: Path | None = None,
          comments: Path | None = None) -> dict:
    """Write DEST/index.html and the files it names (DEST is emptied of earlier builds' files first).
    Returns {"page", "files", "bytes"}. The round is the desktop page's open round (`static.round_for`)."""
    from lienzo.review import categories
    dest = Path(dest).resolve()
    work = categories.ALL if work in (None, categories.ALL) else work
    comments = comments or comments_folder(work)
    public, images, scripts = static.payload(work, round_name or static.round_for(comments), out_root)
    public["mode"] = "artifact"
    keep_rel = {}
    for f in public["figures"]:
        f["versions"] = pick(f["versions"])
        engine = [v["id"] for v in f["versions"] if ENGINE.match(v["id"])]
        f["newest"] = engine[-1] if engine else f["newest"]
        for v in f["versions"]:
            rel = v["url"].removesuffix(".png") + ".webp"
            keep_rel[rel] = images[v["url"]]
            v["url"] = rel
    files = {}
    for rel, src in keep_rel.items():
        files[rel] = webp(src)
    for rel, body in scripts.items():
        files[rel] = body.encode("utf-8")
    html = static.embed(public)
    title = re.search(r"<title>.*?</title>", html).group(0)
    files["index.html"] = html.replace(title, title + "\n" + SEARCH, 1).encode("utf-8")
    key = f"artifact-{work}"
    if dest.exists():                         # only what the last run wrote here, never other files
        static.warn_stale(dest, static.prune(dest, key, set(files), legacy="artifact",
                                             old_rule=("**/*.webp", "**/example.js")))
    for rel, body in files.items():
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
    static.record_written(dest, key, set(files), legacy="artifact")
    return {"page": dest / "index.html", "files": len(files), "bytes": sum(len(b) for b in files.values())}


def documents(dump: str) -> list[tuple[str, dict]]:
    """(id, data) of each document in DUMP: db_list's or db_query's lines, one JSON object each ({"id", "data", …});
    other lines (the tool's notices) are skipped."""
    docs = []
    for line in dump.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        d = json.loads(line)
        if isinstance(d, dict) and "id" in d and isinstance(d.get("data"), dict):
            docs.append((d["id"], d["data"]))
    return docs


def check(doc_id: str, data: dict) -> None:
    """Refuse what is not a file the desktop page could have written: a stem outside the naming scheme, a round
    without its keys or not submitted, a palette choice of another kind."""
    if not STEM.match(doc_id):
        raise ValueError(f"{doc_id}: not a feedback-<round>-<name>-<stamp> or palettes-<stamp>-<name> name")
    if doc_id.startswith("feedback-"):
        missing = [k for k in ROUND_KEYS if k not in data]
        if missing:
            raise ValueError(f"{doc_id}: missing {', '.join(missing)}")
        if data["round_status"] != "submitted" or data["round"] != doc_id.split("-")[1]:
            raise ValueError(f"{doc_id}: not the submitted round {doc_id.split('-')[1]}")
    elif data.get("kind") != "proposal_choice":
        raise ValueError(f"{doc_id}: a palettes file must be a proposal_choice")


def _ordered(d: dict, kind: str) -> dict:
    keys = [k for k in ORDER[kind] if k in d] + [k for k in d if k not in ORDER[kind]]
    return {k: d[k] for k in keys}


def restore(data: dict) -> dict:
    """`data` with its keys in the desktop file's order (rounds, their entries and regions, colour comments, and the
    top level of a palette choice)."""
    if data.get("kind") == "proposal_choice":
        out = _ordered(data, "choice")
    else:
        out = _ordered(data, "round")
        out["entries"] = [{**_ordered(e, "entry"), **({"regions": [_ordered(r, "region") for r in e["regions"]]}
                                                      if isinstance(e.get("regions"), list) else {})}
                          for e in data.get("entries", [])]
    if isinstance(out.get("proposal_comments"), list):
        out["proposal_comments"] = [_ordered(c, "colour") for c in out["proposal_comments"]]
    return out


def text(data: dict) -> str:
    """The file's bytes as the desktop page writes them: JSON.stringify(x, null, 1), keys in the page's order."""
    return json.dumps(restore(data), ensure_ascii=False, indent=1)


def file_rounds(dump: str, comments: Path) -> list[Path]:
    """Write each unfiled document of DUMP to COMMENTS/<id>.json; returns the files written. A document already
    marked `filed` is skipped; a file already there with other content is never overwritten (ValueError)."""
    docs = [(i, d) for i, d in documents(dump) if "filed" not in d]
    for i, d in docs:
        check(i, d)
    written = []
    for i, d in docs:
        # bytes, not text: on Windows write_text turned "\n" into "\r\n" , and read_text hid it on comparison
        target, body = Path(comments) / f"{i}.json", text(d).encode("utf-8")
        if target.exists():
            if target.read_bytes() != body:
                raise ValueError(f"{target.name} exists with other content: not overwritten")
            continue
        target.write_bytes(body)
        written.append(target)
    return written

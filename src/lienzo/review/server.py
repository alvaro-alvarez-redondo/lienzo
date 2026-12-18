"""The review server: standard library only, bound to 127.0.0.1, nothing leaves the computer.

GET  /                  the page
GET  /api/manifest      figures and versions (image URLs only, no paths)
GET  /api/feedback      the round's comments
POST /api/feedback      {figure, version, comment, status[, preferred_version, regions, reviewer]}: one entry per
                        (figure, version), saved atomically; `all` entries carry the preferred version and regions
POST /api/submit        round_status = submitted
GET  /img/<n>           the n-th image of the manifest (no other file is served)
GET  /download          the round's JSON as an attachment
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from lienzo import review

HOST = "127.0.0.1"
PAGE = Path(__file__).with_name("page.html")
_lock = threading.Lock()


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load(path: Path, round_name: str) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"round": round_name, "round_status": "in_progress", "created": now(), "updated": now(), "entries": []}


def save(path: Path, data: dict) -> None:
    """Atomic: write a temporary file in the same folder, then replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data["updated"] = now()
    fd, tmp = tempfile.mkstemp(prefix=path.stem + ".", suffix=".tmp", dir=path.parent)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def check_regions(regions, versions: set) -> list:
    """Region comments (T113): [{id, version, x, y, w, h, comment, timestamp}], coordinates as fractions of the image."""
    if not isinstance(regions, list) or len(regions) > 200:
        raise ValueError("regions must be a list (at most 200)")
    out = []
    for r in regions:
        if not isinstance(r, dict) or r.get("version") not in versions:
            raise ValueError("each region needs a known version")
        xywh = [r.get(k) for k in ("x", "y", "w", "h")]
        if not all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in xywh):
            raise ValueError("region coordinates are fractions between 0 and 1")
        out.append({"id": int(r.get("id", len(out) + 1)), "version": r["version"], **dict(zip("xywh", xywh)),
                    "comment": str(r.get("comment", "")), "timestamp": str(r.get("timestamp") or now())})
    return out


def upsert(data: dict, figure: str, version: str, comment: str, status: str = "open",
           preferred_version: str | None = None, regions: list | None = None) -> dict:
    """One entry per (figure, version). The figure's `all` entry also holds `preferred_version` and `regions`."""
    if status not in ("open", "done"):
        raise ValueError("status must be open or done")
    extra = {}
    if version == "all":
        extra = {"preferred_version": preferred_version or None,
                 "preferred_source": "chosen" if preferred_version else "default", "regions": regions or []}
    for e in data["entries"]:
        if e["figure"] == figure and e["version"] == version:
            e.update(comment=comment, status=status, timestamp=now(), **extra)
            return data
    data["entries"].append({"figure": figure, "version": version, "comment": comment, "timestamp": now(),
                            "status": status, **extra})
    return data


def with_defaults(data: dict, man: dict) -> dict:
    """Every figure gets an `all` entry whose `preferred_version` is the chosen one or, by default, the newest version
    (`preferred_source`: `chosen` / `default`; T114)."""
    for f in man["figures"]:
        e = next((x for x in data["entries"] if x["figure"] == f["id"] and x["version"] == "all"), None)
        if e is None:
            e = {"figure": f["id"], "version": "all", "comment": "", "timestamp": data.get("created") or now(),
                 "status": "open", "regions": []}
            data["entries"].append(e)
        if e.get("preferred_version") and e.get("preferred_source") != "default":
            e["preferred_source"] = "chosen"
        else:
            e["preferred_version"], e["preferred_source"] = f.get("newest"), "default"
        e.setdefault("regions", [])
    return data


def make_handler(man: dict, path: Path, round_name: str):
    images = [v["path"] for f in man["figures"] for v in f["versions"]]
    public = {"work": man["work"], "round": round_name, "figures": []}
    k = 0
    for f in man["figures"]:
        vs = []
        for v in f["versions"]:
            vs.append({"id": v["id"], "label": v["label"], "url": f"/img/{k}", **({"aliases": v["aliases"]} if v.get("aliases") else {})})
            k += 1
        public["figures"].append({**{x: f[x] for x in ("id", "title", "label", "kind", "short", "newest", "pub_caption")},
                                  "versions": vs})
    known = {f["id"]: {x for v in f["versions"] for x in [v["id"], *v.get("aliases", [])]} | {"all"}  # T122: old ids stay valid
             for f in man["figures"]}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):  # quiet
            pass

        def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for k_, v_ in (extra or {}).items():
                self.send_header(k_, v_)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code=200):
            self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                return self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            if self.path == "/api/manifest":
                return self._json(public)
            if self.path == "/api/feedback":
                with _lock:
                    return self._json(load(path, round_name))
            if self.path == "/download":
                with _lock:
                    body = json.dumps(with_defaults(load(path, round_name), man), ensure_ascii=False, indent=1).encode("utf-8")
                return self._send(200, body, "application/json; charset=utf-8",
                                  {"Content-Disposition": f'attachment; filename="{path.name}"'})
            if self.path.startswith("/img/"):
                try:
                    p = Path(images[int(self.path[5:])])
                except (ValueError, IndexError):
                    return self._send(404, b"not found", "text/plain")
                return self._send(200, p.read_bytes(), "image/png")
            return self._send(404, b"not found", "text/plain")

        def do_POST(self):
            n = int(self.headers.get("Content-Length", "0") or 0)
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except json.JSONDecodeError:
                return self._json({"error": "invalid JSON"}, 400)
            with _lock:
                data = load(path, round_name)
                if self.path == "/api/feedback":
                    fig, ver = body.get("figure"), body.get("version", "all")
                    if fig not in known or ver not in known[fig]:
                        return self._json({"error": "unknown figure or version"}, 400)
                    try:
                        pv = body.get("preferred_version") or None
                        if pv is not None and pv not in known[fig]:
                            raise ValueError("unknown preferred version")
                        regions = check_regions(body.get("regions") or [], known[fig] - {"all"})
                        upsert(data, fig, ver, str(body.get("comment", "")), body.get("status", "open"), pv, regions)
                        if body.get("reviewer"):
                            data["reviewer"] = str(body["reviewer"])[:80]
                    except ValueError as e:
                        return self._json({"error": str(e)}, 400)
                    if data.get("round_status") == "submitted" and body.get("reopen"):
                        data["round_status"] = "in_progress"
                elif self.path == "/api/submit":
                    data["round_status"] = "submitted"
                    data["submitted"] = now()
                else:
                    return self._json({"error": "not found"}, 404)
                save(path, with_defaults(data, man))
            return self._json({"ok": True, "updated": data["updated"], "round_status": data["round_status"]})

    return Handler


def serve(work: str | None = None, round_name: str | None = None, port: int = 0, open_browser: bool = True,
          folder: Path | None = None):
    """Start the server (blocking unless used through `start`). Returns nothing; prints the URL."""
    httpd, url = start(work, round_name, port, folder)
    print(url, flush=True)
    if open_browser:
        import webbrowser
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


def start(work: str | None = None, round_name: str | None = None, port: int = 0, folder: Path | None = None):
    """Create the server bound to 127.0.0.1 (port 0: a free one); returns (server, url)."""
    folder = folder or review.FEEDBACK
    round_name = round_name or review.new_round(folder=folder)
    if not review.ROUND.match(round_name):
        raise ValueError("round must be yy_mm_dd plus a letter, e.g. 26_12_06a")
    path = folder / f"feedback-{round_name}.json"
    with _lock:
        if not path.exists():
            save(path, load(path, round_name))
    httpd = ThreadingHTTPServer((HOST, port), make_handler(review.manifest(work), path, round_name))
    return httpd, f"http://{HOST}:{httpd.server_address[1]}/"

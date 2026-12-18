"""Pinned inputs: every data file is named in a project's inputs.yaml (projects/<work>/inputs.yaml) with its
SHA-256 and checked on load. Pin names are one namespace across the projects.

Data are used exactly as in the sources: this module reads, it never fills, interpolates or corrects.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import polars as pl
import yaml

from lienzo import REPO_ROOT
from lienzo.inputs import synthetic

CONFIG = REPO_ROOT / "config"
VECTOR_SUFFIXES = {".shp", ".gpkg", ".geojson"}


class InputError(RuntimeError):
    pass


def _yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _manifests() -> list[dict]:
    return [_yaml(p) for p in sorted((REPO_ROOT / "projects").glob("*/inputs.yaml"))]


def manifest() -> dict:
    """{pin name: pin} of every project's inputs.yaml; a name pinned twice is an error."""
    out: dict = {}
    for m in _manifests():
        for name, pin in (m.get("inputs") or {}).items():
            if name in out:
                raise InputError(f"input '{name}' is pinned in two projects")
            out[name] = pin
    return out


def data_label(release: str | None = None, work: str | None = None) -> str | None:
    """The short label of a project's data release, shown with each revision of a figure that reads it: the
    project's `data_label(release)` hook names it (none: the release id as it is). Without a release, the label
    of the release pinned now (`data: label` in a project's inputs.yaml), or None."""
    from lienzo import projects
    if release is None:
        return next((m["data"]["label"] for m in _manifests() if m.get("data")), None)
    hook = projects.hook(work or projects.default(), "data_label")
    return hook(release) if hook is not None else release


def uses_release(spec) -> bool:
    """A figure reads its project's data release (the project's `uses_release` hook, none: False)."""
    from lienzo import projects
    return bool(projects.hook(spec.work, "uses_release", lambda s: False)(spec))


def local_paths() -> dict:
    p = CONFIG / "paths.local.yaml"
    return _yaml(p) if p.exists() else {}


def root() -> Path:
    """The folder relative paths are read from (inputs, outputs, stable images, comments): `root` in
    config/paths.local.yaml, relative to the workspace; by default the workspace itself, so nothing is written
    outside it unless the user says so."""
    return (REPO_ROOT / local_paths().get("root", ".")).resolve()


def root_path(raw: str | Path) -> Path:
    """A path from the configuration: absolute as given, relative read from `root `."""
    p = Path(raw)
    return p if p.is_absolute() else (root() / p).resolve()



def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


@dataclass
class Status:
    """State of one pinned input on this machine. `state` is ok | synthetic | missing | mismatch | unknown."""
    name: str
    state: str
    detail: str = ""
    path: Path | None = None
    digest: str | None = None


def status(name: str, *, hash_file: bool = True) -> Status:
    """Resolve a pinned input without reading its data. With hash_file=False a present file is reported ok
    unchecked (cheap test for availability); load always checks the hash."""
    pins = manifest()
    if name not in pins:
        return Status(name, "unknown", "not in any project's inputs.yaml")
    pin = pins[name]
    if pin.get("synthetic"):
        return Status(name, "synthetic", "generated in code")
    raw = local_paths().get("inputs", {}).get(name)
    if not raw:
        return Status(name, "missing", "no path in config/paths.local.yaml")
    path = root_path(raw)  # a relative path is read from the root (e.g. a file versioned beside the workspace)
    if not path.exists():
        return Status(name, "missing", f"{path} not found", path)
    if not hash_file:
        return Status(name, "ok", "present, hash not checked", path)
    digest = sha256(path)
    if digest != pin.get("sha256"):
        return Status(name, "mismatch", f"SHA-256 {digest} differs from the pin {pin.get('sha256')}", path, digest)
    return Status(name, "ok", "hash matches the pin", path, digest)


def available(name: str) -> bool:
    """True when the input can be built from on this machine (synthetic, or a file present at its path)."""
    return status(name, hash_file=False).state in {"ok", "synthetic"}


def check() -> list[Status]:
    """Status of every pinned input, hashing each file present."""
    return [status(n) for n in manifest()]


def _read(path: Path, csv: dict | None = None):
    """Read a pinned file. CSV/TSV come back as strings, unquoted by default; a pin's `csv` options (e.g.
    `quote_char: '"'` for a file whose labels are quoted) are passed to polars."""
    if path.suffix == ".parquet":
        return pl.read_parquet(path)
    if path.suffix in {".tsv", ".csv"}:
        sep = "\t" if path.suffix == ".tsv" else ","
        opts = {"quote_char": None, **(csv or {})}
        return pl.read_csv(path, separator=sep, infer_schema_length=0, **opts)
    if path.suffix in VECTOR_SUFFIXES:
        import geopandas as gpd
        return gpd.read_file(path)
    raise InputError(f"unsupported format {path.suffix}")


def load(name: str):
    """Return (data, fingerprint) for a pinned input. Stops if the file is missing or its hash differs.
    Tables come back as polars DataFrames (CSV/TSV as strings, as in the file); vector files as GeoDataFrames."""
    st = status(name)
    if st.state == "synthetic":
        return synthetic.generate(name), f"synthetic:{name}"
    if st.state != "ok":
        raise InputError(f"input '{name}': {st.detail}")
    try:
        return _read(st.path, manifest()[name].get("csv")), st.digest
    except InputError as e:
        raise InputError(f"input '{name}': {e}") from None

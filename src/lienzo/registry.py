"""Figure registry: one YAML spec and one Python module per figure, side by side in projects/<work>/figures/ ."""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from lienzo import projects, style
REQUIRED = ["id", "work", "status", "title", "message", "caption", "inputs"]
STATUSES = ["idea", "draft", "ready", "in_manuscript", "superseded"]
REVIEWS = [None, "promoted", "relegated"]


@dataclass
class Spec:
    id: str
    work: str
    status: str
    title: str
    message: str
    caption: str
    inputs: list[str]
    output: str | None = None  # folder relative to the root (inputs.root); None writes to out/<work>/
    formats: list[str] = field(default_factory=lambda: ["png", "svg", "pdf"])
    width: str = "two_column"
    height_mm: float = 80
    params: dict = field(default_factory=dict)  # figure-specific constants (orders, bins, colours, spans)
    style: str = "house"       # style profile applied before the build (style.PROFILES)
    stamp: str | None = None   # text of a discreet stamp the CLI adds (e.g. internal draft); `lienzo build --no-stamp` drops it
    replaces: str | None = None    # id of the figure this one redraws (e.g. a coauthor's figure)
    manuscript: str | None = None  # where the figure stands in a manuscript (e.g. «Figure 4»)
    pub_caption: str | None = None  # the publication caption: <= 120 words, no internal provenance
    deposit_tables: list = field(default_factory=list)  # data tables the figure needs in a deposit, † = tbc
    placement: str | None = None   # proposed placement, ordering the contact sheet: «main», «supplement»
    review: str | None = None      # the reviewer's call on the review page: «promoted» to a figure without a
                                   # number yet, or «relegated» to the suggested figures; `manuscript` is kept
    review_label: str | None = None  # the page's label of a promoted figure (default «Figure (promoted)»)
    category: str | None = None    # the review category the figure belongs to, overriding the workspace's
    path: Path | None = None

    @property
    def module(self) -> Path:
        return self.path.with_suffix(".py")

    def build_function(self):
        spec = importlib.util.spec_from_file_location(self.id.replace("-", "__"), self.module)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.build


class SpecError(ValueError):
    pass


def read(path: Path) -> Spec:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    missing = [k for k in REQUIRED if k not in data]
    if missing:
        raise SpecError(f"{path.name}: missing {missing}")
    if data["id"] != path.stem:
        raise SpecError(f"{path.name}: id '{data['id']}' must equal the file name")
    if data["work"] != path.parent.parent.name:
        raise SpecError(f"{path.name}: work '{data['work']}' must equal its project '{path.parent.parent.name}'")
    if data["status"] not in STATUSES:
        raise SpecError(f"{path.name}: status must be one of {STATUSES}")
    if data.get("review") not in REVIEWS:
        raise SpecError(f"{path.name}: review must be one of {REVIEWS}")
    if data.get("style", "house") not in style.PROFILES:
        raise SpecError(f"{path.name}: style must be one of {style.PROFILES}")
    if not path.with_suffix(".py").exists():
        raise SpecError(f"{path.name}: no module {path.with_suffix('.py').name}")
    known = set(Spec.__dataclass_fields__) - {"path"}
    return Spec(**{k: v for k, v in data.items() if k in known}, path=path)


def folder(work: str) -> Path:
    """The folder of a work's specs and modules: projects/<work>/figures/."""
    return projects.folder(work)


def all_specs(work: str | None = None) -> list[Spec]:
    paths = sorted(projects.ROOT.glob(f"{work or '*'}/figures/*.yaml"))
    return [read(p) for p in paths]

"""lienzo's core on its own (T228): a workspace with a blank pack and the demo project (conftest.py), and nothing else."""

from __future__ import annotations

import json
import re
import subprocess
import sys

import numpy as np
import polars as pl
import pytest

import lienzo
from lienzo import cli, inputs, pack, projects, proposals, registry, scaffold, versions
from lienzo.inputs import synthetic
from lienzo.measures import group_sum
from lienzo.review import palettes, static
from lienzo.style import checks, custom

from conftest import WORKSPACE

def _data(html: str) -> dict:
    m = re.search(r'<script id="tg-data" type="application/json">(.*?)</script>', html, re.S)
    return json.loads(m.group(1).replace("<\\/", "</"))


# --- workspace, pack, project ------------------------------------------------------------------------------------------

def test_the_workspace_is_the_one_named_and_holds_a_blank_pack_and_the_demo():
    assert lienzo.REPO_ROOT == WORKSPACE.resolve() and lienzo.setting("pack") == "blank"
    assert pack.NAME == "blank" and not pack.has_base() and pack.PROFILES == ()
    assert sorted(p.name for p in (WORKSPACE / "packs" / "blank").iterdir()) == ["custom.py", "pack.yaml", "rules.md"]
    assert projects.names() == ["demo"] and projects.default() == "demo"
    assert [s.id for s in registry.all_specs("demo")] == ["demo-coverage", "demo-series"]


def test_without_a_workspace_file_the_current_folder_is_the_workspace(tmp_path):
    code = "import lienzo, pathlib; print(lienzo.REPO_ROOT == pathlib.Path.cwd().resolve(), lienzo.setting('pack'))"
    env = {k: v for k, v in __import__("os").environ.items() if k != "LIENZO_WORKSPACE"}
    r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, cwd=tmp_path, env=env)
    assert r.stdout.split() == ["True", "None"], r.stderr
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "workspace.yaml").write_text("pack: x\n", encoding="utf-8")
    (tmp_path / "deeper").mkdir()
    code = "import lienzo; print(lienzo.REPO_ROOT.name, lienzo.setting('pack'))"
    r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, cwd=tmp_path / "deeper",
                       env=env)
    assert r.stdout.split() == [tmp_path.name, "x"], r.stderr


def test_a_blank_custom_is_greyscale_and_offers_published_palettes_only():
    own = pack.custom_palette()
    assert not any(own.chosen(r) for r in custom.BLANK_ROLES)
    assert all(h[1:3] == h[3:5] == h[5:7] for cols in own.roles().values() for h in cols)
    opts = palettes.custom_options()
    assert opts and {o["key"] for o in opts} <= set(proposals.PUBLISHED) and not any(o["default"] for o in opts)
    assert all(len(o["names"]) == len(o["colors"]) == len(o["subjects"]) for o in opts)
    c = custom.blank(custom.BLANK_ROLES, {"Categories": "Okabe-Ito", "Amount ramp": "cividis"})
    assert c.roles()["Categories"] == proposals.PUBLISHED["Okabe-Ito"][1][:7]
    assert c.roles()["Amount ramp"] == proposals.PUBLISHED["cividis"][1]
    with pytest.raises(ValueError):
        custom.blank(custom.BLANK_ROLES, {"Amount ramp": "Okabe-Ito"})    # a qualitative palette never fills a ramp


def test_the_public_library_holds_published_palettes_only():
    assert "Okabe-Ito" in proposals.PUBLISHED
    assert all(src in proposals.SOURCES for src, _ in proposals.PUBLISHED.values())
    assert set(proposals.SEQUENTIAL) <= set(proposals.PUBLISHED)
    assert not any(hasattr(proposals, n) for n in ("PROPOSALS", "ADAPTED", "OPTIONS", "ENGINE", "TUNED"))


def test_scaffold_refuses_bad_names_and_never_overwrites(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "workspace.yaml").write_text("# head\npack: old   # why\ndefault_project: x\n",
                                                        encoding="utf-8")
    scaffold.set_workspace("pack", "new", tmp_path)
    assert (tmp_path / "config" / "workspace.yaml").read_text(encoding="utf-8") == \
        "# head\npack: new   # why\ndefault_project: x\n"
    with pytest.raises(ValueError):
        scaffold.new_pack("Bad Name", tmp_path)
    scaffold.new_pack("ok", tmp_path)
    with pytest.raises(FileExistsError):
        scaffold.new_pack("ok", tmp_path)
    scaffold.new_demo(tmp_path)
    with pytest.raises(FileExistsError):
        scaffold.new_demo(tmp_path)


def test_a_spec_must_live_in_its_project_folder(tmp_path):
    p = tmp_path / "other" / "figures" / "demo-x.yaml"
    p.parent.mkdir(parents=True)
    p.write_text("id: demo-x\nwork: demo\nstatus: idea\ntitle: t\nmessage: m\ncaption: c\ninputs: []\n", encoding="utf-8")
    p.with_suffix(".py").write_text("def build(data, spec): pass\n", encoding="utf-8")
    with pytest.raises(registry.SpecError, match="project"):
        registry.read(p)


# --- data ---------------------------------------------------------------------------------------------------------------

def test_the_generic_synthetic_input_and_unknown_ones():
    d, fp = inputs.load("synthetic_demo")
    assert fp == "synthetic:synthetic_demo" and d.columns == ["unit", "category", "year", "value"] and d.height > 1000
    assert inputs.check()[0].state == "synthetic"
    with pytest.raises(KeyError):
        synthetic.generate("synthetic_nothing")


def test_a_release_label_without_a_project_hook_is_the_release_id():
    assert inputs.data_label() is None and inputs.data_label("2026-01-02_x", "demo") == "2026-01-02_x"


def test_group_sum_does_not_depend_on_row_order():
    rng = np.random.default_rng(0)
    df = pl.DataFrame({"k": rng.integers(0, 5, 500), "v": rng.random(500) * 1e6})
    ref = group_sum(df, "k", "v")
    for seed in range(5):
        assert group_sum(df.sample(fraction=1.0, shuffle=True, seed=seed), "k", "v").equals(ref)


def test_colour_checks_are_computed():
    assert checks.delta_e("#336699", "#336699") == 0
    assert checks.delta_e("#000000", "#FFFFFF") > 90


# --- build and review ---------------------------------------------------------------------------------------------------

def test_the_demo_builds_with_its_synthetic_mark_and_a_review_page(tmp_path):
    out = tmp_path / "out"
    assert cli.main(["build", "--work", "demo", "--out", str(out)]) == 0
    for fid in ("demo-coverage", "demo-series"):
        for ext in ("png", "svg", "pdf", "md", "json"):
            assert (out / "demo" / f"{fid}.{ext}").exists()
        assert "SYNTHETIC DATA" in (out / "demo" / f"{fid}.svg").read_text(encoding="utf-8")
    assert cli.main(["build", "--work", "demo"]) == 0                  # into the workspace: the page shows them
    page = static.build(tmp_path / "page", "demo")
    html = page.read_text(encoding="utf-8")
    data = _data(html)
    assert [f["id"] for f in data["figures"]] == ["demo-coverage", "demo-series"]
    assert data["proposals"] == [] and data["paint"] == {} and data["examples"] == {}
    assert list(data["grey"]) == list(custom.BLANK_ROLES)


def test_versions():
    assert versions.to_pep440("2026.12.11a") == "2026.12.11.1" and versions.to_tag("2026.12.11.1") == "2026.12.11a"
    assert versions.current() == "v" + lienzo.__version__          # no version of the workspace's own


# --- agents ---------------------------------------------------------------------------------------------------------------

def test_agent_instructions_say_the_rules():
    text = (lienzo.CORE / "AGENTS.md").read_text(encoding="utf-8")
    for rule in ("rules.md", "Never fill data", "Never revise without the user's word", "No polling", "pack new"):
        assert rule in text


# --- 0.1.1: relative paths stay in the workspace; the artifact; time axes; month names ----------------------------------

def test_relative_paths_are_read_from_the_workspace_unless_a_root_is_set(tmp_path, monkeypatch):
    assert inputs.root() == WORKSPACE.resolve()
    assert inputs.root_path("figs") == WORKSPACE.resolve() / "figs"
    spec = registry.all_specs("demo")[0]
    from lienzo import export
    import dataclasses
    assert export.destination(dataclasses.replace(spec, output="figs")) == WORKSPACE.resolve() / "figs"
    monkeypatch.setattr(inputs, "local_paths", lambda: {"root": str(tmp_path)})
    assert inputs.root_path("figs") == tmp_path.resolve() / "figs"
    assert inputs.root_path(tmp_path / "abs") == tmp_path / "abs"


def test_the_phone_page_builds_for_a_project_without_a_project_yaml(tmp_path):
    from lienzo.review import artifact
    assert not (WORKSPACE / "projects" / "demo" / "project.yaml").exists()
    assert artifact.comments_folder("demo") == WORKSPACE.resolve() / "review" / "comments"
    assert cli.main(["build", "--work", "demo"]) == 0
    assert cli.main(["review", "--artifact", str(tmp_path / "art"), "--work", "demo"]) == 0
    html = (tmp_path / "art" / "index.html").read_text(encoding="utf-8")
    assert [f["id"] for f in _data(html)["figures"]] == ["demo-coverage", "demo-series"]


def test_a_time_axis_has_no_split_unless_the_pack_asks(monkeypatch):
    import matplotlib.pyplot as plt
    from lienzo.kinds import axes
    assert axes.SPLIT is None and axes.SPAN is None
    fig, ax = plt.subplots()
    ax.plot([1900, 1950, 2000], [1, 2, 3])
    axes.time_axis(ax)                                     # no span given: the data's
    assert ax.get_xlim() == (1899.5, 2000.5) and ax.get_xscale() == "linear" and not hasattr(ax, "_tg_seam")
    assert float(axes.compress(1990, 1900, 2000, ax=ax)) == 1990            # nothing moves without a split
    with pytest.raises(ValueError):
        axes.post_start(1900, 2000, ax=ax)
    plt.close(fig)
    monkeypatch.setattr(axes, "SPLIT", 1961)                # a pack's time_axis.split
    monkeypatch.setattr(axes, "BREAK", 1960.5)
    fig, ax = plt.subplots()
    axes.time_axis(ax, 1900, 2000)
    assert ax.get_xscale() == "function" and ax._tg_seam[0] > 1960.5
    assert float(axes.split(1990, 1900, 2000, ax=ax)) > 1990
    plt.close(fig)


def test_revision_labels_name_months_in_english_unless_the_pack_says(monkeypatch):
    from lienzo import revisions
    rev = {"rev": "r3", "date": "2026-12-11", "data": None}
    assert revisions.label(rev).startswith("r3 · 11 Dec")
    monkeypatch.setitem(pack.META, "months", ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct",
                                              "nov", "dic"])
    assert revisions.label(rev).startswith("r3 · 11 dic")

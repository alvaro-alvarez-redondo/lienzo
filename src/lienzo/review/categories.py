"""Review categories: how the combined review page groups a workspace's figures (a paper, a chapter, a report…).

They are defined in `config/workspace.yaml`:

    review:
      title: Papers                  # the page's name (default «All figures»)
      comments: review/comments      # the phone page's rounds folder, from the workspace (the default)
      categories:                    # in the page's order
        - {id: article_1, title: "Article 1", projects: [atlas]}
        - {id: chapter_2, title: "Chapter 2", projects: [notes], figures: [atlas-overview]}

A figure belongs to the category its spec names (`category:`), else to the one that lists it in `figures`, else to
the one that lists its project. With no `categories`, each project is a category of its own. An unknown project,
figure or category, a duplicate id, or a figure that falls in two categories is an error.
"""

from __future__ import annotations

from lienzo import projects, registry, setting

ALL = "all"                       # the combined page's work id (its comments, its record, its browser storage)


class CategoryError(ValueError):
    pass


def configured() -> list[dict] | None:
    return ((setting("review") or {}).get("categories")) or None


def categories() -> list[dict]:
    """[{id, title, projects, figures}] in the page's order: the workspace's, else one per project."""
    conf = configured()
    if conf is None:
        return [{"id": w, "title": w, "projects": [w], "figures": []} for w in projects.names()]
    return [{"id": str(c.get("id", "")), "title": str(c.get("title") or c.get("id", "")),
             "projects": list(c.get("projects") or []), "figures": list(c.get("figures") or [])} for c in conf]


def assign(specs: list | None = None) -> dict[str, list]:
    """{category id: [specs]} (each category's specs in registry order), after validating the configuration."""
    cats = categories()
    specs = registry.all_specs() if specs is None else specs
    ids = [c["id"] for c in cats]
    if any(not i for i in ids) or len(set(ids)) != len(ids):
        raise CategoryError(f"review categories need distinct, non-empty ids: {ids}")
    known_projects, known_figures = set(projects.names()), {s.id for s in specs}
    listed: dict[str, str] = {}
    for c in cats:
        bad = [p for p in c["projects"] if p not in known_projects]
        if bad:
            raise CategoryError(f"category {c['id']}: unknown project(s) {bad}")
        for f in c["figures"]:
            if f not in known_figures:
                raise CategoryError(f"category {c['id']}: unknown figure {f}")
            if f in listed:
                raise CategoryError(f"figure {f} is listed in two categories: {listed[f]} and {c['id']}")
            listed[f] = c["id"]
    out: dict[str, list] = {i: [] for i in ids}
    for s in specs:
        if s.category:
            if s.category not in out:
                raise CategoryError(f"{s.id}: unknown category {s.category!r}")
            out[s.category].append(s)
        elif s.id in listed:
            out[listed[s.id]].append(s)
        else:
            by_project = [c["id"] for c in cats if s.work in c["projects"]]
            if len(by_project) > 1:
                raise CategoryError(f"{s.id} falls in two categories ({', '.join(by_project)}): name one in its spec "
                                    f"(`category:`) or in a category's `figures`")
            if by_project:
                out[by_project[0]].append(s)
    return out


def title() -> str:
    return str((setting("review") or {}).get("title") or "All figures")

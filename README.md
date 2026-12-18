# lienzo

**lienzo: Layered, Iterative ENgine, from Zero to Output.** Charts, maps, scientific figures, diagrams and
illustrations in Python, with review rounds on a desktop page and a phone page. It starts from a blank canvas: a new
user's colours are greyscale until they choose palettes.

lienzo keeps the engine, a user's style and a work's figures apart. Each figure is a short spec plus a function that
draws it with matplotlib; every build checks the finished figure for colour-vision safety, contrast and type size at
print size, pins its data by checksum, and records a revision only when the image changes. A review page shows
every version of each figure, so a reviewer can compare, comment and choose.

## Install

Python 3.12 or newer.

```
pip install git+https://github.com/alvaro-alvarez-redondo/lienzo@v0.1.5
# or, in a uv project:
uv add git+https://github.com/alvaro-alvarez-redondo/lienzo --tag v0.1.5
```

## Layers

| Layer | Where | What it holds |
|---|---|---|
| Core | this repository, package `lienzo` (`src/lienzo/`) | Kinds of figure, export, checks, revisions, review pages, the public palette library `lienzo.proposals` (basic palettes, each from one published source and as published, with citation and licence) |
| Pack | `packs/<pack>/` of a workspace | One user's style: `pack.yaml`, style profiles, the palettes they made, their Custom (one palette per colour role), `rules.md`. Private to its owner |
| Project | `projects/<work>/` of a workspace | One work's figures (`figures/<work>-<topic>.yaml` spec + `.py` with `build(data, spec)`), data pins (`inputs.yaml`, SHA-256 per file), project code and the hooks the core calls (`__init__.py`) |

A **workspace** is any folder with `config/workspace.yaml` (`pack:`, `default_project:`). lienzo uses the folder the
environment variable `LIENZO_WORKSPACE` names, else the nearest folder with that file from the current one upwards.
The core names no pack and no project: it reaches them through `lienzo.pack` and `lienzo.projects`.

**Settings.** A pack's `pack.yaml` may split every time axis at one year (`time_axis: {split, span, label, key,
bar_key, colour_role}`; none by default) and name the months of revision labels (`months`, English by default).
Relative paths in a project (outputs, inputs, comments) are read from the workspace, or from the folder `root` names
in `config/paths.local.yaml`.

**Checks.** Every build runs the required checks on the finished figure and stops it (`NOT BUILT`) when one fails:
minimum type size at print size (the profile's `PRINT`, else 6 pt with the figure's width and at most 230 mm high);
colour vision of its legend keys (colour-vision-deficiency and normal-vision separations, greyscale neighbours);
contrast of each key against the surface (below 3:1 only with an outline). Data integrity is checked as inputs load
(pins) and as flows and ledgers are drawn (sums). Warnings only: lightness band and chroma floor. Results go to the
sidecar (`checks`). A pack may excuse a failing check for one figure (`check_exceptions` in `pack.yaml`:
`{figure id: [{check, value: {variant: detail}, why}]}`, variants named as in `reference_images.yaml`: `default`, `palette=earth`, …): only
that failure, in that variant, is excused (state `excused` in the sidecar). What is matched is the recorded detail:
the worst pair for colour vision and greyscale, the keys below 3:1 for contrast, the smallest size and the first
five small texts for type size. A change that leaves that summary as it was is not detected; one that changes it
stops the figure.
Everything else is a pack's rule.

**Caption numbers.** A figure's caption may cite numbers the figure computes: `{{key}}` in the spec's `caption`. The
module hands them over with `lienzo.caption_numbers(fig, {key: formatted text})` before it returns the figure; they
fill the placeholders and are kept in the sidecar's `numbers`. Several calls add up. (The older form, setting
`fig._tg_numbers`, is still read, with a warning that it is deprecated.)

**Review categories.** The review page groups the figures into categories the user defines, in
`config/workspace.yaml`:

```yaml
review:
  title: Papers                        # the combined page's name (default «All figures»)
  comments: review/comments            # the phone page's rounds folder, from the workspace (the default)
  categories:                          # in the page's order
    - {id: article_1, title: "Article 1", projects: [atlas]}
    - {id: chapter_2, title: "Chapter 2", projects: [notes], figures: [atlas-overview]}
```

A figure belongs to the category its spec names (`category:`), else to the one that lists it in `figures`, else to
the one that lists its project. With no `categories`, each project is a category of its own, so a new workspace needs
no configuration. An unknown project, figure or category, a duplicate id, or a figure that falls in two categories is
an error. `review --static DIR` and `--artifact DIR` without `--work` build the combined page (`figure_review.html`):
one section per category, each with its own figure numbers (the project's `number` hook), the colour proposals once,
comments keyed by figure id. `--work W` builds that project's page alone (`W-figure_review.html`).

**Review folders.** `review --static DIR` and `--artifact DIR` record the files they write in
`DIR/.lienzo-<static|artifact>-<work>.json` (the combined page's work is `all`) and on a rebuild remove only files their own previous run wrote, never a
file another record in DIR lists (an older record without a work, from lienzo 0.1.2, only protects its files). A
folder with no record is never pruned: the files an older lienzo would have removed are listed as a warning.

**Data.** Figures draw values exactly as their pinned inputs hold them: no gap-filling, interpolation, modelling or
correction. A real input is pinned by the SHA-256 of its file; synthetic inputs are for development and their figures
are marked «SYNTHETIC DATA».

## Quick start

```
mkdir my-figures && cd my-figures
lienzo pack new mine --use      # a blank pack: every colour role greyscale until you choose a palette
lienzo demo                     # a demo project: two figures on synthetic data
lienzo build                    # builds them into out/demo/
lienzo review --static review   # the review page: review/figure_review.html
```

Then copy the demo's spec and module (`projects/demo/figures/`) to start a figure of your own, and choose palettes for
your pack's colour roles in `packs/mine/custom.py`.

## Commands

`lienzo`: `list`, `check`, `build [ids] [--work W] [--out DIR] [--set key=value]`, `review [--work W] [--round R]
[--static DIR | --artifact DIR]`, `record --work W --why TEXT` (a revision for each figure whose image changed),
`map-comments`, `file-rounds`, `sheet`, `contact`, `reference freeze|check FILE` (pixel signatures to prove a
reorganisation changed no image), `pack new NAME [--use]`, `demo`.

## Agents

Agents working with lienzo follow `AGENTS.md` (also shipped in the package): read the active pack and its rules,
apply, check, record the revision, never fill data, never revise without the user's word, no polling.

## Development

```
uv sync
uv run pytest
```

## Licence

MIT; see `LICENSE`.

## Third-party data

`src/lienzo/review/wada/colors.json`: the colours and combinations of Sanzo Wada's *A Dictionary of Colour
Combinations*, as digitised by Matt DesLauriers (`mattdesl/dictionary-of-colour-combinations`), MIT licence
(`src/lienzo/review/wada/LICENSE.md`; source and checksum in `SOURCE.md`). The palettes of `lienzo.proposals` come
from their published sources, each cited with its licence in `lienzo.proposals.SOURCES`.

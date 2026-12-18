"""Before/after sheet: one page per figure, the images it replaces on the left, the new build on the right.

The images to compare are machine paths, so they are listed in config/paths.local.yaml:

    before_after:
      <work>:
        <column label>: {<figure id>: <path to image>, ...}

They are copied next to the sheet (out/<work>/before-<id>-<column>.png), so the HTML opens locally with relative
paths, also in viewers that only resolve files in the page's own folder."""

from __future__ import annotations

import html
import shutil
from pathlib import Path

from lienzo import export, inputs, registry


def build(work: str, out_root: Path | None = None) -> Path:
    """Before/after sheet of the figures that redraw an existing one (`replaces`) and of any other figure a
    column lists (e.g. the engine's images before a release change, T158); a new figure no column lists has no
    «before» and goes to the contact sheet instead (`contact`)."""
    cols = inputs.local_paths().get("before_after", {}).get(work, {})
    listed = {i for paths in cols.values() for i in (paths or {})}
    specs = [s for s in registry.all_specs(work) if s.replaces or not s.manuscript or s.id in listed]
    folder = export.destination(specs[0], out_root) if specs else Path(".")
    folder.mkdir(parents=True, exist_ok=True)
    pages, sheets = [], []
    key = _keys(specs)
    for s in sorted(specs, key=lambda s: key[s.id]):
        cells = []
        for j, (label, paths) in enumerate(cols.items()):
            src = inputs.thesis_path(paths[s.id]) if paths.get(s.id) else None
            if src and src.exists():
                dst = folder / f"before-{s.id}-{j}{src.suffix}"
                shutil.copyfile(src, dst)
                cells.append((label, dst.name))
            else:
                cells.append((label, None))
        new = folder / f"{s.id}.png"
        cells.append(("New (this engine)", new.name if new.exists() else None))
        sheets.append((f"{s.manuscript or ''} · {s.title}",
                       [(lab, folder / src if src else None) for lab, src in cells]))
        figs = "".join(
            f'<figure><figcaption>{html.escape(lab)}</figcaption>'
            + (f'<a href="{src}"><img src="{src}" alt="{html.escape(lab)}"></a>' if src else "<p>not available</p>")
            + "</figure>" for lab, src in cells)
        pages.append(
            f'<section id="{s.id}"><h2>{html.escape(s.manuscript or "")} · {html.escape(s.title)}</h2>'
            f'<p class="meta"><code>{s.id}</code> replaces <code>{html.escape(s.replaces or "-")}</code>. '
            f'{html.escape(s.message.strip())}</p><div class="row">{figs}</div></section>')
    toc = " · ".join(f'<a href="#{s.id}">{html.escape(s.manuscript or s.id)}</a>'
                     for s in sorted(specs, key=lambda s: key[s.id]))
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{work}: before / after</title>
<style>
body {{ font-family: Arial, Helvetica, sans-serif; color: #333; margin: 1.5rem; }}
h1 {{ font-size: 1.2rem; }} h2 {{ font-size: 1rem; margin: 0 0 .3rem; }}
.meta {{ font-size: .8rem; color: #666; max-width: 70rem; }}
section {{ page-break-after: always; border-top: 1px solid #ddd; padding-top: 1rem; margin-top: 1.5rem; }}
.row {{ display: grid; grid-template-columns: repeat({len(cols) + 1}, 1fr); gap: 1rem; align-items: start; }}
figure {{ margin: 0; }} figcaption {{ font-size: .75rem; font-weight: bold; margin-bottom: .3rem; }}
img {{ width: 100%; border: 1px solid #eee; }}
nav {{ font-size: .85rem; }}
</style></head><body>
<h1>{work}: before / after (internal draft, not for circulation)</h1>
<nav>{toc}</nav>
{''.join(pages)}
</body></html>
"""
    out = folder / "before_after.html"
    out.write_text(page, encoding="utf-8")
    _pdf(folder / "before_after.pdf", work, sheets)
    return out


def _pdf(path: Path, work: str, sheets: list) -> None:
    """The same sheet as a PDF (A3 landscape, one page per figure), for viewers that do not load local images."""
    import matplotlib.image as mpimg
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    with PdfPages(path, metadata={"CreationDate": None, "ModDate": None}) as pdf:
        for title, cells in sheets:
            fig, axes = plt.subplots(1, len(cells), figsize=(16.5, 11.7), squeeze=False)
            fig.suptitle(f"{work}: {title} (internal draft, not for circulation)", x=0.01, ha="left", fontsize=12)
            for ax, (label, img) in zip(axes[0], cells):
                ax.set_axis_off()
                ax.set_title(label, loc="left", fontsize=9)
                if img is not None:
                    ax.imshow(mpimg.imread(img))
                else:
                    ax.text(0.5, 0.5, "not available", ha="center", transform=ax.transAxes)
            fig.tight_layout(rect=(0, 0, 1, 0.96))
            pdf.savefig(fig, dpi=150)
            plt.close(fig)


def _order(spec) -> tuple:
    m = spec.manuscript or ""
    digits = "".join(c for c in m if c.isdigit())
    return (int(digits) if digits else 999, spec.id)


def _keys(specs) -> dict:
    """Manuscript order; a figure without a number (e.g. a supplementary companion) follows the numbered figure
    that redraws the same original (`replaces`)."""
    base = {s.id: _order(s) for s in specs}
    numbered = {s.replaces: base[s.id] for s in specs if base[s.id][0] != 999 and s.replaces}
    return {s.id: (numbered[s.replaces][0], 1, s.id) if base[s.id][0] == 999 and s.replaces in numbered
            else (base[s.id][0], 0, s.id) for s in specs}


def contact(work: str, match: str = "proposal", name: str = "new_figures", out_root: Path | None = None) -> Path:
    """Contact sheet: one A4 page per figure whose `manuscript` starts with `match`, the image at the top and its
    caption (as built, numbers filled) below. The figures must have been built first. A file
    `compare-<id>-<label>.png` next to a figure (an earlier version kept for comparison) is shown beside it."""
    import textwrap

    import matplotlib.image as mpimg
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    def order(s):  # proposed placement first (S15: main text first), then the brainstorm number
        pl = s.placement or "9"
        return (int(pl.split()[0]) if pl.split()[0].isdigit() else 9, s.id)
    specs = sorted([s for s in registry.all_specs(work) if (s.manuscript or "").startswith(match)], key=order)
    if not specs:
        raise ValueError(f"no {work} figure whose manuscript starts with {match!r}")
    folder = export.destination(specs[0], out_root)
    path = folder / f"{name}.pdf"
    with PdfPages(path, metadata={"CreationDate": None, "ModDate": None}) as pdf:
        for k, s in enumerate(specs, 1):
            img, cap = folder / f"{s.id}.png", folder / f"{s.id}.md"
            if not img.exists() or not cap.exists():
                raise FileNotFoundError(f"{s.id} has not been built in {folder}")
            text = s.pub_caption or cap.read_text(encoding="utf-8").split("\n\n")[1]  # publication caption (S10)
            text = export.style_fill(" ".join(text.split()), None)
            fig = plt.figure(figsize=(8.27, 11.69))
            label = (s.manuscript or "").replace("#", "no. ")  # «#» is lost in some renderers (S15)
            place = " ".join((s.placement or "").split()[1:])
            fig.text(0.06, 0.975, f"{k}/{len(specs)} · {label} · {place} · {s.id}", fontsize=8, color="#767676",
                     va="top")
            fig.text(0.06, 0.96, s.title, fontsize=10, fontweight="bold", va="top")
            im = mpimg.imread(img)
            old = sorted(folder.glob(f"compare-{s.id}-*.png"))  # an earlier version to compare, side by side
            if old:
                h_in = min(3.4 * im.shape[0] / im.shape[1], 7.6)
                for x, (label, pic) in zip((0.06, 0.51), ((old[0].stem.split("-", 2)[2].replace("_", " "),
                                                            mpimg.imread(old[0])), ("new", im))):
                    a = fig.add_axes([x, 0.94 - h_in / 11.69, 0.43, h_in / 11.69])
                    a.imshow(pic)
                    a.set_axis_off()
                    a.set_title(label, loc="left", fontsize=7, color="#767676")
            else:
                h_in = min(6.9 * im.shape[0] / im.shape[1], 7.6)
                ax = fig.add_axes([0.06, 0.94 - h_in / 11.69, 0.88, h_in / 11.69])
                ax.imshow(im)
                ax.set_axis_off()
            fig.text(0.06, 0.92 - h_in / 11.69, "\n".join(textwrap.wrap(text, 125)), fontsize=6.5, va="top",
                     linespacing=1.35)
            pdf.savefig(fig, dpi=200)
            plt.close(fig)
    return path

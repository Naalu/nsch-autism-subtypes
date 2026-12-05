"""Redraw two figures at single-column size for the course paper in paper/class/.

The journal manuscript prints its figures at full page width. The course
paper is two-column, and at column width the labels inside two of those
figures shrink to about 4 points. This script draws the same two figures on
a smaller canvas with the same font sizes and shorter axis titles, so the
labels print at about 6 points, and writes them to ``paper/class/figures/``:

    map.png          the children on two scales, colored by group (Figure 3)
    separation.png   pass rate against bunching for every generating model (Figure 4)

Nothing is recomputed except the two cut lines on the map, which step 12
places at the median of the group means of the children's scores on a
two-scale latent trait model; that model is refit here (seconds) because the
per-K results folder is not in git. The agreement between the groups and
the two cuts is logged so it can be checked against the paper.

Usage::

    uv run python scripts/make_class_figures.py    # needs results/ and results_k4/ from the pipeline
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import make_paper_figures as paper_figures  # noqa: E402
import make_results_figures as results_figures  # noqa: E402
from _common import MAIN_YEARS, REPO, RESULTS_DIR, load_analysis, load_lca_fit, log  # noqa: E402
from nsch_subtypes.data import to_flag_matrix  # noqa: E402
from nsch_subtypes.latent_trait import fit_latent_trait  # noqa: E402
from nsch_subtypes.validate import adjusted_rand_index  # noqa: E402

OUT = REPO / "paper" / "class" / "figures"


def redraw(canvas: tuple[float, float], adjust) -> None:
    """Make the next figure use ``canvas`` (inches) and pass through ``adjust(fig, ax)`` just before it is saved.

    The journal figures are drawn by functions that create, save and close
    their own figure, so the canvas and the last-minute changes are slipped in
    through ``plt.subplots`` and the figure's ``savefig``.
    """
    original = redraw.original

    def subplots(*args, figsize=None, **kwargs):
        fig, ax = original(*args, figsize=canvas, **kwargs)
        save = fig.savefig

        def savefig(path, **options):
            adjust(fig, ax)
            fig.tight_layout()
            save(path, **{**options, "dpi": 300})

        fig.savefig = savefig
        return fig, ax

    plt.subplots = subplots


redraw.original = plt.subplots


def adjust_map(fig, ax) -> None:
    ax.set_xlabel("Developmental and language scale", fontsize=9)
    ax.set_ylabel("Mental health and behavior scale", fontsize=9)
    for text in ax.texts:  # the four group labels; the two bottom ones meet in the middle unless wrapped
        text.set_fontsize(7.5)
        text.set_text(text.get_text().replace("reported diagnoses", "reported\ndiagnoses").replace("developmental and", "developmental\nand"))


def adjust_separation(fig, ax) -> None:
    ax.set_xlabel("Bunching score on two scales (median and range)", fontsize=9)
    ax.set_ylabel("Surveys passing all four tests (%)", fontsize=9)
    moved = {
        "Two bells": (-16, 8),
        "Three scales": (-34, -16),
        "Eight groups": (44, -24),
        "Blurred copy": (8, 8),
        "0.925": (-8, 12),
    }  # offsets in points that keep labels apart on the smaller canvas
    for text in list(ax.texts):
        if text.get_text().startswith("Squares"):
            text.remove()  # the caption says this
        elif text.get_text() in moved:
            text.xyann = moved[text.get_text()]


def draw_map() -> None:
    table, flags = load_analysis(MAIN_YEARS)
    kdir = RESULTS_DIR.parent / f"{RESULTS_DIR.name}_k4"
    fit = load_lca_fit(kdir, 4, table, flags)
    shares = pd.read_csv(kdir / "shares.csv").set_index("class")
    names = results_figures.name_classes(pd.DataFrame(fit.condition_rates, columns=flags))
    label_of = dict(zip(names["class"], names["short_name"], strict=True))
    order = sorted(names.index, key=lambda c: list(results_figures.NAME_COLORS).index(label_of[c]))
    colors = results_figures.class_colors(order, label_of)

    trait = fit_latent_trait(to_flag_matrix(table, flags), n_dims=2, seed=0)
    means = np.vstack([trait.scores[fit.labels == c].mean(axis=0) for c in range(4)])
    cuts = np.median(means, axis=0)
    quadrant = (trait.scores[:, 0] > cuts[0]).astype(int) * 2 + (trait.scores[:, 1] > cuts[1]).astype(int)
    log(f"   groups against two cuts: ARI {adjusted_rand_index(fit.labels, quadrant):.3f} (the paper reports 0.80)")

    results_figures.AXIS_COLORS = {}  # axis titles in the text color, which prints darker than the journal figure's
    results_figures.draw_figure1(RESULTS_DIR / "positions_2d.npz", table, fit, order, label_of, colors, shares, cuts, OUT / "map.png")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    redraw((3.9, 3.7), adjust_map)
    draw_map()
    redraw((4.9, 4.4), adjust_separation)
    paper_figures.OUT = OUT
    real, rows = paper_figures.summarize(paper_figures.TABLES)
    _, bells = paper_figures.summarize(paper_figures.TABLES, paper_figures.BELL_SWEEP)
    paper_figures.separation(real, rows, bells)
    plt.subplots = redraw.original
    log(f"wrote map.png and separation.png to {OUT}")


if __name__ == "__main__":
    main()

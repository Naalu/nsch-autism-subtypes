"""The paper's map: real and simulated children on two dimensions, colored by the four groups they were sorted into.

Rows: autistic children, and as many children with ADHD. Columns: the real children, the first survey simulated without
subtypes (three dimensions), and the first simulated with subtypes (four simple ones). Every panel is made in the same
way from the diagnoses alone: a latent trait model with two dimensions is fitted, each child is placed by one random draw
from the places that the child's diagnoses allow, and four groups are formed with the paper's latent class analysis.
The simulated surveys are the first of the series used in the paper, so none was picked for its looks.

    python scripts/make_map_figure.py --results results_cal
"""

from __future__ import annotations

import importlib
import pickle

import matplotlib.pyplot as plt
import numpy as np

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import draw_positions, fit_latent_trait
from nsch_subtypes.lca_fast import fit_lca_fast

planned = importlib.import_module("40_planned_procedure")
step55 = importlib.import_module("55_size_advice_adhd")
DEVELOPMENT = ("dev_delay", "speech", "learning", "intellectual")
MOOD = ("anxiety", "depression")
COLORS = {(False, False): "#7A7F87", (True, False): "#0B7285", (False, True): "#6741B5", (True, True): "#B8501A"}
NAMES = {(False, False): "fewer", (True, False): "developmental,\nlanguage", (False, True): "mental health", (True, True): "both"}
COLUMNS = ("Real children", "Simulated without subtypes", "Simulated with four subtypes")
SHOWN = 4000  # children drawn in a panel, at random


def place(X: np.ndarray, flags: list[str]) -> tuple[np.ndarray, np.ndarray, np.ndarray, list]:
    """Positions with development across and mood up, the group of each child, whether it is certain, and the groups' corners."""
    trait = fit_latent_trait(X, 2, seed=0)
    xy, slopes = draw_positions(trait, X, n_draws=1, seed=0)[:, 0, :], trait.slopes
    dev, mood = (np.array([slopes[flags.index(f)] for f in names]).mean(axis=0) for names in (DEVELOPMENT, MOOD))
    across = int(np.argmax(np.abs(dev) - np.abs(mood)))
    xy = np.column_stack([xy[:, across] * np.sign(dev[across]), xy[:, 1 - across] * np.sign(mood[1 - across])])
    four = fit_lca_fast(X, 4, n_starts=20, seed=0)
    middle = np.array([np.median(xy[four.labels == k], axis=0) for k in range(4)])
    corners = [None] * 4
    for column in (np.argsort(middle[:, 0])[:2], np.argsort(middle[:, 0])[2:]):  # two groups to the left, two to the right
        low, high = column[np.argsort(middle[column, 1])]
        right = bool(middle[column, 0].mean() > middle[:, 0].mean())
        corners[low], corners[high] = (right, False), (right, True)
    return xy, four.labels, four.responsibilities.max(axis=1) >= 0.8, corners


def surveys(results) -> list[tuple[str, list[str], list[np.ndarray]]]:
    table, flags = load_analysis(MAIN_YEARS)
    X, cell, rows = to_flag_matrix(table, flags), planned.cells_of(table), []
    models = [pickle.loads((results / "cells" / f"{m}.pkl").read_bytes())["partly"] for m in ("three_scales", "four_groups")]
    rows.append(("Autism", list(flags), [X, *(planned.draw(m, cell, len(flags), 41_000) for m in models)]))
    home = results / "adhd"
    few, _, _, flags = step55.adhd_children(home, None, True, 0)
    models = [pickle.loads((home / f"{m}.pkl").read_bytes())["partly"] for m in ("three_scales", "four_groups")]
    cell = planned.cells_of(few)
    rows.append(("ADHD", list(flags), [to_flag_matrix(few, flags), *(planned.draw(m, cell, len(flags), 41_000) for m in models)]))
    return rows


def main() -> None:
    args = make_parser(__doc__.splitlines()[0], backend=False).parse_args()
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"], "pdf.fonttype": 42, "font.size": 8})
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 5.1), sharex=True, sharey=True)
    for i, (who, flags, sets) in enumerate(surveys(args.results)):
        for j, X in enumerate(sets):
            ax, (xy, group, sure, corners) = axes[i, j], place(X, flags)
            keep = np.random.default_rng(0).permutation(len(X))[:SHOWN]
            shade = np.array([COLORS[corners[g]] for g in group])
            ax.scatter(*xy[keep].T, s=2.2, c=shade[keep], alpha=np.where(sure[keep], 0.6, 0.15), lw=0, rasterized=True)
            for g, (right, up) in enumerate(corners):
                x, y = 4.2 if right else -4.2, 4.25 if up else -4.25
                text = f"{NAMES[right, up]}\n{(group == g).mean():.0%}"
                ax.text(x, y, text, color=COLORS[right, up], fontsize=7.2, weight="bold", ha="right" if right else "left", va="top" if up else "bottom")
            if i == 0:
                ax.set_title(COLUMNS[j], fontsize=8.6, loc="left", pad=6)
            ax.set(xlim=(-4.3, 4.3), ylim=(-4.3, 4.3), xticks=[], yticks=[])
            ax.set_aspect("equal")
            ax.spines[["top", "right"]].set_visible(False)
            shares = ", ".join(f"{NAMES[corners[g]]} {(group == g).mean():.2f}" for g in range(4)).replace("\n", " ")
            log(f"{who}, {COLUMNS[j]}: {shares}; certain {sure.mean():.2f}")
        axes[i, 0].set_ylabel(f"{who}\n\nMore anxiety and depression \u2192", fontsize=8)
    for ax in axes[1]:
        ax.set_xlabel("More developmental diagnoses \u2192", fontsize=8)
    fig.tight_layout(w_pad=1.2, h_pad=1.0)
    path = REPO / "reports" / "figures" / "results" / "map.pdf"
    fig.savefig(path, dpi=400)
    log(f"wrote {path}")


if __name__ == "__main__":
    main()

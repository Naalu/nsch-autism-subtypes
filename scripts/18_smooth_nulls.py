"""Step 18 of 18. Is the lumpiness of the real children clumps, or only a spread that is not bell-shaped?

Why this step exists
--------------------
Step 14 measures how much better a free-form distribution of positions fits
than a bell curve ("lumpiness"). The real children score far above data
simulated from the two-scale model. But that model draws positions from a
bell curve, so its simulations score near the floor by construction, and the
statistic rises for any departure from a bell curve: a lopsided spread, a
pile of children at the low end, or a third scale left out of the model.
None of those is a group. This step asks how high lumpiness goes for data
that have no groups and are not bell-shaped either.

What happens here
-----------------
Several kinds of data with no groups are simulated, each the size of the real
sample, and each is scored exactly as step 14 scores a dataset (refit the
two-scale model, estimate the free-form distribution, record the gain over
the bell curve):

``smooth h``
    Positions are drawn from the real children's estimated distribution after
    it has been blurred with a round Gaussian kernel of width ``h`` (in units
    of one standard deviation of a scale). Blurring keeps the overall shape
    (lopsidedness, a heavy low end) and removes local clumps narrower than
    about ``h``. Answers are then drawn from the fitted two-scale model.
``three scales``, ``four scales``
    Positions and answers are drawn from the fitted three-scale or four-scale
    model with bell-curve positions, then scored with the two-scale
    statistic. This is the lumpiness that scales left out of the two-scale
    picture produce: diagnoses that go together in more ways than two scales
    describe pile children up when they are drawn on two.

Each simulated set is also sorted into K classes, and the share of children
whose best class has probability below 0.8 is recorded, next to the same
share for the bell-curve continuum and for data simulated from K real
classes. That gives the real children's share a reference.

Outputs, under ``--results``::

    smooth_nulls.csv     one row per (data, replicate): improvement, uncertain_share
    smooth_nulls.json    the real values, the range for each kind and the settings

Usage::

    python scripts/18_smooth_nulls.py --results results --replicates 100
    python scripts/18_smooth_nulls.py --results results --replicates 2   # quicker
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, backend_or_exit, load_analysis, load_lca_fit, log, make_parser, resolve_k, save_json
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_density, fit_latent_trait, simulate_latent_trait
from nsch_subtypes.lca import simulate_classes

UNCERTAIN_BELOW = 0.8


def blur(nodes: np.ndarray, weights: np.ndarray, width: float) -> np.ndarray:
    """Blur a distribution on a grid with a round Gaussian kernel of the given width; the result sums to 1."""
    squared = ((nodes[:, None, :] - nodes[None, :, :]) ** 2).sum(axis=2)
    kernel = np.exp(-0.5 * squared / width**2)
    blurred = kernel @ weights
    return blurred / blurred.sum()


def simulate_from_grid(trait, nodes: np.ndarray, weights: np.ndarray, n: int, seed: int) -> np.ndarray:
    """Draw n children: a position from a distribution on a grid (with jitter inside the cell), then answers from the trait model."""
    rng = np.random.default_rng(seed)
    step = np.diff(np.unique(nodes[:, 0]))[0]
    picked = rng.choice(len(weights), size=n, p=weights)
    theta = nodes[picked] + rng.uniform(-step / 2, step / 2, size=(n, nodes.shape[1]))
    p = 1 / (1 + np.exp(-(theta @ trait.slopes.T + trait.intercepts[None, :])))
    return (rng.random(p.shape) < p).astype(np.uint8)


def score(name: str, replicate: int, X: np.ndarray, fit_lca, k: int, n_starts: int, seed: int, trait=None) -> dict:
    """Lumpiness as in step 14, and the share of children a K-class fit cannot place with confidence."""
    fit = trait if trait is not None else fit_latent_trait(X, n_dims=2, seed=seed)
    density = fit_latent_density(fit, X)
    classes = fit_lca(X, k, n_starts=n_starts, seed=seed)
    uncertain = float((classes.responsibilities.max(axis=1) < UNCERTAIN_BELOW).mean())
    log(f"   {name} {replicate}: lumpiness {density.improvement:.1f}; {uncertain:.0%} of children below {UNCERTAIN_BELOW} for their best class")
    return {"data": name, "replicate": replicate, "improvement": density.improvement, "uncertain_share": uncertain}


def main() -> None:
    parser = make_parser("Lumpiness and class uncertainty for data with no groups that are not bell-shaped")
    parser.add_argument("--k", type=int, default=None, help="number of classes (default: step 13's choice)")
    parser.add_argument("--replicates", type=int, default=25, help="simulated datasets per kind")
    parser.add_argument("--widths", type=float, nargs="+", default=[0.25, 0.5, 1.0], help="blur widths, in standard deviations of a scale")
    parser.add_argument("--n-starts", type=int, default=5, help="starting points for each class fit")
    args = parser.parse_args()

    fit_lca = backend_or_exit(args.backend, "lca")["lca"]
    table, flags = load_analysis(MAIN_YEARS)
    X = to_flag_matrix(table, flags)
    n = X.shape[0]
    k = resolve_k(args)
    class_model = load_lca_fit(args.results, k, table, flags)

    log("fitting the two-, three- and four-scale latent trait models to the real children")
    trait = fit_latent_trait(X, n_dims=2, seed=args.seed)
    trait3 = fit_latent_trait(X, n_dims=3, seed=args.seed)
    trait4 = fit_latent_trait(X, n_dims=4, seed=args.seed)
    real_density = fit_latent_density(trait, X)

    rows = [score("real", 0, X, fit_lca, k, args.n_starts, args.seed, trait=trait)]
    blurred = {width: blur(real_density.nodes, real_density.weights, width) for width in args.widths}
    for r in range(args.replicates):
        fake = simulate_latent_trait(trait, n, seed=args.seed + 100 + r)  # the same sets as step 14
        rows.append(score("continuum", r, fake, fit_lca, k, args.n_starts, args.seed))
        fake = simulate_classes(class_model.class_sizes, class_model.condition_rates, n, seed=args.seed + 200 + r)
        rows.append(score("classes", r, fake, fit_lca, k, args.n_starts, args.seed))
        for width, weights in blurred.items():
            fake = simulate_from_grid(trait, real_density.nodes, weights, n, seed=args.seed + 600 + r)
            rows.append(score(f"smooth {width:g}", r, fake, fit_lca, k, args.n_starts, args.seed))
        fake = simulate_latent_trait(trait3, n, seed=args.seed + 700 + r)
        rows.append(score("three scales", r, fake, fit_lca, k, args.n_starts, args.seed))
        fake = simulate_latent_trait(trait4, n, seed=args.seed + 2000 + r)
        rows.append(score("four scales", r, fake, fit_lca, k, args.n_starts, args.seed))

    out = pd.DataFrame(rows)
    out.to_csv(args.results / "smooth_nulls.csv", index=False)
    summary = out.groupby("data")[["improvement", "uncertain_share"]].agg(["min", "median", "max"])
    log("lumpiness and uncertain share by kind of data:\n" + summary.round(3).to_string())
    save_json(
        {
            "k": k,
            "replicates": args.replicates,
            "widths": args.widths,
            "uncertain_below": UNCERTAIN_BELOW,
            "summary": {
                name: {
                    "improvement": [float(g["improvement"].min()), float(g["improvement"].median()), float(g["improvement"].max())],
                    "uncertain_share": [float(g["uncertain_share"].min()), float(g["uncertain_share"].median()), float(g["uncertain_share"].max())],
                }
                for name, g in out.groupby("data")
            },
        },
        args.results / "smooth_nulls.json",
    )
    log(f"wrote smooth_nulls.csv and smooth_nulls.json to {args.results}")


if __name__ == "__main__":
    main()

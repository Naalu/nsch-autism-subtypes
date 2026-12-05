"""Step 27. How much does the four-scale fit move between starts, grids and slope limits?

Why this step exists
--------------------
The fit comparison rests on the BIC of the four-scale latent trait model.
That model is fit from random starts, integrates over children's positions
on a grid of 7 points per scale (one scale uses 21), and holds every slope
within plus or minus 10, a limit the ADHD slope reaches. A reader can fairly
ask whether a different start, a finer grid or a looser limit would move the
BIC by enough to change the comparison with the group models, whose BIC is
778 (eight groups) and 1,550 (four groups) higher.

What happens here
-----------------
The model is refit to the 2016 to 2024 children under four settings, one row
of output per fit:

- four scales, the default grid and limit, ``--seeds`` starts (default 12)
- four scales on a 9-point grid, 3 starts
- four scales with the slope limit raised to 20, 3 starts
- three scales, the default grid and limit, 6 starts (the comparison that is
  not at a limit)

Each row records the log-likelihood, BIC, whether any slope sits at its
limit, the largest slope and the diagnosis it belongs to.

Outputs::

    reports/tables/four_scale_refits.csv

Usage::

    uv run python scripts/27_four_scale_refits.py            # about 20 minutes
    uv run python scripts/27_four_scale_refits.py --seeds 2  # a quick look
"""

from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import MAX_SLOPE, fit_latent_trait

OUT = REPO / "reports" / "tables" / "four_scale_refits.csv"


def settings(n_seeds: int) -> list[tuple[int, int | None, int, float]]:
    """(scales, grid points per scale or None for the default, seed, slope limit) for every fit."""
    return (
        [(4, None, seed, MAX_SLOPE) for seed in range(n_seeds)]
        + [(4, 9, seed, MAX_SLOPE) for seed in range(3)]
        + [(4, None, seed, 2 * MAX_SLOPE) for seed in range(3)]
        + [(3, None, seed, MAX_SLOPE) for seed in range(6)]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", type=int, default=12, help="starts of the four-scale model at the default grid and slope limit")
    args = parser.parse_args()

    table, flags = load_analysis(MAIN_YEARS)
    X = to_flag_matrix(table, flags)
    rows = []
    for n_dims, grid, seed, limit in settings(args.seeds):
        started = time.time()
        fit = fit_latent_trait(X, n_dims=n_dims, n_quadrature=grid, seed=seed, max_slope=limit)
        slopes = np.abs(fit.unrotated_slopes)
        rows.append(
            {
                "scales": n_dims,
                "grid_points": fit.n_quadrature,
                "seed": seed,
                "slope_limit": limit,
                "log_likelihood": round(fit.log_likelihood, 2),
                "bic": round(fit.bic(), 1),
                "at_limit": bool(fit.at_bound),
                "largest_slope": round(float(slopes.max()), 2),
                "largest_slope_diagnosis": flags[int(slopes.max(axis=1).argmax())],
            }
        )
        log(f"   {n_dims} scales, grid {fit.n_quadrature}, seed {seed}, limit {limit:g}: BIC {rows[-1]['bic']:.1f} ({time.time() - started:.0f}s)")
        pd.DataFrame(rows).to_csv(OUT, index=False)  # rewritten after every fit, so a stopped run keeps what it finished
    summary = pd.DataFrame(rows).groupby(["scales", "grid_points", "slope_limit"])["bic"].agg(["min", "max", "count"])
    log("BIC range by setting:\n" + summary.to_string())
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()

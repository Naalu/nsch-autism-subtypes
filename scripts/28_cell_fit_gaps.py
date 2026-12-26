"""Step 28. Does the fit comparison hold inside each age band and survey era?

Why this step exists
--------------------
The fit comparison of step 21 pools children aged 6 to 17 from nine survey
years. Diagnosis rates change with age (anxiety and depression rise) and
with era, and a mixture of ages can by itself look like smooth variation.
If scales beat groups only because ages are pooled, the comparison should
weaken or reverse inside a narrow age band of one era.

What happens here
-----------------
The 2016 to 2024 children are split into four cells, two age bands (6 to 11,
12 to 17) by two eras (2016 to 2021, 2022 to 2024), the same cells the
simulated surveys of step 15 use. In each cell four models are fitted to
that cell's children alone:

- latent class models with four and with eight groups (``--lca-starts``
  random starts each, best kept)
- latent trait models with three and with four scales (``--trait-starts``
  starts each, best BIC kept)

One row per cell and model records the log-likelihood, the number of free
parameters and BIC, and whether a slope sits at its limit. A second table
gives, per cell, the BIC of each group model minus the BIC of each scale
model; a positive gap favors scales.

Outputs::

    reports/tables/cell_fits.csv        one row per cell and model
    reports/tables/cell_fit_gaps.csv    one row per cell: the four gaps

Usage::

    uv run python scripts/28_cell_fit_gaps.py                    # about 10 minutes
    uv run python scripts/28_cell_fit_gaps.py --trait-starts 1   # a quick look
"""

from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait
from nsch_subtypes.lca import fit_lca

TABLES = REPO / "reports" / "tables"
AGE_BANDS = {"6 to 11": (6, 11), "12 to 17": (12, 17)}
ERAS = {"2016 to 2021": (2016, 2021), "2022 to 2024": (2022, 2024)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lca-starts", type=int, default=20, help="random starts for each latent class model")
    parser.add_argument("--trait-starts", type=int, default=3, help="random starts for each latent trait model")
    args = parser.parse_args()

    table, flags = load_analysis(MAIN_YEARS)
    fits, gaps = [], []
    for age_name, (age_low, age_high) in AGE_BANDS.items():
        for era_name, (year_low, year_high) in ERAS.items():
            rows = table["age"].between(age_low, age_high) & table["year"].between(year_low, year_high)
            X = to_flag_matrix(table[rows], flags)
            cell = {"ages": age_name, "years": era_name, "children": len(X), "distinct_patterns": len(np.unique(X, axis=0))}
            bic = {}
            for k in (4, 8):
                started = time.time()
                fit = fit_lca(X, n_classes=k, n_starts=args.lca_starts, seed=0)
                bic[f"{k} groups"] = fit.bic()
                fits.append(
                    {
                        **cell,
                        "model": f"{k} groups",
                        "log_likelihood": round(fit.log_likelihood, 2),
                        "parameters": fit.n_parameters,
                        "bic": round(fit.bic(), 1),
                        "at_limit": False,
                    }
                )
                log(f"   ages {age_name}, {era_name}: {k} groups BIC {fit.bic():.1f} ({time.time() - started:.0f}s)")
            for d in (3, 4):
                started = time.time()
                best = min((fit_latent_trait(X, n_dims=d, seed=seed) for seed in range(args.trait_starts)), key=lambda f: f.bic())
                bic[f"{d} scales"] = best.bic()
                fits.append(
                    {
                        **cell,
                        "model": f"{d} scales",
                        "log_likelihood": round(best.log_likelihood, 2),
                        "parameters": best.n_parameters,
                        "bic": round(best.bic(), 1),
                        "at_limit": bool(best.at_bound),
                    }
                )
                log(f"   ages {age_name}, {era_name}: {d} scales BIC {best.bic():.1f}, at limit {best.at_bound} ({time.time() - started:.0f}s)")
            gaps.append({**cell, **{f"{g} minus {s}": round(bic[g] - bic[s], 1) for g in ("4 groups", "8 groups") for s in ("4 scales", "3 scales")}})
            pd.DataFrame(fits).to_csv(TABLES / "cell_fits.csv", index=False)
            pd.DataFrame(gaps).to_csv(TABLES / "cell_fit_gaps.csv", index=False)
    log("BIC of the group model minus BIC of the scale model, by cell (positive favors scales):\n" + pd.DataFrame(gaps).to_string(index=False))
    log(f"wrote cell_fits.csv and cell_fit_gaps.csv to {TABLES}")


if __name__ == "__main__":
    main()

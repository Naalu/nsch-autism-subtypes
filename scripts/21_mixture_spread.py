"""Step 21. On four scales, does an uneven spread fit better than a smooth bell?

Why this step exists
--------------------
Step 12 found that four scales describe the 18 answers better than any number
of groups, but that model assumes children's positions follow one bell curve.
Step 18 found the real children clump more than such a bell allows. Step 17
asked whether groups on top of the scales help, but on two scales only, where
the four-scale model's extra structure can leak into the comparison. This step
asks the same question on the four scales the fit prefers: keep the scales and
items, re-estimate everything, and let the spread be a mixture of two or three
bell curves of the same shape. If that beats the single bell by BIC, the
evidence for "scales with an uneven spread" no longer rests on the clumping
score alone.

What happens here
-----------------
1. Fit the four-scale latent trait model to the 2016 to 2024 children, as
   ``build_site_extras.py`` does (7-point Gauss-Hermite grid per scale).
2. Fit the same model with a spread made of K = 1, 2, 3 bell curves
   (``nsch_subtypes.mixture_spread``), on the same grid, with every slope,
   intercept, share and mean re-estimated. K = 1 is the latent trait model.
3. Put them in one table by log-likelihood, parameter count and BIC beside
   the latent class models with 4, 6 and 8 groups (step 3's fits) and the
   two-scale models of step 17.

Outputs, under ``--results`` (and copied to ``reports/tables``)::

    mixture_spread.csv    one row per model
    mixture_spread.json   the same, with each mixture's shares and means and the run time

Usage::

    python scripts/21_mixture_spread.py
    python scripts/21_mixture_spread.py --components 1 2   # skip three components
"""

from __future__ import annotations

import time

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, load_lca_fit, log, make_parser, save_json
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait
from nsch_subtypes.mixture_spread import fit_latent_trait_mixture


def lca_row(results, k, table, flags, n) -> dict | None:
    """A latent class model from step 3, with its BIC computed the usual way."""
    path = results / f"lca_k{k}.npz"
    if not path.exists():
        return None
    fit = load_lca_fit(results, k, table, flags)
    params = (k - 1) + k * len(flags)
    return {
        "model": f"{k} groups (latent class)",
        "scales": 0,
        "components": k,
        "log_likelihood": fit.log_likelihood,
        "n_parameters": params,
        "bic": -2 * fit.log_likelihood + params * np.log(n),
        "at_bound": False,
    }


def main() -> None:
    parser = make_parser("Fit four scales with an uneven (mixture) spread and compare by BIC", backend=False)
    parser.add_argument("--components", type=int, nargs="+", default=[1, 2, 3], help="numbers of bell curves in the spread")
    parser.add_argument("--n-starts", type=int, default=6)
    args = parser.parse_args()

    table, flags = load_analysis(MAIN_YEARS)
    X = to_flag_matrix(table, flags)
    n = X.shape[0]

    started = time.time()
    trait = fit_latent_trait(X, n_dims=4, seed=args.seed)
    log(f"four scales, one bell: log-likelihood {trait.log_likelihood:.1f}, BIC {trait.bic():.1f} ({time.time() - started:.0f} s)")

    rows, details = [], {}
    for k in args.components:
        t = time.time()
        fit = fit_latent_trait_mixture(X, trait, n_components=k, n_starts=args.n_starts, seed=args.seed)
        seconds = time.time() - t
        log(f"   {k} bell curve(s): log-likelihood {fit.log_likelihood:.1f}, BIC {fit.bic():.1f}, shares {np.round(fit.shares, 3)} ({seconds:.0f} s)")
        rows.append(
            {
                "model": f"4 scales, spread of {k} bell curve{'s' if k > 1 else ''}",
                "scales": 4,
                "components": k,
                "log_likelihood": fit.log_likelihood,
                "n_parameters": fit.n_parameters,
                "bic": fit.bic(),
                "at_bound": fit.at_bound,
            }
        )
        details[str(k)] = {"shares": fit.shares, "means": fit.means, "converged": fit.converged, "seconds": seconds}

    for k in (4, 6, 8):
        row = lca_row(args.results, k, table, flags, n)
        if row:
            rows.append(row)
    step17 = REPO / "reports" / "tables" / "factor_mixture.csv"
    if step17.exists():
        fm = pd.read_csv(step17)
        for _, r in fm[fm["version"] == "shared spread"].iterrows():
            rows.append(
                {
                    "model": f"2 scales, {int(r['groups'])} group{'s' if r['groups'] > 1 else ''} on top (step 17)",
                    "scales": 2,
                    "components": int(r["groups"]),
                    "log_likelihood": r["log_likelihood"],
                    "n_parameters": int(r["n_parameters"]),
                    "bic": r["bic"],
                    "at_bound": bool(r["at_bound"]),
                }
            )

    out = pd.DataFrame(rows).sort_values("bic").reset_index(drop=True)
    base = out.loc[(out["scales"] == 4) & (out["components"] == 1), "bic"]
    out["bic_vs_one_bell"] = out["bic"] - (base.iloc[0] if len(base) else np.nan)
    out.to_csv(args.results / "mixture_spread.csv", index=False)
    tables = REPO / "reports" / "tables"
    out.to_csv(tables / "mixture_spread.csv", index=False)
    payload = {
        "n_children": n,
        "grid": "7-point Gauss-Hermite per scale (2,401 points), as in fit_latent_trait for four scales",
        "one_bell": {"log_likelihood": trait.log_likelihood, "bic": trait.bic(), "at_bound": trait.at_bound},
        "mixtures": details,
        "table": out.to_dict(orient="records"),
        "seconds": time.time() - started,
    }
    save_json(payload, args.results / "mixture_spread.json")
    save_json(payload, tables / "mixture_spread.json")
    log(out[["model", "log_likelihood", "n_parameters", "bic", "bic_vs_one_bell"]].round(1).to_string(index=False))
    log(f"wrote mixture_spread.csv and .json to {args.results} and {tables}")


if __name__ == "__main__":
    main()

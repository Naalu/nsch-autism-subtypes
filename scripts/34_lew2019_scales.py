"""Step 34. Lew and Xian 2019: classes against scales on the same children.

Why this step exists
--------------------
Step 32 reproduced the four adversity classes of Lew and Xian 2019 exactly.
The paper compared class models only with each other. This step fits the
continuous alternative, latent trait models with one to three scales, to the
same 17,170 children, and sets every model's BIC side by side (step 2 of
``docs/reanalysis-plan.md``).

What happens here
-----------------
1. Class models with 1 to 7 classes, ``--class-starts`` random starts each,
   fitted on the distinct answer patterns with their counts (the same model
   as step 32, in seconds). More starts than step 32 used, because the
   paper's own table shows a better seven-class solution than 20 starts found.
2. Latent trait models with 1 to 3 scales, the best of ``--scale-starts``
   starts each. Children with some items blank stay in both kinds of model
   and are scored on the items answered.
3. One table: parameters, log-likelihood, BIC, and BIC minus the four-class
   model's BIC.

The paper fitted its model only to children with at least one adversity and
did not allow for that cut in the model; both kinds of model are fitted the
same way here. That is a limit of the comparison (see the plan).

Outputs::

    reports/tables/lew2019_fit_comparison.csv   one row per model
    results/lew2019_models.npz                  the four-class model and every scale model (not in git)

Usage::

    uv run python scripts/34_lew2019_scales.py     # about 5 minutes; needs step 32's sample
"""

from __future__ import annotations

import argparse
import importlib

import numpy as np
import pandas as pd

from _common import INTERIM_DIR, RAW_DIR, REPO, RESULTS_DIR, log
from nsch_subtypes.data import find_dta
from nsch_subtypes.latent_trait import fit_latent_trait
from nsch_subtypes.reanalysis import fit_lca_patterns

step32 = importlib.import_module("32_reproduce_lew2019")
TABLES = REPO / "reports" / "tables"
PUBLISHED_K = 4
PUBLISHED_K_ALL = 5  # on all children: the paper's four groups plus its no-adversity group


def load_items(sample: str) -> np.ndarray:
    """The nine items (1, 0 or NaN) for the paper's sample or for all children.

    ``at-least-one``: the 17,170 children of the paper's class model (step 32).
    ``all``: every child aged 6 to 17 except those with all nine items blank,
    which adds the 18,086 children with no adversity (plan, entry of 2026-12-24).
    """
    if sample == "at-least-one":
        return pd.read_parquet(INTERIM_DIR / "lew2019_sample.parquet")[list(step32.ITEMS)].to_numpy(dtype=float)
    raw = pd.read_stata(find_dta(step32.YEAR, RAW_DIR), columns=["sc_age_years", *step32.ITEMS.values()], convert_categoricals=False)
    coded = step32.code_items(raw[raw["sc_age_years"].between(6, 17)])
    return coded[~coded.isna().all(axis=1)].to_numpy(dtype=float)


def suffix(sample: str) -> str:
    return "" if sample == "at-least-one" else "_all"


def best_scale_fit(X: np.ndarray, n_dims: int, n_starts: int):
    """The latent trait fit with the highest likelihood over ``n_starts`` seeded starts."""
    fits = [fit_latent_trait(X, n_dims=n_dims, seed=seed) for seed in range(n_starts)]
    return max(fits, key=lambda fit: fit.log_likelihood)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--class-starts", type=int, default=100)
    parser.add_argument("--scale-starts", type=int, default=3)
    parser.add_argument(
        "--sample", choices=["at-least-one", "all"], default="at-least-one", help="the paper's sample, or all children (added later; see the plan)"
    )
    args = parser.parse_args()
    all_children = args.sample == "all"
    published_k = PUBLISHED_K_ALL if all_children else PUBLISHED_K

    X = load_items(args.sample)
    n = len(X)
    log(f"{n:,} children, {int(np.isnan(X).any(axis=1).sum()):,} with some items blank")

    rows, saved = [], {}
    for k in range(1, 9 if all_children else 8):
        fit = fit_lca_patterns(X, k, n_starts=args.class_starts, seed=0)
        published = np.nan if all_children else step32.PUBLISHED_BIC[k]
        rows.append(
            {
                "model": f"{k} classes",
                "kind": "classes",
                "size": k,
                "parameters": fit.n_parameters,
                "log_likelihood": fit.log_likelihood,
                "bic": fit.bic(),
                "published bic": published,
            }
        )
        if k == published_k:
            saved.update(class_sizes=fit.class_sizes, condition_rates=fit.condition_rates, labels=fit.labels)
        log(f"{k} classes: BIC {fit.bic():,.1f} (published {published:,.1f})")
    for d in (1, 2, 3):
        fit = best_scale_fit(X, d, args.scale_starts)
        rows.append(
            {
                "model": f"{d} scale{'s' if d > 1 else ''}",
                "kind": "scales",
                "size": d,
                "parameters": fit.n_parameters,
                "log_likelihood": fit.log_likelihood,
                "bic": fit.bic(n),
                "published bic": np.nan,
            }
        )
        saved.update(
            {
                f"scale{d}_slopes": fit.slopes,
                f"scale{d}_intercepts": fit.intercepts,
                f"scale{d}_at_bound": np.array(fit.at_bound),
                f"scale{d}_converged": np.array(fit.converged),
            }
        )
        log(f"{d} scale(s): BIC {fit.bic(n):,.1f}; converged {fit.converged}; slope at bound {fit.at_bound}")

    table = pd.DataFrame(rows)
    reference = float(table.loc[(table["kind"] == "classes") & (table["size"] == published_k), "bic"].iloc[0])
    table["bic minus published classes"] = table["bic"] - reference
    table = table.round({"log_likelihood": 2, "bic": 1, "bic minus published classes": 1})
    table.to_csv(TABLES / f"lew2019_fit_comparison{suffix(args.sample)}.csv", index=False)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    np.savez(RESULTS_DIR / f"lew2019_models{suffix(args.sample)}.npz", flags=np.array(list(step32.ITEMS)), **saved)
    log(table.to_string(index=False))
    scales = table[table["kind"] == "scales"]
    best = scales.loc[scales["bic"].idxmin()]
    log(f"lowest-BIC scale model: {best['model']}; {published_k} classes minus it: {reference - best['bic']:+,.1f} (positive favors scales)")


if __name__ == "__main__":
    main()

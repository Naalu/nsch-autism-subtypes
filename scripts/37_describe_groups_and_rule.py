"""Three descriptions added after referee-style readings of the paper.

1. The stability rule for K exactly as it runs inside simulated surveys (step 15
   ``--select-k``: 50 resamples, 5 starts each, stop after two unstable K), applied to
   the real children, whose own rule in step 6 used 200 resamples.
2. How common each of the 18 conditions is, unweighted and weighted.
3. How many children each group holds (most likely group, unweighted).

Reads the processed analysis table and step 3's fits; writes
``stability_rule_inside.csv``, ``condition_prevalence.csv`` and ``group_sizes.csv``.
"""

from __future__ import annotations

import importlib

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, load_lca_fit, log, make_parser
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.lca import fit_lca

TABLES = REPO / "reports" / "tables"


def prevalence(table: pd.DataFrame, flags: list[str]) -> pd.DataFrame:
    """Children with each condition: count, unweighted percent, weighted percent."""
    weight = table["weight"].to_numpy(float)
    rows = []
    for flag in flags:
        x = table[flag].to_numpy(float)
        rows.append({"condition": flag, "children": int(x.sum()), "percent": 100 * x.mean(), "weighted_percent": 100 * np.average(x, weights=weight)})
    return pd.DataFrame(rows).sort_values("percent", ascending=False)


def main() -> None:
    args = make_parser(__doc__.splitlines()[0], backend=False).parse_args()
    results = args.results or REPO / "results"
    table, flags = load_analysis(MAIN_YEARS)
    X = to_flag_matrix(table, flags)

    prevalence(table, flags).round(2).to_csv(TABLES / "condition_prevalence.csv", index=False)
    fit = load_lca_fit(results, 4)
    counts = np.bincount(np.asarray(fit.labels), minlength=4)
    top = [" ".join(np.array(flags)[np.argsort(-r)[:3]]) for r in fit.condition_rates]
    pd.DataFrame({"class": range(4), "children": counts, "fitted_share": fit.class_sizes, "highest_rates": top}).to_csv(TABLES / "group_sizes.csv", index=False)
    log(f"groups hold {counts.tolist()} children")

    step15 = importlib.import_module("15_replication_calibration")
    chosen, tried = step15.select_k(X, fit_lca, 8, 20, 50, 5, args.seed)
    pd.DataFrame(tried, columns=["k", "least_stable_jaccard"]).assign(chosen=chosen).to_csv(TABLES / "stability_rule_inside.csv", index=False)
    log(f"the rule as run inside simulated surveys chooses K={chosen} on the real children: {tried}")


if __name__ == "__main__":
    main()

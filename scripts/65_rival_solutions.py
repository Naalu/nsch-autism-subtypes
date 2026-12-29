"""Step 65. Do two different solutions fit almost equally well?

Exploratory, made after the result of step 62 was seen. For each model without subtypes, one very large simulated survey
(12 times the autism sample) is sorted into 2 to 5 groups from 16 single random starts. A rival is the best fitting
solution whose agreement with the best one is below 0.65. ``gap`` is how much worse the rival fits (log-likelihood, for
as many children as the autism sample), ``spread`` how much that difference varies between samples of that size, and
``flip`` the chance that the rival fits better in one of them, from a normal curve. Real autistic children: as they are.

Output: reports/tables/rival_solutions.csv
"""

from __future__ import annotations

import importlib
import pickle

import numpy as np
import pandas as pd
from scipy.special import logsumexp
from scipy.stats import norm

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.lca_fast import fit_lca_fast
from nsch_subtypes.validate import adjusted_rand_index

planned = importlib.import_module("40_planned_procedure")
step55 = importlib.import_module("55_size_advice_adhd")
step62 = importlib.import_module("62_number_of_groups")
TIMES, STARTS, THRESHOLD = 12, 16, 0.65


def child_fit(X: np.ndarray, fit) -> np.ndarray:
    """The log-likelihood of every child."""
    rates = np.clip(fit.condition_rates, 1e-9, 1 - 1e-9)
    return logsumexp(X @ np.log(rates).T + (1 - X) @ np.log(1 - rates).T + np.log(fit.class_sizes), axis=1)


def rivals(X: np.ndarray, n: int, **names) -> list[dict]:
    rows = []
    for k in range(2, 6):
        fits = [fit_lca_fast(X, k, n_starts=1, seed=1000 + s) for s in range(STARTS)]
        each = [child_fit(X, f) for f in fits]
        order = np.argsort([-e.mean() for e in each])
        agree = {i: adjusted_rand_index(fits[i].labels, fits[order[0]].labels) for i in order}
        row = {**names, "groups": k}
        other = next((i for i in order if agree[i] < THRESHOLD), None)
        if other is not None:
            d = each[order[0]] - each[other]
            row |= {"agreement": round(agree[other], 2), "gap": round(n * d.mean(), 1), "spread": round(np.sqrt(n) * d.std(), 1)}
            row["flip"] = round(float(norm.cdf(-np.sqrt(n) * d.mean() / d.std())), 2)
        rows.append(row)
    return rows


def main() -> None:
    args = make_parser(__doc__.splitlines()[0], backend=False).parse_args()
    rows = []
    for condition in ("autism", "adhd"):
        if condition == "autism":
            (table, flags), home = load_analysis(MAIN_YEARS), args.results / "cells"
            n = len(table)
            rows += rivals(to_flag_matrix(table, flags), n, condition=condition, data="real")
        else:
            home = args.results / "adhd"
            table, _, _, flags = step55.adhd_children(home, None, True, 0)
        cells = planned.cells_of(pd.concat([table] * TIMES, ignore_index=True))
        for name in [m for m in step62.WITHOUT if m in step62.MODELS[condition]]:
            models = pickle.loads((home / f"{name}.pkl").read_bytes())["partly"]
            rows += rivals(planned.draw(models, cells, len(flags), 777), n, condition=condition, data=name)
            log(f"   {condition}, {name}")
    pd.DataFrame(rows).to_csv(REPO / "reports" / "tables" / "rival_solutions.csv", index=False)


if __name__ == "__main__":
    main()

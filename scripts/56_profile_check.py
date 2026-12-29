"""Step 56. A looser check of replication: do the profiles of the groups found in two sets of children correlate?

The plan is point 4 of the entry of 2026-12-29 in docs/planned-procedure-plan.md. Writes
reports/tables/profile_check.csv: for every survey, the lowest correlation between paired
groups across years and in the new children.
"""

from __future__ import annotations

import importlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.lca_fast import fit_lca_fast

planned = importlib.import_module("40_planned_procedure")
MODELS = importlib.import_module("make_main_displays").ROWS


def lowest(a: np.ndarray, b: np.ndarray) -> float:
    """The lowest correlation between paired rows of two tables of rates."""
    r = np.corrcoef(a, b)[: len(a), len(a) :]
    return float(r[linear_sum_assignment(-r)].min())


def one(X: np.ndarray, X_new: np.ndarray, late: np.ndarray, seed: int) -> dict[str, float]:
    early, later, whole, new = (fit_lca_fast(part, 4, n_starts=20, seed=seed).condition_rates for part in (X[~late], X[late], X, X_new))
    return {"across years": round(lowest(early, later), 4), "new children": round(lowest(whole, new), 4)}


def run(job: tuple) -> list[dict]:
    name, folder, seed = job
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis([2025])
    late = (table["year"] >= 2022).to_numpy()
    if name == "real":
        return [{"model": name, "survey": -1, **one(to_flag_matrix(table, flags), to_flag_matrix(new, flags), late, seed)}]
    make = planned.surveys_from(name, "partly", folder, planned.cells_of(table), planned.cells_of(new), len(flags), seed)
    return [{"model": name, "survey": r, **one(*make(r), late, seed)} for r in range(100)]


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    rows = []
    with ProcessPoolExecutor(args.jobs) as pool:
        for part in pool.map(run, [(m, args.results / "cells", args.seed) for m in ("real", *MODELS)]):
            rows += part
            pd.DataFrame(rows).to_csv(REPO / "reports" / "tables" / "profile_check.csv", index=False)
    t = pd.DataFrame(rows)
    low = t[["across years", "new children"]].min(axis=1)
    log(pd.DataFrame({f"{m:.2f}": (low >= m).groupby(t.model).sum() for m in (0.8, 0.9, 0.95)}).to_string())
    log(str(rows[0]))


if __name__ == "__main__":
    main()

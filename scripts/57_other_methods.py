"""Step 57. The four tests with k-means and Ward's hierarchical clustering, on the surveys already on file.

The plan is the entry "other clustering methods" of 2026-12-29 in docs/planned-procedure-plan.md.
``--model NAME`` runs one model (``real`` for the real children); ``--collect`` writes
reports/tables/other_methods.csv.
"""

from __future__ import annotations

import importlib

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import cdist
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes.data import to_flag_matrix

planned = importlib.import_module("40_planned_procedure")
MODELS = importlib.import_module("make_main_displays").ROWS
NUMBERS = range(2, 11)


class Grouping:
    """Groups at every number from 2 to 10 for one set of children, made only when asked for."""

    def __init__(self, X: np.ndarray, method: str, seed: int):
        self.X, self.method, self.seed, self.made = X.astype(np.float32), method, seed, {}
        self.tree = linkage(X.astype(float), "ward") if method == "ward" else None

    def labels(self, k: int) -> np.ndarray:
        if k not in self.made:
            if self.method == "ward":
                self.made[k] = fcluster(self.tree, k, "maxclust") - 1
            else:
                self.made[k] = KMeans(k, n_init=300 if k == 4 else 50, random_state=self.seed).fit(self.X).labels_
        return self.made[k]

    def sort(self, others: np.ndarray, k: int) -> np.ndarray:
        own = self.labels(k)
        means = np.stack([self.X[own == g].mean(axis=0) for g in np.unique(own)])
        return cdist(others, means).argmin(axis=1)

    def best(self) -> int:
        few = np.random.default_rng(self.seed).choice(len(self.X), min(2000, len(self.X)), replace=False)
        width = {k: silhouette_score(self.X[few], self.labels(k)[few]) for k in NUMBERS if len(np.unique(self.labels(k)[few])) > 1}
        return max(width, key=width.get)


def one(X, X_new, table, method: str, seed: int) -> dict:
    late = (table["year"] >= 2022).to_numpy()
    bands = [table["age"].between(*b).to_numpy() for b in ((6, 11), (12, 17))]
    sets = [X, X[~late], X[late], X_new, X[bands[0]], X[bands[1]]]
    whole, early, later, new, young, old = (Grouping(s, method, seed) for s in sets)
    pairs = {"Years": (early, later), "2025": (whole, new), "Ages 6 to 11": (whole, young), "Ages 12 to 17": (whole, old)}

    def score(a: Grouping, b: Grouping, k: int) -> float:
        return round(adjusted_rand_score(a.sort(b.X, k), b.labels(k)), 4)

    k = whole.best()
    row = {f"four {t}": score(a, b, 4) for t, (a, b) in pairs.items()}
    row |= {"k once": k} | {f"once {t}": score(a, b, k) for t, (a, b) in pairs.items()}
    for t, (a, b) in pairs.items():
        ka, kb = a.best(), b.best()
        row |= {f"k {t}": f"{ka} {kb}", f"each {t}": score(a, b, ka) if ka == kb else 0.0}
    return row


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--model", default="real")
    parser.add_argument("--surveys", type=int, default=100)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    folder = args.results / "step57"
    folder.mkdir(parents=True, exist_ok=True)
    if args.collect:
        pd.concat([pd.read_csv(folder / f"{m}.csv") for m in ("real", *MODELS)]).to_csv(REPO / "reports" / "tables" / "other_methods.csv", index=False)
        return
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis([2025])
    if args.model == "real":
        surveys, make = [-1], lambda r: (to_flag_matrix(table, flags), to_flag_matrix(new, flags))
    else:
        surveys = range(args.surveys)
        make = planned.surveys_from(args.model, "partly", args.results / "cells", planned.cells_of(table), planned.cells_of(new), len(flags), args.seed)
    path = folder / f"{args.model}.csv"
    rows = pd.read_csv(path).to_dict("records") if path.exists() else []
    done = {(r["survey"], r["method"]) for r in rows}
    for r in surveys:
        for method in ("kmeans", "ward"):
            if (r, method) not in done:
                rows.append({"model": args.model, "survey": r, "method": method, **one(*make(r), table, method, args.seed)})
        pd.DataFrame(rows).to_csv(path, index=False)
    log(f"{args.model}: {len(rows)} rows on file")


if __name__ == "__main__":
    main()

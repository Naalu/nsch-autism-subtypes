"""Step 58. How often do two k-means groups reach 98% accuracy in held-out children when there are none?

Made-up data only. The plan is point 2 of the entry "other clustering methods" of 2026-12-29 in
docs/planned-procedure-plan.md. Writes reports/tables/two_group_check.csv, one row for each data set.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.neighbors import KNeighborsClassifier

from _common import REPO, log, make_parser

N, SCORES, SETS, NULLS = 615, 8, 200, 200


def without(rng, r: float, shape: str) -> np.ndarray:
    severity = {
        "normal": lambda: rng.standard_normal(N),
        "skewed": lambda: (rng.chisquare(4, N) - 4) / np.sqrt(8),
        "even": lambda: rng.uniform(-(3**0.5), 3**0.5, N),
    }[shape]()
    return np.sqrt(r) * severity[:, None] + np.sqrt(1 - r) * rng.standard_normal((N, SCORES))


def with_groups(rng, gap: float, r: float) -> np.ndarray:
    return gap * (rng.random(N) < 0.6)[:, None] + np.sqrt(r) * rng.standard_normal((N, 1)) + np.sqrt(1 - r) * rng.standard_normal((N, SCORES))


def index(X: np.ndarray, seed: int) -> float:
    """SigClust's cluster index: the spread within two k-means groups over the whole spread."""
    return KMeans(2, n_init=5, random_state=seed).fit(X).inertia_ / ((X - X.mean(axis=0)) ** 2).sum()


def accuracy(X: np.ndarray, rng, seed: int) -> float:
    order = rng.permutation(N)
    first, held = X[order[: round(N * 2 / 3)]], X[order[round(N * 2 / 3) :]]
    a, b = (KMeans(2, n_init=20, random_state=seed).fit(part).labels_ for part in (first, held))
    same = (KNeighborsClassifier(15).fit(first, a).predict(held) == b).mean()
    return float(max(same, 1 - same))


def main() -> None:
    args = make_parser(__doc__.splitlines()[0], backend=False).parse_args()
    settings = [("without", s, r, lambda g, r=r, s=s: without(g, r, s)) for s in ("normal", "skewed", "even") for r in (0.2, 0.4, 0.6, 0.8)]
    settings += [("with", f"gap {d}", r, lambda g, d=d, r=r: with_groups(g, d, r)) for d in (1.0, 1.5, 2.0) for r in (0.0, 0.4)]
    rows = []
    for i, (kind, shape, r, make) in enumerate(settings):
        for j in range(SETS):
            rng = np.random.default_rng([args.seed + 58, i, j])
            X = make(rng)
            row = {"kind": kind, "shape": shape, "correlation": r, "set": j, "accuracy": round(accuracy(X, rng, j), 4), "index": index(X, j)}
            if j < 50:  # the test against one normal distribution, on the first 50 for time
                root = np.linalg.cholesky(np.cov(X.T))
                nulls = [index(rng.standard_normal((N, SCORES)) @ root.T, j) for _ in range(NULLS)]
                row["p"] = (1 + sum(v <= row["index"] for v in nulls)) / (1 + len(nulls))
            rows.append(row)
        pd.DataFrame(rows).to_csv(REPO / "reports" / "tables" / "two_group_check.csv", index=False)
        log(f"{kind}, {shape}, {r}: median accuracy {np.median([x['accuracy'] for x in rows[-SETS:]]):.3f}")


if __name__ == "__main__":
    main()

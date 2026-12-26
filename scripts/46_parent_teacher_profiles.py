"""Step 46. Kang et al. (2022): how often four parent-teacher profiles replicate without subtypes.

The plan is docs/published-studies-plan.md. Nothing here reads the survey: all
samples are simulated from numbers printed in the paper.

``--part choose``  picks each model's settings from the published fit table.
``--part pairs``   simulates 100 pairs of samples (283 and 514 youth) from each model.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from itertools import product

import numpy as np
import pandas as pd

from _common import REPO, log, make_parser
from nsch_subtypes.mixture import fit_mixture
from nsch_subtypes.validate import adjusted_rand_index

TABLES = REPO / "reports" / "tables"
N_FIRST, N_SECOND = 283, 514
PARAMETERS = np.array([12, 19, 26, 33, 40])
AIC = np.array([16094.94, 15664.95, 15512.43, 15396.12, 15342.45])  # Table 1 of the paper, one to five profiles
LOGLIK = (2 * PARAMETERS - AIC) / 2
GAIN = LOGLIK[1:] - LOGLIK[0]
SHARES = np.array([0.265, 0.181, 0.342, 0.212])  # Figure 1 of the paper
PARENT_HIGH, TEACHER_HIGH = np.array([0, 1, 0, 1]), np.array([1, 0, 0, 1])
ENTROPY = np.array([0.804, 0.766, 0.77, 0.752])


def no_subtypes(n: int, w: float, c: float, rng) -> np.ndarray:
    """Six ratings: w is the correlation within an informant, c between informants."""
    parent = rng.normal(size=n)
    teacher = (c / w) * parent + np.sqrt(1 - (c / w) ** 2) * rng.normal(size=n)
    return np.sqrt(w) * np.stack([parent] * 3 + [teacher] * 3, axis=1) + np.sqrt(1 - w) * rng.normal(size=(n, 6))


def subtypes(n: int, d: float, _, rng) -> np.ndarray:
    """Four groups with the published shares, d apart on each rating, unrelated within a group."""
    group = rng.choice(4, n, p=SHARES / SHARES.sum())
    return d * np.stack([PARENT_HIGH[group]] * 3 + [TEACHER_HIGH[group]] * 3, axis=1) + rng.normal(size=(n, 6))


def linked_subtypes(n: int, d: float, r: float, rng) -> np.ndarray:
    """The same four groups, but ratings by the same person also correlate r within a group."""
    group = rng.choice(4, n, p=SHARES / SHARES.sum())
    own = np.sqrt(r) * np.repeat(rng.normal(size=(n, 2)), 3, axis=1) + np.sqrt(1 - r) * rng.normal(size=(n, 6))
    return d * np.stack([PARENT_HIGH[group]] * 3 + [TEACHER_HIGH[group]] * 3, axis=1) + own


MODELS = {"without subtypes": no_subtypes, "with subtypes": subtypes, "with linked subtypes": linked_subtypes}


def gains(job) -> np.ndarray:
    kind, a, b, seed, starts = job
    x = MODELS[kind](N_SECOND, a, b, np.random.default_rng(seed))
    ll = [fit_mixture(x, k, n_starts=starts if k > 1 else 1, seed=seed).loglik for k in range(1, 6)]
    return np.array(ll[1:]) - ll[0]


def four_combinations(x: np.ndarray, model) -> bool:
    """Whether the four profiles are the four combinations of parent high or low and teacher high or low."""
    high = np.stack([model.mean[:, :3].mean(axis=1) > x[:, :3].mean(), model.mean[:, 3:].mean(axis=1) > x[:, 3:].mean()], axis=1)
    return len({tuple(row) for row in high}) == 4


def pair(job) -> dict:
    kind, a, b, r, seed = job
    rng = np.random.default_rng([seed, r, len(kind)])
    first, second = MODELS[kind](N_FIRST, a, b, rng), MODELS[kind](N_SECOND, a, b, rng)
    model_1, model_2 = fit_mixture(first, 4, seed=seed + r), fit_mixture(second, 4, seed=seed + r)
    top = model_2.posterior.max(axis=1)
    by_profile = [top[model_2.labels == k].mean() for k in range(4)]
    row = {"model": kind, "pair": r, "first four": four_combinations(first, model_1), "second four": four_combinations(second, model_2)}
    row |= {"ari": adjusted_rand_index(model_1.assign(second), model_2.labels), "entropy": model_2.entropy}
    row |= {"lowest certainty": min(by_profile), "highest certainty": max(by_profile)}
    lls = [model_2.loglik if k == 4 else fit_mixture(second, k, n_starts=50 if k > 1 else 1, seed=seed + r).loglik for k in range(1, 6)]
    row |= {f"gain{k}": lls[k - 1] - lls[0] for k in range(2, 6)}
    bic = PARAMETERS * np.log(N_SECOND) - 2 * np.array(lls)
    return row | {"bic falls to five": bool((np.diff(bic) < 0).all())}


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=["choose", "pairs"], required=True)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    log(f"published gains over one profile: {np.round(GAIN, 1)}")
    chosen_path = TABLES / "published_kang_settings.csv"
    with ProcessPoolExecutor(args.workers) as pool:
        if args.part == "choose":
            grids = {
                "without subtypes": [(w, c) for w, c in product(np.round(np.arange(0.30, 0.91, 0.05), 2), np.round(np.arange(0, 0.61, 0.05), 2)) if c < w],
                "with subtypes": [(d, 0.0) for d in np.round(np.arange(1.0, 3.01, 0.1), 2)],
                "with linked subtypes": list(product(np.round(np.arange(1.0, 1.81, 0.1), 2), np.round(np.arange(0.1, 0.61, 0.1), 2))),
            }
            rows = []
            for kind, grid in grids.items():
                jobs = [(kind, a, b, args.seed + s, 10) for a, b in grid for s in range(20)]
                found = np.array(list(pool.map(gains, jobs, chunksize=20))).reshape(len(grid), 20, 4).mean(axis=1)
                for (a, b), mean in zip(grid, found, strict=True):
                    rows.append({"model": kind, "a": a, "b": b, "distance": ((mean - GAIN) ** 2).sum(), **{f"gain{k}": mean[k - 2] for k in range(2, 6)}})
            table = pd.DataFrame(rows).sort_values(["model", "distance"]).round(3)
            table.to_csv(chosen_path, index=False)
            log(table.groupby("model").head(4).to_string())
            return
        settings = pd.read_csv(chosen_path).groupby("model").first()
        jobs = [(kind, settings.a[kind], settings.b[kind], r, args.seed) for kind in MODELS for r in range(100)]
        table = pd.DataFrame(pool.map(pair, jobs, chunksize=5))
    table.round(4).to_csv(TABLES / "published_kang_pairs.csv", index=False)
    log(table.groupby("model").mean(numeric_only=True).round(3).T.to_string())
    log(table.assign(passed=table.ari >= 0.65, both=table["first four"] & table["second four"]).groupby("model")[["passed", "both"]].sum().to_string())
    for kind, g in table.groupby("model"):
        low, high = g[[f"gain{k}" for k in range(2, 6)]].quantile([0.05, 0.95]).to_numpy()
        log(f"{kind}: middle 90 of the gains {np.round(low, 0)} to {np.round(high, 0)}; published inside: {((GAIN >= low) & (GAIN <= high)).tolist()}")


if __name__ == "__main__":
    main()

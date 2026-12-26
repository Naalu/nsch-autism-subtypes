"""Step 47. Reetzke et al. (2026, preprint): how often their groups replicate without subtypes.

The plan is docs/published-studies-plan.md. Nothing here reads the survey: all
samples are simulated from Table 1 of the preprint.

``--part settings`` works out the model without subtypes and shows how well it matches.
``--part samples``  simulates 100 samples per model and age group, sorts them and runs both checks.
``--part export``   writes the first samples to a folder, for a run in the authors' package (clustMD).
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq, minimize
from scipy.stats import betabinom, binom, norm

from _common import REPO, log, make_parser
from nsch_subtypes.mixture import fit_mixture
from nsch_subtypes.validate import adjusted_rand_index

TABLES = REPO / "reports" / "tables"
LINK = 0.3  # correlation within a group in "with linked subtypes": an assumption, see the plan's log
LEVELS = (3, 3, 5)  # spoken language, nonverbal cognition, motor delays; a higher level is a lower skill
PUBLISHED = {
    "children": {
        "groups": ("intermediate", "higher", "lower"),
        "language": [[287, 464, 365], [1953, 644, 95], [132, 188, 554]],
        "cognition": [[82, 224, 810], [1003, 1027, 662], [34, 63, 777]],
        "motor": [[328, 371, 177, 111, 129], [1558, 687, 254, 107, 86], [207, 289, 142, 85, 151]],
        "social": [(14.3, 2.3), (9.8, 4.3), (18.1, 1.3)],
        "check": 0.84,
        "entropy": 0.50,
    },
    "adolescents": {
        "groups": ("lower", "higher"),
        "language": [[178, 165, 200], [392, 122, 78]],
        "cognition": [[20, 33, 490], [91, 163, 338]],
        "motor": [[207, 132, 68, 67, 69], [359, 102, 50, 42, 39]],
        "social": [(18.1, 1.4), (12.2, 3.6)],
        "check": 0.93,
        "entropy": 0.54,
    },
}


def social_scores(mean: float, sd: float) -> np.ndarray:
    """Probabilities of the scores 0 to 20: a beta-binomial with this mean and SD, or a binomial if the SD is smaller."""
    p, var = mean / 20, sd**2
    if var <= 20 * p * (1 - p):
        return binom.pmf(np.arange(21), 20, p)
    rho = (var / (20 * p * (1 - p)) - 1) / 19
    size = 1 / rho - 1
    return betabinom.pmf(np.arange(21), 20, p * size, (1 - p) * size)


def columns(age: str) -> tuple[np.ndarray, list[np.ndarray]]:
    """Group shares, and for each measure the probability of every level in every group."""
    t = PUBLISHED[age]
    counts = [np.array(t[name], float) for name in ("language", "cognition", "motor")]
    size = counts[0].sum(axis=1)
    if not all((c.sum(axis=1) == size).all() for c in counts):
        raise ValueError("the published counts do not add up")
    social = np.stack([social_scores(m, s) for m, s in t["social"]])
    return size, [c / size[:, None] for c in counts] + [social]


def implied_correlations(size: np.ndarray, tables: list[np.ndarray]) -> np.ndarray:
    """Correlations of the four scores when they are unrelated within each published group."""
    share = size / size.sum()
    means = np.stack([t @ np.arange(t.shape[1]) for t in tables], axis=1)
    square = np.array([share @ (t @ np.arange(t.shape[1]) ** 2) for t in tables])
    center = means - share @ means
    cov = (share[:, None] * center).T @ center
    np.fill_diagonal(cov, square - (share @ means) ** 2)
    sd = np.sqrt(np.diag(cov))
    return cov / np.outer(sd, sd)


NODES = np.linspace(-6, 6, 241)
WEIGHT = norm.pdf(NODES) / norm.pdf(NODES).sum()


def score_correlation(r: float, cuts_a: np.ndarray, cuts_b: np.ndarray) -> float:
    """Correlation of two cut normal variables whose own correlation is r."""

    def mean(cuts: np.ndarray, load: float) -> tuple[np.ndarray, float, float]:
        at_node = norm.sf((cuts[:, None] - load * NODES) / np.sqrt(1 - load**2)).sum(axis=0)
        upper = norm.sf(cuts)
        first = upper.sum()
        return at_node, first, ((2 * np.arange(1, len(cuts) + 1) - 1) * upper).sum() - first**2

    load = np.sqrt(abs(r))
    a, ma, va = mean(cuts_a, load)
    b, mb, vb = mean(cuts_b, load * np.sign(r))
    return float((WEIGHT * (a - ma) * (b - mb)).sum() / np.sqrt(va * vb))


def degree_model(age: str) -> dict:
    """Cut points and loadings of the model without subtypes, for one and for two dimensions."""
    size, tables = columns(age)
    share = size / size.sum()
    cuts = [norm.isf(1 - np.cumsum(share @ t)[:-1]) for t in tables]
    target = implied_correlations(size, tables)
    pairs = [(i, j) for i in range(4) for j in range(i)]
    normal = {(i, j): brentq(lambda r, i=i, j=j: score_correlation(r, cuts[i], cuts[j]) - target[i, j], -0.99, 0.99) for i, j in pairs}
    out = {"cuts": cuts, "target": target}
    for dims in (1, 2):

        def loss(v, dims=dims):
            load = v.reshape(4, dims)
            over = np.maximum((load**2).sum(axis=1) - 0.98, 0).sum()
            return sum((load[i] @ load[j] - normal[i, j]) ** 2 for i, j in pairs) + 100 * over

        fits = [minimize(loss, np.random.default_rng(s).uniform(0.2, 0.8, 4 * dims), method="L-BFGS-B") for s in range(20)]
        load = min(fits, key=lambda f: f.fun).x.reshape(4, dims)
        off = max(abs(score_correlation(float(load[i] @ load[j]), cuts[i], cuts[j]) - target[i, j]) for i, j in pairs)
        out[dims] = {"loadings": load, "largest error": off}
    return out


def draw(age: str, kind: str, rng, model: dict | None = None) -> np.ndarray:
    """One sample: the three ordered measures and the social score."""
    size, tables = columns(age)
    n = int(size.sum())
    if kind in ("with subtypes", "with linked subtypes"):
        group = rng.choice(len(size), n, p=size / n)
        u = rng.random((n, 4))
        if kind == "with linked subtypes":  # the measures also share a factor within a group
            u = norm.cdf(np.sqrt(LINK) * rng.normal(size=(n, 1)) + np.sqrt(1 - LINK) * rng.normal(size=(n, 4)))
        return np.stack([(u[:, [j]] > np.cumsum(t, axis=1)[group][:, :-1]).sum(axis=1) for j, t in enumerate(tables)], axis=1)
    load = model[1 if kind == "one dimension" else 2]["loadings"]
    y = rng.normal(size=(n, load.shape[1])) @ load.T + rng.normal(size=(n, 4)) * np.sqrt(1 - (load**2).sum(axis=1))
    return np.stack([(y[:, [j]] > c).sum(axis=1) for j, c in enumerate(model["cuts"])], axis=1)


def split(sample: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return sample[:, 3:].astype(float), sample[:, :3].astype(np.int32)


def sort_by_columns(train: np.ndarray, labels: np.ndarray, test: np.ndarray, k: int) -> np.ndarray:
    """A classifier with unrelated measures within a group, trained on known labels."""
    x, z = split(train)
    logp = np.zeros((len(test), k))
    tx, tz = split(test)
    for g in range(k):
        mine = labels == g
        if not mine.any():
            logp[:, g] = -np.inf
            continue
        mean, sd = x[mine, 0].mean(), max(x[mine, 0].std(), 1e-3)
        logp[:, g] = np.log(mine.mean()) + norm.logpdf(tx[:, 0], mean, sd)
        for j, levels in enumerate(LEVELS):
            p = (np.bincount(z[mine, j], minlength=levels) + 0.5) / (mine.sum() + 0.5 * levels)
            logp[:, g] += np.log(p)[tz[:, j]]
    return logp.argmax(axis=1)


def checks(sample: np.ndarray, k: int, rng, seed: int, starts: int = 20) -> dict:
    x, z = split(sample)

    def fit(rows):
        return fit_mixture(x[rows], k, z[rows], LEVELS, equal_var=False, n_starts=starts, seed=seed)

    everyone = np.arange(len(sample))
    model = fit(everyone)
    labels, theirs = model.labels, []
    for _ in range(10):
        order = rng.permutation(len(sample))
        a, b = order[: len(order) // 2], order[len(order) // 2 :]
        theirs.append(adjusted_rand_index(sort_by_columns(sample[a], labels[a], sample[b], k), labels[b]))
    half_a, half_b = fit(a), fit(b)
    level = np.concatenate([model.mean, *(model.prob[:, s : s + w] @ np.arange(w)[:, None] for s, w in zip((0, 3, 6), LEVELS, strict=True))], axis=1)
    ranks = level.argsort(axis=0).argsort(axis=0)
    return {
        "their check": np.mean(theirs),
        "separate halves": adjusted_rand_index(half_a.assign(x[b], z[b]), half_b.labels),
        "entropy": model.entropy,
        "ordered on all four": bool((ranks == ranks[:, :1]).all()),
        "smallest group": np.bincount(labels, minlength=k).min() / len(labels),
    }


def one(job) -> dict:
    age, kind, r, seed, model = job
    rng = np.random.default_rng([seed, r, len(kind), len(age)])
    return {"age": age, "model": kind, "sample": r, **checks(draw(age, kind, rng, model), len(PUBLISHED[age]["groups"]), rng, seed + r)}


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=["settings", "samples", "export"], required=True)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--folder", type=Path)
    args = parser.parse_args()
    models = {age: degree_model(age) for age in PUBLISHED}
    kinds = ["with subtypes", "one dimension", "with linked subtypes"]  # one dimension matches every correlation within 0.05, so the plan adds no second
    if args.part == "settings":
        for age, m in models.items():
            log(f"{age}: correlations implied by the published groups\n{np.round(m['target'], 2)}")
            for dims in (1, 2):
                log(f"  {dims} dimension(s): largest error {m[dims]['largest error']:.3f}, loadings {np.round(m[dims]['loadings'], 2).tolist()}")
        return
    if args.part == "export":
        for age in PUBLISHED:
            for kind in kinds[:2]:
                for r in range(10):
                    rng = np.random.default_rng([args.seed, r, len(kind), len(age)])
                    name = f"{age}_{kind.replace(' ', '-')}_{r}.csv"
                    pd.DataFrame(draw(age, kind, rng, models[age]), columns=["language", "cognition", "motor", "social"]).to_csv(
                        args.folder / name, index=False
                    )
        return
    jobs = [(age, kind, r, args.seed, models[age]) for age in PUBLISHED for kind in kinds for r in range(100)]
    with ProcessPoolExecutor(args.workers) as pool:
        table = pd.DataFrame(pool.map(one, jobs, chunksize=5))
    table.round(4).to_csv(TABLES / "published_reetzke_samples.csv", index=False)
    table["passed"] = table["separate halves"] >= 0.65
    log(table.groupby(["age", "model"]).mean(numeric_only=True).round(3).drop(columns="sample").to_string())


if __name__ == "__main__":
    main()

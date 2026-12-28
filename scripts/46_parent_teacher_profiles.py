"""Step 46. Lerner et al. (2017) and Kang et al. (2023): how often their parent-teacher profiles replicate without subtypes.

The plan is docs/published-studies-plan.md, with the correction of 2026-12-27.
Nothing here reads the survey: all samples are simulated from numbers printed in
the two papers.

``--part choose``  picks the settings of the model without subtypes from both fit tables.
``--part pairs``   simulates 100 pairs of samples (218 and 514 youth) from each model.
``--part checks``  counts the published pattern by sample size, by method and by how the settings were chosen.
``--part figure``  asks which samples give the averages in Figure 1 of Kang et al.
``--part own``     asks the same of subtypes built from the groups of Kang et al. themselves.
``--part tougher``  repeats the counts with skewed ratings and with a rule that also asks for the printed levels.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from itertools import permutations, product

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import gamma, norm

from _common import REPO, log, make_parser
from nsch_subtypes.mixture import Mixture, fit_mixture
from nsch_subtypes.validate import adjusted_rand_index

TABLES = REPO / "reports" / "tables"
# Lerner et al.: Table 2 (log-likelihood, one to five profiles), Table 1 (ratings) and Tables 3 and 4 (profiles).
# Ratings are the parent's social, language and repetitive symptoms, then the teacher's.
LERNER = np.array([-3471.02, -3301.81, -3220.88, -3141.10, -3112.11])
MEAN = np.array([5.92, 5.10, 5.21, 6.75, 5.14, 4.71])
SD = np.array([3.32, 3.54, 3.12, 3.71, 3.82, 3.46])
SHARE = np.array([96, 64, 37, 21]) / 218
PROFILE_MEAN = np.array(
    [
        [6.56, 5.89, 5.85, 8.13, 6.42, 5.80],
        [5.97, 4.30, 5.38, 3.25, 1.55, 1.36],
        [2.00, 1.16, 2.46, 6.32, 4.00, 4.97],
        [10.19, 11.48, 8.33, 11.52, 11.62, 9.14],
    ]
)
PROFILE_SD = np.array(
    [
        [2.61, 2.76, 2.83, 2.80, 2.91, 2.90],
        [2.78, 2.37, 2.89, 2.06, 1.08, 1.26],
        [1.47, 0.83, 1.26, 3.65, 2.77, 2.95],
        [2.18, 0.87, 3.04, 0.93, 0.81, 2.35],
    ]
)
# Kang et al.: Table 1 (AIC, one to five profiles).
KANG = (2 * np.array([12, 19, 26, 33, 40]) - np.array([16094.94, 15664.95, 15512.43, 15396.12, 15342.45])) / 2
GAINS = {"first": LERNER[1:] - LERNER[0], "second": KANG[1:] - KANG[0]}
SIZE = {"first": 218, "second": 514}
PARAMETERS = {"first": 12 + 13 * np.arange(5), "second": 12 + 7 * np.arange(5)}
TOP, LINK, MIN_VAR = 12, 0.3, 0.25
NONE = "without subtypes"


def moments(mu: float, sigma: float) -> tuple[float, float]:
    """Mean and SD of a normal variable after rounding to whole numbers and cutting off at 0 and 12."""
    steps = norm.cdf((np.arange(TOP) + 0.5 - mu) / sigma)
    p = np.diff(np.concatenate([[0], steps, [1]]))
    values = np.arange(TOP + 1)
    m = p @ values
    return m, np.sqrt(p @ (values - m) ** 2)


def before_cutting(mean: float, sd: float) -> tuple[float, float]:
    """The normal variable whose rounded and cut-off version comes closest to a printed mean and SD."""

    def off(v):
        m, s = moments(v[0], np.exp(v[1]))
        return (m - mean) ** 2 + (s - sd) ** 2

    v = minimize(off, [mean, np.log(sd)], method="Nelder-Mead", options={"xatol": 1e-6, "fatol": 1e-10, "maxiter": 4000}).x
    return v[0], np.exp(v[1])


ALL = np.array([before_cutting(m, s) for m, s in zip(MEAN, SD, strict=True)])
WITHIN = np.array([[before_cutting(m, s) for m, s in zip(ms, ss, strict=True)] for ms, ss in zip(PROFILE_MEAN, PROFILE_SD, strict=True)])


def rate(z: np.ndarray, mu: np.ndarray, sigma: np.ndarray) -> np.ndarray:
    return np.clip(np.rint(mu + sigma * z), 0, TOP)


def no_subtypes(n: int, w: float, c: float, rng) -> np.ndarray:
    """Six ratings: w is the correlation within a rater, c between raters, both before cutting off."""
    parent = rng.normal(size=n)
    teacher = (c / w) * parent + np.sqrt(1 - (c / w) ** 2) * rng.normal(size=n)
    z = np.sqrt(w) * np.stack([parent] * 3 + [teacher] * 3, axis=1) + np.sqrt(1 - w) * rng.normal(size=(n, 6))
    return rate(z, ALL[:, 0], ALL[:, 1])


def subtypes(n: int, r: float, _, rng) -> np.ndarray:
    """The four printed profiles; ratings by the same person correlate r within a profile."""
    group = rng.choice(4, n, p=SHARE)
    z = np.sqrt(r) * np.repeat(rng.normal(size=(n, 2)), 3, axis=1) + np.sqrt(1 - r) * rng.normal(size=(n, 6))
    return rate(z, WITHIN[group, :, 0], WITHIN[group, :, 1])


SEPARATE = "without subtypes, separate settings"  # each sample with the settings that fit its own table best
MODELS = {"without subtypes": no_subtypes, "with subtypes": subtypes, "with linked subtypes": subtypes, SEPARATE: no_subtypes}
FIXED = {"with subtypes": (0.0, 0.0), "with linked subtypes": (LINK, 0.0)}


def sort(x: np.ndarray, which: str, k: int, starts: int, seed: int) -> Mixture:
    """Variances free in the first study and equal in the second, as their numbers of parameters show."""
    return fit_mixture(x, k, equal_var=which == "second", n_starts=starts if k > 1 else 1, seed=seed, min_var=MIN_VAR)


def gains(job) -> np.ndarray:
    w, c, which, seed = job
    x = no_subtypes(SIZE[which], w, c, np.random.default_rng([seed, len(which)]))
    ll = [sort(x, which, k, 10, seed).loglik for k in range(1, 6)]
    return np.array(ll[1:]) - ll[0]


def differences(mean: np.ndarray, x: np.ndarray) -> np.ndarray:
    """For each profile, the parent's level minus the teacher's, both in standard deviations of the sample."""
    parent, teacher = x[:, :3].mean(axis=1), x[:, 3:].mean(axis=1)
    return (mean[:, :3].mean(axis=1) - parent.mean()) / parent.std() - (mean[:, 3:].mean(axis=1) - teacher.mean()) / teacher.std()


def published_pattern(d: np.ndarray, apart: float = 0.5) -> bool:
    """Two profiles on which the raters agree and two on which they disagree in opposite directions."""
    return int((d > apart).sum()) == 1 and int((d < -apart).sum()) == 1


def degree_settings() -> dict[str, dict[str, tuple[float, float]]]:
    """(w, c) for each sample: chosen from both fit tables, or from each sample's own."""
    table = pd.read_csv(TABLES / "published_kang_settings.csv")
    both, own = table.loc[table.distance.idxmin()], {}
    for which, target in GAINS.items():
        off = ((table[[f"{which} gain{k}" for k in range(2, 6)]].to_numpy() / target - 1) ** 2).sum(axis=1)
        own[which] = table.loc[off.argmin()]
    return {"without subtypes": {w: (both.w, both.c) for w in SIZE}, SEPARATE: {w: (own[w].w, own[w].c) for w in SIZE}}


def has_pattern(job) -> bool:
    kind, a, b, n, equal, r, seed = job
    x = MODELS[kind](n, a, b, np.random.default_rng([seed, r, n, int(equal), len(kind)]))
    m = fit_mixture(x, 4, equal_var=equal, n_starts=50, seed=seed + r, min_var=MIN_VAR)
    return published_pattern(differences(m.mean, x))


def pair(job) -> dict:
    kind, settings, r, seed = job
    rng, row = np.random.default_rng([seed, r, len(kind)]), {"model": kind, "pair": r}
    samples, models = {}, {}
    for which, n in SIZE.items():
        x = samples[which] = MODELS[kind](n, *settings[which], rng)
        fits = [sort(x, which, k, 50, seed + r) for k in range(1, 6)]
        m = models[which] = fits[3]
        d = np.sort(differences(m.mean, x))
        row |= {f"{which} d{i + 1}": v for i, v in enumerate(d)}
        lls = np.array([f.loglik for f in fits])
        row |= {f"{which} gain{k}": lls[k - 1] - lls[0] for k in range(2, 6)}
        bic = PARAMETERS[which] * np.log(n) - 2 * lls
        row |= {f"{which} bic": int(bic.argmin()) + 1, f"{which} entropy": m.entropy, f"{which} certainty": m.posterior.max(axis=1).mean()}
    row["ari"] = adjusted_rand_index(models["first"].assign(samples["second"]), models["second"].labels)
    return row


LEVELS = np.stack([(PROFILE_MEAN[:, c].mean(axis=1) - MEAN[c].mean()) for c in (slice(0, 3), slice(3, 6))], axis=1)  # points on the 0 to 12 scale


def skewed(n: int, w: float, c: float, skew: float, place: np.ndarray, rng) -> np.ndarray:
    """As ``no_subtypes``, with a skewed parent level and teacher level (standardized gamma variables)."""

    def level(z: np.ndarray) -> np.ndarray:
        if not skew:
            return z
        shape = 4 / skew**2
        return (gamma.ppf(norm.cdf(z), shape) - shape) / np.sqrt(shape)

    parent = rng.normal(size=n)
    teacher = (c / w) * parent + np.sqrt(1 - (c / w) ** 2) * rng.normal(size=n)
    z = np.sqrt(w) * np.stack([level(parent)] * 3 + [level(teacher)] * 3, axis=1) + np.sqrt(1 - w) * rng.normal(size=(n, 6))
    return rate(z, place[:, 0], place[:, 1])


def placed(w: float, c: float, skew: float) -> np.ndarray:
    """Means and SDs before cutting off that give skewed ratings the printed means and SDs."""
    place = ALL.copy()
    for _ in range(15):
        x = skewed(100_000, w, c, skew, place, np.random.default_rng(1))
        place[:, 1] *= SD / x.std(axis=0)
        place[:, 0] += MEAN - x.mean(axis=0)
    return place


def close_match(mean: np.ndarray, x: np.ndarray, apart: float = 0.5, target: np.ndarray = LEVELS) -> bool:
    """Whether the four profiles can be paired with the printed ones so that every level is within ``apart`` SDs."""
    rater = [x[:, :3].mean(axis=1), x[:, 3:].mean(axis=1)]
    found = np.stack([(mean[:, 3 * i : 3 * i + 3].mean(axis=1) - r.mean()) / r.std() for i, r in enumerate(rater)], axis=1)
    printed = target / np.array([r.std() for r in rater])
    return any((np.abs(found[list(order)] - printed) <= apart).all() for order in permutations(range(4)))


# Kang et al., Figure 1: profile means read off the marks of the figure, and the printed shares.
KANG_MEAN = np.array(
    [[4.65, 4.26, 4.18, 8.85, 7.50, 6.35], [7.77, 7.21, 7.30, 4.97, 2.54, 3.72], [4.69, 2.93, 3.99, 4.69, 2.26, 3.72], [8.44, 9.54, 7.57, 9.00, 9.66, 6.42]]
)
KANG_SHARE = np.array([0.265, 0.181, 0.342, 0.212])


def around(mean: np.ndarray, overall: np.ndarray) -> np.ndarray:
    """Parent and teacher level of each profile, in points above the average of all youth."""
    return np.stack([mean[:, c].mean(axis=1) - overall[c].mean() for c in (slice(0, 3), slice(3, 6))], axis=1)


KANG_LEVELS = around(KANG_MEAN, KANG_SHARE @ KANG_MEAN)


def figure_match(job) -> dict:
    """One sample like the second study's: are its four profiles at the levels of either study?"""
    kind, skew, settings, place, r, seed = job
    rng = np.random.default_rng([seed, r, int(10 * skew), len(kind), 77])
    x = skewed(SIZE["second"], *settings, skew, place, rng) if kind == NONE else subtypes(SIZE["second"], settings[0], 0.0, rng)
    mean = sort(x, "second", 4, 50, seed + r).mean
    sd = [x[:, :3].mean(axis=1).std(), x[:, 3:].mean(axis=1).std()]
    return {
        "model": kind,
        "skewness": skew,
        "levels of the second study": close_match(mean, x, target=KANG_LEVELS),
        "levels of the first study": close_match(mean, x),
        "parent sd": sd[0],
        "teacher sd": sd[1],
    }


def own_groups(n: int, sd: float, r: float, rng) -> np.ndarray:
    """The four profiles of Kang et al.; ``sd`` within a profile, ratings by the same person correlated r there."""
    group = rng.choice(4, n, p=KANG_SHARE / KANG_SHARE.sum())
    z = np.sqrt(r) * np.repeat(rng.normal(size=(n, 2)), 3, axis=1) + np.sqrt(1 - r) * rng.normal(size=(n, 6))
    place = np.array([[before_cutting(m, sd) for m in means] for means in KANG_MEAN]) if (sd not in OWN_PLACES) else OWN_PLACES[sd]
    OWN_PLACES[sd] = place
    return rate(z, place[group, :, 0], place[group, :, 1])


OWN_PLACES: dict[float, np.ndarray] = {}


def own_gains(job) -> np.ndarray:
    sd, r, seed = job
    x = own_groups(SIZE["second"], sd, r, np.random.default_rng([seed, 6]))
    ll = [sort(x, "second", k, 10, seed).loglik for k in range(1, 6)]
    return np.array(ll[1:]) - ll[0]


def one_of_second(job) -> dict:
    """One sample like the second study's, for every model with settings chosen from that study's fit table."""
    kind, skew, settings, place, r, seed = job
    rng, n = np.random.default_rng([seed, r, int(10 * skew), len(kind), 99]), SIZE["second"]
    x = skewed(n, *settings, skew, place, rng) if kind == NONE else own_groups(n, *settings, rng)
    fits = [sort(x, "second", k, 50, seed + r) for k in range(1, 6)]
    lls = np.array([f.loglik for f in fits])
    bic = PARAMETERS["second"] * np.log(n) - 2 * lls
    return {
        "model": kind,
        "skewness": skew,
        "pattern": published_pattern(differences(fits[3].mean, x)),
        "levels of the second study": close_match(fits[3].mean, x, target=KANG_LEVELS),
        "BIC at four": int(bic.argmin()) == 3,
        "BIC at five": int(bic.argmin()) == 4,
        **{f"gain{k}": lls[k - 1] - lls[0] for k in range(2, 6)},
    }


def tougher(job) -> dict:
    kind, skew, which, settings, place, r, seed = job
    rng, n = np.random.default_rng([seed, r, int(10 * skew), len(kind), len(which)]), SIZE[which]
    x = skewed(n, *settings, skew, place, rng) if kind == NONE else subtypes(n, settings[0], 0.0, rng)
    fits = [sort(x, which, k, 50, seed + r) for k in range(1, 6)]
    bic = PARAMETERS[which] * np.log(n) - 2 * np.array([f.loglik for f in fits])
    found = published_pattern(differences(fits[3].mean, x))
    return {
        "model": kind,
        "skewness": skew,
        "sample": which,
        "pattern": found,
        "pattern and BIC at four": found and int(bic.argmin()) == 3,
        "close match": close_match(fits[3].mean, x),
        "gain4": fits[3].loglik - fits[0].loglik,
    }


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=["choose", "pairs", "checks", "tougher", "figure", "own"], required=True)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    chosen_path = TABLES / "published_kang_settings.csv"
    target = np.concatenate(list(GAINS.values()))
    log(f"published gains over one profile: {np.round(target, 1)}")
    with ProcessPoolExecutor(args.workers) as pool:
        if args.part == "figure":
            own = degree_settings()[SEPARATE]["second"]
            cells = [(NONE, skew, own, placed(*own, skew)) for skew in (0.0, 0.5, 1.0)] + [(kind, 0.0, FIXED[kind], None) for kind in FIXED]
            jobs = [(*cell, r, args.seed) for cell in cells for r in range(100)]
            table = pd.DataFrame(list(pool.map(figure_match, jobs, chunksize=5)))
            out = table.groupby(["model", "skewness"], sort=False).agg(
                {"levels of the second study": "sum", "levels of the first study": "sum", "parent sd": "mean", "teacher sd": "mean"}
            )
            out.round(2).reset_index().to_csv(TABLES / "published_kang_figure.csv", index=False)
            log(out.to_string())
            sd = out[["parent sd", "teacher sd"]].mean().to_numpy()
            both, first = KANG_LEVELS / sd, LEVELS / sd
            off = min(np.abs(both[list(order)] - first).max() for order in permutations(range(4)))
            log(f"second study, parent minus teacher: {np.round(both[:, 0] - both[:, 1], 2)}; largest distance from the first study's levels {off:.2f} SD")
            return
        if args.part == "own":
            grid = [(sd, r) for sd in np.round(np.arange(1.5, 5.01, 0.25), 2) for r in np.round(np.arange(0, 0.61, 0.1), 1)]
            found = np.array(list(pool.map(own_gains, [(*g, args.seed + s) for g in grid for s in range(20)], chunksize=20)))
            table = pd.DataFrame(grid, columns=["sd", "r"]).assign(
                distance=((found.reshape(len(grid), 20, 4).mean(axis=1) / GAINS["second"] - 1) ** 2).sum(axis=1)
            )
            table = pd.concat([table, pd.DataFrame(found.reshape(len(grid), 20, 4).mean(axis=1), columns=[f"gain{k}" for k in range(2, 6)])], axis=1)
            table.sort_values("distance").round(3).to_csv(TABLES / "published_kang_own_settings.csv", index=False)
            log(table.sort_values("distance").head(6).to_string())
            simple, any_link = table[table.r == 0], table
            chosen = {f"{name} subtypes": tuple(t.loc[t.distance.idxmin(), ["sd", "r"]]) for name, t in (("simple", simple), ("linked", any_link))}
            free = degree_settings()[SEPARATE]["second"]
            cells = [(NONE, skew, free, placed(*free, skew)) for skew in (0.0, 0.5, 1.0)] + [(kind, 0.0, v, None) for kind, v in chosen.items()]
            table = pd.DataFrame(list(pool.map(one_of_second, [(*cell, r, args.seed) for cell in cells for r in range(100)], chunksize=5)))
            gains_ = [f"gain{k}" for k in range(2, 6)]
            groups = table.groupby(["model", "skewness"], sort=False)
            out = groups[["pattern", "levels of the second study", "BIC at four", "BIC at five"]].sum()
            for name, q in (("low", 0.05), ("median", 0.5), ("high", 0.95)):
                out = out.join(groups[gains_].quantile(q).add_suffix(f" {name}"))
            out.round(1).reset_index().to_csv(TABLES / "published_kang_own.csv", index=False)
            log(f"settings {chosen}, published gains {np.round(GAINS['second'], 1)}")
            log(out.round(1).T.to_string())
            return
        if args.part == "tougher":
            own, jobs = degree_settings()[SEPARATE], []
            for which in SIZE:
                cells = [(NONE, skew, own[which], placed(*own[which], skew)) for skew in (0.0, 0.5, 1.0)]
                cells += [(kind, 0.0, FIXED[kind], None) for kind in FIXED]
                jobs += [(kind, skew, which, setting, place, r, args.seed) for kind, skew, setting, place in cells for r in range(100)]
            table = pd.DataFrame(list(pool.map(tougher, jobs, chunksize=5)))
            out = table.groupby(["sample", "model", "skewness"], sort=False).agg(
                {"pattern": "sum", "pattern and BIC at four": "sum", "close match": "sum", "gain4": "median"}
            )
            out.round(1).reset_index().to_csv(TABLES / "published_kang_tougher.csv", index=False)
            log(out.to_string())
            return
        if args.part == "choose":
            grid = [(w, c) for w, c in product(np.round(np.arange(0.30, 0.91, 0.05), 2), np.round(np.arange(0, 0.61, 0.05), 2)) if c < w]
            jobs = [(w, c, which, args.seed + s) for w, c in grid for which in SIZE for s in range(20)]
            found = np.array(list(pool.map(gains, jobs, chunksize=20))).reshape(len(grid), 2, 20, 4).mean(axis=2).reshape(len(grid), 8)
            names = [f"{which} gain{k}" for which in SIZE for k in range(2, 6)]
            table = pd.DataFrame(grid, columns=["w", "c"]).assign(distance=((found / target - 1) ** 2).sum(axis=1))
            table = pd.concat([table, pd.DataFrame(found, columns=names)], axis=1).sort_values("distance").round(3)
            table.to_csv(chosen_path, index=False)
            log(table.head(8).to_string())
            return
        settings = degree_settings() | {kind: dict.fromkeys(SIZE, s) for kind, s in FIXED.items()}
        log(settings)
        if args.part == "checks":
            cases = {}
            for name, kind, (a, b) in (
                ("both tables", "without subtypes", settings["without subtypes"]["first"]),
                ("first table", "without subtypes", settings[SEPARATE]["first"]),
                ("second table", "without subtypes", settings[SEPARATE]["second"]),
                ("printed profiles", "with subtypes", FIXED["with subtypes"]),
                ("printed profiles", "with linked subtypes", FIXED["with linked subtypes"]),
            ):
                for n, equal in product(SIZE.values(), (False, True)):
                    cases[name, kind, n, "equal" if equal else "free"] = [(kind, a, b, n, equal, r, args.seed) for r in range(100)]
            rows = [(*case, sum(pool.map(has_pattern, jobs, chunksize=5))) for case, jobs in cases.items()]
            table = pd.DataFrame(rows, columns=["settings", "model", "n", "variances", "pattern"])
            table.to_csv(TABLES / "published_kang_checks.csv", index=False)
            log(table.to_string())
            return
        table = pd.DataFrame(pool.map(pair, [(kind, settings[kind], r, args.seed) for kind in MODELS for r in range(100)], chunksize=5))
    table.round(6).to_csv(TABLES / "published_kang_pairs.csv", index=False)
    for kind, g in table.groupby("model"):
        log(kind)
        for apart in (0.4, 0.5, 0.75):
            hit = {w: [published_pattern(d, apart) for d in g[[f"{w} d{i}" for i in range(1, 5)]].to_numpy()] for w in SIZE}
            log(f"  pattern at {apart}: first {sum(hit['first'])}, second {sum(hit['second'])}, both {int(np.logical_and(hit['first'], hit['second']).sum())}")
        log(f"  stricter check {(g.ari >= 0.65).sum()}, median {g.ari.median():.2f}")
        log(f"  lowest BIC, first: {g['first bic'].value_counts().sort_index().to_dict()}, second: {g['second bic'].value_counts().sort_index().to_dict()}")
        for which in SIZE:
            low, high = g[[f"{which} gain{k}" for k in range(2, 6)]].quantile([0.05, 0.95]).to_numpy()
            inside = ((GAINS[which] >= low) & (GAINS[which] <= high)).tolist()
            log(f"  {which}: gains {np.round(low)} to {np.round(high)}, published {np.round(GAINS[which])}, inside {inside}")


if __name__ == "__main__":
    main()

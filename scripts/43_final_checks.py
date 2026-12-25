"""Step 43. Checks asked for before submission, each on models or surveys that already exist.

The plan, with the reading of each result, is the entry of 2026-12-25 on the
last checks in docs/planned-procedure-plan.md.

    --part fits      every scale and hybrid model of Table 2 from the same number of random starts
    --part bunching  the bunching score on two scales in partly shared surveys, and in the real children
    --part fidelity  simple counts in partly shared surveys from all eight generating models
    --part refits    the four replication scores when children are resampled and every model is refitted
    --part groups    the groups by race and ethnicity, adjusted, and the fit comparison within race and insurance groups
    --part tables    gather the pieces into reports/tables

Pieces go to ``--results``/cells.
"""

from __future__ import annotations

import importlib

import numpy as np
import pandas as pd
from scipy import optimize

from _common import MAIN_YEARS, REPO, load_analysis, load_lca_fit, log, make_parser
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_density, fit_latent_trait
from nsch_subtypes.lca_fast import fit_lca_fast
from nsch_subtypes.mixture_spread import fit_latent_trait_mixture
from nsch_subtypes.scale_links import fit_scales
from nsch_subtypes.validate import adjusted_rand_index

planned = importlib.import_module("40_planned_procedure")
linked = importlib.import_module("39_linked_groups")
describe = importlib.import_module("24_describe_sample")
TABLES = REPO / "reports" / "tables"
RAW = REPO / "data" / "raw"
GROUPS = ["Fewer reported diagnoses", "Developmental and language", "Mental health and behavior", "Both kinds"]


def part_fits(X: np.ndarray, flags: list[str], model: str, starts: range, folder) -> None:
    """One row per random start. The hybrids start from the ordinary scale fit of the same seed."""
    rows, block = [], linked.columns("B", flags)
    for s in starts:
        if model.startswith("hybrid"):
            _, scales, clusters = model.split("_")
            fit = fit_latent_trait_mixture(X, fit_latent_trait(X, n_dims=int(scales), seed=s), n_components=int(clusters), seed=s)
            found = (fit.log_likelihood, fit.bic(), float(np.abs(fit.slopes).max()))
        elif model.startswith("linked"):
            fit = fit_scales(X, int(model.split("_")[1]), block=block, seed=s)
            found = (fit.log_likelihood, fit.bic(), float(np.abs(fit.slopes).max()))
        else:
            fit = fit_latent_trait(X, n_dims=int(model.split("_")[1]), seed=s)
            found = (fit.log_likelihood, fit.bic(), float(np.abs(fit.slopes).max()))
        rows.append(dict(zip(("model", "start", "log_likelihood", "bic", "largest_slope"), (model, s, *found), strict=True)))
        log(f"   {model} {s}: BIC {found[1]:,.1f}, largest slope {found[2]:.2f}")
        pd.DataFrame(rows).round(3).to_csv(folder / f"fits_{model}_from{starts.start:03d}.csv", index=False)


def part_bunching(X: np.ndarray, name: str, surveys: range, make, seed: int, folder) -> None:
    rows = []
    for r in surveys:  # -1 is the real children
        data = X if r < 0 else make(r)[0]
        score = fit_latent_density(fit_latent_trait(data, n_dims=2, seed=seed), data, n_points=41).improvement
        rows.append({"data": "real" if r < 0 else name, "replicate": r, "score": score})
        log(f"   {name} {r}: {score:.1f}")
        pd.DataFrame(rows).round(3).to_csv(folder / f"bunching_{name}_from{surveys.start:03d}.csv", index=False)


def simple_counts(data: np.ndarray, flags: list[str], real_pairs: np.ndarray) -> dict[str, float]:
    count = data.sum(axis=1)
    pairs = (data.T.astype(float) @ data / len(data))[np.triu_indices(len(flags), 1)]
    both = (data[:, flags.index("adhd")] == 1) & (data[:, flags.index("anxiety")] == 1) & (count == 2)
    return {
        "mean": count.mean(),
        "none": 100 * (count == 0).mean(),
        "patterns": len(np.unique(data, axis=0)),
        "adhd_anxiety": int(both.sum()),
        "pair_gap": np.abs(pairs - real_pairs).mean(),
    }


def part_fidelity(X: np.ndarray, flags: list[str], surveys: range, cell, cell_new, seed: int, folder) -> None:
    real_pairs = (X.T.astype(float) @ X / len(X))[np.triu_indices(len(flags), 1)]
    rows = [{"data": "real", "replicate": -1, **simple_counts(X, flags, real_pairs)}]
    for name in planned.MODELS:
        if name == "four_scales_linked":
            continue
        make = planned.surveys_from(name, "partly", folder, cell, cell_new, len(flags), seed)
        rows += [{"data": name, "replicate": r, **simple_counts(make(r)[0], flags, real_pairs)} for r in surveys]
        log(f"   {name} done")
    pd.DataFrame(rows).round(5).to_csv(folder / "fidelity.csv", index=False)


def refit_scores(X: np.ndarray, X_new: np.ndarray, table: pd.DataFrame, resamples: int, seed: int) -> list[dict[str, float]]:
    """Resample the children of each side of a test, refit both models, and compare how they sort the original children."""
    late = (table["year"] >= 2022).to_numpy()
    bands = {f"Ages {low} to {high}": table["age"].between(low, high).to_numpy() for low, high in ((6, 11), (12, 17))}
    rng = np.random.default_rng(seed + 43)

    def refit(rows: np.ndarray, starts: int = 10):
        return fit_lca_fast(rows[rng.integers(0, len(rows), len(rows))], 4, n_starts=starts, seed=seed)

    out = []
    for _ in range(resamples):
        early_fit, late_fit, pooled, new_fit = refit(X[~late]), refit(X[late]), refit(X), refit(X_new)
        scores = {
            "Years": adjusted_rand_index(planned.label(X[late], early_fit), planned.label(X[late], late_fit)),
            "2025": adjusted_rand_index(planned.label(X_new, pooled), planned.label(X_new, new_fit)),
        }
        for test, band in bands.items():
            scores[test] = adjusted_rand_index(planned.label(X[band], pooled), planned.label(X[band], refit(X[band])))
        out.append(scores)
    return out


def part_refits(X: np.ndarray, X_new: np.ndarray, table: pd.DataFrame, resamples: int, seed: int, folder) -> None:
    out = pd.DataFrame([{"resample": b, **s} for b, s in enumerate(refit_scores(X, X_new, table, resamples, seed))])
    out.round(4).to_csv(folder / "refits.csv", index=False)
    log(out.drop(columns="resample").quantile([0.025, 0.5, 0.975]).round(3).to_string())


def strata_of(table: pd.DataFrame) -> dict[str, pd.Series]:
    """Race and ethnicity, and type of insurance, of every child in the table."""
    extra = describe.read_characteristics(table, RAW)
    return {
        "race": pd.Series(describe.race_ethnicity(extra).to_numpy(), index=table.index),
        "insurance": pd.Series(extra["instype"].map(describe.INSURANCE).to_numpy(), index=table.index),
    }


def weighted_multinomial(D: np.ndarray, y: np.ndarray, w: np.ndarray, n_groups: int) -> tuple[np.ndarray, np.ndarray]:
    """Coefficients (first group is the reference) and the inverse of the weighted information."""
    n, p = D.shape
    Y = np.eye(n_groups)[y][:, 1:]

    def probabilities(b: np.ndarray) -> np.ndarray:
        eta = np.column_stack([np.zeros(n), D @ b.reshape(n_groups - 1, p).T])
        eta -= eta.max(axis=1, keepdims=True)
        e = np.exp(eta)
        return e / e.sum(axis=1, keepdims=True)

    def loss(b: np.ndarray):
        q = probabilities(b)
        value = -(w * np.log(np.clip(q[np.arange(n), y], 1e-300, None))).sum()
        return value, -(D.T @ (w[:, None] * (Y - q[:, 1:]))).T.ravel()

    fit = optimize.minimize(loss, np.zeros((n_groups - 1) * p), jac=True, method="BFGS", options={"maxiter": 2000, "gtol": 1e-4})
    q = probabilities(fit.x)[:, 1:]
    info = np.zeros((len(fit.x), len(fit.x)))
    for a in range(n_groups - 1):
        for c in range(n_groups - 1):
            v = w * q[:, a] * ((a == c) - q[:, c])
            info[a * p : (a + 1) * p, c * p : (c + 1) * p] = D.T @ (v[:, None] * D)
    return fit.x, np.linalg.inv(info)


def adjusted_shares(frame: pd.DataFrame, y: np.ndarray, by: str, others: list[str], n_groups: int = 4) -> pd.DataFrame:
    """Group shares in each level of ``by`` as if every level had the whole sample's other characteristics.

    Survey-weighted multinomial regression, averaged over the sample; intervals by linearization
    with strata of year by state by sampling stratum (one child per household).
    """
    keep = frame[[by, *others]].notna().all(axis=1).to_numpy()
    d, y = frame[keep].reset_index(drop=True), y[keep]
    w = d["weight"].to_numpy(float)
    w = w / w.mean()
    levels = sorted(d[by].unique())

    def design(level: str | None) -> np.ndarray:
        values = d[by] if level is None else pd.Series(level, index=d.index)
        columns = [np.ones(len(d))] + [(values == v).to_numpy(float) for v in levels[1:]]
        for other in others:
            columns += [(d[other] == v).to_numpy(float) for v in sorted(d[other].unique())[1:]]
        return np.column_stack(columns)

    D = design(None)
    b, bread = weighted_multinomial(D, y, w, n_groups)
    p = D.shape[1]

    def probabilities(M: np.ndarray, coefficients: np.ndarray) -> np.ndarray:
        eta = np.column_stack([np.zeros(len(M)), M @ coefficients.reshape(n_groups - 1, p).T])
        e = np.exp(eta - eta.max(axis=1, keepdims=True))
        return e / e.sum(axis=1, keepdims=True)

    residual = np.eye(n_groups)[y][:, 1:] - probabilities(D, b)[:, 1:]
    influence = (w[:, None, None] * residual[:, :, None] * D[:, None, :]).reshape(len(d), -1) @ bread
    strata = d.groupby(["year", "state", "stratum"]).ngroup().to_numpy()
    rows = []
    for level in levels:
        M = design(level)
        q = probabilities(M, b)
        for g in range(n_groups):
            share = np.average(q[:, g], weights=w)
            gradient = np.concatenate([(M * (w * q[:, g] * ((g == a + 1) - q[:, a + 1]))[:, None]).sum(axis=0) / w.sum() for a in range(n_groups - 1)])
            z = influence @ gradient + w * (q[:, g] - share) / w.sum()
            variance = sum(len(s) / (len(s) - 1) * ((s - s.mean()) ** 2).sum() for s in (z[strata == h] for h in np.unique(strata)) if len(s) > 1)
            half = 1.96 * np.sqrt(variance)
            rows.append(
                {"by": by, "adjusted_for": "+".join(others), "level": level, "group": GROUPS[g], "share": share, "low": share - half, "high": share + half}
                | {"n": int((d[by] == level).sum()), "n_model": len(d)}
            )
    return pd.DataFrame(rows)


def part_groups(X: np.ndarray, table: pd.DataFrame, flags: list[str], results, seed: int, folder) -> None:
    extra = describe.read_characteristics(table, RAW)
    frame = table.copy()
    frame["race"] = describe.race_ethnicity(extra).to_numpy()
    frame["insurance"] = extra["instype"].map(describe.INSURANCE).to_numpy()
    income = extra[[c for c in describe.IMPLICATES if extra[c].notna().any()]].mean(axis=1).to_numpy()
    frame["income"] = pd.cut(income, [0, 100, 200, 400, np.inf], right=False, labels=["a", "b", "c", "d"]).astype(object)
    frame["age_group"] = pd.cut(frame["age"], [5, 8, 11, 14, 17], labels=["6", "9", "12", "15"]).astype(str)
    four = load_lca_fit(results, 4, table, flags)
    group = describe.site_order(four.condition_rates, flags)[four.labels]
    basic = ["age_group", "sex", "year"]
    shares = [adjusted_shares(frame, group, "race", basic), adjusted_shares(frame, group, "race", [*basic, "insurance", "income"])]
    pd.concat(shares).round(4).to_csv(folder / "race_adjusted.csv", index=False)
    log(pd.concat(shares).query("level.str.startswith('Black') or level.str.startswith('White')").round(3).to_string())
    rows = []
    for column, levels in (
        ("race", ["White, non-Hispanic", "Hispanic", "Black, non-Hispanic"]),
        ("insurance", ["Private only", "Public only"]),
    ):
        for level in levels:
            data = X[(frame[column] == level).to_numpy()]
            for k in range(2, 9):
                rows.append({"by": column, "level": level, "n": len(data), "model": f"{k} classes", "bic": fit_lca_fast(data, k, n_starts=20, seed=seed).bic()})
            for d in (2, 3):
                fits = [fit_latent_trait(data, n_dims=d, seed=seed + s) for s in range(3)]
                best = min(fits, key=lambda f: f.bic())
                rows.append(
                    {"by": column, "level": level, "n": len(data), "model": f"{d} scales", "bic": best.bic(), "at_limit": np.abs(best.slopes).max() > 9.99}
                )
            log(f"   {level}: " + ", ".join(f"{r['model']} {r['bic']:,.0f}" for r in rows if r["level"] == level))
            pd.DataFrame(rows).round(2).to_csv(folder / "fits_by_group.csv", index=False)


def part_tables(folder) -> None:
    def pieces(pattern: str) -> pd.DataFrame:
        return pd.concat([pd.read_csv(f) for f in sorted(folder.glob(pattern))], ignore_index=True)

    out = {
        "final_fits": pieces("fits_*_from*.csv").drop_duplicates(["model", "start"]),
        "planned_bunching": pieces("bunching_*.csv").drop_duplicates(["data", "replicate"]),
        "planned_fidelity": pieces("fidelity.csv"),
        "replication_refits": pieces("refits.csv"),
        "race_adjusted": pieces("race_adjusted.csv"),
        "fits_by_group": pieces("fits_by_group.csv"),
    }
    for name, frame in out.items():
        frame.to_csv(TABLES / f"{name}.csv", index=False)
        log(f"   {name}: {len(frame)} rows")


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("fits", "bunching", "fidelity", "refits", "groups", "tables"), required=True)
    parser.add_argument("--model", default="", help="scales_2..4, linked_3, linked_4, hybrid_<scales>_<clusters>; for bunching, a generating model of step 40")
    parser.add_argument("--surveys", type=int, nargs=2, default=(0, 20), help="surveys, or random starts with --part fits; -1 is the real children")
    parser.add_argument("--resamples", type=int, default=200)
    args = parser.parse_args()
    folder = args.results / "cells"
    if args.part == "tables":
        part_tables(folder)
        return
    table, flags = load_analysis(MAIN_YEARS)
    table = table.reset_index(drop=True)
    new, _ = load_analysis([2025])
    X, X_new = to_flag_matrix(table, flags), to_flag_matrix(new, flags)
    cell, cell_new = planned.cells_of(table), planned.cells_of(new)
    span = range(*args.surveys)
    if args.part == "fits":
        part_fits(X, flags, args.model, span, folder)
    elif args.part == "bunching":
        part_bunching(X, args.model, span, planned.surveys_from(args.model, "partly", folder, cell, cell_new, len(flags), args.seed), args.seed, folder)
    elif args.part == "fidelity":
        part_fidelity(X, flags, span, cell, cell_new, args.seed, folder)
    elif args.part == "refits":
        part_refits(X, X_new, table, args.resamples, args.seed, folder)
    else:
        part_groups(X, table, flags, args.results, args.seed, folder)


if __name__ == "__main__":
    main()

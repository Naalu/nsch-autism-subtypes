"""Step 44. Checks asked for by a later reading of the paper.

The plan, with the reading of each result, is the last entry of
docs/planned-procedure-plan.md. Two more generating models are made here and
then run through step 40's parts by this script, because they are not fitted
the way the others are:

    free_scales  three scales whose spread in each cell of children is the free-shape spread, smoothed until surveys bunch as the children do
    four_close   four classes pulled toward the overall rates until surveys bunch as the children do

    --part make      build and save the two models
    --part designs, rule, planned, bunching, gaps    as in steps 40 and 43
    --part choice    the number of groups BIC chooses in parts of the sample and in resamples
    --part heldout   five-fold held-out log-likelihood per child, partly shared models
    --part later     the same for one model of all children, fitted to earlier years and scored on later ones
    --part joint     how often all four tests pass together when simulated surveys are resampled and refitted
    --part strata    four groups fitted within race and insurance groups against the groups of all children
    --part merged    the four tests at four groups with the overlapping developmental items merged
    --part small     groups fitted to small random samples, to read the result of --part strata
    --part same      share of children who keep their group in each of the four tests
    --part built     how well four ordinary groups recover the classes built into simulated surveys
    --part profiles  diagnosis rates in the four groups found in surveys simulated without subtypes, beside those of the real children
    --part fidelity  simple counts in surveys from the two models
    --part exact     log-likelihood of the scale and hybrid fits of step 43 with a fine integration, for --model and its random starts --surveys
    --part export    the answer patterns for the check in other software
    --part tables    gather the pieces into reports/tables
"""

from __future__ import annotations

import dataclasses
import importlib
import itertools
import json
import pickle

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.special import logsumexp
from scipy.stats import norm, qmc

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes import linked_lca, scale_links
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import LatentTraitResult, fit_latent_density, fit_latent_trait
from nsch_subtypes.lca_fast import fit_lca_fast
from nsch_subtypes.mixture_spread import fit_latent_trait_mixture
from nsch_subtypes.scale_links import ScaleModel
from nsch_subtypes.validate import adjusted_rand_index

planned = importlib.import_module("40_planned_procedure")
last = importlib.import_module("43_final_checks")
linked = importlib.import_module("39_linked_groups")
TABLES = REPO / "reports" / "tables"
planned.MODELS |= {"free_scales": ("scales", 3, False), "four_close": ("classes", 4, False)}
WIDTHS = (0.2, 0.3, 0.4, 0.5, 0.6, 0.75, 0.9)
CLOSENESS = (0.95, 0.9, 0.85, 0.8, 0.75, 0.7, 0.65, 0.6)
HELD_OUT = ("four_groups", "six_groups", "eight_groups", "linked_groups", "three_scales", "four_scales", "three_scales_linked")


def on_unit_axes(model: ScaleModel) -> ScaleModel:
    """The same model with every scale at mean 0 and standard deviation 1."""
    return dataclasses.replace(
        model,
        slopes=model.slopes * model.spread,
        intercepts=model.intercepts + model.slopes @ model.mean,
        mean=np.zeros(model.n_dims),
        spread=np.ones(model.n_dims),
    )


def free_spread(model: ScaleModel, Xc: np.ndarray) -> tuple[ScaleModel, np.ndarray, np.ndarray]:
    """The model on unit axes with the grid and weights of the children's free-shape spread."""
    unit = on_unit_axes(model)
    trait = LatentTraitResult(
        n_dims=unit.n_dims, slopes=unit.slopes, intercepts=unit.intercepts, scores=np.zeros((0, unit.n_dims)), log_likelihood=0.0, n_iter=0, converged=True
    )
    density = fit_latent_density(trait, Xc, n_points=13)
    return unit, density.nodes, density.weights


def smoothed(unit: ScaleModel, nodes: np.ndarray, weights: np.ndarray, width: float) -> ScaleModel:
    """Draw a grid point, then add normal noise of ``width``; points are drawn in toward their mean so the variance stays as estimated."""
    weights = weights / weights.sum()
    center = weights @ nodes
    variance = weights @ (nodes - center) ** 2
    shrink = np.sqrt(np.clip(1 - width**2 / variance, 0, None))
    keep = weights > 1e-6
    means = (center + (nodes[keep] - center) * shrink) / width  # simulate_scales multiplies by the spread
    return dataclasses.replace(unit, spread=np.full(unit.n_dims, width), shares=weights[keep], means=means)


def closer(model, share: float):
    """Class rates moved to ``share`` of their distance from the overall rates."""
    sizes = np.asarray(model.class_sizes) / np.sum(model.class_sizes)
    rates = 1 / (1 + np.exp(-model.main))
    overall = sizes @ rates
    moved = np.clip(overall + share * (rates - overall), 1e-6, 1 - 1e-6)
    return dataclasses.replace(model, main=np.log(moved / (1 - moved)))


def bunching(data: np.ndarray, seed: int) -> float:
    return fit_latent_density(fit_latent_trait(data, n_dims=2, seed=seed), data, n_points=41).improvement


def part_make(X: np.ndarray, cell: np.ndarray, seed: int, folder) -> None:
    real = bunching(X, seed)
    scales = pickle.loads((folder / "three_scales.pkl").read_bytes())["partly"]
    classes = pickle.loads((folder / "four_groups.pkl").read_bytes())["partly"]
    free = {c: free_spread(scales[c], X[cell == c]) for c in range(4)}
    makers = {
        "free_scales": (WIDTHS, lambda w: {c: smoothed(*free[c], w) for c in range(4)}),
        "four_close": (CLOSENESS, lambda s: {c: closer(classes[c], s) for c in range(4)}),
    }
    rows = []
    for name, (values, build) in makers.items():
        medians = {}
        for v in values:
            models = build(v)
            scores = [bunching(planned.draw(models, cell, X.shape[1], seed + 91_000 + 13 * r), seed) for r in range(10)]
            medians[v] = float(np.median(scores))
            rows.append({"model": name, "setting": v, "median": medians[v], "low": min(scores), "high": max(scores)})
            log(f"   {name} at {v:g}: bunching {medians[v]:.1f} ({min(scores):.1f} to {max(scores):.1f}); real {real:.1f}")
        best = min(medians, key=lambda v: abs(medians[v] - real))
        (folder / f"{name}.pkl").write_bytes(pickle.dumps({"partly": build(best), "setting": best}))
        log(f"   {name}: {best:g}")
        pd.DataFrame(rows).round(3).to_csv(folder / "matched_settings.csv", index=False)


def best_k(X: np.ndarray, seed: int, most: int = 10) -> dict[str, float]:
    bic = {k: fit_lca_fast(X, k, n_starts=10, seed=seed).bic() for k in range(1, most + 1)}
    return {"k": min(bic, key=bic.get), **{f"bic{k}": v for k, v in bic.items()}}


def part_fidelity(X: np.ndarray, flags: list[str], cell, cell_new, seed: int, folder) -> None:
    """Step 43's simple counts for the two models made here."""
    real_pairs = (X.T.astype(float) @ X / len(X))[np.triu_indices(len(flags), 1)]
    rows = []
    for name in ("free_scales", "four_close"):
        make = planned.surveys_from(name, "partly", folder, cell, cell_new, len(flags), seed)
        rows += [{"data": name, "replicate": r, **last.simple_counts(make(r)[0], flags, real_pairs)} for r in range(20)]
    pd.DataFrame(rows).round(5).to_csv(folder / "fidelity_matched.csv", index=False)


def part_choice(X, X_new, table, resamples: int, seed: int, folder) -> None:
    late, young = (table["year"] >= 2022).to_numpy(), (table["age"] <= 11).to_numpy()
    parts = {"All, 2016 to 2024": X, "2016 to 2021": X[~late], "2022 to 2024": X[late], "2025": X_new, "Ages 6 to 11": X[young], "Ages 12 to 17": X[~young]}
    rows = [{"part": name, "resample": -1, "n": len(rows), **best_k(rows, seed)} for name, rows in parts.items()]
    for r in rows:
        log(f"   {r['part']}: {r['k']}")
    rng = np.random.default_rng(seed + 44)
    for b in range(resamples):
        rows.append({"part": "resample", "resample": b, "n": len(X), **best_k(X[rng.integers(0, len(X), len(X))], seed)})
        pd.DataFrame(rows).round(2).to_csv(folder / "choice.csv", index=False)
    log(pd.DataFrame(rows).query("resample >= 0").k.value_counts().to_string())


def part_heldout(X: np.ndarray, cell: np.ndarray, flags: list[str], name: str, seed: int, folder) -> None:
    """The folds of step 40's cross-validation, at the pull it chose, keeping each child's log-likelihood."""
    block = linked.columns("B", flags)
    module, score, _ = planned.tools(name)
    score = exact_by_child if planned.MODELS[name][0] == "scales" else score
    pull = pickle.loads((folder / f"{name}.pkl").read_bytes())["pull"]
    fold, rng = np.empty(len(X), dtype=int), np.random.default_rng(seed + 40)
    for c in range(4):
        where = np.flatnonzero(cell == c)
        fold[rng.permutation(where)] = np.arange(len(where)) % planned.FOLDS
    out = np.empty(len(X))
    for f in range(planned.FOLDS):
        everyone = planned.fit_everyone(X[fold != f], name, block, seed)
        for c in range(4):
            here = (fold == f) & (cell == c)
            out[here] = score(X[here], module.fit_toward(X[(fold != f) & (cell == c)], everyone, pull))
        log(f"   {name}, fold {f}: {out[fold == f].sum():.1f}")
    np.save(folder / f"heldout_{name}.npy", out)


def part_later(X: np.ndarray, X_new: np.ndarray, table: pd.DataFrame, flags: list[str], name: str, seed: int, folder) -> None:
    """One model for all children, fitted to earlier years and scored on later ones: 2016 to 2021 on 2022 to 2024, and 2016 to 2024 on 2025."""
    block, late = linked.columns("B", flags), (table["year"] >= 2022).to_numpy()
    score = exact_by_child if planned.MODELS[name][0] == "scales" else planned.tools(name)[1]
    for split, train, test in (("late", X[~late], X[late]), ("new", X, X_new)):
        value = score(test, planned.fit_everyone(train, name, block, seed))
        np.save(folder / f"later_{split}_{name}.npy", value)
        log(f"   {name}, {split}: {value.sum():.1f}")


def part_joint(table: pd.DataFrame, name: str, surveys: range, resamples: int, make, seed: int, folder) -> None:
    rows = []
    for r in surveys:
        data, new = make(r)
        scores = last.refit_scores(data, new, table, resamples, seed + 97 * r)
        rows += [{"data": name, "survey": r, "resample": b, **s} for b, s in enumerate(scores)]
        pd.DataFrame(rows).round(4).to_csv(folder / f"joint_{name}_from{surveys.start:03d}.csv", index=False)
    wide = pd.DataFrame(rows)[["Years", "2025", "Ages 6 to 11", "Ages 12 to 17"]]
    log(f"   {name}: all four pass in {100 * (wide >= 0.65).all(axis=1).mean():.0f}% of {len(wide)} refits")


def part_strata(X: np.ndarray, table: pd.DataFrame, seed: int, folder) -> None:
    everyone = fit_lca_fast(X, 4, n_starts=20, seed=seed)
    levels = last.strata_of(table)
    rows = []
    for column, values in levels.items():
        for level in pd.unique(values.dropna()):
            here = (values == level).to_numpy()
            if here.sum() < 600:
                continue
            own = fit_lca_fast(X[here], 4, n_starts=20, seed=seed)
            rows.append({"by": column, "level": level, "n": int(here.sum()), "ari": adjusted_rand_index(planned.label(X[here], everyone), own.labels)})
            log(f"   {level} ({here.sum():,d}): {rows[-1]['ari']:.2f}")
    pd.DataFrame(rows).round(4).to_csv(folder / "strata.csv", index=False)


def exact_log_likelihood(X: np.ndarray, model: ScaleModel, draws: int = 2**16, seed: int = 0) -> float:
    """The marginal log-likelihood of all children, finely integrated."""
    return float(exact_by_child(X, model, draws, seed).sum())


def exact_by_child(X: np.ndarray, model: ScaleModel, draws: int = 2**16, seed: int = 0) -> np.ndarray:
    """Each child's marginal log-likelihood by quasi-random integration over positions, instead of the fit's coarse grid."""
    rows, inverse = np.unique(X, axis=0, return_inverse=True)
    rows = rows.astype(float)
    shares = np.ones(1) if model.shares is None else model.shares / model.shares.sum()
    means = np.zeros((1, model.n_dims)) if model.shares is None else model.means
    base = norm.ppf(np.clip(qmc.Sobol(model.n_dims, seed=seed).random(draws), 1e-12, 1 - 1e-12))
    free = [j for j in range(rows.shape[1]) if j not in model.block]
    first, second = np.triu_indices(len(model.block), 1)
    cells = np.array(list(itertools.product((0.0, 1.0), repeat=len(model.block)))) if model.block else None
    total = np.full(len(rows), -np.inf)
    for share, mean in zip(shares, means, strict=True):
        for z in np.array_split((base + mean) * model.spread + model.mean, max(1, draws // 4096)):
            eta = z @ model.slopes.T + model.intercepts
            value = rows @ eta.T - np.logaddexp(0, eta[:, free]).sum(axis=1)
            if model.block:
                own = rows[:, model.block]
                value += ((own[:, first] * own[:, second]) @ model.links)[:, None]
                every = eta[:, model.block] @ cells.T + (cells[:, first] * cells[:, second]) @ model.links
                value -= logsumexp(every, axis=1)
            total = np.logaddexp(total, logsumexp(value, axis=1) + np.log(share / draws))
    return total[inverse.ravel()]


def part_exact(X: np.ndarray, flags: list[str], name: str, starts: range, folder) -> None:
    """Refit a model of step 43 from the given random starts and integrate each fit finely, twice, to show the integration error."""
    rows = []
    for s in starts:
        kind, size, *more = name.split("_")
        if kind == "hybrid":
            fit = scale_links.from_mixture(fit_latent_trait_mixture(X, fit_latent_trait(X, n_dims=int(size), seed=s), n_components=int(more[0]), seed=s))
        else:
            fit = scale_links.fit_scales(X, int(size), block=linked.columns("B", flags) if kind == "linked" else None, seed=s)
        values = [exact_log_likelihood(X, fit, seed=k) for k in range(2)]
        rows.append({"model": name, "start": s, "coarse": fit.log_likelihood, "exact": values[0], "again": values[1]})
        log(f"   {name} {s}: {fit.log_likelihood:.1f} on the fit's grid, {values[0]:.1f} and {values[1]:.1f} integrated finely")
        pd.DataFrame(rows).round(2).to_csv(folder / f"exact_{name}_from{starts.start:03d}.csv", index=False)


def part_merged(X, X_new, table, flags, names, surveys: range, cell, cell_new, seed: int, folder, stem: str) -> None:
    """The four tests at four groups with the four overlapping developmental items merged into one (one file per run)."""
    block = linked.columns("A", flags)

    def merge(data: np.ndarray) -> np.ndarray:
        return np.column_stack([np.delete(data, block, axis=1), data[:, block].max(axis=1)])

    rows = [{"data": "real", "replicate": -1, **planned.tests(merge(X), merge(X_new), table, 4, seed, 20)}]
    log(f"   real: {rows[0]}")
    for name in names:
        make = planned.surveys_from(name, "partly", folder, cell, cell_new, len(flags), seed)
        for r in surveys:
            rows.append({"data": name, "replicate": r, **planned.tests(*(merge(z) for z in make(r)), table, 4, seed, 20)})
        pd.DataFrame(rows).round(4).to_csv(folder / f"{stem}.csv", index=False)
        log(f"   {name} done")


def part_same(X, X_new, table, seed: int, folder) -> None:
    """In each of the four tests at four groups, the share of children whose two groups correspond (best one-to-one match)."""
    late, pooled = (table["year"] >= 2022).to_numpy(), fit_lca_fast(X, 4, n_starts=20, seed=seed)

    def fit(rows: np.ndarray):
        return fit_lca_fast(rows, 4, n_starts=20, seed=seed)

    pairs = {"Years": (planned.label(X[late], fit(X[~late])), fit(X[late]).labels), "2025": (planned.label(X_new, pooled), fit(X_new).labels)}
    for low, high in ((6, 11), (12, 17)):
        band = table["age"].between(low, high).to_numpy()
        pairs[f"Ages {low} to {high}"] = (planned.label(X[band], pooled), fit(X[band]).labels)
    rows = []
    for test, (one, two) in pairs.items():
        counts = np.zeros((4, 4))
        np.add.at(counts, (one, two), 1)
        row, col = linear_sum_assignment(-counts)
        rows.append({"test": test, "ari": adjusted_rand_index(one, two), "same_group": counts[row, col].sum() / len(one)})
    pd.DataFrame(rows).round(4).to_csv(folder / "same_group.csv", index=False)


def part_built(cell, surveys: range, n_flags: int, seed: int, folder) -> None:
    """Agreement of four ordinary groups with the four classes that a simulated survey was built from."""

    def with_class(fit, n: int, seed: int) -> np.ndarray:  # simulate_linked draws the class of every child first
        drawn = linked_lca.simulate_linked(fit, n, seed)
        labels = np.random.default_rng(seed).choice(fit.n_classes, size=n, p=fit.class_sizes / fit.class_sizes.sum())
        return np.column_stack([drawn, labels]).astype(np.uint8)

    rows = []
    for name in ("four_groups", "linked_groups"):
        models = pickle.loads((folder / f"{name}.pkl").read_bytes())["partly"]
        for r in surveys:
            made = importlib.import_module("15_replication_calibration").simulate_each_cell(with_class, models, cell, n_flags + 1, seed + 41_000 + 13 * r)
            found = fit_lca_fast(made[:, :-1], 4, n_starts=20, seed=seed).labels
            rows.append({"data": name, "replicate": r, "ari": adjusted_rand_index(made[:, -1].astype(int), found)})
    frame = pd.DataFrame(rows).round(4)
    frame.to_csv(folder / "built_in.csv", index=False)
    log(frame.groupby("data").ari.describe().round(2).to_string())


def part_profiles(X: np.ndarray, cell, surveys: range, flags: list[str], seed: int, folder) -> None:
    """Diagnosis rates in four ordinary groups: the real children's, and those of simulated surveys, matched to them."""

    def tidy(fit, order, name: str, r: int) -> pd.DataFrame:
        frame = pd.DataFrame(fit.condition_rates[order], columns=flags)
        return frame.assign(data=name, replicate=r, group=range(4), size=(fit.class_sizes / fit.class_sizes.sum())[order])

    real = fit_lca_fast(X, 4, n_starts=20, seed=seed)
    order = [int(np.argmin(((real.condition_rates - rates) ** 2).sum(axis=1))) for rates in site_profiles(flags)]
    target, rows = real.condition_rates[order], [tidy(real, order, "real", -1)]
    for name in ("three_scales", "four_scales", "four_groups", "linked_groups"):
        models = pickle.loads((folder / f"{name}.pkl").read_bytes())["partly"]
        for r in surveys:
            found = fit_lca_fast(planned.draw(models, cell, len(flags), seed + 41_000 + 13 * r), 4, n_starts=20, seed=seed)
            cost = ((target[:, None, :] - found.condition_rates[None, :, :]) ** 2).sum(axis=2)
            rows.append(tidy(found, linear_sum_assignment(cost)[1], name, r))
        log(f"   {name}: {len(surveys)} surveys")
    pd.concat(rows, ignore_index=True).round(4).to_csv(folder / "group_profiles.csv", index=False)


def site_profiles(flags: list[str]) -> np.ndarray:
    """The four groups' rates in the order of the paper's figure."""
    model = json.loads((REPO / "site" / "static" / "data" / "model.json").read_text())
    where = [c["flag"] for c in model["conditions"]]
    return np.array([[c["rates"][where.index(f)] for f in flags] for c in model["classes"]])


def part_small(X: np.ndarray, table: pd.DataFrame, draws: int, seed: int, folder) -> None:
    """Groups fitted to random samples of White children as small as the sample of Black children, against the groups of all children."""
    everyone, race = fit_lca_fast(X, 4, n_starts=20, seed=seed), last.strata_of(table)["race"]
    white, size = np.flatnonzero(race == "White, non-Hispanic"), int((race == "Black, non-Hispanic").sum())
    rng, rows = np.random.default_rng(seed + 45), []
    for b in range(draws):
        here = rng.choice(white, size, replace=False)
        own = fit_lca_fast(X[here], 4, n_starts=20, seed=seed)
        rows.append({"draw": b, "n": size, "ari": adjusted_rand_index(planned.label(X[here], everyone), own.labels)})
    pd.DataFrame(rows).round(4).to_csv(folder / "small_samples.csv", index=False)
    log(pd.DataFrame(rows).ari.describe().round(2).to_string())


def gather(folder, stem: str) -> pd.DataFrame:
    return pd.concat([pd.read_csv(p) for p in sorted(folder.glob(f"{stem}_from*.csv"))], ignore_index=True)


def part_tables(folder) -> None:
    counts = pd.concat([pd.read_csv(folder / "fidelity.csv"), pd.read_csv(folder / "fidelity_matched.csv")])
    counts.to_csv(TABLES / "planned_fidelity.csv", index=False)
    single = {
        "matched_settings": "matched_settings",
        "group_profiles": "group_profiles",
        "choice": "bic_choice",
        "strata": "replication_strata",
        "small_samples": "small_samples",
        "same_group": "same_group",
        "built_in": "built_in",
    }
    for source, target in single.items():
        pd.read_csv(folder / f"{source}.csv").to_csv(TABLES / f"{target}.csv", index=False)
    pd.concat([gather(folder, f"joint_{m}") for m in planned.MODELS if list(folder.glob(f"joint_{m}_from*.csv"))]).to_csv(
        TABLES / "joint_refits.csv", index=False
    )
    merged = pd.concat([pd.read_csv(p) for p in sorted(folder.glob("merged_tests*.csv"))])  # one file per run, each with the real children
    merged.drop_duplicates(["data", "replicate"]).to_csv(TABLES / "merged_tests.csv", index=False)
    rows = []
    for split, stem in (("partly shared, five folds", "heldout"), ("2022 to 2024", "later_late"), ("2025", "later_new")):
        values = {name: np.load(folder / f"{stem}_{name}.npy") for name in HELD_OUT if (folder / f"{stem}_{name}.npy").exists()}
        for name, own in values.items():
            row = {"scored on": split, "model": name, "n": len(own), "heldout": own.sum()}
            for other in ("three_scales", "four_scales"):
                d = own - values[other]
                row |= {f"minus_{other}": d.sum(), f"se_{other}": d.std(ddof=1) * np.sqrt(len(d))}
            rows.append(row)
    pd.DataFrame(rows).round(2).to_csv(TABLES / "heldout_exact.csv", index=False)
    log(pd.DataFrame(rows).round(1).to_string())
    exact = pd.concat([pd.read_csv(p) for p in sorted(folder.glob("exact_*_from*.csv"))], ignore_index=True)
    exact.to_csv(TABLES / "exact_fits.csv", index=False)


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parts = (
        "make",
        "designs",
        "rule",
        "planned",
        "bunching",
        "gaps",
        "choice",
        "heldout",
        "later",
        "joint",
        "strata",
        "merged",
        "small",
        "same",
        "built",
        "profiles",
        "fidelity",
        "exact",
        "export",
        "tables",
    )
    parser.add_argument("--part", choices=parts, required=True)
    parser.add_argument("--model", default=None, help="a generating model of step 40, free_scales or four_close; for --part exact, a name of step 43's fits")
    parser.add_argument("--surveys", type=int, nargs=2, default=(0, 50))
    parser.add_argument("--resamples", type=int, default=100)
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
    span, seed = range(*args.surveys), args.seed
    if args.part == "make":
        part_make(X, cell, seed, folder)
    elif args.part == "choice":
        part_choice(X, X_new, table, args.resamples, seed, folder)
    elif args.part == "strata":
        part_strata(X, table, seed, folder)
    elif args.part == "merged":
        names = (args.model,) if args.model else ("four_groups", "four_close", "three_scales", "free_scales")
        stem = f"merged_tests_{args.model}" if args.model else "merged_tests"
        part_merged(X, X_new, table, flags, names, span, cell, cell_new, seed, folder, stem)
    elif args.part == "same":
        part_same(X, X_new, table, seed, folder)
    elif args.part == "built":
        part_built(cell, span, len(flags), seed, folder)
    elif args.part == "profiles":
        part_profiles(X, cell, span, flags, seed, folder)
    elif args.part == "small":
        part_small(X, table, args.resamples, seed, folder)
    elif args.part == "fidelity":
        part_fidelity(X, flags, cell, cell_new, seed, folder)
    elif args.part == "heldout":
        part_heldout(X, cell, flags, args.model, seed, folder)
    elif args.part == "later":
        part_later(X, X_new, table, flags, args.model, seed, folder)
    elif args.part == "exact":
        part_exact(X, flags, args.model, span, folder)
    elif args.part == "export":
        pd.DataFrame(X, columns=flags).to_csv(folder / "answers.csv", index=False)
    else:
        make = planned.surveys_from(args.model, "partly", folder, cell, cell_new, len(flags), seed)
        if args.part == "designs":
            planned.part_designs(table, args.model, "partly", folder, span, make, seed)
        elif args.part == "rule":
            planned.part_rule(args.model, "partly", folder, span, make, seed)
        elif args.part == "planned":
            planned.part_planned(X, X_new, table, args.model, "partly", folder, span, 50, make, seed)
        elif args.part == "gaps":
            planned.part_gaps(X, args.model, folder, span, make, seed)
        elif args.part == "bunching":
            last.part_bunching(X, args.model, span, make, seed, folder)
        else:
            part_joint(table, args.model, span, args.resamples, make, seed, folder)


if __name__ == "__main__":
    main()

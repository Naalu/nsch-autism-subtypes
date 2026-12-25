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
    --part joint     how often all four tests pass together when simulated surveys are resampled and refitted
    --part strata    four groups fitted within race and insurance groups against the groups of all children
    --part export    the answer patterns for the check in other software
    --part tables    gather the pieces into reports/tables
"""

from __future__ import annotations

import dataclasses
import importlib
import pickle

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import LatentTraitResult, fit_latent_density, fit_latent_trait
from nsch_subtypes.lca_fast import fit_lca_fast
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


def gather(folder, stem: str) -> pd.DataFrame:
    return pd.concat([pd.read_csv(p) for p in sorted(folder.glob(f"{stem}_from*.csv"))], ignore_index=True)


def part_tables(folder) -> None:
    single = {"matched_settings": "matched_settings", "choice": "bic_choice", "strata": "replication_strata"}
    for source, target in single.items():
        pd.read_csv(folder / f"{source}.csv").to_csv(TABLES / f"{target}.csv", index=False)
    pd.concat([gather(folder, f"joint_{m}") for m in planned.MODELS if list(folder.glob(f"joint_{m}_from*.csv"))]).to_csv(
        TABLES / "joint_refits.csv", index=False
    )
    base = np.load(folder / "heldout_four_scales.npy")
    rows = []
    for name in HELD_OUT:
        own = np.load(folder / f"heldout_{name}.npy")
        d = own - base
        rows.append({"model": name, "heldout": own.sum(), "minus_four_scales": d.sum(), "se": d.std(ddof=1) * np.sqrt(len(d))})
        three = own - np.load(folder / "heldout_three_scales.npy")
        rows[-1] |= {"minus_three_scales": three.sum(), "se_three": three.std(ddof=1) * np.sqrt(len(d))}
    pd.DataFrame(rows).round(2).to_csv(TABLES / "heldout_partly.csv", index=False)
    log(pd.DataFrame(rows).round(1).to_string())


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parts = ("make", "designs", "rule", "planned", "bunching", "gaps", "choice", "heldout", "joint", "strata", "export", "tables")
    parser.add_argument("--part", choices=parts, required=True)
    parser.add_argument("--model", choices=list(planned.MODELS), default=None)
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
    elif args.part == "heldout":
        part_heldout(X, cell, flags, args.model, seed, folder)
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

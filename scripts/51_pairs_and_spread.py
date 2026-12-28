"""Step 51. Dimensions with extra pairs of diagnoses and an uneven spread, the two additions together.

The plan is the entry "after five new readers" in docs/planned-procedure-plan.md.

    free_linked3, free_linked4    three and four dimensions

``--part make`` fits both in each cell of children and saves them in ``--results``/cells: the spread is
freed on an even grid, the items are refitted under it, the two steps alternate, and the spread is
smoothed until surveys bunch as the children do. ``--part run --model NAME`` and ``--part checks --model NAME``
do what step 48 does; the checks also take the other models of the paper, to extend their counts.
``--part predict --model NAME`` scores left-out children as step 44 does (parts heldout and later).
``--part collect`` writes reports/tables/pairs_and_spread{,_checks,_settings}.csv and longer_checks.csv.
"""

from __future__ import annotations

import dataclasses
import importlib
import pickle

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes import scale_links
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import MAX_INTERCEPT, MAX_SLOPE, _even_grid
from nsch_subtypes.linked_lca import LIMIT
from nsch_subtypes.scale_links import ScaleModel

planned = importlib.import_module("40_planned_procedure")
matched = importlib.import_module("44_matched_models")
more = importlib.import_module("45_more_surveys")
two = importlib.import_module("48_two_more_models")
TABLES = REPO / "reports" / "tables"
SOURCES = {"free_linked3": "three_scales_linked", "free_linked4": "four_scales_linked"}
LONGER = ("linked_groups", "hybrid")
WIDTHS = (0.1, *matched.WIDTHS)
POINTS, LIMIT_GRID, ROUNDS = 13, 4.0, 5


def on_grid(rows: np.ndarray, model: ScaleModel, nodes: np.ndarray) -> np.ndarray:
    """log P(row | position), one column for each grid point."""
    pairs = scale_links._pairs(rows, model.block)
    items = (model.slopes, model.intercepts, model.links, model.block)
    one = [scale_links._value_and_gradient(rows, None, pairs, *items, node[None], np.ones(1), gradient=False)[0] for node in nodes]
    return np.stack(one, axis=1)


def free_weights(lik: np.ndarray, counts: np.ndarray, weights: np.ndarray, max_iter: int = 3000, tol: float = 1e-8) -> np.ndarray:
    """The share of children at each grid point, by the EM steps of ``fit_latent_density``."""
    scaled, previous = np.exp(lik - lik.max(axis=1, keepdims=True)), -np.inf
    for _ in range(max_iter):
        mix = scaled @ weights
        current = float(counts @ np.log(mix))
        if current - previous < tol * abs(current):
            break
        previous = current
        weights = weights * ((counts / mix) @ scaled) / counts.sum()
    return weights


def refit_items(rows, counts, model: ScaleModel, nodes, weights, pull: float) -> ScaleModel:
    """Slopes, intercepts and pair terms under a given spread, pulled toward those of ``model``."""
    j, d = model.slopes.shape
    pairs, goal = scale_links._pairs(rows, model.block), np.concatenate([model.slopes.ravel(), model.intercepts, model.links])

    def objective(theta):
        slopes, intercepts, links = theta[: j * d].reshape(j, d), theta[j * d : j * d + j], theta[j * d + j :]
        value, by_eta, by_link = scale_links._value_and_gradient(rows, counts, pairs, slopes, intercepts, links, model.block, nodes, weights)
        grad = np.concatenate([(by_eta.T @ nodes).ravel(), by_eta.sum(axis=0), by_link])
        return -(counts @ value - 0.5 * pull * ((theta - goal) ** 2).sum()), -(grad - pull * (theta - goal))

    bounds = [(-MAX_SLOPE, MAX_SLOPE)] * (j * d) + [(-MAX_INTERCEPT, MAX_INTERCEPT)] * j + [(-LIMIT, LIMIT)] * len(model.links)
    theta = minimize(objective, goal, jac=True, method="L-BFGS-B", bounds=bounds, options={"maxiter": 1000, "ftol": 1e-10, "gtol": 1e-2}).x
    return dataclasses.replace(model, slopes=theta[: j * d].reshape(j, d), intercepts=theta[j * d : j * d + j], links=theta[j * d + j :])


def fit_cell(X: np.ndarray, start: ScaleModel, pull: float) -> tuple[ScaleModel, np.ndarray, np.ndarray, list[float]]:
    """Alternate the spread and the items; the log-likelihood after every round is returned with the fit."""
    rows, counts, _ = scale_links.patterns(X)
    model = matched.on_unit_axes(start)
    nodes = _even_grid(model.n_dims, POINTS, LIMIT_GRID)
    weights = np.exp(-0.5 * (nodes**2).sum(axis=1))
    weights /= weights.sum()
    values = []
    for _ in range(ROUNDS):
        weights = free_weights(on_grid(rows, model, nodes), counts, np.maximum(weights, 1e-12))
        keep = weights > 1e-7
        model = refit_items(rows, counts, model, nodes[keep], weights[keep] / weights[keep].sum(), pull)
        lik = on_grid(rows, model, nodes[keep])
        top = lik.max(axis=1)
        values.append(float(counts @ (top + np.log(np.exp(lik - top[:, None]) @ (weights[keep] / weights[keep].sum())))))
    return model, nodes, weights, values


def part_make(X: np.ndarray, cell: np.ndarray, seed: int, folder) -> None:
    real, rows = matched.bunching(X, seed), []
    for name, source in SOURCES.items():
        saved = pickle.loads((folder / f"{source}.pkl").read_bytes())
        fits = {c: fit_cell(X[cell == c], saved["partly"][c], saved["pull"]) for c in range(4)}
        for c, (_, _, weights, values) in fits.items():
            log(f"   {name}, cell {c}: {saved['partly'][c].log_likelihood:.1f} before, then {np.round(values, 1)}; {(weights > 1e-3).sum()} points above 0.1%")
        medians = {}
        for width in WIDTHS:
            models = {c: matched.smoothed(*fits[c][:3], width) for c in range(4)}
            scores = [matched.bunching(planned.draw(models, cell, X.shape[1], seed + 91_000 + 13 * r), seed) for r in range(10)]
            medians[width] = float(np.median(scores))
            rows.append({"model": name, "setting": width, "median": medians[width], "low": min(scores), "high": max(scores), "real": real})
            log(f"   {name}, width {width:g}: bunching {medians[width]:.1f} ({min(scores):.1f} to {max(scores):.1f}); real {real:.1f}")
        width = min(medians, key=lambda w: abs(medians[w] - real))
        models = {c: matched.smoothed(*fits[c][:3], width) for c in range(4)}
        (folder / f"{name}.pkl").write_bytes(pickle.dumps({"partly": models, "setting": width}))
        pd.DataFrame(rows).round(3).to_csv(folder / "pairs_and_spread_settings.csv", index=False)


def by_child(X: np.ndarray, fit: tuple, width: float, seed: int, draws: int = 60_000) -> np.ndarray:
    """Each child's log-likelihood under a smoothed spread, averaged over positions drawn from it."""
    model = matched.smoothed(*fit, width)
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((draws, model.n_dims)) + model.means[rng.choice(len(model.shares), size=draws, p=model.shares / model.shares.sum())]
    z *= model.spread
    rows, _, inverse = scale_links.patterns(X)
    pairs, total = scale_links._pairs(rows, model.block), np.full(len(rows), -np.inf)
    for part in np.array_split(z, draws // 2000):
        value = scale_links._value_and_gradient(
            rows, None, pairs, model.slopes, model.intercepts, model.links, model.block, part, np.full(len(part), 1 / draws), gradient=False
        )[0]
        total = np.logaddexp(total, value)
    return total[inverse]


def part_predict(X, X_new, table, name: str, block: list[int], seed: int, folder) -> None:
    source = {"free_scales": "three_scales", **SOURCES}[name]
    refit = name in SOURCES
    pull = pickle.loads((folder / f"{source}.pkl").read_bytes())["pull"]
    width = pickle.loads((folder / f"{name}.pkl").read_bytes())["setting"]
    cell, late = planned.cells_of(table), (table["year"] >= 2022).to_numpy()

    def fit(rows: np.ndarray, start: ScaleModel) -> tuple:
        return fit_cell(rows, start, pull)[:3] if refit else matched.free_spread(start, rows)

    def compare(own: np.ndarray, stem: str, rows: list, scored: str) -> None:
        for other in ("linked_groups", "three_scales", "three_scales_linked", "four_scales"):
            path = folder / f"{stem}_{other}.npy"
            if path.exists():
                d = own - np.load(path)
                rows.append({"model": name, "scored on": scored, "against": other, "difference": d.sum(), "se": d.std(ddof=1) * np.sqrt(len(d))})
                log(f"   {name}, {scored}: {rows[-1]['difference']:+.0f} (SE {rows[-1]['se']:.0f}) against {other}")
        pd.DataFrame(rows).round(2).to_csv(folder / f"pairspredict_{name}.csv", index=False)

    rows: list = []
    for split, train, test, scored in (("late", X[~late], X[late], "2022 to 2024"), ("new", X, X_new, "2025")):
        everyone = planned.fit_everyone(train, source, block, seed)
        own = by_child(test, fit(train, everyone), width, seed)
        np.save(folder / f"later_{split}_{name}.npy", own)
        compare(own, f"later_{split}", rows, scored)
    fold, rng = np.empty(len(X), dtype=int), np.random.default_rng(seed + 40)
    for c in range(4):
        where = np.flatnonzero(cell == c)
        fold[rng.permutation(where)] = np.arange(len(where)) % planned.FOLDS
    out = np.empty(len(X))
    module = planned.tools(source)[0]
    for f in range(planned.FOLDS):
        everyone = planned.fit_everyone(X[fold != f], source, block, seed)
        for c in range(4):
            here, train = (fold == f) & (cell == c), X[(fold != f) & (cell == c)]
            out[here] = by_child(X[here], fit(train, module.fit_toward(train, everyone, pull)), width, seed)
        log(f"   {name}, fold {f}: {out[fold == f].sum():.1f}")
    np.save(folder / f"heldout_{name}.npy", out)
    compare(out, "heldout", rows, "partly shared, five folds")


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("make", "run", "checks", "predict", "collect"), required=True)
    parser.add_argument("--model", choices=(*SOURCES, *LONGER, "free_scales"))
    parser.add_argument("--surveys", type=int, nargs=2, default=(0, 100), help="first survey and one past the last")
    args = parser.parse_args()
    folder = args.results / "cells"
    if args.part == "collect":
        for stem, names, target in (
            ("pairs", SOURCES, "pairs_and_spread"),
            ("pairschecks", SOURCES, "pairs_and_spread_checks"),
            ("pairschecks", LONGER, "longer_checks"),
        ):
            parts = {m: pd.concat([pd.read_csv(p) for p in sorted(folder.glob(f"{stem}_{m}_from*.csv"))]) for m in names}
            joined = pd.concat(parts, names=["data"]).reset_index(level=0).drop_duplicates(["data", "replicate"]).query("replicate < 100")
            joined.sort_values(["data", "replicate"]).to_csv(TABLES / f"{target}.csv", index=False)
            log(joined.groupby("data").size().to_string())
        predicted = pd.concat([pd.read_csv(p) for p in sorted(folder.glob("pairspredict_*.csv"))])
        predicted.to_csv(TABLES / "pairs_and_spread_prediction.csv", index=False)
        pd.read_csv(folder / "pairs_and_spread_settings.csv").to_csv(TABLES / "pairs_and_spread_settings.csv", index=False)
        return
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis([2025])
    X, cell = to_flag_matrix(table, flags), planned.cells_of(table)
    if args.part == "make":
        return part_make(X, cell, args.seed, folder)
    if args.part == "predict":
        block = importlib.import_module("39_linked_groups").columns("B", flags)
        return part_predict(X, to_flag_matrix(new, flags), table.reset_index(drop=True), args.model, block, args.seed, folder)
    make = planned.surveys_from(args.model, "partly", folder, cell, planned.cells_of(new), len(flags), args.seed)
    checks = args.part == "checks"
    path = folder / f"{'pairschecks' if checks else 'pairs'}_{args.model}_from{args.surveys[0]:03d}.csv"
    rows = pd.read_csv(path).to_dict("records") if path.exists() else []
    done = {int(row["replicate"]) for row in rows}
    for r in range(*args.surveys):
        if r in done:
            continue
        rows.append((two.one_check if checks else two.short_survey if r < 50 else more.one_survey)(*make(r), table, r, args.seed))
        pd.DataFrame(rows).to_csv(path, index=False)
        log(f"   {args.model} {r}: " + ", ".join(f"{k} {v:g}" for k, v in rows[-1].items() if k in ("rule_k", "bic_k", "gap", "bunching")))


if __name__ == "__main__":
    main()

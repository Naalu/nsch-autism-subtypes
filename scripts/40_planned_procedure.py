"""Step 40. The planned procedure under known truth, and models that may differ between ages and years.

The plan, with the reading of each result, is docs/planned-procedure-plan.md.

    --part cells      cross-validate shared, partly shared and separate models, and save the partly shared and shared ones
    --part fits       BIC and held-out scores of the scale models with linked diagnoses
    --part planned    year tests at eight groups, and BIC's choice of K followed by the four tests
    --part rule       the stability rule's choice of K on simulated surveys
    --part second     the planned second method and k-means on partly shared surveys
    --part gaps       BIC of three scales on partly shared surveys
    --part designs    the four tests at four groups under shared and partly shared generating models
    --part stability  starts and resamples of the linked groups, on the real children and on simulated surveys

``--model`` picks the model (or generating model) and ``--surveys`` a range,
so that a part can run in pieces. Fitted models go to ``--results``/cells and
tables to reports/tables.
"""

from __future__ import annotations

import importlib
import pickle

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, load_analysis, log, make_parser
from nsch_subtypes import class_cells, linked_lca, scale_links
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.hierarchical import cluster_hierarchical
from nsch_subtypes.latent_trait import fit_latent_trait
from nsch_subtypes.lca_fast import fit_lca_fast
from nsch_subtypes.mixture_spread import fit_latent_trait_mixture
from nsch_subtypes.validate import adjusted_rand_index, bootstrap_stability

linked = importlib.import_module("39_linked_groups")
FOLDS = 5
JACCARD_STABLE = 0.75
PRIORS = (10, 30, 100, 300, 1000)
PENALTIES = (0.3, 1, 3, 10, 30)
SEPARATE = 0
# name: (kind, groups or scales, linked diagnoses)
MODELS = {
    "four_groups": ("classes", 4, False),
    "six_groups": ("classes", 6, False),
    "eight_groups": ("classes", 8, False),
    "linked_groups": ("classes", 4, True),
    "three_scales": ("scales", 3, False),
    "four_scales": ("scales", 4, False),
    "three_scales_linked": ("scales", 3, True),
    "four_scales_linked": ("scales", 4, True),
    "hybrid": ("scales", 4, False),  # four scales whose spread is two normal clusters
}


def cells_of(table: pd.DataFrame) -> np.ndarray:
    """0 to 3: age band (6 to 11, 12 to 17), plus 2 for 2022 onwards."""
    return importlib.import_module("15_replication_calibration").strata(table, "age-year")


def fit_everyone(X: np.ndarray, name: str, block: list[int], seed: int):
    kind, size, has_links = MODELS[name]
    use = block if has_links else []
    if kind == "classes":
        return class_cells.fit_all(X, size, use, seed=seed)
    return scale_links.fit_scales(X, size, block=use or None, seed=seed)


def tools(name: str):
    """(module, function scoring children, grid of pulls) for a model's kind."""
    if MODELS[name][0] == "classes":
        return class_cells, linked_lca.log_likelihood, PRIORS
    return scale_links, scale_links.log_likelihood, PENALTIES


def cross_validate(X: np.ndarray, cell: np.ndarray, name: str, block: list[int], seed: int) -> pd.DataFrame:
    """Held-out log-likelihood of every way to share parameters between the four cells, by fold."""
    module, score, pulls = tools(name)
    fold = np.empty(len(X), dtype=int)
    rng = np.random.default_rng(seed + 40)
    for c in range(4):
        where = np.flatnonzero(cell == c)
        fold[rng.permutation(where)] = np.arange(len(where)) % FOLDS
    rows = []
    for f in range(FOLDS):
        train, test = fold != f, fold == f
        everyone = fit_everyone(X[train], name, block, seed)
        rows.append({"fold": f, "sharing": "shared", "pull": np.inf, "heldout": score(X[test], everyone).sum()})
        parts = [X[train & (cell == c)] for c in range(4)]
        held = [X[test & (cell == c)] for c in range(4)]
        options = {("shared items", np.nan): module.fit_shared_items(parts, everyone)}
        for pull in (*pulls, SEPARATE):
            options["separate" if pull == SEPARATE else "partly shared", pull] = [module.fit_toward(p, everyone, pull) for p in parts]
        for (sharing, pull), models in options.items():
            rows.append({"fold": f, "sharing": sharing, "pull": pull, "heldout": sum(score(h, m).sum() for h, m in zip(held, models, strict=True))})
        log(
            f"   {name}, fold {f}: "
            + ", ".join(f"{r['sharing']} {r['pull']:g} {r['heldout'] - rows[-len(options) - 1]['heldout']:+.1f}" for r in rows[-len(options) :])
        )
    out = pd.DataFrame(rows)
    out.insert(0, "model", name)
    return out


def part_cells(X: np.ndarray, cell: np.ndarray, name: str, block: list[int], seed: int, folder) -> None:
    module, _, _ = tools(name)
    table = cross_validate(X, cell, name, block, seed)
    table.round(3).to_csv(folder / f"cv_{name}.csv", index=False)
    totals = table.groupby(["sharing", "pull"], dropna=False).heldout.sum()
    pull = float(totals["partly shared"].idxmax())
    everyone = fit_everyone(X, name, block, seed)
    partly = {c: module.fit_toward(X[cell == c], everyone, pull) for c in range(4)}
    (folder / f"{name}.pkl").write_bytes(pickle.dumps({"shared": dict.fromkeys(range(4), everyone), "partly": partly, "pull": pull}))
    log(f"   {name}: pull {pull:g}; BIC of the shared model {everyone.bic():,.1f}")
    log(totals.sub(totals["shared"].iloc[0]).round(1).to_string())


def draw(models: dict, cell: np.ndarray, n_flags: int, seed: int) -> np.ndarray:
    step15 = importlib.import_module("15_replication_calibration")
    simulate = scale_links.simulate_scales if isinstance(models[0], scale_links.ScaleModel) else linked_lca.simulate_linked
    return step15.simulate_each_cell(simulate, models, cell, n_flags, seed)


def label(X: np.ndarray, fit) -> np.ndarray:
    return linked_lca.class_scores(X, class_cells.from_lca(fit)).argmax(axis=1)


def tests(X: np.ndarray, X_new: np.ndarray, table: pd.DataFrame, k: int, seed: int, n_starts: int, pooled=None, only_years: bool = False) -> dict[str, float]:
    """The paper's four replication tests with ordinary groups at any K."""

    def fit(rows: np.ndarray):
        return fit_lca_fast(rows, k, n_starts=n_starts, seed=seed)

    if k == 1:
        return {}
    late = (table["year"] >= 2022).to_numpy()
    pooled = pooled if pooled is not None else fit(X)
    out = {
        "Years": adjusted_rand_index(label(X[late], fit(X[~late])), fit(X[late]).labels),
        "2025": adjusted_rand_index(label(X_new, pooled), fit(X_new).labels),
    }
    if not only_years:
        for low, high in ((6, 11), (12, 17)):
            band = table["age"].between(low, high).to_numpy()
            out[f"Ages {low} to {high}"] = adjusted_rand_index(label(X[band], pooled), fit(X[band]).labels)
    return out


def surveys_from(name: str, design: str, folder, cell, cell_new, n_flags: int, seed: int):
    saved = pickle.loads((folder / f"{name}.pkl").read_bytes())
    if design == "separate":  # each cell's own model, started from the model of all children
        table, flags = load_analysis(MAIN_YEARS)
        X, where, everyone = to_flag_matrix(table, flags), cells_of(table), saved["shared"][0]
        models = {c: tools(name)[0].fit_toward(X[where == c], everyone, SEPARATE) for c in range(4)}
    else:
        models = saved[design]
    return lambda r: (draw(models, cell, n_flags, seed + 41_000 + 13 * r), draw(models, cell_new, n_flags, seed + 47_000 + 13 * r))


def part_planned(X, X_new, table, name, design, folder, surveys, choose, make, seed) -> None:
    """Year tests at eight groups on every survey; on those below ``choose``, BIC's K and the tests at that K."""
    rows, chosen = [], []
    for r in surveys:  # -1 is the real children
        data, new = (X, X_new) if r < 0 else make(r)
        eight = fit_lca_fast(data, 8, n_starts=10, seed=seed)
        found = {(8, "eight"): tests(data, new, table, 8, seed, 10, eight, only_years=r >= choose)}
        if r < choose:
            fits = {k: eight if k == 8 else fit_lca_fast(data, k, n_starts=10, seed=seed) for k in range(1, 13)}
            bic = {k: f.bic() for k, f in fits.items()}
            best = min(bic, key=bic.get)
            chosen.append({"data": "real" if r < 0 else name, "replicate": r, "k": best, **{f"bic{k}": v for k, v in bic.items()}})
            found[best, "chosen by BIC"] = found[8, "eight"] if best == 8 else tests(data, new, table, best, seed, 10, fits[best])
            own = MODELS[name][1] if MODELS[name][0] == "classes" and not MODELS[name][2] and r >= 0 else None
            if own and own != 8:
                found[own, "generating"] = found[best, "chosen by BIC"] if own == best else tests(data, new, table, own, seed, 10, fits[own])
        for (k, why), scores in found.items():
            rows += [{"data": "real" if r < 0 else name, "replicate": r, "k": k, "why": why, "test": t, "ari": a} for t, a in scores.items()]
        years = found[8, "eight"]
        log(f"   {name} {r}: at eight, years {years['Years']:.2f}, 2025 {years['2025']:.2f}" + (f"; BIC chose {chosen[-1]['k']}" if r < choose else ""))
        tag = f"{name}{'' if design == 'partly' else '_' + design}_from{surveys.start:03d}"
        pd.DataFrame(rows).round(4).to_csv(folder / f"planned_{tag}.csv", index=False)
        if chosen:
            pd.DataFrame(chosen).round(2).to_csv(folder / f"planned_k_{tag}.csv", index=False)


def part_designs(table, name, design, folder, surveys, make, seed) -> None:
    rows = []
    for r in surveys:
        scores = tests(*make(r), table, 4, seed, 20)
        rows += [{"data": name, "design": design, "replicate": r, "test": t, "ari": a} for t, a in scores.items()]
        pd.DataFrame(rows).round(4).to_csv(folder / f"designs_{name}_{design}_from{surveys.start:03d}.csv", index=False)
    wide = pd.DataFrame(rows).pivot(index="replicate", columns="test", values="ari")
    log(f"   {name}, {design}: {int((wide >= 0.65).all(axis=1).sum())} of {len(wide)} pass all four")


def rule_gives_four(X: np.ndarray, seed: int) -> tuple[bool, dict[int, float]]:
    """Whether the stability rule of step 15 (``select_k``: 20 starts, 50 resamples of 5 starts, stop after two unstable K) ends at four.

    It does when four groups are stable, five and six are not, and two or three groups were stable on the way.
    The values of K are tried in the order that settles this soonest.
    """
    least = {}

    def stable(k: int) -> bool:
        reference = fit_lca_fast(X, k, n_starts=20, seed=seed)
        least[k] = float(
            bootstrap_stability(X, reference.labels, lambda Z, c: fit_lca_fast(Z, c, n_starts=5, seed=seed).labels, k, n_boot=50, seed=seed + 1).mean.min()
        )
        return least[k] >= JACCARD_STABLE

    return stable(4) and not stable(5) and not stable(6) and (stable(3) or stable(2)), least


def part_rule(name, design, folder, surveys, make, seed) -> None:
    """The rule that chose four groups for the real children, on the surveys whose four groups passed the four tests."""
    done = pd.read_csv(folder / f"designs_{name}_{design}_from000.csv").pivot(index="replicate", columns="test", values="ari")
    passed = (done >= 0.65).all(axis=1)
    rows = []
    for r in surveys:
        four, least = rule_gives_four(make(r)[0], seed + r) if passed[r] else (False, {})
        rows.append({"data": name, "design": design, "replicate": r, "passed": bool(passed[r]), "four": four, **{f"least{k}": v for k, v in least.items()}})
        log(f"   {name}, {design} {r}: passed {bool(passed[r])}, four {four}")
        pd.DataFrame(rows).round(4).to_csv(folder / f"rule_{name}_{design}_from{surveys.start:03d}.csv", index=False)


def part_second(X, name, folder, surveys, make, seed) -> None:
    """The planned second method (average linkage on Jaccard distances) and k-means against the four latent class groups."""
    from sklearn.cluster import KMeans

    rows = []
    for r in surveys:  # -1 is the real children
        data = X if r < 0 else make(r)[0]
        groups = fit_lca_fast(data, 4, n_starts=20, seed=seed).labels
        patterns, inverse, counts = np.unique(data, axis=0, return_inverse=True, return_counts=True)
        labels = np.asarray(cluster_hierarchical(patterns, 4, weights=counts).labels)[inverse.ravel()]
        means = KMeans(4, n_init=200, random_state=seed).fit_predict(data.astype(float))
        rows.append(
            {
                "data": "real" if r < 0 else name,
                "replicate": r,
                "hierarchical": adjusted_rand_index(groups, labels),
                "largest": np.bincount(labels).max() / len(labels),
                "kmeans": adjusted_rand_index(groups, means),
            }
        )
        log(f"   {name} {r}: hierarchical {rows[-1]['hierarchical']:.2f} (largest {rows[-1]['largest']:.2f}), k-means {rows[-1]['kmeans']:.2f}")
        pd.DataFrame(rows).round(4).to_csv(folder / f"second_{name}_from{surveys.start:03d}.csv", index=False)


def part_gaps(X, name, folder, surveys, make, seed) -> None:
    """BIC of three scales on partly shared surveys; the class fits of the same surveys are in planned_k."""
    rows = []
    for r in surveys:  # -1 is the real children
        data = X if r < 0 else make(r)[0]
        bic = fit_latent_trait(data, n_dims=3, seed=seed).bic()
        rows.append({"data": "real" if r < 0 else name, "replicate": r, "scales3": bic})
        log(f"   {name} {r}: three scales {bic:,.1f}")
        pd.DataFrame(rows).round(2).to_csv(folder / f"gaps_{name}_from{surveys.start:03d}.csv", index=False)


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("cells", "planned", "designs", "rule", "gaps", "second"), required=True)
    parser.add_argument("--model", choices=list(MODELS), required=True)
    parser.add_argument("--design", choices=("shared", "partly", "separate"), default="partly")
    parser.add_argument("--surveys", type=int, nargs=2, default=(0, 50), help="first survey and one past the last; -1 is the real children")
    parser.add_argument("--choose", type=int, default=50, help="with --part planned, surveys below this number also get BIC's choice of K")
    args = parser.parse_args()
    folder = args.results / "cells"
    folder.mkdir(parents=True, exist_ok=True)
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis([2025])
    X, X_new = to_flag_matrix(table, flags), to_flag_matrix(new, flags)
    cell, cell_new = cells_of(table), cells_of(new)
    if args.part == "cells" and args.model == "hybrid":
        # The clusters are fitted once; the pull is the one cross-validation chose for four scales.
        trait = fit_latent_trait(X, n_dims=4, seed=args.seed)
        everyone = scale_links.from_mixture(fit_latent_trait_mixture(X, trait, n_components=2, seed=args.seed))
        pull = pickle.loads((folder / "four_scales.pkl").read_bytes())["pull"]
        partly = {c: scale_links.fit_toward(X[cell == c], everyone, pull) for c in range(4)}
        (folder / "hybrid.pkl").write_bytes(pickle.dumps({"shared": dict.fromkeys(range(4), everyone), "partly": partly, "pull": pull}))
        log(f"   hybrid: log-likelihood {everyone.log_likelihood:.1f}, clusters {np.round(everyone.shares, 3)}")
        return
    if args.part == "cells":
        part_cells(X, cell, args.model, linked.columns("B", flags), args.seed, folder)
        return
    make = surveys_from(args.model, args.design, folder, cell, cell_new, len(flags), args.seed)
    if args.part == "planned":
        part_planned(X, X_new, table, args.model, args.design, folder, range(*args.surveys), args.choose, make, args.seed)
    elif args.part == "rule":
        part_rule(args.model, args.design, folder, range(*args.surveys), make, args.seed)
    elif args.part == "second":
        part_second(X, args.model, folder, range(*args.surveys), make, args.seed)
    elif args.part == "gaps":
        part_gaps(X, args.model, folder, range(*args.surveys), make, args.seed)
    else:
        part_designs(table, args.model, args.design, folder, range(*args.surveys), make, args.seed)


if __name__ == "__main__":
    main()

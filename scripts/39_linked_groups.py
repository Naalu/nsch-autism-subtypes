"""Step 39. Do groups fit as well as scales once diagnoses may be linked inside a group?

The plan is ``docs/linked-groups-plan.md``, written before this ran. The
ordinary latent class model treats diagnoses as independent inside a group, so
"scales fit better than groups" could mean only that this assumption fails.
Here K = 1 to 10 groups are fitted with a block of linked items:

- Links A: the four overlapping developmental items
- Links B: those plus anxiety, depression, ADHD and behavior problems

and compared, by BIC and on children the models have not seen, with the
ordinary groups and the scale models.

Outputs::

    reports/tables/linked_fits.csv      one row per block and K
    reports/tables/linked_heldout.csv   held-out log-likelihood against the scale models
    <results>/linked_<block>_k<K>.npz   the fits

Usage::

    uv run python scripts/39_linked_groups.py --results results
"""

from __future__ import annotations

import dataclasses
import importlib
import time

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait, latent_trait_log_likelihood, simulate_latent_trait
from nsch_subtypes.lca_fast import fit_lca_fast
from nsch_subtypes.linked_lca import LinkedLCAResult, class_scores, fit_linked_lca, log_likelihood, simulate_linked
from nsch_subtypes.mixture_spread import fit_latent_trait_mixture, simulate_mixture_spread
from nsch_subtypes.validate import adjusted_rand_index, class_model_log_likelihood

TABLES = REPO / "reports" / "tables"
DEVELOPMENTAL = ["dev_delay", "speech", "learning", "intellectual"]
BLOCKS = {"A": DEVELOPMENTAL, "B": [*DEVELOPMENTAL, "anxiety", "depression", "adhd", "behavior"]}


def columns(block: str, flags: list[str]) -> list[int]:
    return [flags.index(name) for name in BLOCKS[block]]


def save_fit(path, fit: LinkedLCAResult) -> None:
    np.savez_compressed(path, class_sizes=fit.class_sizes, main=fit.main, links=fit.links, block=fit.block, log_likelihood=fit.log_likelihood)


def tables(flags: list[str], results) -> None:
    """Collect the fits, the best model's profiles and the calibration surveys into reports/tables."""
    fits = pd.concat([pd.read_csv(results / f"linked_fits_{block}.csv") for block in BLOCKS])
    fits.to_csv(TABLES / "linked_fits.csv", index=False)
    best = fits.loc[fits["bic"].idxmin()] if fits["bic"].index.is_unique else fits.sort_values("bic").iloc[0]
    z = np.load(results / f"linked_{best['block']}_k{int(best['groups'])}.npz")
    model = LinkedLCAResult(z["class_sizes"], z["main"], z["links"], [int(j) for j in z["block"]], np.zeros((0, len(z["class_sizes"]))), 0.0, 0, True)
    order = np.argsort(-model.class_sizes)
    names = pd.read_csv(REPO / "data" / "processed" / "codebook.csv").set_index("flag")["label"]
    frame = pd.DataFrame(np.vstack([model.class_sizes[order], model.condition_rates()[order].T]), index=["Share of children", *[names[f] for f in flags]])
    frame.columns = [f"group {g + 1}" for g in range(len(order))]
    frame.round(4).to_csv(TABLES / "linked_profiles.csv")
    for generator in ("linked", "threescales", "bell", "twobells"):
        path = results / f"linked_calibration_{generator}_from000.csv"
        if path.exists():
            pd.read_csv(path).to_csv(TABLES / f"linked_calibration_{generator}.csv", index=False)
    log(frame.round(2).to_string())


def heldout(table: pd.DataFrame, flags: list[str], seed: int) -> pd.DataFrame:
    """Held-out log-likelihood of the linked four-group model minus that of each other model, with paired standard errors."""
    step13 = importlib.import_module("13_heldout_selection")
    everyone = pd.concat([table, load_analysis([2025])[0]], ignore_index=True)
    rows = []
    for split, (fit_years, test_years) in step13.SPLITS.items():
        train = to_flag_matrix(everyone[everyone["year"].isin(list(fit_years))], flags)
        test = to_flag_matrix(everyone[everyone["year"].isin(list(test_years))], flags)
        scored = {"linked four groups": log_likelihood(test, fit_linked_lca(train, 4, columns("B", flags), seed=seed))}
        scored["seven groups, four linked"] = log_likelihood(test, fit_linked_lca(train, 7, columns("A", flags), seed=seed))
        for k in (4, 8):
            fit = fit_lca_fast(train, k, seed=seed)
            scored[f"{k} groups"] = class_model_log_likelihood(test, fit.class_sizes, fit.condition_rates, per_child=True)
        for d in (2, 3, 4):
            fit = fit_latent_trait(train, n_dims=d, seed=seed)
            checked = dataclasses.replace(fit, n_quadrature=step13.CHECK_GRID[d])
            scored[f"{d} scales"] = latent_trait_log_likelihood(checked, test, per_child=True)
        for name, values in scored.items():
            gap = scored["linked four groups"] - values
            rows.append(
                {
                    "split": split,
                    "model": name,
                    "n_test": len(test),
                    "heldout_ll": values.sum(),
                    "linked_minus_model": gap.sum(),
                    "se": np.sqrt(len(gap)) * gap.std(ddof=1),
                }
            )
            log(f"   {split} {name}: {values.sum():.1f}; linked four groups ahead by {gap.sum():+.1f} (SE {rows[-1]['se']:.1f})")
    return pd.DataFrame(rows)


def replication_scores(X: np.ndarray, X_new: np.ndarray, table: pd.DataFrame, block: list[int], seed: int) -> dict[str, float]:
    """The paper's four replication tests with linked four-group models in place of the ordinary ones."""

    def fit(rows: np.ndarray) -> LinkedLCAResult:
        return fit_linked_lca(rows, 4, block, seed=seed)

    late = (table["year"] >= 2022).to_numpy()
    pooled = fit(X)
    out = {
        "Years": adjusted_rand_index(label(X[late], fit(X[~late])), fit(X[late]).labels),
        "2025": adjusted_rand_index(label(X_new, pooled), fit(X_new).labels),
    }
    for low, high in ((6, 11), (12, 17)):
        band = table["age"].between(low, high).to_numpy()
        out[f"Ages {low} to {high}"] = adjusted_rand_index(label(X[band], pooled), fit(X[band]).labels)
    out["against the ordinary four groups"] = adjusted_rand_index(pooled.labels, fit_lca_fast(X, 4, seed=seed).labels)
    return out


def generating_model(generator: str, X: np.ndarray, block: list[int], seed: int) -> tuple:
    """The model fitted once to all children, and the function that draws surveys from it."""
    if generator == "linked":
        return fit_linked_lca(X, 4, block, seed=seed), simulate_linked
    if generator == "twobells":
        return fit_latent_trait_mixture(X, fit_latent_trait(X, n_dims=4, seed=seed), n_components=2, seed=seed), simulate_mixture_spread
    return fit_latent_trait(X, n_dims=4 if generator == "bell" else 3, seed=seed), simulate_latent_trait


def replicate(table: pd.DataFrame, flags: list[str], generator: str, surveys: int, seed: int, by_cell: bool = False) -> None:
    """The four tests with linked four-group models: on the real children, then on surveys simulated from ``generator``."""
    block = columns("B", flags)
    X, X_new = to_flag_matrix(table, flags), to_flag_matrix(load_analysis([2025])[0], flags)
    rows = []
    if by_cell:  # one model per age band and era, as in the paper's calibration of the replication tests
        step15 = importlib.import_module("15_replication_calibration")
        cells, cells_new = step15.strata(table, "age-year"), step15.strata(load_analysis([2025])[0], "age-year")
        fitted = {int(c): generating_model(generator, X[cells == c], block, seed) for c in np.unique(cells)}
        models, draw = {c: m for c, (m, _) in fitted.items()}, next(iter(fitted.values()))[1]

        def survey(r: int) -> tuple[np.ndarray, np.ndarray]:
            return tuple(step15.simulate_each_cell(draw, models, where, X.shape[1], seed=seed + s + r) for where, s in ((cells, 3300), (cells_new, 3400)))

    else:
        model, draw = generating_model(generator, X, block, seed)

        def survey(r: int) -> tuple[np.ndarray, np.ndarray]:
            return draw(model, len(X), seed=seed + 3100 + r), draw(model, len(X_new), seed=seed + 3200 + r)

    for r in range(-1, surveys):  # -1 is the real children
        data = (X, X_new) if r < 0 else survey(r)
        scores = replication_scores(*data, table, block, seed)
        rows += [{"data": "real" if r < 0 else generator, "replicate": r, "test": name, "ari": ari} for name, ari in scores.items()]
        log(f"   {'real children' if r < 0 else f'survey {r}'}: " + ", ".join(f"{name} {ari:.2f}" for name, ari in scores.items()))
        pd.DataFrame(rows).round(4).to_csv(TABLES / f"linked_replication_{generator}{'_cells' if by_cell else ''}.csv", index=False)


def label(X: np.ndarray, model: LinkedLCAResult) -> np.ndarray:
    """The most likely group of each child under a model fitted to other children."""
    return class_scores(X, model).argmax(axis=1)


def stored_scales(generator: str, survey: int, four_groups: float) -> dict[str, float]:
    """Scale-model BICs that step 26 stored for this survey; empty unless its four-group BIC shows it is the same survey."""
    four = TABLES / f"fit_calibration_{generator}.csv"
    three = pd.read_csv(TABLES / "fit_calibration_three_scales.csv")
    three = three[(three["data"] == generator) & (three["replicate"] == survey)]
    found = {}
    if four.exists():
        table = pd.read_csv(four)
        table = table[(table["data"] == generator) & (table["replicate"] == survey)].set_index("check")["bic"]
        if "4 groups" in table and abs(table["4 groups"] - four_groups) < 0.5:
            found["4 scales"] = float(table["four scales"])
    if len(three) and abs(three["4 groups"].iloc[0] - four_groups) < 0.5:
        found["3 scales"] = float(three["three scales"].iloc[0])
    return found


def calibrate(X: np.ndarray, flags: list[str], generator: str, surveys: range, seed: int, results) -> None:
    """BIC of linked groups, scales and ordinary groups on surveys simulated from one model, as in step 26."""
    block, n = columns("B", flags), len(X)
    model, draw = generating_model(generator, X, block, seed)
    rows = []
    for r in [*([-1] if surveys.start == 0 else []), *surveys]:  # -1 is the real children
        data = X if r < 0 else draw(model, n, seed=seed + 2600 + r)
        found = {"linked four groups": fit_linked_lca(data, 4, block, n_starts=10, seed=seed).bic()}
        found |= {f"{k} groups": fit_lca_fast(data, k, n_starts=10, seed=seed).bic() for k in (4, 8)}
        found |= stored_scales(generator, r, found["4 groups"])
        found |= {f"{d} scales": fit_latent_trait(data, n_dims=d, seed=seed).bic() for d in (3, 4) if f"{d} scales" not in found}
        rows += [{"data": "real" if r < 0 else generator, "replicate": r, "check": name, "bic": bic} for name, bic in found.items()]
        gaps = [found["linked four groups"] - found[f"{d} scales"] for d in (4, 3)]
        log(f"   {generator} {r}: linked four groups minus four scales {gaps[0]:+.1f}, minus three {gaps[1]:+.1f}")
        pd.DataFrame(rows).round(3).to_csv(results / f"linked_calibration_{generator}_from{surveys.start:03d}.csv", index=False)


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--k-max", type=int, default=10)
    parser.add_argument("--blocks", nargs="+", choices=list(BLOCKS), default=list(BLOCKS))
    parser.add_argument("--part", choices=("fits", "heldout", "replicate", "calibrate", "tables"), default="fits")
    parser.add_argument("--generator", choices=("linked", "bell", "twobells", "threescales"), default="linked", help="with --part calibrate")
    parser.add_argument("--surveys", type=int, nargs=2, default=(0, 20), help="with --part calibrate, first survey and one past the last")
    parser.add_argument("--by-cell", action="store_true", help="with --part replicate, fit the generating model within age band and era")
    args = parser.parse_args()
    table, flags = load_analysis(MAIN_YEARS)
    X = to_flag_matrix(table, flags)
    if args.part == "tables":
        tables(flags, args.results)
        return
    if args.part == "heldout":
        heldout(table, flags, args.seed).round(3).to_csv(TABLES / "linked_heldout.csv", index=False)
        return
    if args.part == "replicate":
        replicate(table, flags, args.generator, args.surveys[1], args.seed, args.by_cell)
        return
    if args.part == "calibrate":
        calibrate(X, flags, args.generator, range(*args.surveys), args.seed, args.results)
        return
    for block in args.blocks:
        rows = []
        for k in range(1, args.k_max + 1):
            started = time.time()
            fit = fit_linked_lca(X, k, columns(block, flags), n_starts=20, seed=args.seed)
            save_fit(args.results / f"linked_{block}_k{k}.npz", fit)
            near = sum(fit.log_likelihood - v < 0.5 for v in fit.start_log_likelihoods)
            rows.append(
                {
                    "block": block,
                    "groups": k,
                    "parameters": fit.n_parameters,
                    "log_likelihood": fit.log_likelihood,
                    "bic": fit.bic(),
                    "starts_at_best": near,
                    "converged": fit.converged,
                }
            )
            log(f"   links {block}, {k} groups: BIC {fit.bic():,.1f}, {near} of {len(fit.start_log_likelihoods)} at the best ({time.time() - started:.0f} s)")
            pd.DataFrame(rows).round(3).to_csv(args.results / f"linked_fits_{block}.csv", index=False)


if __name__ == "__main__":
    main()

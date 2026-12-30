"""Step 41. Linked groups against linked scales, and whether the linked groups are a stable fit.

Parts 3 and 4 of docs/planned-procedure-plan.md.

    --part linked-scales  BIC and held-out log-likelihood of scales whose diagnoses may be linked
    --part starts         100 random starts of the linked groups on the real children, all run to convergence
    --part tables         gather the pieces of steps 40 and 41 into reports/tables
    --part stability      starts, resamples and returning groups with lighter settings: ``--data`` real, linked_groups or three_scales
"""

from __future__ import annotations

import importlib

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, load_analysis, log, make_parser
from nsch_subtypes import linked_lca, scale_links
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.lca_fast import fit_lca_fast
from nsch_subtypes.linked_lca import fit_linked_lca
from nsch_subtypes.validate import adjusted_rand_index, bootstrap_stability

linked = importlib.import_module("39_linked_groups")
planned = importlib.import_module("40_planned_procedure")
NEAR = 5.0  # log-likelihood units: 10 on the BIC scale


def linked_scales(table: pd.DataFrame, X: np.ndarray, X_new: np.ndarray, block: list[int], seed: int, folder) -> None:
    late = (table["year"] >= 2022).to_numpy()
    fitted = {}
    for name, d, use in (("3 scales", 3, None), ("4 scales", 4, None), ("3 scales, linked", 3, block), ("4 scales, linked", 4, block)):
        for split, rows in (("all", X), ("early", X[~late])):
            fitted[name, split] = scale_links.fit_scales(rows, d, block=use, n_starts=3, seed=seed)
        f = fitted[name, "all"]
        log(f"   {name}: BIC {f.bic():,.1f}, {f.n_parameters} parameters, starts {np.round(f.start_log_likelihoods, 1)}")
    for name, make in (
        ("linked four groups", lambda rows: fit_linked_lca(rows, 4, block, seed=seed)),
        ("8 groups", lambda rows: importlib.import_module("nsch_subtypes.class_cells").from_lca(fit_lca_fast(rows, 8, seed=seed))),
    ):
        for split, rows in (("all", X), ("early", X[~late])):
            fitted[name, split] = make(rows)
    names = list(dict.fromkeys(name for name, _ in fitted))
    pd.DataFrame(
        [
            {"model": n, "parameters": fitted[n, "all"].n_parameters, "log_likelihood": fitted[n, "all"].log_likelihood, "bic": fitted[n, "all"].bic()}
            for n in names
        ]
    ).round(3).to_csv(folder / "linked_scales_fits.csv", index=False)
    rows = []
    for split, children, which in (("2022_24", X[late], "early"), ("2025", X_new, "all")):
        each = {n: (scale_links if "scales" in n else linked_lca).log_likelihood(children, fitted[n, which]) for n in names}
        for n in names:
            gap = each["linked four groups"] - each[n]
            se = np.sqrt(len(gap)) * gap.std(ddof=1)
            rows.append({"split": split, "model": n, "n_test": len(gap), "heldout_ll": each[n].sum(), "linked_minus_model": gap.sum(), "se": se})
            log(f"   {split} {n}: {each[n].sum():.1f}; linked groups ahead by {gap.sum():+.1f} (SE {se:.1f})")
    pd.DataFrame(rows).round(3).to_csv(folder / "linked_scales_heldout.csv", index=False)


def many_starts(X: np.ndarray, block: list[int], n: int) -> list:
    """``n`` single random starts, each run to convergence, best first."""
    fits = [fit_linked_lca(X, 4, block, n_starts=1, keep=1, seed=1000 + s) for s in range(n)]
    return sorted(fits, key=lambda f: -f.log_likelihood)


def distinct(fits: list) -> list:
    """Drop repeats of the same solution (within 0.1 in log-likelihood and the same sorting up to 1% of pairs)."""
    kept = []
    for f in fits:
        if not any(abs(f.log_likelihood - g.log_likelihood) < 0.1 and adjusted_rand_index(f.labels, g.labels) > 0.99 for g in kept):
            kept.append(f)
    return kept


def near_best(fits: list) -> dict[str, float]:
    """How well the best solution agrees with the others within 10 BIC units, and with the ten best distinct ones."""
    best = fits[0]
    different = distinct(fits)
    near = [f for f in different[1:] if best.log_likelihood - f.log_likelihood < NEAR]
    ten = [adjusted_rand_index(best.labels, f.labels) for f in different[1:11]]
    close = [adjusted_rand_index(best.labels, f.labels) for f in near]
    return {
        "starts": len(fits),
        "at_best": sum(best.log_likelihood - f.log_likelihood < 0.1 for f in fits),
        "near": len(near),
        "near_min_ari": min(close, default=np.nan),
        "near_median_ari": float(np.median(close)) if close else np.nan,
        "ten_min_ari": min(ten, default=np.nan),
        "ten_median_ari": float(np.median(ten)) if ten else np.nan,
        "gap_to_second": best.log_likelihood - different[1].log_likelihood if len(different) > 1 else np.nan,
    }


def returning(X, X_new, table, block, pooled, n_starts, seed) -> dict[str, float]:
    """For each pooled group (largest intellectual disability rate first), its best Jaccard overlap with a refit's groups in every test."""

    def fit(rows):
        return fit_linked_lca(rows, 4, block, n_starts=n_starts, keep=min(5, max(n_starts // 3, 1)), seed=seed)

    def sort(rows, model):
        return linked_lca.class_scores(rows, model).argmax(axis=1)

    late = (table["year"] >= 2022).to_numpy()
    pairs = {"Years": (sort(X[late], fit(X[~late])), fit(X[late]).labels), "2025": (sort(X_new, pooled), fit(X_new).labels)}
    for low, high in ((6, 11), (12, 17)):
        band = table["age"].between(low, high).to_numpy()
        pairs[f"Ages {low} to {high}"] = (sort(X[band], pooled), fit(X[band]).labels)
    out = {}
    for test, (a, b) in pairs.items():
        out[f"{test}: ari"] = adjusted_rand_index(a, b)
        if test != "Years":  # the reference model of the year test is another fit, whose groups are numbered differently
            for k in range(4):
                overlap = [((a == k) & (b == g)).sum() / max(((a == k) | (b == g)).sum(), 1) for g in range(4)]
                out[f"{test}: group {k}"] = max(overlap)
    return out


def stability(data: str, X, X_new, table, block, surveys, starts, resamples, refits, seed, folder, make) -> None:
    rows = []
    for r in surveys if data != "real" else [-1]:
        children, new = (X, X_new) if r < 0 else make(r)
        fits = many_starts(children, block, starts)
        best = fits[0]

        def refit(resampled: np.ndarray, k: int) -> np.ndarray:
            return fit_linked_lca(resampled, k, block, n_starts=refits, keep=min(5, max(refits // 3, 1)), seed=seed).labels

        jaccard = bootstrap_stability(children, best.labels, refit, 4, n_boot=resamples, seed=seed).mean
        row = {"data": data, "replicate": r, **near_best(fits), "smallest_jaccard": jaccard.min()}
        row |= {f"jaccard {k}": v for k, v in enumerate(jaccard)} | {f"share {k}": v for k, v in enumerate(best.class_sizes)}
        row |= returning(children, new, table, block, best, refits, seed)
        rows.append(row)
        log(f"   {data} {r}: near {row['near']}, median ARI {row['near_median_ari']:.2f}; ten best {row['ten_median_ari']:.2f}; Jaccard {np.round(jaccard, 2)}")
        pd.DataFrame(rows).round(4).to_csv(folder / f"stability_{data}_{starts}x{resamples}_from{surveys.start:03d}.csv", index=False)


def gather(folder) -> None:
    """One table per part from the pieces the runs wrote; the raw scores of every survey are kept."""

    def pieces(pattern: str, leave_out: str = "~") -> pd.DataFrame:
        files = [f for f in sorted(folder.glob(pattern)) if leave_out not in f.name and f.stat().st_size > 5]
        return pd.concat([pd.read_csv(f).assign(file=f.stem) for f in files], ignore_index=True)

    tests = pieces("planned_*_from*.csv", "planned_k")

    def design_of(file: pd.Series) -> np.ndarray:
        return np.select([file.str.contains("_shared_"), file.str.contains("_separate_")], ["shared", "separate"], "partly")

    tests["design"] = design_of(tests.file)
    chosen = pieces("planned_k_*.csv")
    chosen["design"] = design_of(chosen.file)
    tests = tests.drop(columns="file").drop_duplicates(["data", "design", "replicate", "k", "why", "test"])
    out = {
        "planned_tests": tests,
        "planned_k": chosen.drop(columns="file").drop_duplicates(["data", "design", "replicate"]),
        "planned_rule": pieces("rule_*.csv").drop(columns="file"),
        "planned_gaps": pieces("gaps_*.csv").drop(columns="file").drop_duplicates(["data", "replicate"]),
        "planned_designs": pieces("designs_*.csv").drop(columns="file"),
        "planned_second": pieces("second_*.csv").drop(columns="file").sort_values(["data", "replicate"]),
        "cells_cv": pieces("cv_*.csv").drop(columns="file"),
        "linked_stability": pieces("stability_*_10x10_from*.csv").drop(columns="file"),
        "linked_starts": pieces("linked_starts.csv").drop(columns="file"),
        "linked_scales_fits": pieces("linked_scales_fits.csv").drop(columns="file"),
        "linked_scales_heldout": pieces("linked_scales_heldout.csv").drop(columns="file"),
    }
    out["planned_k"].loc[out["planned_k"].replicate < 0, "data"] = "real"
    for name, table in out.items():
        table.to_csv(linked.TABLES / f"{name}.csv", index=False)
        log(f"   {name}: {len(table)} rows")


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("linked-scales", "starts", "stability", "tables"), required=True)
    parser.add_argument("--data", choices=("real", "linked_groups", "three_scales"), default="real")
    parser.add_argument("--surveys", type=int, nargs=2, default=(0, 30))
    parser.add_argument("--starts", type=int, default=20)
    parser.add_argument("--resamples", type=int, default=20)
    parser.add_argument("--refits", type=int, default=20, help="random starts of each refit")
    args = parser.parse_args()
    folder = args.results / "cells"
    if args.part == "tables":
        gather(folder)
        return
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis([2025])
    X, X_new = to_flag_matrix(table, flags), to_flag_matrix(new, flags)
    block = linked.columns("B", flags)
    if args.part == "linked-scales":
        linked_scales(table, X, X_new, block, args.seed, folder)
        return
    if args.part == "starts":
        fits = many_starts(X, block, 100)
        pd.DataFrame(
            [
                {"log_likelihood": f.log_likelihood, "ari_with_best": adjusted_rand_index(fits[0].labels, f.labels), "smallest": f.class_sizes.min()}
                for f in fits
            ]
        ).round(4).to_csv(folder / "linked_starts.csv", index=False)
        log(str(near_best(fits)))
        return
    make = None
    if args.data != "real":
        make = planned.surveys_from(args.data, "partly", folder, planned.cells_of(table), planned.cells_of(new), len(flags), args.seed)
    stability(args.data, X, X_new, table, block, range(*args.surveys), args.starts, args.resamples, args.refits, args.seed, folder, make)


if __name__ == "__main__":
    main()

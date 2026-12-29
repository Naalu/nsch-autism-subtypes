"""Step 64. Do groups pass a shuffle test when there are no subtypes?

Litman et al. (2025) compared how well their four groups were found again with what shuffled data give. Here the same two
comparisons are made on surveys simulated without and with subtypes. The plan and the readings are the entry of
2026-12-29 on the shuffle test in docs/planned-procedure-plan.md.

Four groups are fitted to the children of 2016 to 2024 and used to sort the new children of 2025. For every group and
condition, the share with the condition minus the share among all children of that sample is its profile. The result is
the correlation of the profiles in the two samples, over groups and conditions. It is compared with
    labels    the new children's group labels shuffled (``SHUFFLES`` times), and
    data      every condition shuffled by itself among the first children, and the groups fitted anew (``REFITS`` times).
The refits also give the agreement score of the paper: the sorted new children against groups fitted to them alone.

Output: ``--results``/step64/<condition>_<model>_from<first>.csv, one row per survey; the surveys are those of step 62.
``--collect`` joins the files into reports/tables/shuffle_test.csv.
"""

from __future__ import annotations

import importlib
import pickle

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes.lca_fast import fit_lca_fast
from nsch_subtypes.validate import adjusted_rand_index, shuffle_each_column

planned = importlib.import_module("40_planned_procedure")
step55 = importlib.import_module("55_size_advice_adhd")
step62 = importlib.import_module("62_number_of_groups")
GROUPS, STARTS, SHUFFLES, REFITS = 4, 20, 999, 19
MODELS = {
    "autism": (*step62.WITHOUT, "four_groups", "linked_groups"),
    "adhd": step62.MODELS["adhd"],
}


def profile(X: np.ndarray, labels: np.ndarray, k: int = GROUPS) -> np.ndarray:
    """Share with each condition in each group, minus the share among all children (0 for a group without children)."""
    out = np.zeros((k, X.shape[1]))
    for g in range(k):
        if (labels == g).any():
            out[g] = X[labels == g].mean(axis=0) - X.mean(axis=0)
    return out


def alike(a: np.ndarray, b: np.ndarray) -> float:
    """Correlation of two sets of profiles over groups and conditions; 0 if one of them is flat."""
    a, b = a.ravel(), b.ravel()
    return float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else 0.0


def share_at_least(real: float, shuffled: np.ndarray) -> float:
    """The p-value of a permutation test: the real result counts as one of the shuffles."""
    return (1 + int((shuffled >= real).sum())) / (1 + len(shuffled))


def shuffle_tests(X: np.ndarray, X_new: np.ndarray, seed: int, shuffles: int = SHUFFLES, refits: int = REFITS, starts: int = STARTS) -> dict:
    """Both comparisons for one pair of samples."""
    own = fit_lca_fast(X_new, GROUPS, n_starts=starts, seed=seed).labels

    def replicate(rows: np.ndarray, fit_seed: int):
        fit = fit_lca_fast(rows, GROUPS, n_starts=starts, seed=fit_seed)
        sorted_new = planned.label(X_new, fit)
        first = profile(rows, planned.label(rows, fit))
        return first, sorted_new, alike(first, profile(X_new, sorted_new)), adjusted_rand_index(sorted_new, own)

    first, sorted_new, result, agreement = replicate(X, seed)
    rng = np.random.default_rng([64, seed])
    labels = np.array([alike(first, profile(X_new, rng.permutation(sorted_new))) for _ in range(shuffles)])
    refit = np.array([replicate(shuffle_each_column(X, seed + 1 + i), seed + 1 + i)[2:] for i in range(refits)])
    return {
        "correlation": result,
        "agreement": agreement,
        "p_labels": share_at_least(result, labels),
        "p_data": share_at_least(result, refit[:, 0]),
        "p_agreement": share_at_least(agreement, refit[:, 1]),
        "data_mean": refit[:, 0].mean(),
        "data_max": refit[:, 0].max(),
        "agreement_mean": refit[:, 1].mean(),
        "agreement_max": refit[:, 1].max(),
    }


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--condition", choices=tuple(MODELS))
    parser.add_argument("--model", choices=(*MODELS["autism"], "real"))
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    folder, home = args.results / "step64", args.results / "adhd"
    folder.mkdir(parents=True, exist_ok=True)
    if args.collect:
        rows = pd.concat([pd.read_csv(p) for p in sorted(folder.glob("*.csv"))]).sort_values(["condition", "data", "replicate"])
        if rows.duplicated(["condition", "data", "replicate"]).any():
            raise SystemExit("a survey is on file twice")
        rows.to_csv(REPO / "reports" / "tables" / "shuffle_test.csv", index=False)
        return
    if args.condition == "autism":
        (table, flags), (new, _), cells, everyone = load_analysis(MAIN_YEARS), load_analysis([2025]), args.results / "cells", None
    else:
        (table, new, _, flags), cells, everyone = step55.adhd_children(home, None, True, 0), home, pd.read_parquet(home / "sample.parquet")
    models = None if args.model == "real" else pickle.loads((cells / f"{args.model}.pkl").read_bytes())["partly"]
    rows, add = step55.saver(folder / f"{args.condition}_{args.model}_from{args.first:03d}.csv")
    done = {int(r["replicate"]) for r in rows}
    for r in range(args.first, args.first + args.count):
        if r not in done:
            X, X_new, _ = step62.survey(args.condition, args.model, r, (table, new, flags, models, everyone))
            found = shuffle_tests(X, X_new, 1000 * r)
            add({"condition": args.condition, "data": args.model, "replicate": r, **{k: round(float(v), 4) for k, v in found.items()}})
    log(f"   {args.condition}, {args.model}: {len(rows)} rows")


if __name__ == "__main__":
    main()

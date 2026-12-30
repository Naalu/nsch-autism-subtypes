"""Step 52. Last checks on the real children, asked for by five new readers.

The plan is part 5 of the entry "after five new readers" in docs/planned-procedure-plan.md.

    merges    who has the merged diagnosis, the two groups that the second rule chose there, and the four tests
              with other ways to count: intellectual disability kept apart, developmental delay left out
    refits    subtypes with linked diagnoses refitted with 100 starts in each test; agreement with the refit of
              the best solution, and with whichever of the solutions within 10 BIC units comes closer

Writes reports/tables/merged_variants.csv, merged_two_groups.csv and linked_refits.csv.
"""

from __future__ import annotations

import importlib
import pickle

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes import linked_lca
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.lca_fast import fit_lca_fast
from nsch_subtypes.validate import adjusted_rand_index

planned = importlib.import_module("40_planned_procedure")
equal = importlib.import_module("41_equal_terms")
linked = importlib.import_module("39_linked_groups")
merge = importlib.import_module("49_merged_from_the_start").merge
TABLES = REPO / "reports" / "tables"


def part_merges(X: np.ndarray, X_new: np.ndarray, table: pd.DataFrame, flags: list[str], seed: int) -> None:
    def at(*names: str) -> list[int]:
        return [flags.index(n) for n in names]

    all_four, three = at(*linked.DEVELOPMENTAL), at("dev_delay", "speech", "learning")
    ways = {
        "18 diagnoses": lambda z: z,
        "four merged": lambda z: merge(z, all_four),
        "three merged, intellectual disability apart": lambda z: merge(z, three),
        "developmental delay left out": lambda z: np.delete(z, at("dev_delay"), axis=1),
    }
    rows = []
    for name, way in ways.items():
        for k in (2, 3, 4):
            rows.append({"way": name, "groups": k, **planned.tests(way(X), way(X_new), table, k, seed, 20)})
        log(f"   {name}: " + "; ".join(", ".join(f"{v:.2f}" for t, v in row.items() if t not in ("way", "groups")) for row in rows[-3:]))
    pd.DataFrame(rows).round(4).to_csv(TABLES / "merged_variants.csv", index=False)
    Z = merge(X, all_four)
    names = [f for f in flags if f not in linked.DEVELOPMENTAL] + ["any of four"]
    two, four = fit_lca_fast(Z, 2, n_starts=20, seed=seed), fit_lca_fast(X, 4, n_starts=20, seed=seed)
    order = np.argsort(-two.class_sizes)
    rates = pd.DataFrame(two.condition_rates[order].T, index=names, columns=["larger", "smaller"]).assign(everyone=Z.mean(axis=0))
    rates.loc["share"] = [*(two.class_sizes[order] / two.class_sizes.sum()), 1.0]
    rates.loc["mean number of diagnoses"] = [*(Z[two.labels == g].sum(axis=1).mean() for g in order), Z.sum(axis=1).mean()]
    rates.loc["agreement with the four groups"] = [adjusted_rand_index(two.labels, four.labels), np.nan, np.nan]
    rates.round(4).rename_axis("row").reset_index().to_csv(TABLES / "merged_two_groups.csv", index=False)
    log(rates.round(2).to_string())


def part_refits(X: np.ndarray, X_new: np.ndarray, table: pd.DataFrame, block: list[int], starts: int, folder) -> None:
    def solutions(data: np.ndarray) -> list:
        """The best fit first, then the different fits within 10 BIC units of it (5 log-likelihood units)."""
        fits = equal.distinct(equal.many_starts(data, block, starts))
        return [f for f in fits if fits[0].log_likelihood - f.log_likelihood < 5]

    def sort(data: np.ndarray, model) -> np.ndarray:
        return linked_lca.class_scores(data, model).argmax(axis=1)

    late = (table["year"] >= 2022).to_numpy()
    young = table["age"].between(6, 11).to_numpy()
    pooled, rows = solutions(X), []
    saved = pickle.loads((folder / "linked_groups.pkl").read_bytes())["shared"][0]
    log(f"   all children: {len(pooled)} solutions, best {pooled[0].log_likelihood:.1f} (saved {saved.log_likelihood:.1f})")
    for test, data, models in (
        ("Years", X[late], solutions(X[~late])),
        ("2025", X_new, pooled),
        ("Ages 6 to 11", X[young], pooled),
        ("Ages 12 to 17", X[~young], pooled),
    ):
        own = solutions(data)
        scores = np.array([[adjusted_rand_index(sort(data, m), f.labels) for f in own] for m in models])
        rows.append({"test": test, "best": scores[0, 0], "closest": scores.max(), "solutions given": len(models), "solutions refitted": len(own)})
        log(f"   {test}: best with best {scores[0, 0]:.2f}, closest pair {scores.max():.2f} ({scores.shape})")
    pd.DataFrame(rows).round(4).to_csv(TABLES / "linked_refits.csv", index=False)


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("merges", "refits"), required=True)
    parser.add_argument("--starts", type=int, default=100)
    args = parser.parse_args()
    table, flags = load_analysis(MAIN_YEARS)
    table = table.reset_index(drop=True)
    new, _ = load_analysis([2025])
    X, X_new = to_flag_matrix(table, flags), to_flag_matrix(new, flags)
    if args.part == "merges":
        part_merges(X, X_new, table, flags, args.seed)
    else:
        part_refits(X, X_new, table, linked.columns("B", flags), args.starts, args.results / "cells")


if __name__ == "__main__":
    main()

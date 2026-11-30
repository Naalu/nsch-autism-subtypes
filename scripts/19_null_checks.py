"""Step 19. Is the no-types simulation a fair copy of the real children, and what do the story's yardsticks look like in each world?

Why this step exists
--------------------
Step 15 compares the real children with simulated sets that have no types.
That comparison is only as fair as the simulation, so this step checks how
well a simulated set reproduces things about the answers that anyone can
count: how many diagnoses children have, how often each pair of diagnoses
goes together, how many distinct rows of answers there are, and how many
children have exactly ADHD and anxiety. It also measures, in a set with no
types and in a set with four types, the two quantities the story uses as
evidence about labels: the share of children the four-group sorting is less
than 80% sure about, and how often the ADHD-and-anxiety row changes group
when the children are resampled.

What happens here
-----------------
1. Fit the no-types model of step 15's main comparison: four scales, fitted
   within each age band and survey era. Fit the four-group model (step 3).
2. Simulate ``--sets`` sets of each kind with the real size, ages and years.
   For each, record the diagnosis-count distribution, every pair's
   co-occurrence rate, the number of distinct rows, and the size of the
   ADHD-and-anxiety row, next to the same numbers for the real children.
3. For the first set of each kind, sort into four groups and record the share
   of children with a best-group probability below 0.8; then resample the set
   ``--resamples`` times, sort again, and count how often the ADHD-and-anxiety
   row lands in its usual group.

Outputs, under ``--results``::

    null_checks.json           everything above, with the real values beside each kind
    null_checks_summary.json   the ranges across sets and the label measurements, small enough to commit

Usage::

    python scripts/19_null_checks.py --results results_k4 --k 4
    python scripts/19_null_checks.py --results results_k4 --k 4 --sets 5 --resamples 50   # quicker
"""

from __future__ import annotations

import importlib

import numpy as np

from _common import MAIN_YEARS, backend_or_exit, load_analysis, load_lca_fit, log, make_parser, resolve_k, save_json
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait
from nsch_subtypes.lca import simulate_classes
from nsch_subtypes.validate import class_probabilities, match_classes

step15 = importlib.import_module("15_replication_calibration")
FOLLOWED = ("adhd", "anxiety")


def describe(X: np.ndarray, row: np.ndarray) -> dict:
    """Counts anyone can check: diagnoses per child, pairs that go together, distinct rows, the followed row."""
    counts = X.sum(axis=1)
    pairs = (X.T @ X) / len(X)
    upper = np.triu_indices(X.shape[1], k=1)
    return {
        "count_share": [float((counts == c).mean()) for c in range(9)] + [float((counts >= 9).mean())],
        "mean_count": float(counts.mean()),
        "pair_rates": pairs[upper].tolist(),
        "distinct_rows": int(len(np.unique(X, axis=0))),
        "followed_count": int((X == row).all(axis=1).sum()),
    }


def labels(X: np.ndarray, row: np.ndarray, k: int, fit_lca, resamples: int, seed: int) -> dict:
    """The share of children the sorting is unsure about, and how often the followed row keeps its group under resampling."""
    base = fit_lca(X, k, n_starts=10, seed=seed)
    unsure = float((base.responsibilities.max(axis=1) < 0.8).mean())
    home = int(class_probabilities(row, base.class_sizes, base.condition_rates)[0].argmax())
    rng = np.random.default_rng(seed + 4000)
    stays = 0
    for b in range(resamples):
        fit = fit_lca(X[rng.integers(0, len(X), len(X))], k, n_starts=5, seed=seed + b)
        perm = match_classes(base.condition_rates, fit.condition_rates)
        probabilities = class_probabilities(row, fit.class_sizes, fit.condition_rates)[0][perm]
        stays += int(probabilities.argmax() == home)
    probability = class_probabilities(row, base.class_sizes, base.condition_rates)[0]
    return {"unsure_share": unsure, "row_top_probability": float(probability.max()), "row_stays": stays, "resamples": resamples}


def summarize(checks: dict) -> dict:
    """Ranges across the simulated sets for each countable fact, beside the real value, plus the label measurements."""

    def span(sets: list[dict], key) -> list:
        values = [key(s) for s in sets]
        return [min(values), max(values)]

    facts = {
        "mean_count": lambda s: s["mean_count"],
        "none_share": lambda s: s["count_share"][0],
        "distinct_rows": lambda s: s["distinct_rows"],
        "followed_count": lambda s: s["followed_count"],
    }
    return {
        "sets": checks["sets"],
        "real": {name: key(checks["real"]) for name, key in facts.items()},
        "kinds": {
            kind: {name: span(sets, key) for name, key in facts.items()} | {"pair_gap": checks["pair_gap"][kind]} for kind, sets in checks["kinds"].items()
        },
        "labels": checks["labels"],
    }


def main() -> None:
    parser = make_parser("Check the no-types simulation against countable facts, and measure the story's yardsticks in each world")
    parser.add_argument("--k", type=int, default=None, help="number of classes (default: step 13's choice)")
    parser.add_argument("--sets", type=int, default=20, help="simulated sets per kind for the countable facts")
    parser.add_argument("--resamples", type=int, default=200, help="resamples for the followed row, as in the story")
    args = parser.parse_args()

    fit_lca = backend_or_exit(args.backend, "lca")["lca"]
    k = resolve_k(args)
    table, flags = load_analysis(MAIN_YEARS)
    X = to_flag_matrix(table, flags)
    row = np.zeros((1, len(flags)), dtype=np.uint8)
    row[0, [flags.index(f) for f in FOLLOWED]] = 1
    classes = load_lca_fit(args.results, k, table, flags)

    cells = step15.strata(table, "age-year")
    log(f"fitting four-scale models within {len(np.unique(cells))} age and era cells")
    traits = {int(c): fit_latent_trait(X[cells == c], n_dims=4, seed=args.seed) for c in np.unique(cells)}

    real = describe(X, row)
    kinds = {"no_types": [], "four_types": []}
    for r in range(args.sets):
        kinds["no_types"].append(describe(step15.simulate_by_cell(traits, cells, X.shape[1], seed=args.seed + 500 + r), row))
        kinds["four_types"].append(describe(simulate_classes(classes.class_sizes, classes.condition_rates, len(X), seed=args.seed + 700 + r), row))
        log(
            f"   set {r}: followed row {kinds['no_types'][-1]['followed_count']} (no types), "
            f"{kinds['four_types'][-1]['followed_count']} (four types); real {real['followed_count']}"
        )

    log("labels in the real children and in one set of each kind")
    worlds = {
        "real": labels(X, row, k, fit_lca, args.resamples, args.seed),
        "no_types": labels(step15.simulate_by_cell(traits, cells, X.shape[1], seed=args.seed + 500), row, k, fit_lca, args.resamples, args.seed),
        "four_types": labels(
            simulate_classes(classes.class_sizes, classes.condition_rates, len(X), seed=args.seed + 700), row, k, fit_lca, args.resamples, args.seed
        ),
    }
    for name, w in worlds.items():
        log(
            f"   {name}: {w['unsure_share']:.0%} below 0.8; followed row kept its group in {w['row_stays']} of {w['resamples']} "
            f"(top probability {w['row_top_probability']:.2f})"
        )

    real_pairs = np.array(real["pair_rates"])
    gaps = {name: float(np.mean([np.abs(np.array(s["pair_rates"]) - real_pairs).mean() for s in sets])) for name, sets in kinds.items()}
    log("mean absolute gap in pair rates: " + ", ".join(f"{n} {g:.4f}" for n, g in gaps.items()))
    checks = {"k": k, "sets": args.sets, "real": real, "kinds": kinds, "pair_gap": gaps, "labels": worlds, "followed": list(FOLLOWED)}
    save_json(checks, args.results / "null_checks.json")
    save_json(summarize(checks), args.results / "null_checks_summary.json")
    log(f"wrote null_checks.json to {args.results}")


if __name__ == "__main__":
    main()

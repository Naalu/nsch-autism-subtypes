"""Step 48. Two more generating models for the simulated surveys.

The plan is the entry of December 27 in docs/planned-procedure-plan.md.

    linked_second   four linked classes from the second-best solution of the 100 starts of step 41
    free_scales4    four scales whose spread in each cell of children is the free-shape spread,
                    smoothed until surveys bunch as the children do (step 44 does this for three)

``--part make`` builds both and saves them in ``--results``/cells. ``--part run --model NAME``
puts surveys through the four analyses with the settings and seeds of steps 40 (first 50) and 45.
``--part checks --model NAME`` runs three comparisons with the real survey on the first 50 surveys:
the two tests across survey years at eight groups, the BIC gap between eight classes and three scales,
and the bunching score (steps 40 and 43).
``--part collect`` writes reports/tables/two_more_models.csv and two_more_checks.csv.
"""

from __future__ import annotations

import importlib
import json
import pickle

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes import class_cells
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait
from nsch_subtypes.lca_fast import fit_lca_fast
from nsch_subtypes.validate import adjusted_rand_index

planned = importlib.import_module("40_planned_procedure")
equal = importlib.import_module("41_equal_terms")
matched = importlib.import_module("44_matched_models")
more = importlib.import_module("45_more_surveys")
TABLES = REPO / "reports" / "tables"
NAMES = ("linked_second", "free_scales4")


def second_solution(X: np.ndarray, block: list[int], best):
    """Among the 100 starts of step 41, the best fit that sorts the children differently (agreement under 0.9) from the best one."""
    alike = [(fit, adjusted_rand_index(fit.labels, best.labels)) for fit in equal.many_starts(X, block, 100)]
    return max((pair for pair in alike if pair[1] < 0.9), key=lambda pair: pair[0].log_likelihood)


def part_make(X: np.ndarray, cell: np.ndarray, block: list[int], seed: int, folder) -> None:
    saved = pickle.loads((folder / "linked_groups.pkl").read_bytes())
    best = saved["shared"][0]
    second, alike = second_solution(X, block, best)
    log(f"   linked: best {best.log_likelihood:.2f}, second {second.log_likelihood:.2f}, agreement {alike:.3f}")
    partly = {c: class_cells.fit_toward(X[cell == c], second, saved["pull"]) for c in range(4)}
    (folder / "linked_second.pkl").write_bytes(pickle.dumps({"shared": dict.fromkeys(range(4), second), "partly": partly, "pull": saved["pull"]}))

    real = matched.bunching(X, seed)
    scales = pickle.loads((folder / "four_scales.pkl").read_bytes())["partly"]
    free = {c: matched.free_spread(scales[c], X[cell == c]) for c in range(4)}
    medians, rows = {}, []
    for width in matched.WIDTHS:
        models = {c: matched.smoothed(*free[c], width) for c in range(4)}
        scores = [matched.bunching(planned.draw(models, cell, X.shape[1], seed + 91_000 + 13 * r), seed) for r in range(10)]
        medians[width] = float(np.median(scores))
        rows.append({"model": "free_scales4", "setting": width, "median": medians[width], "low": min(scores), "high": max(scores)})
        log(f"   four scales, width {width:g}: bunching {medians[width]:.1f} ({min(scores):.1f} to {max(scores):.1f}); real {real:.1f}")
    width = min(medians, key=lambda w: abs(medians[w] - real))
    models = {c: matched.smoothed(*free[c], width) for c in range(4)}
    (folder / "free_scales4.pkl").write_bytes(pickle.dumps({"partly": models, "setting": width}))

    def points(weights: np.ndarray, share: float) -> int:
        """How many grid points, the heaviest first, hold this share of the children."""
        return int(np.searchsorted(np.cumsum(np.sort(weights / weights.sum())[::-1]), share) + 1)

    three = pickle.loads((folder / "free_scales.pkl").read_bytes())
    spreads = {"free_scales": [np.asarray(m.shares) for m in three["partly"].values()], "free_scales4": [w for _, _, w in free.values()]}
    out = {
        "linked": {"best": best.log_likelihood, "second": second.log_likelihood, "agreement": alike, "shares": np.sort(second.class_sizes)[::-1].tolist()},
        "width": {"free_scales": three["setting"], "free_scales4": width},
        "points_for_90": {k: [points(w, 0.9) for w in v] for k, v in spreads.items()},
        "heaviest": {k: [float((w / w.sum()).max()) for w in v] for k, v in spreads.items()},
    }
    (TABLES / "two_more_models.json").write_text(json.dumps(out, indent=1) + "\n")
    pd.DataFrame(rows).round(3).to_csv(TABLES / "two_more_settings.csv", index=False)


def short_survey(X, X_new, table, r: int, seed: int) -> dict:
    """As step 45, but the second rule is followed only as far as needed to know whether four groups are chosen and pass (as in step 40)."""
    row: dict = {"replicate": r}
    four = planned.tests(X, X_new, table, 4, seed, more.STARTS["four"])
    row.update({f"four {t}": round(a, 4) for t, a in four.items()})
    passed = min(four.values()) >= 0.65
    row["rule_k"] = 4 if passed and planned.rule_gives_four(X, seed + r)[0] else 0  # 0: another number, or the four did not pass
    fits = {k: fit_lca_fast(X, k, n_starts=more.STARTS["bic"], seed=seed) for k in range(1, 13)}
    row["bic_k"] = min(fits, key=lambda k: fits[k].bic())
    row.update({f"bic {t}": round(a, 4) for t, a in planned.tests(X, X_new, table, row["bic_k"], seed, more.STARTS["bic"], fits[row["bic_k"]]).items()})
    return row


def one_check(X, X_new, table, r: int, seed: int) -> dict:
    eight = fit_lca_fast(X, 8, n_starts=10, seed=seed)
    years = planned.tests(X, X_new, table, 8, seed, 10, eight, only_years=True)
    gap = eight.bic() - fit_latent_trait(X, n_dims=3, seed=seed).bic()
    return {"replicate": r, **{f"eight {t}": round(a, 4) for t, a in years.items()}, "gap": round(gap, 2), "bunching": round(matched.bunching(X, seed), 3)}


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("make", "run", "checks", "collect"), required=True)
    parser.add_argument("--model", choices=NAMES)
    parser.add_argument("--surveys", type=int, nargs=2, default=(0, 100), help="first survey and one past the last")
    args = parser.parse_args()
    folder = args.results / "cells"
    if args.part == "collect":
        for stem, name in (("two", "two_more_models"), ("twochecks", "two_more_checks")):
            parts = {m: pd.concat([pd.read_csv(p) for p in sorted(folder.glob(f"{stem}_{m}_from*.csv"))]) for m in NAMES}
            joined = pd.concat(parts, names=["data"]).reset_index(level=0).drop_duplicates(["data", "replicate"])
            joined.sort_values(["data", "replicate"]).to_csv(TABLES / f"{name}.csv", index=False)
            log(joined.groupby("data").size().to_string())
        return
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis([2025])
    X, cell = to_flag_matrix(table, flags), planned.cells_of(table)
    if args.part == "make":
        block = pickle.loads((folder / "linked_groups.pkl").read_bytes())["shared"][0].block
        return part_make(X, cell, list(block), args.seed, folder)
    make = planned.surveys_from(args.model, "partly", folder, cell, planned.cells_of(new), len(flags), args.seed)
    checks = args.part == "checks"
    path = folder / f"{'twochecks' if checks else 'two'}_{args.model}_from{args.surveys[0]:03d}.csv"
    rows = pd.read_csv(path).to_dict("records") if path.exists() else []
    done = {int(row["replicate"]) for row in rows}
    for r in range(*args.surveys):
        if r in done:
            continue
        rows.append((one_check if checks else short_survey if r < 50 else more.one_survey)(*make(r), table, r, args.seed))
        pd.DataFrame(rows).to_csv(path, index=False)
        log(f"   {args.model} {r}: " + ", ".join(f"{k} {v:g}" for k, v in rows[-1].items() if k in ("rule_k", "bic_k", "gap", "bunching")))


if __name__ == "__main__":
    main()

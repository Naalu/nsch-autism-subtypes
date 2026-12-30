"""Step 60. More simulated surveys for one number: how often groups chosen by the stability rule replicate.

The paper's leading result rested on 50 surveys per model: with the stability rule, groups replicated in 48% to 74%
of surveys without subtypes. This step adds surveys 100 to 249 of every model, which nobody had looked at when
this was written (2026-12-29), with the settings and seeds of step 45.

What decides, fixed before the first of these surveys was run: the new surveys alone, for the five models without
subtypes and with a single peak (three and four dimensions, three dimensions with extra pairs, and three and four
dimensions with both additions).

    lowest of the five rates at 25% or more     the paper keeps this as its leading result
    lowest rate under 25%                       it does not; the paper is planned again before any more runs

A survey passes if the rule chooses two or more groups and all four agreement scores are at least 0.65.

``--part run --model NAME`` runs ``--replicates`` surveys from ``--replicate-start`` on. A survey that is on file is
skipped. Output: ``--results``/step60/<model>_from<start>.csv, one row per survey.
``--part collect`` joins the files into reports/tables/more_stability_surveys.csv and prints the rates.
The models come from ``--results``/cells/*.pkl; ``53_saved_models.py --part restore`` writes them from the repository.
"""

from __future__ import annotations

import importlib

import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes.lca_fast import fit_lca_fast

step15 = importlib.import_module("15_replication_calibration")
planned = importlib.import_module("40_planned_procedure")
WITHOUT = ("three_scales", "four_scales", "three_scales_linked", "smooth_linked3", "smooth_linked4")
WITH = ("four_groups", "eight_groups", "linked_groups", "linked_second")
TESTS = ("Years", "2025", "Ages 6 to 11", "Ages 12 to 17")
MARK, STARTS = 0.65, 20
FIRST, LAST = 100, 249


def one_survey(X, X_new, table, r: int, seed: int) -> dict:
    """The stability rule and the four tests at its number of groups, as in step 45."""
    k, tried = step15.select_k(X, fit_lca_fast, k_max=8, n_starts=STARTS, n_boot=50, boot_starts=5, seed=seed + r)
    scores = planned.tests(X, X_new, table, k, seed, STARTS)
    return {"replicate": r, "rule_k": k} | {t: round(a, 4) for t, a in scores.items()} | {f"least{n}": round(v, 4) for n, v in tried}


def interval(passed: int, n: int) -> tuple[float, float]:
    """Wilson's 95% interval for a share."""
    z, p = 1.96, passed / n
    middle, half = p + z * z / (2 * n), z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5
    return (middle - half) / (1 + z * z / n), (middle + half) / (1 + z * z / n)


def collect(folder) -> None:
    parts = []
    for name in (*WITHOUT, *WITH):
        files = sorted(folder.glob(f"{name}_from*.csv"))
        if files:
            rows = pd.concat([pd.read_csv(f) for f in files]).drop_duplicates("replicate")
            parts.append(rows[rows.replicate.between(FIRST, LAST)].assign(data=name))
    joined = pd.concat(parts).sort_values(["data", "replicate"])
    joined[["data", *[c for c in joined if c != "data"]]].to_csv(REPO / "reports" / "tables" / "more_stability_surveys.csv", index=False)
    joined["passed"] = (joined.rule_k > 1) & (joined[list(TESTS)].fillna(-1) >= MARK).all(axis=1)
    lowest = 1.0
    for name in (*WITHOUT, *WITH):
        d = joined[joined.data == name]
        if len(d):
            low, high = interval(int(d.passed.sum()), len(d))
            log(f"   {name:20s} {int(d.passed.sum()):3d} of {len(d):3d} = {d.passed.mean():4.0%} ({low:.0%} to {high:.0%})")
            lowest = min(lowest, d.passed.mean()) if name in WITHOUT else lowest
    missing = [n for n in WITHOUT if (joined.data == n).sum() < LAST - FIRST + 1]
    log(f"   lowest rate without subtypes {lowest:.0%}" + (f"; not complete: {', '.join(missing)}" if missing else ""))


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("run", "collect"), default="run")
    parser.add_argument("--model", choices=(*WITHOUT, *WITH))
    parser.add_argument("--replicates", type=int, default=LAST - FIRST + 1, help="surveys to run")
    parser.add_argument("--replicate-start", type=int, default=FIRST, help="number of the first survey")
    args = parser.parse_args()
    folder = args.results / "step60"
    folder.mkdir(parents=True, exist_ok=True)
    if args.part == "collect":
        return collect(folder)
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis([2025])
    make = planned.surveys_from(args.model, "partly", args.results / "cells", planned.cells_of(table), planned.cells_of(new), len(flags), args.seed)
    path = folder / f"{args.model}_from{args.replicate_start:03d}.csv"
    rows = pd.read_csv(path).to_dict("records") if path.exists() else []
    done = {int(row["replicate"]) for row in rows}
    for r in range(args.replicate_start, args.replicate_start + args.replicates):
        if r in done:
            continue
        rows.append(one_survey(*make(r), table, r, args.seed))
        pd.DataFrame(rows).to_csv(path, index=False)
        log(f"   {args.model} {r}: {rows[-1]['rule_k']} groups")
    return None


if __name__ == "__main__":
    main()

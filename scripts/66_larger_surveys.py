"""Step 66. Do groups without subtypes replicate more often in larger surveys?

A prediction from theory, written in docs/planned-procedure-plan.md (2026-12-29, 22:00 UTC) before the run: two models
for autism without subtypes, 3, 6 and 7 groups, surveys with 4 and 12 times the children. ``--collect`` joins the files
into reports/tables/larger_surveys.csv and adds the rates at the usual size from step 62.
"""

from __future__ import annotations

import importlib
import pickle

import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser

planned = importlib.import_module("40_planned_procedure")
MODELS, GROUPS, TIMES, SURVEYS, STARTS = ("three_scales", "three_scales_linked"), (3, 6, 7), (4, 12), 10, 20


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--model", choices=MODELS)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    folder = args.results / "step66"
    folder.mkdir(parents=True, exist_ok=True)
    if args.collect:
        usual = pd.read_csv(REPO / "reports" / "tables" / "number_of_groups.csv")
        usual = usual[(usual.condition == "autism") & usual.data.isin(MODELS) & usual.groups.isin(GROUPS)].assign(times=1)
        rows = pd.concat([usual.drop(columns="condition"), *(pd.read_csv(p) for p in sorted(folder.glob("*.csv")))])
        rows.to_csv(REPO / "reports" / "tables" / "larger_surveys.csv", index=False)
        passed = (rows[["Years", "2025", "Ages 6 to 11", "Ages 12 to 17"]] >= 0.65).all(axis=1)
        log((100 * passed.groupby([rows.data, rows.groups, rows.times]).mean()).unstack().round().to_string())
        return
    (table, flags), (new, _) = load_analysis(MAIN_YEARS), load_analysis([2025])
    models = pickle.loads((args.results / "cells" / f"{args.model}.pkl").read_bytes())["partly"]
    rows = []
    for times in TIMES:
        many, many_new = (pd.concat([t] * times, ignore_index=True) for t in (table, new))
        for r in range(SURVEYS):
            seed = 800_000_000 + MODELS.index(args.model) * 10_000_000 + times * 100_000 + r * 1_000
            X, X_new = (planned.draw(models, planned.cells_of(t), len(flags), seed + i) for i, t in ((0, many), (500, many_new)))
            for k in GROUPS:
                scores = {t: round(float(a), 4) for t, a in planned.tests(X, X_new, many, k, 0, STARTS).items()}
                rows.append({"data": args.model, "replicate": r, "groups": k, "times": times, **scores})
            pd.DataFrame(rows).to_csv(folder / f"{args.model}.csv", index=False)
        log(f"   {args.model}: {times} times done")


if __name__ == "__main__":
    main()

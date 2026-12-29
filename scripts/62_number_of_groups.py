"""Step 62. Does the number of groups decide whether groups replicate?

The rules of the paper choose their own number of groups. Here the number is set, from 2 to 8, in autistic children and
in children with ADHD, in samples of the same size. The plan and the readings are the entry of 2026-12-29 on the number
of groups in docs/planned-procedure-plan.md.

``--condition autism|adhd --model NAME``  surveys ``--first`` to ``--first`` + ``--count`` - 1 from one model, or from
                                          ``real``: random samples of the real children with ADHD (autism: the children)
Output: ``--results``/step62/<condition>_<model>_from<first>.csv, one row per survey and number of groups.
``--collect`` joins the files into reports/tables/number_of_groups.csv.
"""

from __future__ import annotations

import importlib
import pickle

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes.data import to_flag_matrix

planned = importlib.import_module("40_planned_procedure")
step55 = importlib.import_module("55_size_advice_adhd")
NUMBERS, STARTS = range(2, 9), 20
WITHOUT = ("three_scales", "three_scales_linked", "smooth_linked3", "four_scales", "smooth_linked4")
WITH = ("four_groups", "eight_groups", "linked_groups", "linked_second")
BETWEEN = ("free_scales", "free_linked3", "free_scales4", "free_linked4", "hybrid")
MODELS = {"autism": (*WITHOUT, *WITH, *BETWEEN), "adhd": (*WITHOUT[:4], "four_groups", "linked_groups")}


def seed_for(condition: str, model: str, survey: int) -> int:
    """A seed of its own for every survey, between those of the earlier steps and those of step 61."""
    place = MODELS[condition].index(model) + (20 if condition == "adhd" else 0)
    return 400_000_000 + place * 10_000_000 + survey * 100_000


def survey(condition: str, model: str, r: int, setting: tuple) -> tuple[np.ndarray, np.ndarray, pd.DataFrame]:
    """The children, the new children of 2025, and the table with their ages and years."""
    table, new, flags, models, everyone = setting
    if model == "real" and condition == "autism":
        return to_flag_matrix(table, flags), to_flag_matrix(new, flags), table
    if model == "real":
        rng, parts = np.random.default_rng([62, r]), []
        for frame, n in ((everyone[everyone.year < 2025], len(table)), (everyone[everyone.year == 2025], len(new))):
            parts.append(frame.iloc[np.sort(rng.choice(len(frame), n, replace=False))].reset_index(drop=True))
        return *(to_flag_matrix(p, flags) for p in parts), parts[0]
    seed = seed_for(condition, model, r)
    X, X_new = (planned.draw(models, planned.cells_of(t), len(flags), seed + more) for t, more in ((table, 0), (new, 40_000)))
    return X, X_new, table


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--condition", choices=tuple(MODELS))
    parser.add_argument("--model", choices=(*MODELS["autism"], "real"))
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    folder, home = args.results / "step62", args.results / "adhd"
    folder.mkdir(parents=True, exist_ok=True)
    if args.collect:
        rows = pd.concat([pd.read_csv(p) for p in sorted(folder.glob("*.csv"))]).sort_values(["condition", "data", "replicate", "groups"])
        if rows.duplicated(["condition", "data", "replicate", "groups"]).any():
            raise SystemExit("a survey is on file twice")
        rows.to_csv(REPO / "reports" / "tables" / "number_of_groups.csv", index=False)
        return
    if args.condition == "autism":
        (table, flags), (new, _), cells, everyone = load_analysis(MAIN_YEARS), load_analysis([2025]), args.results / "cells", None
    else:
        (table, new, _, flags), cells, everyone = step55.adhd_children(home, None, True, 0), home, pd.read_parquet(home / "sample.parquet")
    models = None if args.model == "real" else pickle.loads((cells / f"{args.model}.pkl").read_bytes())["partly"]
    rows, add = step55.saver(folder / f"{args.condition}_{args.model}_from{args.first:03d}.csv")
    done = {(int(r["replicate"]), int(r["groups"])) for r in rows}
    for r in range(args.first, args.first + args.count):
        X, X_new, own = survey(args.condition, args.model, r, (table, new, flags, models, everyone))
        for k in NUMBERS:
            if (r, k) not in done:
                scores = {t: round(float(a), 4) for t, a in planned.tests(X, X_new, own, k, 0, STARTS).items()}
                add({"condition": args.condition, "data": args.model, "replicate": r, "groups": k, **scores})
    log(f"   {args.condition}, {args.model}: {len(rows)} rows")


if __name__ == "__main__":
    main()

"""Step 45. Fifty more simulated surveys for the two analyses that choose the number of groups.

The plan is the last entry of docs/planned-procedure-plan.md. Settings and seeds
are those of steps 15 and 40. Three things are saved for each survey:

    the second rule's number of groups (K from 2 up to 8, stopping after two unstable K),
    and the four tests at that number and at four;
    BIC's number of groups (1 to 12), and the four tests at that number.

``--model`` picks the generating model and ``--surveys`` a range. A survey that
is already in the file is skipped, so a stopped run can be started again.
Output: ``--results``/cells/more_<model>.csv, one row per survey.
``--collect`` joins the files into reports/tables/more_surveys.csv.
"""

from __future__ import annotations

import importlib

import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes.lca_fast import fit_lca_fast

step15 = importlib.import_module("15_replication_calibration")
step40 = importlib.import_module("40_planned_procedure")
MODELS = (
    "four_groups",
    "eight_groups",
    "linked_groups",
    "three_scales",
    "four_scales",
    "three_scales_linked",
    "free_scales",
    "four_close",
    "six_groups",
    "hybrid",
)
TABLES = REPO / "reports" / "tables"
STARTS = {"four": 20, "rule": 20, "bic": 10}  # random starts per fit, as in steps 40 (designs), 15 and 40 (planned)


def one_survey(X, X_new, table, r: int, seed: int) -> dict:
    row: dict = {"replicate": r}

    def add(tag: str, k: int, pooled=None) -> None:
        scores = step40.tests(X, X_new, table, k, seed, STARTS[tag], pooled)
        row.update({f"{tag} {test}": round(a, 4) for test, a in scores.items()})

    add("four", 4)
    row["rule_k"], tried = step15.select_k(X, fit_lca_fast, k_max=8, n_starts=20, n_boot=50, boot_starts=5, seed=seed + r)
    row.update({f"least{k}": round(least, 4) for k, least in tried})
    add("rule", row["rule_k"])
    fits = {k: fit_lca_fast(X, k, n_starts=STARTS["bic"], seed=seed) for k in range(1, 13)}
    row["bic_k"] = min(fits, key=lambda k: fits[k].bic())
    add("bic", row["bic_k"], fits[row["bic_k"]])
    return row


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--model", choices=MODELS)
    parser.add_argument("--surveys", type=int, nargs=2, default=(50, 100), help="first survey and one past the last")
    parser.add_argument("--collect", action="store_true", help="join the saved files instead of running surveys")
    args = parser.parse_args()
    folder = args.results / "cells"
    if args.collect:
        parts = {m: folder / f"more_{m}.csv" for m in MODELS}
        joined = pd.concat({m: pd.read_csv(p) for m, p in parts.items() if p.exists()}, names=["data"]).droplevel(1).reset_index()
        joined.sort_values(["data", "replicate"]).to_csv(TABLES / "more_surveys.csv", index=False)
        log(joined.groupby("data").replicate.agg(["min", "max", "size"]).to_string())
        return
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis([2025])
    make = step40.surveys_from(args.model, "partly", folder, step40.cells_of(table), step40.cells_of(new), len(flags), args.seed)
    path = folder / f"more_{args.model}.csv"
    rows = pd.read_csv(path).to_dict("records") if path.exists() else []
    done = {int(row["replicate"]) for row in rows}
    for r in range(*args.surveys):
        if r in done:
            continue
        rows.append(one_survey(*make(r), table, r, args.seed))
        pd.DataFrame(rows).to_csv(path, index=False)
        log(f"   {args.model} {r}: rule {rows[-1]['rule_k']}, BIC {rows[-1]['bic_k']}")


if __name__ == "__main__":
    main()

"""Step 50. The paper's analysis in children with ADHD and without autism.

The plan is the entry "beyond autism" in docs/planned-procedure-plan.md. Children
aged 6 to 17 with current ADHD who were never told that they have autism, 2016 to
2024 and 2025, with all flags answered. ADHD itself is left out, so 17 diagnoses remain.

``--part data``              the sample (needs the raw survey files), saved in ``--results``/adhd
``--part real``              the real children through all four analyses, and the profiles of their four groups
``--part fit --model NAME``  the model that surveys are drawn from
``--part four --model NAME`` the four tests with four groups on 100 surveys
``--part all --model NAME``  all four analyses on the first 25 surveys (used with ``--variant third``)
``--part uneven``            three dimensions with an uneven spread that bunches as these children do (step 49)
``--part checks``            the BIC gap (eight classes or, merged, six, against three dimensions) and bunching: the children and 20 surveys of each model
``--variant merged``         the four overlapping diagnoses counted as one from the start
``--variant third``          children and surveys thinned to the size of the paper's sample
``--part collect``           reports/tables/adhd_{real,profiles,four,all}.csv
"""

from __future__ import annotations

import importlib

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, RAW_DIR, kept_flags, log, make_parser
from nsch_subtypes.config import load_config
from nsch_subtypes.data import AGE_MAX, AGE_MIN, NO, encode_flag, read_year, to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait
from nsch_subtypes.lca_fast import fit_lca_fast

planned = importlib.import_module("40_planned_procedure")
more = importlib.import_module("45_more_surveys")
merged_start = importlib.import_module("49_merged_from_the_start")
matched = importlib.import_module("44_matched_models")
linked = importlib.import_module("39_linked_groups")
merge, DEVELOPMENTAL = merged_start.merge, linked.DEVELOPMENTAL
TABLES = RAW_DIR.parents[1] / "reports" / "tables"
FIRST = ("three_scales", "four_scales", "four_groups")
ADDED = ("three_scales_linked", "free_scales", "linked_groups")  # after five new readers
NAMES = (*FIRST, *ADDED)


def children(years, flags: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The sample, and how many children remain after each step."""
    config = load_config()
    key = config.keys
    conditions = [c for c in config.included if c.name in flags]
    needed = [key["age"], key["sex"], key["asd_ever"], *(v for c in conditions for v in (c.ever, c.currently) if v)]
    tables, counts = [], []
    for year in years:
        frame = read_year(year, RAW_DIR, list(dict.fromkeys(needed)))
        frame = frame[frame[key["age"]].between(AGE_MIN, AGE_MAX)]
        table = pd.DataFrame({"year": year, "age": frame[key["age"]].astype(int), "never autism": frame[key["asd_ever"]] == NO})
        for c in conditions:
            table[c.name] = encode_flag(frame, c)
        adhd = table[table["adhd"] == 1]
        clear = adhd[adhd["never autism"]]
        kept = clear.dropna()
        counts.append({"year": year, "aged 6 to 17": len(table), "current ADHD": len(adhd), "never told autism": len(clear), "all answered": len(kept)})
        tables.append(kept.drop(columns=["never autism", "adhd"]))
    return pd.concat(tables, ignore_index=True), pd.DataFrame(counts)


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("data", "real", "fit", "uneven", "four", "all", "checks", "collect"), required=True)
    parser.add_argument("--model", choices=NAMES)
    parser.add_argument("--variant", choices=("merged", "third"))
    parser.add_argument("--surveys", type=int, nargs=2, help="first survey and one past the last (default 0 100 for four, 0 25 for all)")
    args = parser.parse_args()
    home, seed = args.results / "adhd", args.seed
    folder = home / args.variant if args.variant else home
    folder.mkdir(parents=True, exist_ok=True)
    if args.part == "collect":
        for stem in ("four", "merged/four", "third/four", "third/all"):
            names = FIRST if stem.startswith("third") else NAMES
            joined = pd.concat({m: pd.read_csv(folder / f"{stem}_{m}.csv") for m in names}, names=["data"]).reset_index(level=0)
            stem = "all" if stem == "third/all" else "_".join(reversed(stem.split("/")))
            joined.to_csv(TABLES / f"adhd_{stem}.csv", index=False)
        for stem in ("checks", "merged/checks", "real", "merged/real", "third/real", "profiles", "sample"):
            pd.read_csv(folder / f"{stem}.csv").to_csv(TABLES / f"adhd_{'_'.join(reversed(stem.split('/')))}.csv", index=False)
        return
    if args.part == "data":
        table, counts = children([*MAIN_YEARS, 2025], kept_flags())
        table.to_parquet(folder / "sample.parquet")
        counts.to_csv(folder / "sample.csv", index=False)
        log(counts.to_string())
        return
    everyone = pd.read_parquet(home / "sample.parquet")
    flags = [c for c in everyone.columns if c not in ("year", "age")]
    table, new = (everyone[m].reset_index(drop=True) for m in (everyone.year < 2025, everyone.year == 2025))
    X, X_new = to_flag_matrix(table, flags), to_flag_matrix(new, flags)
    if args.variant == "merged":
        columns = [flags.index(f) for f in DEVELOPMENTAL]
        X, X_new = merge(X, columns), merge(X_new, columns)
        flags = [f for f in flags if f not in DEVELOPMENTAL] + ["any of four"]
    if args.variant == "third" and args.part != "fit":  # the models are those of the whole sample
        rng = np.random.default_rng(seed + 50)
        few, few_new = (np.sort(rng.choice(len(t), n, replace=False)) for t, n in ((table, 8891), (new, 1505)))
        table, new, X, X_new = table.iloc[few].reset_index(drop=True), new.iloc[few_new].reset_index(drop=True), X[few], X_new[few_new]
    models = home if args.variant == "third" else folder
    cell, cell_new = planned.cells_of(table), planned.cells_of(new)
    if args.part == "fit":
        block = [flags.index(f) for f in (*linked.BLOCKS["B"], "any of four") if f in flags]
        planned.part_cells(X, cell, args.model, block if args.model in ADDED else [], seed, folder)
    elif args.part == "uneven":
        merged_start.part_uneven(X, cell, seed, folder, (("free_scales", "three_scales"),))
    elif args.part == "checks":
        k = 6 if args.variant == "merged" else 8

        def check(name: str, r: int, data: np.ndarray) -> dict:
            gap = fit_lca_fast(data, k, n_starts=10, seed=seed).bic() - fit_latent_trait(data, n_dims=3, seed=seed).bic()
            return {"data": name, "replicate": r, "gap": round(gap, 2), "bunching": round(matched.bunching(data, seed), 3)}

        rows = [check("real", -1, X)]
        for name in NAMES:
            make = planned.surveys_from(name, "partly", models, cell, cell_new, len(flags), seed)
            rows += [check(name, r, make(r)[0]) for r in range(20)]
            pd.DataFrame(rows).to_csv(folder / "checks.csv", index=False)
            log(f"   {name}: " + pd.DataFrame(rows).query("data == @name")[["gap", "bunching"]].agg(["min", "median", "max"]).round(0).to_string())
        log(str(rows[0]))
    elif args.part == "real":
        row = more.one_survey(X, X_new, table, 0, seed)
        pd.DataFrame([row]).to_csv(folder / "real.csv", index=False)
        log(str(row))
        four = fit_lca_fast(X, 4, n_starts=20, seed=seed)
        order = np.argsort(-four.class_sizes)
        frame = pd.DataFrame(four.condition_rates[order], columns=flags).assign(share=four.class_sizes[order] / four.class_sizes.sum())
        frame.round(4).to_csv(folder / "profiles.csv", index=False)
        log(frame.T.round(2).to_string())
    else:
        make = planned.surveys_from(args.model, "partly", models, cell, cell_new, len(flags), seed)
        path = folder / f"{args.part}_{args.model}.csv"
        rows = pd.read_csv(path).to_dict("records") if path.exists() else []
        done = {int(row["replicate"]) for row in rows}
        for r in range(*(args.surveys or ((0, 100) if args.part == "four" else (0, 25)))):
            if r in done:
                continue
            data = make(r)
            if args.part == "four":
                scores = planned.tests(*data, table, 4, seed, more.STARTS["four"])
                rows.append({"replicate": r, **{t: round(a, 4) for t, a in scores.items()}})
            else:
                rows.append(more.one_survey(*data, table, r, seed))
            pd.DataFrame(rows).to_csv(path, index=False)
        log(f"   {args.part}, {args.model}: {len(rows)} surveys")


if __name__ == "__main__":
    main()

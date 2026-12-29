"""Step 63. Who the children with ADHD are, and what their five groups are.

Readers of the paper found that the ADHD sample was not described, and that the five groups chosen by the stability rule
were not shown. The sample is that of step 50, read again from the Census files with the columns that describe it; the
flags have to match those of step 50 row by row. Percentages and means use the survey weights, as in step 24; the groups
are formed without them, as in the paper.

Output, in reports/tables: ``adhd_by_group.csv`` (characteristics, all children and each of five groups) and
``adhd_group_profiles.csv`` (diagnosis rates in the four, five and six groups of all 27,340 children). With
``--part fits``, ``real_model_bic.csv``: BIC of the models with and without subtypes in both populations, fitted by the
code that the trial of step 55 used, so that the difference can be set beside the differences in its surveys.

    python scripts/63_describe_adhd.py --results results_cal
"""

from __future__ import annotations

import importlib

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, RAW_DIR, REPO, kept_flags, load_analysis, log, make_parser
from build_site_extras import design_mean
from nsch_subtypes.config import load_config
from nsch_subtypes.data import AGE_MAX, AGE_MIN, NO, encode_flag, read_year, to_flag_matrix
from nsch_subtypes.lca_fast import fit_lca_fast

step24 = importlib.import_module("24_describe_sample")
linked = importlib.import_module("39_linked_groups")
planned = importlib.import_module("40_planned_procedure")
MORE = ["k2q31c", "k2q31d", "sc_race_r", "sc_hispanic_r", *step24.IMPLICATES]
SEVERITY = {1: "ADHD rated mild", 2: "ADHD rated moderate", 3: "ADHD rated severe"}


def described_children(flags: list[str]) -> pd.DataFrame:
    """The children of step 50 (2016 to 2024), with what describes them."""
    config, tables = load_config(), []
    key = config.keys
    conditions = [c for c in config.included if c.name in flags]
    needed = [key[k] for k in ("age", "sex", "asd_ever", "weight", "stratum", "state")] + [v for c in conditions for v in (c.ever, c.currently) if v]
    for year in MAIN_YEARS:
        raw = read_year(year, RAW_DIR, list(dict.fromkeys([*needed, *MORE])))
        raw = raw[raw[key["age"]].between(AGE_MIN, AGE_MAX) & (raw[key["asd_ever"]] == NO)]
        t = pd.DataFrame({"year": year, "age": raw[key["age"]].astype(int)})
        for c in conditions:
            t[c.name] = encode_flag(raw, c)
        kept = (t["adhd"] == 1) & t.notna().all(axis=1)
        t, raw = t[kept].drop(columns="adhd"), raw[kept]
        extra = (
            raw.reindex(columns=MORE)
            .add_prefix("raw_")
            .assign(boy=raw[key["sex"]] == 1, weight=raw[key["weight"]].astype(float), state=raw[key["state"]], stratum=raw[key["stratum"]])
        )
        tables.append(pd.concat([t, extra], axis=1))
    return pd.concat(tables, ignore_index=True)


def characteristics(frame: pd.DataFrame, count: np.ndarray, group: np.ndarray, names: list[str]) -> pd.DataFrame:
    raw = frame.filter(like="raw_").rename(columns=lambda c: c.removeprefix("raw_"))
    race, rows = step24.race_ethnicity(raw), []
    traits = {"Boys": frame["boy"].astype(float), "Takes medicine for ADHD": raw["k2q31d"].map({1: 1.0, 2: 0.0})}
    traits |= {label: raw["k2q31c"].eq(v).astype(float).where(raw["k2q31c"].notna()) for v, label in SEVERITY.items()}
    traits |= {level: race.eq(level).astype(float).where(race.notna()) for level in sorted(race.dropna().unique())}
    for g, name in [(None, "All children"), *enumerate(names)]:
        inside = np.ones(len(frame), dtype=bool) if g is None else group == g
        here = {"group": name, "children": int(inside.sum())}
        rows.append(
            {**here, "trait": "Share of US children with ADHD", **design_mean(frame.assign(_y=inside.astype(float)), "_y", np.ones(len(frame), dtype=bool))}
        )
        for trait, y in traits.items():
            rows.append({**here, "trait": trait, **design_mean(frame.assign(_y=y), "_y", inside)})
        for label, low, high in step24.POVERTY:
            per = []
            for c in (c for c in step24.IMPLICATES if raw[c].notna().any()):
                y = ((raw[c] >= low) & (raw[c] < high)).astype(float).where(raw[c].notna())
                per.append(design_mean(frame.assign(_y=y), "_y", inside))
            rows.append({**here, "trait": label, **per[0], "share": float(np.mean([p["share"] for p in per]))})
        for trait, column in (("Mean age", frame["age"].to_numpy(float)), ("Mean number of the 17 diagnoses", count.astype(float))):
            rows.append({**here, "trait": trait, "share": float(np.average(column[inside], weights=frame["weight"][inside])), "n": int(inside.sum())})
    return pd.DataFrame(rows)


def model_bic(X: np.ndarray, flags: list[str], seed: int) -> list[dict]:
    block = [flags.index(f) for f in linked.BLOCKS["B"] if f in flags]
    rows = [{"kind": "with", "model": f"{k} groups", "bic": fit_lca_fast(X, k, n_starts=20, seed=seed).bic()} for k in range(2, 13)]
    for name in ("linked_groups", "three_scales", "four_scales", "three_scales_linked"):
        rows.append({"kind": "with" if name == "linked_groups" else "without", "model": name, "bic": planned.fit_everyone(X, name, block, seed).bic()})
    return rows


def fits_part(before: pd.DataFrame, flags: list[str], seed: int) -> None:
    children, autism_flags = load_analysis(MAIN_YEARS)
    samples = {"autism": (to_flag_matrix(children, autism_flags), autism_flags), "adhd": (to_flag_matrix(before, flags), flags)}
    out = pd.DataFrame([{"population": p, **r} for p, (X, names) in samples.items() for r in model_bic(X, names, seed)])
    out["bic"] = out.bic.round(1)
    out.to_csv(REPO / "reports" / "tables" / "real_model_bic.csv", index=False)
    log(out.to_string())


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("describe", "fits"), default="describe")
    args = parser.parse_args()
    before = pd.read_parquet(args.results / "adhd" / "sample.parquet").query("year < 2025").reset_index(drop=True)
    flags = [c for c in before.columns if c not in ("year", "age")]
    if args.part == "fits":
        return fits_part(before, flags, args.seed)
    frame = described_children([*flags, "adhd"])
    if not (frame[before.columns].astype(int).to_numpy() == before.astype(int).to_numpy()).all():
        raise SystemExit("the children are not those of step 50")
    if set(flags) != set(kept_flags()) - {"adhd"}:
        raise SystemExit("the diagnoses are not those of the paper")
    X, tables = to_flag_matrix(frame, flags), REPO / "reports" / "tables"
    profiles = []
    for k in (4, 5, 6):
        fit = fit_lca_fast(X, k, n_starts=20, seed=args.seed)
        profiles += [{"groups": k, "group": g, "share": fit.class_sizes[g], **dict(zip(flags, fit.condition_rates[g], strict=True))} for g in range(k)]
        if k == 5:
            group = fit.labels
    pd.DataFrame(profiles).round(4).to_csv(tables / "adhd_group_profiles.csv", index=False)
    out = characteristics(frame, X.sum(axis=1), group, [f"Group {g}" for g in range(5)])
    out.round(4).to_csv(tables / "adhd_by_group.csv", index=False)
    log(pd.DataFrame(profiles).round(2).T.to_string())
    log(out.pivot(index="trait", columns="group", values="share").round(2).to_string())


if __name__ == "__main__":
    main()

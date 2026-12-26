"""Step 24. Who the children are, by group, and missed care by count within each group.

Why this step exists
--------------------
The groups sort children by their reported diagnoses only. Readers need to
know who is in the sample and in each group (race and ethnicity, health
insurance, household income) before reading any rate by group, and the
missed-care result needs one more cut: does missed care rise with the number
of diagnoses inside each group, as it does overall?

What happens here
-----------------
1. Read race, Hispanic origin, insurance type and the family poverty ratio
   for every studied child from the Census files (``data/raw``), matched on
   survey year and household ID. These columns are read here only; they never
   enter the models.
2. Weighted shares (survey weights, design-based 95% intervals, as on the
   site) of each category, for all 8,891 children and within each group.
   The poverty ratio is multiply imputed by the Census Bureau; each band's
   share is the average over the implicates present (six in most years), and
   the interval is that of the first implicate.
3. Missed care (went without needed health care in the past year), weighted,
   by number of diagnoses (0 to 1, 2 to 3, 4 to 5, 6 or more) within each
   group.

Writes, under ``--tables`` (default ``reports/tables``)::

    sample_by_group.csv          characteristic, level, group, share, interval, unweighted n
    forgone_care_by_group_count.csv   group, count band, share, interval, n

Usage::

    python scripts/24_describe_sample.py --results results_k4
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, RAW_DIR, REPO, load_analysis, load_lca_fit, log, make_parser
from build_site_extras import design_mean, site_order
from nsch_subtypes.data import read_year, to_flag_matrix

GROUPS = ["Fewer reported diagnoses", "Developmental and language", "Mental health and behavior", "Both kinds"]
IMPLICATES = [f"fpl_i{i}" for i in range(1, 7)]
COLUMNS = ["year", "hhid", "sc_race_r", "sc_hispanic_r", "instype", *IMPLICATES]


def race_ethnicity(raw: pd.DataFrame) -> pd.Series:
    """Five categories: Hispanic of any race, then non-Hispanic White, Black, Asian, and other or more than one race."""
    out = pd.Series("Other or more than one race, non-Hispanic", index=raw.index, dtype="object")
    out[raw["sc_race_r"] == 1] = "White, non-Hispanic"
    out[raw["sc_race_r"] == 2] = "Black, non-Hispanic"
    out[raw["sc_race_r"] == 4] = "Asian, non-Hispanic"
    out[raw["sc_hispanic_r"] == 1] = "Hispanic"
    out[raw["sc_race_r"].isna() & raw["sc_hispanic_r"].isna()] = np.nan
    return out


INSURANCE = {1: "Public only", 2: "Private only", 3: "Public and private", 4: "Insured, type not given", 5: "Not insured"}
POVERTY = [("Below 100% of the poverty line", 0, 100), ("100% to 199%", 100, 200), ("200% to 399%", 200, 400), ("400% or more", 400, np.inf)]


def read_characteristics(table: pd.DataFrame, raw_dir: Path) -> pd.DataFrame:
    """The extra columns for the studied children, in the order of ``table``."""
    pieces = []
    for year in sorted(table["year"].unique()):
        raw = read_year(int(year), raw_dir, COLUMNS)
        raw["hhid"] = raw["hhid"].astype("int64")
        pieces.append(raw)
    raw = pd.concat(pieces, ignore_index=True)
    merged = table[["year", "hhid"]].merge(raw, on=["year", "hhid"], how="left", validate="one_to_one")
    if merged["sc_race_r"].isna().all():
        raise SystemExit("no child matched the Census files; check data/raw")
    return merged


def shares(frame: pd.DataFrame, column: str, levels: list[str], inside: np.ndarray, label: str, group: str) -> list[dict]:
    rows = []
    for level in levels:
        frame["_y"] = np.where(frame[column].isna(), np.nan, (frame[column] == level).astype(float))
        rows.append({"characteristic": label, "level": level, "group": group, **design_mean(frame, "_y", inside)})
    return rows


def children_by_group(frame: pd.DataFrame, group: np.ndarray, count: np.ndarray) -> pd.DataFrame:
    """Age, sex, parent-rated severity and number of diagnoses, weighted to US autistic children, for all children and each group."""
    everyone = np.ones(len(frame), dtype=bool)
    frame = frame.assign(_count=count.astype(float), _age=frame["age"].astype(float))
    traits = {
        "Aged 6 to 11 years": (frame["age"] <= 11, None),
        "Boys": (frame["sex"] == "male", frame["sex"]),
        "Autism rated mild": (frame["severity"] == "mild", frame["severity"]),
        "Autism rated moderate": (frame["severity"] == "moderate", frame["severity"]),
        "Autism rated severe": (frame["severity"] == "severe", frame["severity"]),
    }
    rows = []
    for g, name in [(None, "All children"), *enumerate(GROUPS)]:
        inside = everyone if g is None else group == g
        here = {"group": name, "children": int(inside.sum())}
        for trait, (yes, known) in traits.items():
            frame["_y"] = yes.astype(float) if known is None else np.where(known.isna(), np.nan, yes.astype(float))
            rows.append({**here, "trait": trait, **design_mean(frame, "_y", inside)})
        for trait, column in (("Mean age", "_age"), ("Mean number of the 18 diagnoses", "_count")):
            part = frame[inside]
            rows.append({**here, "trait": trait, "share": float(np.average(part[column], weights=part["weight"])), "n": len(part)})
    return pd.DataFrame(rows)


def main() -> None:
    parser = make_parser("Describe the sample by group, and missed care by count within group", backend=False)
    parser.add_argument("--raw", type=Path, default=RAW_DIR, help="where the Census files live")
    parser.add_argument("--tables", type=Path, default=REPO / "reports" / "tables", help="where the two tables go")
    parser.add_argument("--only-basics", action="store_true", help="write children_by_group.csv, which needs no Census files, and stop")
    args = parser.parse_args()

    table, flags = load_analysis(MAIN_YEARS)
    table = table.reset_index(drop=True)
    X = to_flag_matrix(table, flags)
    four = load_lca_fit(args.results, 4, table, flags)
    group = site_order(four.condition_rates, flags)[four.labels]
    children_by_group(table.copy(), group, X.sum(axis=1)).round(4).to_csv(args.tables / "children_by_group.csv", index=False)
    if args.only_basics:
        return
    extra = read_characteristics(table, args.raw)

    frame = table.copy()
    frame["race_ethnicity"] = race_ethnicity(extra).to_numpy()
    frame["insurance"] = extra["instype"].map(INSURANCE).to_numpy()
    implicates = [c for c in IMPLICATES if extra[c].notna().any()]
    log(f"{len(table)} children; poverty implicates present: {len(implicates)}")

    rows = []
    for g, name in [(None, "All children"), *enumerate(GROUPS)]:
        inside = np.ones(len(frame), dtype=bool) if g is None else group == g
        rows += shares(frame, "race_ethnicity", sorted(frame["race_ethnicity"].dropna().unique()), inside, "Race and ethnicity", name)
        rows += shares(frame, "insurance", [v for v in INSURANCE.values() if (frame["insurance"] == v).any()], inside, "Health insurance", name)
        for label, low, high in POVERTY:
            per = []
            for c in implicates:
                frame["_y"] = np.where(extra[c].isna(), np.nan, ((extra[c] >= low) & (extra[c] < high)).astype(float))
                per.append(design_mean(frame, "_y", inside))
            first = per[0]
            rows.append(
                {
                    "characteristic": "Household income",
                    "level": label,
                    "group": name,
                    "share": float(np.mean([p["share"] for p in per])),
                    "low": first["low"],
                    "high": first["high"],
                    "n": first["n"],
                }
            )
    sample = pd.DataFrame(rows)
    sample.to_csv(args.tables / "sample_by_group.csv", index=False)

    frame["y_forgone"] = np.where(frame["forgone_care"].isna(), np.nan, (frame["forgone_care"] == "yes").astype(float))
    count = X.sum(axis=1)
    bands = [("0 or 1", count <= 1), ("2 or 3", (count >= 2) & (count <= 3)), ("4 or 5", (count >= 4) & (count <= 5)), ("6 or more", count >= 6)]
    care = []
    for g, name in enumerate(GROUPS):
        for band, mask in bands:
            inside = (group == g) & mask
            if inside.sum() >= 30:  # too few children for a stable weighted share
                care.append({"group": name, "count": band, **design_mean(frame, "y_forgone", inside)})
            else:
                care.append({"group": name, "count": band, "share": np.nan, "low": np.nan, "high": np.nan, "n": int(inside.sum())})
    care = pd.DataFrame(care)
    care.to_csv(args.tables / "forgone_care_by_group_count.csv", index=False)

    log(sample[sample["group"] == "All children"].round(3).to_string(index=False))
    log(care.round(3).to_string(index=False))
    log(f"wrote sample_by_group.csv and forgone_care_by_group_count.csv to {args.tables}")


if __name__ == "__main__":
    main()

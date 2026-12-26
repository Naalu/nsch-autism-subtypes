"""Step 29. Who are the children left out for a blank answer?

Why this step exists
--------------------
The models need an answer to all 18 diagnosis questions, so children with
any blank are dropped: 819 of the 9,710 selected in 2016 to 2024. If those
children differ from the ones kept, the groups and scales describe a
selected sample. This step compares the two sets on what the survey records
for both.

What happens here
-----------------
For the kept and the dropped children the table gives, unweighted and
weighted by the survey weight: mean age, the share of girls, the share in
each age band and era, the parent's severity rating, and the mean number of
"yes" answers among the diagnosis questions each child did answer. It also
counts how many questions the dropped children left blank and which
questions are blank most often.

Outputs::

    reports/tables/dropped_children.csv        kept against dropped, one row per measure
    reports/tables/dropped_children_blanks.csv  blanks per question among the dropped

Usage::

    uv run python scripts/29_dropped_children.py    # seconds
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from _common import ANALYSIS_PATH, MAIN_YEARS, REPO, kept_flags, log

TABLES = REPO / "reports" / "tables"


def share(mask: pd.Series, weight: pd.Series | None = None) -> float:
    """Share of rows where ``mask`` is true, weighted if a weight is given; rows where mask is missing are left out."""
    known = mask.notna()
    values = mask[known].astype(float)
    if weight is None:
        return float(values.mean())
    return float(np.average(values, weights=weight[known]))


def describe(children: pd.DataFrame, flags: list[str]) -> dict[str, tuple[float, float]]:
    """Each measure as (unweighted, weighted)."""
    w = children["weight"]
    answered_yes = children[flags].sum(axis=1) / children[flags].notna().sum(axis=1).clip(lower=1)
    measures = {
        "mean age (years)": (float(children["age"].mean()), float(np.average(children["age"], weights=w))),
        "girls": (share(children["sex"] == "female"), share(children["sex"] == "female", w)),
        "ages 6 to 11": (share(children["age"] <= 11), share(children["age"] <= 11, w)),
        "surveyed 2022 to 2024": (share(children["year"] >= 2022), share(children["year"] >= 2022, w)),
        "share of answered diagnosis questions that are yes": (float(answered_yes.mean()), float(np.average(answered_yes, weights=w))),
    }
    severity = children["severity"].where(children["severity"].notna())
    for level in ("mild", "moderate", "severe"):
        measures[f"parent rates autism {level}"] = (share(severity.eq(level).where(severity.notna())), share(severity.eq(level).where(severity.notna()), w))
    return measures


def main() -> None:
    flags = kept_flags()
    table = pd.read_parquet(ANALYSIS_PATH)
    table = table[table["year"].isin(list(MAIN_YEARS))]
    complete = table[flags].notna().all(axis=1)
    kept, dropped = table[complete], table[~complete]
    log(f"   {len(table):,} selected, {len(kept):,} kept, {len(dropped):,} dropped; severity levels: {sorted(table['severity'].dropna().unique())}")

    rows = []
    kept_measures, dropped_measures = describe(kept, flags), describe(dropped, flags)
    for name in kept_measures:
        rows.append(
            {
                "measure": name,
                "kept": round(kept_measures[name][0], 4),
                "dropped": round(dropped_measures[name][0], 4),
                "kept (weighted)": round(kept_measures[name][1], 4),
                "dropped (weighted)": round(dropped_measures[name][1], 4),
            }
        )
    rows.append({"measure": "children", "kept": len(kept), "dropped": len(dropped)})
    blanks_per_child = dropped[flags].isna().sum(axis=1)
    rows.append({"measure": "dropped children with exactly one blank", "dropped": int((blanks_per_child == 1).sum())})
    rows.append({"measure": "dropped children with all 18 blank", "dropped": int((blanks_per_child == len(flags)).sum())})
    rows.append({"measure": "median blanks per dropped child", "dropped": float(blanks_per_child.median())})
    summary = pd.DataFrame(rows)
    summary.to_csv(TABLES / "dropped_children.csv", index=False)
    by_question = dropped[flags].isna().sum().sort_values(ascending=False).rename("dropped children with this question blank").rename_axis("question")
    by_question.to_csv(TABLES / "dropped_children_blanks.csv")
    log(summary.to_string(index=False))
    log(by_question.head(6).to_string())
    log(f"wrote dropped_children.csv and dropped_children_blanks.csv to {TABLES}")


if __name__ == "__main__":
    main()

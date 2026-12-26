"""Step 36. Lew and Xian 2019: does the class label predict better than a count of adversities?

Why this step exists
--------------------
The paper relates its four adversity classes to anxiety and depression and
reads the differences between classes as evidence that the type of
adversity matters. A simpler summary is the number of adversities a child
has had. This step asks which predicts the paper's two outcomes better on
children the model has not seen, and whether the label adds anything once
the count is known (step 4 of ``docs/reanalysis-plan.md``).

What happens here
-----------------
1. Take the 17,170 children of the class model (step 32) with the class
   each was assigned by the four-class model (step 34's fit, the published
   one), and count each child's "yes" answers (1 to 9).
2. Outcomes, as in the paper: ever told the child has anxiety or depression
   (any), and both.
3. Four logistic regressions per outcome, each with the paper's covariates:
   covariates only; plus the count; plus the class label; plus both.
4. Five-fold cross-validation: fit on four fifths, score the log loss on
   the fifth. The same folds are used for every model.

Judged by the plan's rule: the label "adds to the count" only if the model
with both has a lower cross-validated loss than the count alone by more than
the fold-to-fold standard error of the difference.

The paper's regressions were survey-weighted and used children with no
adversity as the reference class. Here the models are unweighted (as fixed
in the plan) and include only children with at least one adversity, where
both the label and the count vary.

Outputs::

    reports/tables/lew2019_label_vs_count.csv        loss of each model, per outcome
    reports/tables/lew2019_label_vs_count_folds.csv  loss in every fold
    reports/tables/lew2019_outcome_sample.csv        children kept and covariates used

Usage::

    uv run python scripts/36_lew2019_label_vs_count.py     # under a minute; needs steps 32 and 34
"""

from __future__ import annotations

import argparse
import importlib

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold

from _common import INTERIM_DIR, RAW_DIR, REPO, RESULTS_DIR, log
from nsch_subtypes.data import find_dta

step32 = importlib.import_module("32_reproduce_lew2019")
TABLES = REPO / "reports" / "tables"
# The paper's covariates and the 2016 variable each comes from.
COVARIATES = {
    "sex": "sc_sex",
    "age": "sc_age_years",
    "race or ethnicity": "sc_hispanic_r, sc_race_r",
    "parent's rating of child's health": "k2q01",
    "needed health care not received": "k4q27",
    "currently insured": "currcov",
    "birth order": "agepos4",
    "family type": "family",
    "income relative to poverty": "fpl_i1",
    "people in household": "hhcount",
    "parent born in the United States": "a1_born",
    "parent employed 50 of 52 weeks": "a1_k11q50_r",
    "parent's mental health": "a1_menthealth",
}
RAW_COLUMNS = [
    "hhid",
    "sc_sex",
    "sc_age_years",
    "sc_hispanic_r",
    "sc_race_r",
    "k2q01",
    "k4q27",
    "currcov",
    "agepos4",
    "family",
    "fpl_i1",
    "hhcount",
    "a1_born",
    "a1_k11q50_r",
    "a1_menthealth",
    "k2q32a",
    "k2q33a",
]


def three_levels(column: pd.Series) -> pd.Series:
    """Five-point health ratings as the paper groups them: excellent; very good or good; fair or poor."""
    return column.map({1: "excellent", 2: "good", 3: "good", 4: "fair or poor", 5: "fair or poor"})


def covariate_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """One column per covariate, categorical ones as labels; missing where the parent gave no valid answer."""
    out = pd.DataFrame(index=raw.index)
    out["female"] = raw["sc_sex"].map({1: 0.0, 2: 1.0})
    out["age"] = raw["sc_age_years"].astype(float)
    race = pd.Series("other", index=raw.index).where(raw["sc_race_r"].notna())
    race = race.mask(raw["sc_race_r"].eq(1), "white").mask(raw["sc_race_r"].eq(2), "black").mask(raw["sc_hispanic_r"].eq(1), "hispanic")
    out["race"] = race.where(raw["sc_hispanic_r"].notna())
    out["child_health"] = three_levels(raw["k2q01"])
    out["unmet_care"] = raw["k4q27"].map({1: 1.0, 2: 0.0})
    out["insured"] = raw["currcov"].map({1: 1.0, 2: 0.0})
    out["birth_order"] = raw["agepos4"].map({1: "only child", 2: "oldest", 3: "second", 4: "third", 5: "fourth or later"})
    out["family"] = raw["family"].map(
        {
            1: "two parents, married",
            3: "two parents, married",
            2: "two parents, unmarried",
            4: "two parents, unmarried",
            5: "single mother",
            6: "single mother",
            7: "other",
            8: "other",
        }
    )
    out["poverty"] = pd.cut(
        raw["fpl_i1"], [0, 50, 99, 199, 399, 1000], labels=["50 or less", "51-99", "100-199", "200-399", "400 or more"], include_lowest=True
    ).astype(object)
    out["household_size"] = raw["hhcount"].astype(float)
    out["parent_born_us"] = raw["a1_born"].map({1: 1.0, 2: 0.0})
    out["parent_employed"] = raw["a1_k11q50_r"].map({1: 1.0, 2: 0.0})
    out["parent_mental_health"] = three_levels(raw["a1_menthealth"])
    return out


def cross_validated_losses(designs: dict[str, np.ndarray], y: np.ndarray, n_folds: int, seed: int) -> pd.DataFrame:
    """Log loss of each design in each fold; rows are folds, columns are models."""
    folds = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    rows = []
    for train, test in folds.split(np.zeros(len(y)), y):
        row = {}
        for name, design in designs.items():
            mean, spread = design[train].mean(axis=0), design[train].std(axis=0)
            spread[spread == 0] = 1.0
            model = LogisticRegression(C=np.inf, max_iter=5000, tol=1e-8).fit((design[train] - mean) / spread, y[train])
            p = np.clip(model.predict_proba((design[test] - mean) / spread)[:, 1], 1e-12, 1 - 1e-12)
            row[name] = float(-(y[test] * np.log(p) + (1 - y[test]) * np.log(1 - p)).mean())
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--seed", type=int, default=3600)
    parser.add_argument(
        "--sample", choices=["at-least-one", "all"], default="at-least-one", help="the paper's class-model sample, or all children (added later; see the plan)"
    )
    args = parser.parse_args()
    tag = "" if args.sample == "at-least-one" else "_all"

    sample = pd.read_parquet(INTERIM_DIR / "lew2019_sample.parquet")
    models = np.load(RESULTS_DIR / "lew2019_models.npz", allow_pickle=False)
    names = step32.name_classes(models["condition_rates"])
    sample["label"] = [names[c] for c in models["labels"]]
    sample["count"] = sample[list(step32.ITEMS)].eq(1).sum(axis=1)
    raw = pd.read_stata(find_dta(step32.YEAR, RAW_DIR), columns=[*RAW_COLUMNS, *step32.ITEMS.values()], convert_categoricals=False)
    reference = "divorce only"  # the largest of the four groups
    if args.sample == "all":
        # As the paper set its regressions up: children with no adversity are a fifth level, and the reference.
        coded = step32.code_items(raw)
        everyone = raw.loc[raw["sc_age_years"].between(6, 17) & ~coded.isna().all(axis=1), ["hhid"]].copy()
        everyone["count"] = coded.loc[everyone.index].eq(1).sum(axis=1)
        sample = everyone.merge(sample[["hhid", "label"]], on="hhid", how="left", validate="one_to_one")
        sample["label"] = sample["label"].fillna("no adversity")
        reference = "no adversity"
    merged = sample[["hhid", "label", "count"]].merge(raw, on="hhid", how="left", validate="one_to_one")
    covariates = covariate_frame(merged)
    anxiety, depression = merged["k2q33a"].map({1: 1.0, 2: 0.0}), merged["k2q32a"].map({1: 1.0, 2: 0.0})
    outcomes = {
        "any anxiety or depression": ((anxiety == 1) | (depression == 1))
        .astype(float)
        .where((anxiety == 1) | (depression == 1) | (anxiety.notna() & depression.notna())),
        "both anxiety and depression": ((anxiety == 1) & (depression == 1)).astype(float).where(anxiety.notna() & depression.notna()),
    }

    base = pd.get_dummies(covariates, drop_first=True, dtype=float)
    base = base.where(covariates.notna().all(axis=1))  # get_dummies turns a missing category into all zeros; keep it missing
    label_dummies = pd.get_dummies(merged["label"], dtype=float).drop(columns=reference)
    flow, summaries, fold_tables = [], [], []
    for outcome, y in outcomes.items():
        keep = (y.notna() & base.notna().all(axis=1)).to_numpy()
        yk = y[keep].to_numpy()
        designs = {
            "covariates only": base[keep].to_numpy(),
            "count": np.column_stack([base[keep].to_numpy(), merged.loc[keep, "count"].to_numpy(dtype=float)]),
            "class label": np.column_stack([base[keep].to_numpy(), label_dummies[keep].to_numpy()]),
            "both": np.column_stack([base[keep].to_numpy(), merged.loc[keep, "count"].to_numpy(dtype=float), label_dummies[keep].to_numpy()]),
        }
        losses = cross_validated_losses(designs, yk, args.folds, args.seed)
        fold_tables.append(losses.assign(outcome=outcome, fold=range(1, args.folds + 1)))
        flow.append(
            {
                "outcome": outcome,
                "children": len(sample),
                "with outcome and every covariate": int(keep.sum()),
                "with the outcome (%)": round(100 * yk.mean(), 1),
            }
        )

        def compare(a: str, b: str, losses=losses) -> tuple[float, float]:
            difference = losses[a] - losses[b]
            return float(difference.mean()), float(difference.std(ddof=1) / np.sqrt(len(difference)))

        label_minus_count, se_lc = compare("class label", "count")
        both_minus_count, se_bc = compare("both", "count")
        both_minus_label, se_bl = compare("both", "class label")
        summaries.append(
            {
                "outcome": outcome,
                "children": int(keep.sum()),
                **{f"loss, {name}": round(float(losses[name].mean()), 5) for name in designs},
                "label minus count": round(label_minus_count, 5),
                "label minus count, SE": round(se_lc, 5),
                "label minus count (%)": round(100 * label_minus_count / float(losses["count"].mean()), 2),
                "both minus count": round(both_minus_count, 5),
                "both minus count, SE": round(se_bc, 5),
                "label adds to the count": bool(both_minus_count < -se_bc),
                "both minus label": round(both_minus_label, 5),
                "both minus label, SE": round(se_bl, 5),
                "count adds to the label": bool(both_minus_label < -se_bl),
            }
        )
    summary = pd.DataFrame(summaries)
    summary.to_csv(TABLES / f"lew2019_label_vs_count{tag}.csv", index=False)
    pd.concat(fold_tables).round(6).to_csv(TABLES / f"lew2019_label_vs_count_folds{tag}.csv", index=False)
    used = pd.DataFrame({"covariate": list(COVARIATES), "variable": list(COVARIATES.values())})
    pd.concat([pd.DataFrame(flow), used], axis=1).to_csv(TABLES / f"lew2019_outcome_sample{tag}.csv", index=False)
    log(pd.DataFrame(flow).to_string(index=False))
    log(summary.T.to_string())


if __name__ == "__main__":
    main()

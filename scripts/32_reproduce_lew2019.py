"""Step 32. Reproduce the four adversity classes of Lew and Xian 2019 from the public 2016 file.

Why this step exists
--------------------
``docs/reanalysis-plan.md`` (entry of 2026-12-24 adding this paper) puts a
published latent class analysis of this survey through the paper's
calibration. Before anything else is run on its data, the published
analysis has to be reproduced within the tolerances fixed in advance.

What the paper did
------------------
Lew and Xian 2019 (Child Psychiatry Hum Dev 50:668-680,
doi:10.1007/s10578-019-00871-y). National Survey of Children's Health 2016,
children aged 6 to 17 (35,718). A latent class model of nine yes-or-no
adverse childhood experiences, fitted in poLCA to the children with at
least one (17,170 across the four classes): income hardship only 2,797,
divorce only 7,235, mental illness or substance use 4,546, high adversity
overall 2,592. Children with none (18,086) were set aside.

What happens here
-----------------
1. Read the 2016 file, keep ages 6 to 17, code the nine items (income
   hardship is yes for "somewhat often" or "very often").
2. Keep every child except those with all nine answered "no" and those
   with all nine blank, which is what the paper's counts imply
   (35,718 - 18,086 - 17,170 = 462 left out). ``--complete-cases`` gives
   the first specification instead (all nine answered, at least one yes),
   which missed the published sample by 12.9%; see the plan's log.
3. Fit four classes (unweighted, ``--starts`` random starts), name each
   fitted class by its item probabilities and compare shares.
4. Fit one to seven classes and set our BIC beside the paper's Table 3.

The plan's rule: reproduced if the sample is within 1% of 17,170 and every
class share is within 2 percentage points of the published share.

Outputs::

    data/interim/lew2019_sample.parquet        the class-model sample (not in git)
    reports/tables/lew2019_sample_flow.csv     children at each stage, ours and published
    reports/tables/lew2019_classes.csv         the four classes: share, published share, item probabilities
    reports/tables/lew2019_class_fits.csv      BIC for 1 to 7 classes, ours and published
    results/lew2019_lca_k4.npz                 the fitted four-class model (not in git)

Usage::

    uv run python scripts/32_reproduce_lew2019.py     # about 10 minutes; needs the 2016 file (make download)
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from _common import INTERIM_DIR, RAW_DIR, REPO, RESULTS_DIR, log
from nsch_subtypes.data import find_dta
from nsch_subtypes.lca import fit_lca

TABLES = REPO / "reports" / "tables"
YEAR = 2016
# Our name -> Census variable. ace1 has four answers; the rest are 1 = yes, 2 = no.
ITEMS = {
    "income_hardship": "ace1",
    "divorce": "ace3",
    "death": "ace4",
    "jail": "ace5",
    "domestic_violence": "ace6",
    "neighborhood_violence": "ace7",
    "mental_illness": "ace8",
    "substance_use": "ace9",
    "discrimination": "ace10",
}
PUBLISHED_COUNTS = {
    "income hardship only": 2797,
    "divorce only": 7235,
    "mental illness or substance use": 4546,
    "high adversity overall": 2592,
}
PUBLISHED_N = sum(PUBLISHED_COUNTS.values())  # 17,170
PUBLISHED_AGED, PUBLISHED_NONE = 35718, 18086
PUBLISHED_BIC = {1: 133574.9, 2: 127101.2, 3: 125806.0, 4: 124547.6, 5: 124222.7, 6: 123891.7, 7: 123582.3}
SAMPLE_TOLERANCE, SHARE_TOLERANCE = 0.01, 0.02


def code_items(frame: pd.DataFrame) -> pd.DataFrame:
    """Nine columns of 1 (yes), 0 (no) or missing, coded as the paper describes."""
    coded = pd.DataFrame(index=frame.index)
    for name, variable in ITEMS.items():
        if variable == "ace1":
            coded[name] = frame[variable].map({1: 0.0, 2: 0.0, 3: 1.0, 4: 1.0})
        else:
            coded[name] = frame[variable].map({1: 1.0, 2: 0.0})
    return coded


def name_classes(condition_rates: np.ndarray) -> list[str]:
    """Match the four fitted classes to the published ones by their item probabilities."""
    rates = pd.DataFrame(condition_rates, columns=list(ITEMS))
    names: dict[int, str] = {}
    high = int(rates.mean(axis=1).idxmax())
    names[high] = "high adversity overall"
    rest = rates.drop(index=high)
    income = int(rest["income_hardship"].idxmax())
    names[income] = "income hardship only"
    rest = rest.drop(index=income)
    divorce = int(rest["divorce"].idxmax())
    names[divorce] = "divorce only"
    names[int(rest.drop(index=divorce).index[0])] = "mental illness or substance use"
    return [names[c] for c in range(4)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--starts", type=int, default=20, help="random starts for each latent class model")
    parser.add_argument("--complete-cases", action="store_true", help="first specification: only children with all nine items answered")
    args = parser.parse_args()
    suffix = "_complete_cases" if args.complete_cases else ""

    path = find_dta(YEAR, RAW_DIR)
    if path is None:
        raise SystemExit(f"the {YEAR} file is not in {RAW_DIR}; run scripts/01_select.py --years {YEAR} --download")
    raw = pd.read_stata(path, columns=["hhid", "sc_age_years", "fwc", *ITEMS.values()], convert_categoricals=False)
    aged = raw[raw["sc_age_years"].between(6, 17)]
    coded = code_items(aged)
    complete = coded.notna().all(axis=1)
    any_yes = coded.eq(1).any(axis=1)
    all_blank = coded.isna().all(axis=1)
    if args.complete_cases:  # the first specification in the plan, kept so its result can be rerun
        in_model = complete & any_yes
    else:  # the paper's counts: everyone except "all nine no" and "all nine blank"
        in_model = ~(complete & ~any_yes) & ~all_blank
    sample = pd.concat([aged[["hhid", "sc_age_years", "fwc"]], coded], axis=1)[in_model].reset_index(drop=True)
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    sample.to_parquet(INTERIM_DIR / f"lew2019_sample{suffix}.parquet", index=False)

    flow = pd.DataFrame(
        {
            "stage": [
                "aged 6 to 17",
                "all nine answered, none yes",
                "in the class model",
                "of those: all nine answered",
                "of those: some blank, at least one yes",
                "of those: some blank, none yes",
                "all nine blank",
            ],
            "ours": [
                len(aged),
                int((complete & ~any_yes).sum()),
                len(sample),
                int((in_model & complete).sum()),
                int((in_model & ~complete & any_yes).sum()),
                int((in_model & ~complete & ~any_yes).sum()),
                int(all_blank.sum()),
            ],
            "published": [PUBLISHED_AGED, PUBLISHED_NONE, PUBLISHED_N, np.nan, np.nan, np.nan, PUBLISHED_AGED - PUBLISHED_NONE - PUBLISHED_N],
        }
    )
    flow["difference (%)"] = (100 * (flow["ours"] - flow["published"]) / flow["published"]).round(2)
    flow.to_csv(TABLES / f"lew2019_sample_flow{suffix}.csv", index=False)
    log(flow.to_string(index=False))

    X = sample[list(ITEMS)].to_numpy(dtype=float)  # NaN marks a blank; fit_lca scores a child on the items answered
    n = len(X)
    four = fit_lca(X, n_classes=4, n_starts=args.starts, seed=0)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    np.savez(
        RESULTS_DIR / f"lew2019_lca_k4{suffix}.npz",
        class_sizes=four.class_sizes,
        condition_rates=four.condition_rates,
        flags=np.array(list(ITEMS)),
        labels=four.labels,
    )
    names = name_classes(four.condition_rates)
    weight = sample["fwc"].to_numpy()
    rows = []
    for c, name in enumerate(names):
        share = float((four.labels == c).mean())
        published = PUBLISHED_COUNTS[name] / PUBLISHED_N
        rows.append(
            {
                "class": name,
                "children": int((four.labels == c).sum()),
                "published children": PUBLISHED_COUNTS[name],
                "share": round(share, 4),
                "published share": round(published, 4),
                "difference (points)": round(100 * (share - published), 2),
                "model share": round(float(four.class_sizes[c]), 4),
                "weighted share": round(float(weight[four.labels == c].sum() / weight.sum()), 4),
                **{item: round(float(r), 3) for item, r in zip(ITEMS, four.condition_rates[c], strict=True)},
            }
        )
    classes = pd.DataFrame(rows).sort_values("published children", ascending=False)
    classes.to_csv(TABLES / f"lew2019_classes{suffix}.csv", index=False)
    log(classes.T.to_string())

    sample_ok = abs(n - PUBLISHED_N) <= SAMPLE_TOLERANCE * PUBLISHED_N
    shares_ok = bool((classes["difference (points)"].abs() <= 100 * SHARE_TOLERANCE).all())
    log(f"sample within 1%: {sample_ok}; every share within 2 points: {shares_ok}")
    log("REPRODUCED" if sample_ok and shares_ok else "NOT REPRODUCED under the plan's rule")

    # Not part of the rule: our BIC beside the paper's Table 3.
    fits = []
    for k in range(1, 8):
        fit = four if k == 4 else fit_lca(X, n_classes=k, n_starts=args.starts, seed=0)
        fits.append(
            {
                "classes": k,
                "log_likelihood": round(fit.log_likelihood, 2),
                "parameters": fit.n_parameters,
                "our BIC": round(fit.bic(), 1),
                "published BIC": PUBLISHED_BIC[k],
            }
        )
        pd.DataFrame(fits).to_csv(TABLES / f"lew2019_class_fits{suffix}.csv", index=False)
        log(str(fits[-1]))


if __name__ == "__main__":
    main()

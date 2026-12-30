"""Step 30. Reproduce the four classes of He et al. 2026 from the public 2023 file.

Why this step exists
--------------------
``docs/reanalysis-plan.md`` puts published latent class analyses of this
survey through the paper's calibration. Before anything else is run on a
paper's data, its analysis has to be reproduced: the same sample and the
same classes, within the tolerances the plan fixed in advance. This step is
that test for He et al. 2026 (General Psychiatry, doi:10.1002/gps3.70048).

What the paper did
------------------
National Survey of Children's Health 2023; children aged 6 to 17 with no
missing answer on nine mental health diagnoses or fifteen physical
conditions (30,556 of 33,638). A latent class model of the nine lifetime
("ever told") diagnoses, with developmental delay and intellectual
disability combined into one item; four classes chosen: low mental health
concerns 75.8%, developmental delay or intellectual disability with mixed
problems 8.0%, ADHD with behavioral problems 8.0%, emotional problems 8.2%.

What happens here
-----------------
1. Read the 2023 file, keep ages 6 to 17, and code each of the 24 items
   1 for yes, 0 for no, missing otherwise.
2. Keep children with all 24 answered and count each stage.
3. Fit latent class models with 1 to 8 classes to the nine diagnoses
   (unweighted, ``--starts`` random starts each).
4. At four classes, match each fitted class to a published one by its
   highest-probability diagnoses and compare the shares.

The plan's rule: reproduced if the sample is within 1% of 30,556 and every
class share is within 2 percentage points of the published share.

Outputs::

    data/interim/he2026_sample.parquet        the analysis sample (not in git)
    reports/tables/he2026_sample_flow.csv     children at each stage, ours and published
    reports/tables/he2026_item_blanks.csv     unanswered children per item
    reports/tables/he2026_class_fits.csv      log-likelihood and BIC for 1 to 8 classes
    reports/tables/he2026_classes.csv         the four classes: share, published share, item probabilities
    results/he2026_lca_k4.npz                 the fitted four-class model (not in git)

Usage::

    uv run python scripts/30_reproduce_he2026.py     # about 20 minutes, most of it the six- to eight-class fits; needs the 2023 file (make download)
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from _common import INTERIM_DIR, RAW_DIR, REPO, RESULTS_DIR, log
from nsch_subtypes.data import find_dta
from nsch_subtypes.lca import fit_lca

TABLES = REPO / "reports" / "tables"
YEAR = 2023

# The nine diagnoses of the class model: our name -> the Census "ever told" variable(s).
# Developmental delay and intellectual disability are one item in the paper.
MENTAL = {
    "adhd": ["k2q31a"],
    "autism": ["k2q35a"],
    "dev_delay_or_intellectual": ["k2q36a", "k2q60a"],
    "tourette": ["k2q38a"],
    "speech": ["k2q37a"],
    "learning": ["k2q30a"],
    "behavior": ["k2q34a"],
    "depression": ["k2q32a"],
    "anxiety": ["k2q33a"],
}
# The fifteen physical conditions, used here only for the paper's complete-case rule.
PHYSICAL = {
    "cerebral_palsy": "k2q61a",
    "epilepsy": "k2q42a",
    "headache": "headache",
    "concussion": "concussion",
    "heart": "heart",
    "breathing": "breathing",
    "digestive": "stomach",
    "swallowing": "swallowing",
    "blood": "blood",
    "autoimmune": "autoimmune",
    "allergies": "allergies",
    "asthma": "k2q40a",
    "blindness": "blindness",
    "deafness": "k2q43b",
    "chronic_pain": "physicalpain",
}
PUBLISHED_SAMPLE = {"all children": 55162, "aged 6 to 17": 33638, "all 24 items answered": 30556}
# Published class shares (their Results: n = 23,172, 2,435, 2,438 and 2,511 of 30,556).
PUBLISHED_SHARES = {
    "low mental health concerns": 0.758,
    "developmental delay or intellectual disability with mixed problems": 0.080,
    "ADHD with behavioral problems": 0.080,
    "emotional problems": 0.082,
}
SAMPLE_TOLERANCE, SHARE_TOLERANCE = 0.01, 0.02


def yes_no(column: pd.Series) -> pd.Series:
    """Census coding 1 = yes, 2 = no; anything else is missing."""
    return column.map({1: 1.0, 2: 0.0})


def name_class(rates: pd.Series, share: float) -> str:
    """Match a fitted class to a published one by its item probabilities."""
    if rates.max() < 0.25 and share > 0.5:
        return "low mental health concerns"
    if rates["dev_delay_or_intellectual"] >= max(rates["adhd"], rates["anxiety"], rates["depression"]):
        return "developmental delay or intellectual disability with mixed problems"
    if rates["adhd"] >= rates["anxiety"] and rates["behavior"] >= rates["depression"]:
        return "ADHD with behavioral problems"
    return "emotional problems"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--starts", type=int, default=20, help="random starts for each latent class model")
    args = parser.parse_args()

    path = find_dta(YEAR, RAW_DIR)
    if path is None:
        raise SystemExit(f"the {YEAR} file is not in {RAW_DIR}; run `make download` or scripts/01_select.py --years {YEAR} --download")
    census = sorted({v for vs in MENTAL.values() for v in vs} | set(PHYSICAL.values()))
    raw = pd.read_stata(path, columns=["hhid", "sc_age_years", "sc_sex", "fwc", "stratum", "fipsst", *census], convert_categoricals=False)
    aged = raw[raw["sc_age_years"].between(6, 17)]

    sample = aged[["hhid", "sc_age_years", "sc_sex", "fwc", "stratum", "fipsst"]].copy()
    for name, variables in MENTAL.items():
        answers = pd.concat([yes_no(aged[v]) for v in variables], axis=1)
        # Yes if any part is yes, no if every part is no, missing otherwise.
        sample[name] = np.where(answers.eq(1).any(axis=1), 1.0, np.where(answers.eq(0).all(axis=1), 0.0, np.nan))
    for name, variable in PHYSICAL.items():
        sample[name] = yes_no(aged[variable])
    items = [*MENTAL, *PHYSICAL]
    complete = sample[sample[items].notna().all(axis=1)].reset_index(drop=True)
    blanks = sample[items].isna().sum().rename("children aged 6 to 17 with no yes or no answer").rename_axis("item")
    blanks.reset_index().to_csv(TABLES / "he2026_item_blanks.csv", index=False)
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    complete.to_parquet(INTERIM_DIR / "he2026_sample.parquet", index=False)

    ours = {"all children": len(raw), "aged 6 to 17": len(aged), "all 24 items answered": len(complete)}
    flow = pd.DataFrame({"stage": list(ours), "ours": list(ours.values()), "published": [PUBLISHED_SAMPLE[s] for s in ours]})
    flow["difference (%)"] = (100 * (flow["ours"] - flow["published"]) / flow["published"]).round(2)
    flow.to_csv(TABLES / "he2026_sample_flow.csv", index=False)
    log(flow.to_string(index=False))

    X = complete[list(MENTAL)].to_numpy(dtype=int)
    four = fit_lca(X, n_classes=4, n_starts=args.starts, seed=0)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    np.savez(
        RESULTS_DIR / "he2026_lca_k4.npz",
        class_sizes=four.class_sizes,
        condition_rates=four.condition_rates,
        flags=np.array(list(MENTAL)),
        hhid=complete["hhid"].to_numpy(),
        labels=four.labels,
    )
    weight = complete["fwc"].to_numpy()
    rows = []
    for c in range(4):
        rates = pd.Series(four.condition_rates[c], index=list(MENTAL))
        share = float((four.labels == c).mean())
        name = name_class(rates, share)
        rows.append(
            {
                "class": name,
                "share": round(share, 4),
                "published share": round(PUBLISHED_SHARES[name], 4),
                "difference (points)": round(100 * (share - PUBLISHED_SHARES[name]), 2),
                "model share": round(float(four.class_sizes[c]), 4),
                "weighted share": round(float(weight[four.labels == c].sum() / weight.sum()), 4),
                **{item: round(float(rates[item]), 3) for item in MENTAL},
            }
        )
    classes = pd.DataFrame(rows).sort_values("share", ascending=False)
    classes.to_csv(TABLES / "he2026_classes.csv", index=False)
    log(classes.to_string(index=False))

    sample_ok = abs(len(complete) - PUBLISHED_SAMPLE["all 24 items answered"]) <= SAMPLE_TOLERANCE * PUBLISHED_SAMPLE["all 24 items answered"]
    names_ok = classes["class"].nunique() == 4
    shares_ok = names_ok and bool((classes["difference (points)"].abs() <= 100 * SHARE_TOLERANCE).all())
    log(f"sample within 1%: {sample_ok}; four distinct published classes matched: {names_ok}; every share within 2 points: {shares_ok}")
    log("REPRODUCED" if sample_ok and shares_ok else "NOT REPRODUCED under the plan's rule")

    # The other class counts come last: the eight-class fit takes most of the run.
    fits = {k: four if k == 4 else fit_lca(X, n_classes=k, n_starts=args.starts, seed=0) for k in range(1, 9)}
    pd.DataFrame(
        [{"classes": k, "log_likelihood": round(f.log_likelihood, 2), "parameters": f.n_parameters, "bic": round(f.bic(), 1)} for k, f in fits.items()]
    ).to_csv(TABLES / "he2026_class_fits.csv", index=False)
    log("BIC by number of classes: " + ", ".join(f"{k}: {f.bic():,.0f}" for k, f in fits.items()))


if __name__ == "__main__":
    main()

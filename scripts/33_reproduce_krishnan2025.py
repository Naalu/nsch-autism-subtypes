"""Step 33. Reproduce the three adversity classes of Krishnan and Orsmond 2025.

Why this step exists
--------------------
``docs/reanalysis-plan.md`` (entries of 2026-12-24) puts this published
latent class analysis through the paper's calibration, and requires the
published analysis to be reproduced first within tolerances fixed in
advance.

What the paper did
------------------
Krishnan and Orsmond 2025 (J Autism Dev Disord,
doi:10.1007/s10803-025-07104-3). National Survey of Children's Health 2021
and 2022, autistic youth aged 12 to 17 (parent says ever told and currently
has autism), leaving out 5 with every adversity item blank: 1,332 youth.
Twelve yes-or-no items, three classes chosen by lowest BIC in Mplus: Low
(737), Bullying and Discrimination (377), Household Disruption and
Community Violence (218).

The twelfth item
----------------
One of the twelve, unfair treatment because of sexual orientation or gender
identity (ACE12), was removed from the Census Bureau's public files in 2025.
This step therefore reads copies of the 2021 and 2022 files made before the
removal (see the plan's log for their source), from ``--archive-dir``. In
2021 the copy differs from the current file only by that column.

What happens here
-----------------
1. Read both years, keep the paper's youth, code the twelve items (income
   hardship is yes for "somewhat often" or "very often"; bullying is yes
   for "1-2 times per month" or more often).
2. Fit three classes (unweighted, blanks left in, ``--starts`` random
   starts), name them by their item probabilities, compare shares.
3. Beside the rule: item prevalences, the adversity count, and BIC at 1 to
   10 classes against the paper's Table 2.

The plan's rule: reproduced if the sample is within 1% of 1,332 and every
class share is within 2 percentage points of the published share.

Outputs::

    data/interim/krishnan2025_sample.parquet       the sample (not in git)
    reports/tables/krishnan2025_sample_flow.csv    youth at each stage, ours and published
    reports/tables/krishnan2025_items.csv          item prevalences, ours and the paper's text
    reports/tables/krishnan2025_classes.csv        the three classes
    reports/tables/krishnan2025_class_fits.csv     AIC and BIC for 1 to 10 classes, ours and published
    results/krishnan2025_lca_k3.npz                the fitted three-class model (not in git)

Usage::

    uv run python scripts/33_reproduce_krishnan2025.py --archive-dir data/raw/archive_osf
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from _common import INTERIM_DIR, REPO, RESULTS_DIR, log
from nsch_subtypes.lca import fit_lca

TABLES = REPO / "reports" / "tables"
YEARS = (2021, 2022)
# Our name -> (Census variable, answers coded yes, answers coded no, share the paper's text gives).
ITEMS = {
    "income_hardship": ("ace1", (3, 4), (1, 2), 0.221),
    "divorce": ("ace3", (1,), (2,), 0.364),
    "death": ("ace4", (1,), (2,), 0.071),
    "jail": ("ace5", (1,), (2,), 0.098),
    "domestic_violence": ("ace6", (1,), (2,), 0.096),
    "neighborhood_violence": ("ace7", (1,), (2,), 0.095),
    "mental_illness": ("ace8", (1,), (2,), 0.255),
    "substance_use": ("ace9", (1,), (2,), 0.167),
    "unfair_race": ("ace10", (1,), (2,), 0.064),
    "unfair_health_or_disability": ("ace11", (1,), (2,), 0.065),
    "unfair_orientation_or_gender": ("ace12", (1,), (2,), 0.365),
    "bullied": ("bullied_r", (3, 4, 5), (1, 2), 0.386),
}
HOUSEHOLD = ["divorce", "jail", "domestic_violence", "neighborhood_violence"]
PUBLISHED_COUNTS = {"low": 737, "bullying and discrimination": 377, "household disruption and community violence": 218}
PUBLISHED_N = 1332
PUBLISHED_ALL_BLANK = 5
PUBLISHED_FIT = {  # classes -> (AIC, BIC), the paper's Table 2
    2: (12530.790, 12660.650),
    3: (12310.789, 12508.178),
    4: (12282.160, 12547.076),
    5: (12255.792, 12588.236),
    6: (12242.345, 12642.317),
    7: (12243.768, 12711.267),
    8: (12248.032, 12783.059),
    9: (12248.115, 12850.670),
    10: (12251.716, 12921.799),
}
SAMPLE_TOLERANCE, SHARE_TOLERANCE = 0.01, 0.02


def code_items(frame: pd.DataFrame) -> pd.DataFrame:
    """Twelve columns of 1 (yes), 0 (no) or missing, coded as the paper describes."""
    coded = pd.DataFrame(index=frame.index)
    for name, (variable, yes, no, _) in ITEMS.items():
        coded[name] = frame[variable].map({**dict.fromkeys(yes, 1.0), **dict.fromkeys(no, 0.0)})
    return coded


def name_classes(condition_rates: np.ndarray) -> list[str]:
    """Match the three fitted classes to the published ones by their item probabilities."""
    rates = pd.DataFrame(condition_rates, columns=list(ITEMS))
    low = int(rates.mean(axis=1).idxmin())
    household = int(rates.drop(index=low)[HOUSEHOLD].mean(axis=1).idxmax())
    names = {low: "low", household: "household disruption and community violence"}
    return [names.get(c, "bullying and discrimination") for c in range(3)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--archive-dir", type=Path, required=True, help="folder with the 2021 and 2022 files copied before ACE12 was removed")
    parser.add_argument("--starts", type=int, default=20, help="random starts for each latent class model")
    args = parser.parse_args()

    frames = []
    for year in YEARS:
        path = args.archive_dir / f"nsch_{year}e_topical.dta"
        log(f"{path.name}: {path.stat().st_size:,} bytes, sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")
        frame = pd.read_stata(path, convert_categoricals=False)
        frame.columns = frame.columns.str.lower()
        if "ace12" not in frame or not frame["ace12"].isin([1, 2]).any():
            raise SystemExit(f"{path} has no answers on ace12; this step needs a copy made before the item was removed")
        columns = ["hhid", "sc_age_years", "fwc", "k2q35a", "k2q35b", *[v for v, *_ in ITEMS.values()]]
        frames.append(frame[columns].assign(year=year))
    raw = pd.concat(frames, ignore_index=True)
    autistic = raw[raw["k2q35a"].eq(1) & raw["k2q35b"].eq(1) & raw["sc_age_years"].between(12, 17)]
    coded = code_items(autistic)
    all_blank = coded.isna().all(axis=1)
    sample = pd.concat([autistic[["hhid", "year", "sc_age_years", "fwc"]], coded], axis=1)[~all_blank].reset_index(drop=True)
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    sample.to_parquet(INTERIM_DIR / "krishnan2025_sample.parquet", index=False)

    flow = pd.DataFrame(
        {
            "stage": [
                "families, both years",
                "autistic youth aged 12 to 17",
                "every item blank (left out)",
                "in the class model",
                "of those: some items blank",
            ],
            "ours": [len(raw), len(autistic), int(all_blank.sum()), len(sample), int(sample[list(ITEMS)].isna().any(axis=1).sum())],
            "published": [104995, PUBLISHED_N + PUBLISHED_ALL_BLANK, PUBLISHED_ALL_BLANK, PUBLISHED_N, np.nan],
        }
    )
    flow.to_csv(TABLES / "krishnan2025_sample_flow.csv", index=False)
    log(flow.to_string(index=False))

    flags = sample[list(ITEMS)]
    items = pd.DataFrame(
        {
            "item": list(ITEMS),
            "yes": flags.eq(1).sum().to_numpy(),
            "answered": flags.notna().sum().to_numpy(),
            "share of sample": (flags.eq(1).sum() / len(sample)).round(3).to_numpy(),
            "share of answered": (flags.eq(1).sum() / flags.notna().sum()).round(3).to_numpy(),
            "paper's text": [p for *_, p in ITEMS.values()],
        }
    )
    items.to_csv(TABLES / "krishnan2025_items.csv", index=False)
    log(items.to_string(index=False))
    count = flags.eq(1).sum(axis=1)
    log(f"adversity count: mean {count.mean():.2f} (published 2.24), SD {count.std():.2f} (2.17), max {count.max()} (10)")
    log(f"at least one adversity: {int((count > 0).sum())} = {100 * (count > 0).mean():.1f}% (published 1,013 = 76.1%)")

    X = flags.to_numpy(dtype=float)  # NaN marks a blank; a youth is scored on the items answered
    n = len(X)
    three = fit_lca(X, n_classes=3, n_starts=args.starts, seed=0)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    np.savez(
        RESULTS_DIR / "krishnan2025_lca_k3.npz",
        class_sizes=three.class_sizes,
        condition_rates=three.condition_rates,
        flags=np.array(list(ITEMS)),
        labels=three.labels,
    )
    weight = sample["fwc"].to_numpy()
    rows = []
    for c, name in enumerate(name_classes(three.condition_rates)):
        share = float((three.labels == c).mean())
        published = PUBLISHED_COUNTS[name] / PUBLISHED_N
        rows.append(
            {
                "class": name,
                "youth": int((three.labels == c).sum()),
                "published youth": PUBLISHED_COUNTS[name],
                "share": round(share, 4),
                "published share": round(published, 4),
                "difference (points)": round(100 * (share - published), 2),
                "model share": round(float(three.class_sizes[c]), 4),
                "weighted share": round(float(weight[three.labels == c].sum() / weight.sum()), 4),
                **{item: round(float(r), 3) for item, r in zip(ITEMS, three.condition_rates[c], strict=True)},
            }
        )
    classes = pd.DataFrame(rows).sort_values("published youth", ascending=False)
    classes.to_csv(TABLES / "krishnan2025_classes.csv", index=False)
    log(classes.T.to_string())

    sample_ok = abs(n - PUBLISHED_N) <= SAMPLE_TOLERANCE * PUBLISHED_N
    shares_ok = classes["class"].nunique() == 3 and bool((classes["difference (points)"].abs() <= 100 * SHARE_TOLERANCE).all())
    log(f"sample within 1%: {sample_ok}; every share within 2 points: {shares_ok}")
    log("REPRODUCED" if sample_ok and shares_ok else "NOT REPRODUCED under the plan's rule")

    # Not part of the rule: our fit beside the paper's Table 2.
    fits = []
    for k in range(1, 11):
        fit = three if k == 3 else fit_lca(X, n_classes=k, n_starts=args.starts, seed=0)
        aic, bic = PUBLISHED_FIT.get(k, (np.nan, np.nan))
        fits.append(
            {
                "classes": k,
                "log_likelihood": round(fit.log_likelihood, 3),
                "parameters": fit.n_parameters,
                "our AIC": round(-2 * fit.log_likelihood + 2 * fit.n_parameters, 3),
                "published AIC": aic,
                "our BIC": round(fit.bic(), 3),
                "published BIC": bic,
                "our entropy": round(fit.entropy(), 3),
            }
        )
        pd.DataFrame(fits).to_csv(TABLES / "krishnan2025_class_fits.csv", index=False)
    log(pd.DataFrame(fits).to_string(index=False))


if __name__ == "__main__":
    main()

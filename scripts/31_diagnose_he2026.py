"""Step 31. Why did step 30 miss He et al. 2026? Three checks against their supplement.

Why this step exists
--------------------
Step 30 kept 1.1% more children than the paper and two of its four class
shares were more than 2 points off, so under ``docs/reanalysis-plan.md`` the
paper counted as "not reproduced". The plan's log entry of 2026-12-24 allows
exactly the three checks below, added after that result was seen.

What happens here
-----------------
1. Counts. Children with each diagnosis, and with only that diagnosis, on
   our sample against the paper's Supporting Table S3. With ``--search``,
   every one-variable change to the 24 items is tried to see which give the
   published sample size (30,556 in the text, 30,586 in Table S2).
2. Fit. From the published AIC and BIC (Table S1) the number of parameters
   in the published models follows, since BIC - AIC = parameters * (ln n - 2).
   Our plain latent class models at two to five classes are fitted for
   comparison.
3. Starts. One hundred single random starts at four classes, each kept, to
   see whether any solution has the published shares.

Outputs::

    reports/tables/he2026_diag_counts.csv    our counts and Table S3's
    reports/tables/he2026_diag_fit.csv       published and our fit, parameters implied
    reports/tables/he2026_diag_starts.csv    one row per random start at four classes
    reports/tables/he2026_diag_search.csv    (--search) changes that give a published sample size

Usage::

    uv run python scripts/31_diagnose_he2026.py            # about 15 minutes
    uv run python scripts/31_diagnose_he2026.py --search   # adds the sample-size search
"""

from __future__ import annotations

import argparse
import importlib
import itertools
import math

import numpy as np
import pandas as pd

from _common import INTERIM_DIR, RAW_DIR, REPO, log
from nsch_subtypes.data import find_dta
from nsch_subtypes.lca import fit_lca

step30 = importlib.import_module("30_reproduce_he2026")
TABLES = REPO / "reports" / "tables"

# Supporting Table S3: unweighted children with the diagnosis, and with only that diagnosis.
S3_ANY = dict(anxiety=5742, adhd=4863, behavior=3410, learning=3037, speech=2938, depression=2616, dev_delay_or_intellectual=2450, autism=1424, tourette=130)
S3_ONLY = dict(anxiety=1624, adhd=892, behavior=355, learning=303, speech=830, depression=226, dev_delay_or_intellectual=127, autism=65, tourette=27)
# Supporting Table S1: classes -> (AIC, BIC).
S1 = {2: (138636, 138845), 3: (132320, 132661), 4: (129844, 130319), 5: (129277, 129885)}
N_PUBLISHED = 30556
SAMPLE_TARGETS = (30556, 30586)
PUBLISHED_ASSIGNED = (0.758, 0.082, 0.080, 0.080)  # largest first


def implied_parameters(aic: float, bic: float, n: int) -> float:
    """Parameters of a model from its AIC and BIC: BIC - AIC = p * (ln n - 2)."""
    return (bic - aic) / (math.log(n) - 2.0)


def counts_table(sample: pd.DataFrame) -> pd.DataFrame:
    flags = sample[list(step30.MENTAL)]
    alone = flags.sum(axis=1) == 1
    table = pd.DataFrame({"ours any": flags.sum().astype(int), "published any": pd.Series(S3_ANY)})
    table["ours only"] = [int((flags[c].eq(1) & alone).sum()) for c in table.index]
    table["published only"] = pd.Series(S3_ONLY)
    table["any, ours over published (%)"] = (100 * (table["ours any"] / table["published any"] - 1)).round(2)
    return table.rename_axis("diagnosis").reset_index()


def sample_search() -> pd.DataFrame:
    """Every one-variable addition or swap, and pairs of additions, that land on a published sample size."""
    raw = pd.read_stata(find_dta(step30.YEAR, RAW_DIR), convert_categoricals=False)
    aged = raw[raw["sc_age_years"].between(6, 17)]
    ours = sorted({v for vs in step30.MENTAL.values() for v in vs} | set(step30.PHYSICAL.values()))
    answered = {c: aged[c].notna().to_numpy() for c in aged.columns}
    yes_no = {c: aged[c].isin([1, 2]).to_numpy() for c in aged.columns}
    base = np.logical_and.reduce([yes_no[c] for c in ours])
    others = [c for c in aged.columns if c not in ours]
    hits = []
    for c in others:
        if int((base & answered[c]).sum()) in SAMPLE_TARGETS:
            hits.append({"change": f"also require {c}", "children": int((base & answered[c]).sum())})
    for old in ours:
        rest = np.logical_and.reduce([yes_no[c] for c in ours if c != old])
        for c in others:
            if int((rest & answered[c]).sum()) in SAMPLE_TARGETS:
                hits.append({"change": f"{old} replaced by {c}", "children": int((rest & answered[c]).sum())})
    few = [c for c in others if 0 < int((~answered[c]).sum()) < 1500]
    for a, b in itertools.combinations(few, 2):
        n = int((base & answered[a] & answered[b]).sum())
        if n in SAMPLE_TARGETS:
            hits.append({"change": f"also require {a} and {b}", "children": n})
    return pd.DataFrame(hits)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--starts", type=int, default=100, help="single random starts kept at four classes")
    parser.add_argument("--search", action="store_true", help="also search for the published sample size")
    args = parser.parse_args()

    sample = pd.read_parquet(INTERIM_DIR / "he2026_sample.parquet")
    counts = counts_table(sample)
    counts.to_csv(TABLES / "he2026_diag_counts.csv", index=False)
    log(counts.to_string(index=False))
    if args.search:
        search = sample_search()
        search.to_csv(TABLES / "he2026_diag_search.csv", index=False)
        log(f"{len(search)} changes give a published sample size")

    X = sample[list(step30.MENTAL)].to_numpy(dtype=int)
    n = len(X)
    rows = []
    for k, (aic, bic) in S1.items():
        fit = fit_lca(X, n_classes=k, n_starts=20, seed=0)
        implied = implied_parameters(aic, bic, N_PUBLISHED)
        published_ll = -(aic - 2 * round(implied)) / 2
        rows.append(
            {
                "classes": k,
                "published AIC": aic,
                "published BIC": bic,
                "parameters implied": round(implied, 2),
                "parameters, plain class model": fit.n_parameters,
                "published log-likelihood per child": round(published_ll / N_PUBLISHED, 4),
                "our log-likelihood per child": round(fit.log_likelihood / n, 4),
                "our AIC": round(-2 * fit.log_likelihood + 2 * fit.n_parameters),
                "our BIC": round(fit.bic()),
                "our smallest class (%)": round(100 * np.bincount(fit.labels, minlength=k).min() / n, 1),
                "our entropy": round(fit.entropy(), 3),
            }
        )
        pd.DataFrame(rows).to_csv(TABLES / "he2026_diag_fit.csv", index=False)
        log(str(rows[-1]))

    starts = []
    for seed in range(args.starts):
        fit = fit_lca(X, n_classes=4, n_starts=1, seed=1000 + seed)
        assigned = np.sort(np.bincount(fit.labels, minlength=4) / n)[::-1]
        starts.append(
            {
                "seed": 1000 + seed,
                "log_likelihood": round(fit.log_likelihood, 2),
                **{f"assigned share {i + 1}": round(float(s), 4) for i, s in enumerate(assigned)},
                "largest gap from published (points)": round(100 * float(np.abs(assigned - np.sort(PUBLISHED_ASSIGNED)[::-1]).max()), 2),
            }
        )
        if seed % 10 == 9:
            pd.DataFrame(starts).to_csv(TABLES / "he2026_diag_starts.csv", index=False)
    table = pd.DataFrame(starts)
    table.to_csv(TABLES / "he2026_diag_starts.csv", index=False)
    grouped = table.round({"log_likelihood": 0}).groupby("log_likelihood").agg(starts=("seed", "size"), gap=("largest gap from published (points)", "min"))
    log(grouped.sort_index(ascending=False).to_string())


if __name__ == "__main__":
    main()

"""Four checks asked for by readers of a full draft (December 24, 2026). All are post hoc.

1. Scores, not passes. The simulated surveys' four replication scores from step 15 are
   summarized three ways per generating model: surveys passing the two tests on unseen
   children, the log density of the real children's four scores under a multivariate normal
   fitted to the 100 surveys, and the share of surveys lying at least as far from the
   model's own mean (Mahalanobis) as the real children do.
2. Overlapping items. Developmental delay, speech or language disorder, learning disability
   and intellectual disability are merged into one item (any of the four), leaving 15 items,
   and latent class (1 to 10 groups) and latent trait (1 to 4 scales) models are refitted.
3. Count as categories. The label's gain over the diagnosis count (step 16) with the count
   entered as one indicator per value (10 or more pooled) instead of a line.
4. Intervals for the ratios of pass counts, by the delta method on the log ratio.

Writes ``score_position.csv``, ``merged_items_fit.csv``, ``categorical_count.csv`` and
``pass_ratios.csv`` to ``reports/tables``.
"""

from __future__ import annotations

import importlib

import numpy as np
import pandas as pd
from scipy import stats

from _common import MAIN_YEARS, REPO, load_analysis, load_lca_fit, log, make_parser
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait
from nsch_subtypes.lca import fit_lca
from nsch_subtypes.matched_kinds import LINKED_GROUPS, MATCHED, STRICT_MARK, real_scores, replication_scores, select_k
from nsch_subtypes.validate import ARI_PASS, _fit_ordinal, _outcome_designs, _outcome_frame, child_log_losses, class_probabilities

TABLES = REPO / "reports" / "tables"
OVERLAPPING = ["dev_delay", "speech", "learning", "intellectual"]
TOP_COUNT = 10
UNSEEN = ["held-out years", "2025 forward test"]


def merge_items(table: pd.DataFrame, flags: list[str], merged: list[str]) -> np.ndarray:
    """The flag matrix with ``merged`` replaced by one item: any of them."""
    rest = [f for f in flags if f not in merged]
    return np.column_stack([table[rest].to_numpy(float), table[merged].max(axis=1).to_numpy(float)])


def score_position(scores: np.ndarray, real: np.ndarray) -> tuple[float, float]:
    """Log density of ``real`` under a normal fitted to ``scores``, and the share of surveys at least as far out as it is."""
    mean, cov = scores.mean(axis=0), np.cov(scores, rowvar=False)
    inverse = np.linalg.inv(cov)
    distance = np.einsum("ij,jk,ik->i", scores - mean, inverse, scores - mean)
    d_real = (real - mean) @ inverse @ (real - mean)
    return float(stats.multivariate_normal(mean, cov).logpdf(real)), float((distance >= d_real).mean())


def ratio_interval(a: int, b: int, n: int = 100) -> tuple[float, float, float]:
    """a/n over b/n with a 95% interval on the log scale."""
    r, se = a / b, np.sqrt(1 / a - 1 / n + 1 / b - 1 / n)
    return r, r * np.exp(-1.96 * se), r * np.exp(1.96 * se)


def scores_table() -> pd.DataFrame:
    real = real_scores(TABLES)["replication"]
    rows = []
    for kind in (*MATCHED, LINKED_GROUPS):
        s = replication_scores(TABLES, kind)
        if s is None:
            continue
        density, outside = score_position(s.to_numpy(), np.array([real[c] for c in s.columns]))
        rows.append(
            {
                "model": kind.key,
                "surveys": len(s),
                "pass_strict": int((s >= STRICT_MARK).all(axis=1).sum()),
                "pass_unseen": int((s[UNSEEN] >= ARI_PASS).all(axis=1).sum()),
                "log_density": density,
                "as_far_out": outside,
            }
        )
    return pd.DataFrame(rows)


def ratios_table() -> pd.DataFrame:
    passing = {k.key: int((replication_scores(TABLES, k) >= ARI_PASS).all(axis=1).sum()) for k in MATCHED if replication_scores(TABLES, k) is not None}
    pipeline = {s.key: s.chose_four_and_pass for s in select_k(TABLES)}
    rows = []
    for name, counts in (("four tests", passing), ("choose K, then test", pipeline)):
        for top in ("four_groups", "sep_0_9"):
            for low in ("three_scales", "smooth_bell", "blurred_copy", "two_bells"):
                if counts.get(low):
                    r, lo, hi = ratio_interval(counts[top], counts[low])
                    rows.append({"check": name, "groups": top, "against": low, "ratio": r, "low": lo, "high": hi})
    return pd.DataFrame(rows)


def merged_fit(table: pd.DataFrame, flags: list[str], seed: int) -> pd.DataFrame:
    X = merge_items(table, flags, OVERLAPPING)
    rows = []
    for k in range(1, 11):
        fit = fit_lca(X, k, n_starts=20, seed=seed)
        rows.append({"family": "latent class", "size": k, "bic": fit.bic(), "log_likelihood": fit.log_likelihood})
        log(f"   merged items, {k} groups: BIC {fit.bic():,.1f}")
    for d in range(1, 5):
        best = min((fit_latent_trait(X, n_dims=d, seed=seed + s) for s in range(3)), key=lambda f: f.bic())
        rows.append({"family": "latent trait", "size": d, "bic": best.bic(), "log_likelihood": best.log_likelihood, "at_bound": best.at_bound})
        log(f"   merged items, {d} scales: BIC {best.bic():,.1f}")
    return pd.DataFrame(rows)


def fits_by_sex(table: pd.DataFrame, flags: list[str], seed: int) -> pd.DataFrame:
    """Four to eight groups against three scales, for boys and girls separately."""
    rows = []
    for sex in ("male", "female"):
        X = to_flag_matrix(table[table["sex"] == sex], flags)
        for k in range(3, 9):
            fit = fit_lca(X, k, n_starts=20, seed=seed)
            rows.append({"sex": sex, "children": len(X), "family": "latent class", "size": k, "bic": fit.bic()})
        for d in (2, 3):
            best = min((fit_latent_trait(X, n_dims=d, seed=seed + s) for s in range(3)), key=lambda f: f.bic())
            rows.append({"sex": sex, "children": len(X), "family": "latent trait", "size": d, "bic": best.bic(), "at_bound": best.at_bound})
        log(pd.DataFrame(rows).tail(8).to_string())
        pd.DataFrame(rows).round(1).to_csv(TABLES / "fits_by_sex.csv", index=False)
    return pd.DataFrame(rows)


def with_count_categories(design: pd.DataFrame) -> pd.DataFrame:
    count = pd.Categorical(design["count"].clip(upper=TOP_COUNT), categories=range(TOP_COUNT + 1))
    dummies = pd.get_dummies(count, prefix="count", drop_first=True).astype(float)
    return pd.concat([design.drop(columns="count"), dummies], axis=1)


def categorical_count(results, train: pd.DataFrame, test: pd.DataFrame, flags: list[str]) -> pd.DataFrame:
    fit = load_lca_fit(results, 4)
    test_labels = class_probabilities(to_flag_matrix(test, flags), fit.class_sizes, fit.condition_rates).argmax(axis=1)
    rows = []
    for outcome, levels in importlib.import_module("23_prediction_intervals").OUTCOMES.items():
        a_keep, a, ya = _outcome_frame(train, outcome, levels, np.asarray(fit.labels))
        b_keep, b, yb = _outcome_frame(test, outcome, levels, test_labels)
        years, center = sorted(a["year"].unique()), a["age"].mean()
        da = _outcome_designs(a, a_keep, flags, 4, None, None, years, center)
        db = _outcome_designs(b, b_keep, flags, 4, None, None, years, center)
        loss = {}
        for name, key, categories in (
            ("line", "count", False),
            ("line + label", "both", False),
            ("categories", "count", True),
            ("categories + label", "both", True),
        ):
            xa, xb = (with_count_categories(da[key]), with_count_categories(db[key])) if categories else (da[key], db[key])
            loss[name] = child_log_losses(_fit_ordinal(ya, xa), xb, yb)
        for base in ("line", "categories"):
            gain = loss[base] - loss[f"{base} + label"]
            mean = loss[base].mean()
            se = gain.std(ddof=1) / np.sqrt(len(gain))
            rows.append(
                {
                    "outcome": outcome,
                    "count_as": base,
                    "n_test": len(gain),
                    "loss_count": mean,
                    "gain_percent": 100 * gain.mean() / mean,
                    "se_percent": 100 * se / mean,
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--only", choices=("scores", "sex"), default=None, help="run one part")
    args = parser.parse_args()
    results = args.results or REPO / "results"
    scores_table().round(4).to_csv(TABLES / "score_position.csv", index=False)
    ratios_table().round(3).to_csv(TABLES / "pass_ratios.csv", index=False)
    if args.only == "scores":
        return
    train, flags = load_analysis(MAIN_YEARS)
    fits_by_sex(train, flags, args.seed)
    if args.only == "sex":
        return
    test, _ = load_analysis([2025])
    categorical_count(results, train, test, flags).round(5).to_csv(TABLES / "categorical_count.csv", index=False)
    merged_fit(train, flags, args.seed).round(3).to_csv(TABLES / "merged_items_fit.csv", index=False)


if __name__ == "__main__":
    main()

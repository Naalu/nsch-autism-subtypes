"""Step 23. Intervals for the 2025 prediction results.

Why this step exists
--------------------
Step 16 fits each outcome model on 2016 to 2024 and scores it on the 2025
children, reporting each model's log loss against a model that knows only
how many diagnoses a child has. Differences of one or two percent need an
interval before anyone reads them as better or worse.

What happens here
-----------------
1. Rebuild step 16's frozen inputs exactly: the four-group fit from step 3,
   the two-scale latent trait model (same seed), and the 2025 children's
   group, group probabilities and scale positions.
2. Fit every outcome model on 2016 to 2024 and keep each 2025 child's own
   log loss under each model.
3. Test-set bootstrap (``--test-resamples``, default 2000): resample the
   2025 children and recompute each model's improvement over the count. The
   models are not refit, so this covers who happened to be surveyed in 2025.
4. Full bootstrap (``--refit-resamples``, default 200): resample both the
   2016 to 2024 children and the 2025 children and refit every outcome model.
   The groups and scales stay as fitted, so this covers the outcome models
   and the 2025 sample, not the sorting itself. Each refit takes about 45
   seconds, so on a cluster run them in pieces: ``--replicate-start N
   --refit-resamples 10`` writes ``outcome_refit_draws_from<N>.csv``, and a
   plain run afterwards reads every piece instead of refitting.

Improvement is ``100 * (count loss - model loss) / count loss``: positive
means the model predicts the 2025 answers better than the count does.
Intervals are percentiles of the resampled improvements.

Writes, under ``--results``::

    outcome_heldout_2025_intervals.csv   outcome, model, improvement and both intervals
    outcome_heldout_2025_intervals.json  the settings

Usage::

    python scripts/23_prediction_intervals.py --results results_k4
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, load_analysis, load_lca_fit, log, make_parser, save_json
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait, latent_trait_scores
from nsch_subtypes.validate import SEVERITY_ORDER, _fit_ordinal, _outcome_designs, _outcome_frame, child_log_losses, class_probabilities

OUTCOMES = {
    "severity": SEVERITY_ORDER,
    "forgone_care": ["no", "yes"],
    "er_visits": ["none", "one", "two or more"],
}


def fit_and_score(train_table, train_labels, train_resp, train_scores, test_table, test_labels, test_resp, test_scores, outcome, levels, flags):
    """Every model's per-child log loss on the test children (models x children), in the order of the design dict."""
    train_keep, train_frame, train_response = _outcome_frame(train_table, outcome, levels, train_labels)
    test_keep, test_frame, test_response = _outcome_frame(test_table, outcome, levels, test_labels)
    n_classes = int(max(np.max(train_labels), np.max(test_labels))) + 1
    years = sorted(train_frame["year"].unique().tolist())
    age_center = train_frame["age"].mean()
    train_designs = _outcome_designs(train_frame, train_keep, flags, n_classes, train_resp, train_scores, years, age_center)
    test_designs = _outcome_designs(test_frame, test_keep, flags, n_classes, test_resp, test_scores, years, age_center)
    names = list(train_designs)
    losses = np.vstack([child_log_losses(_fit_ordinal(train_response, train_designs[m]), test_designs[m], test_response) for m in names])
    return names, losses


def improvement(losses: np.ndarray, names: list[str]) -> np.ndarray:
    """Percent improvement in mean log loss over the count model, one value per model."""
    means = losses.mean(axis=1)
    count = means[names.index("count")]
    return 100 * (count - means) / count


def main() -> None:
    parser = make_parser("Bootstrap intervals for the 2025 prediction results", backend=False)
    parser.add_argument("--test-resamples", type=int, default=2000, help="resamples of the 2025 children, models fixed")
    parser.add_argument("--refit-resamples", type=int, default=200, help="resamples of both samples with every outcome model refit")
    parser.add_argument("--replicate-start", type=int, default=None, help="run only refits N to N+--refit-resamples-1 and write them as one piece")
    args = parser.parse_args()

    table, flags = load_analysis(MAIN_YEARS)
    table_2025, _ = load_analysis([2025])
    table, table_2025 = table.reset_index(drop=True), table_2025.reset_index(drop=True)
    X, X_2025 = to_flag_matrix(table, flags), to_flag_matrix(table_2025, flags)
    fit = load_lca_fit(args.results, 4, table, flags)
    log("fitting the two-scale latent trait model (as in step 16)")
    trait = fit_latent_trait(X, n_dims=2, seed=args.seed)
    probs_2025 = class_probabilities(X_2025, fit.class_sizes, fit.condition_rates)
    labels_2025 = probs_2025.argmax(axis=1)
    scores_2025 = latent_trait_scores(trait, X_2025)
    inputs = (table, fit, trait, table_2025, labels_2025, probs_2025, scores_2025, flags)

    if args.replicate_start is not None:  # one piece of the refit bootstrap, as a cluster array task
        first = args.replicate_start
        draws = pd.concat([refit_draw(inputs, args.seed, r) for r in range(first, first + args.refit_resamples)], ignore_index=True)
        draws.to_csv(args.results / f"outcome_refit_draws_from{first:03d}.csv", index=False)
        log(f"wrote refits {first} to {first + args.refit_resamples - 1}")
        return

    pieces = sorted(args.results.glob("outcome_refit_draws_from*.csv"))
    if pieces:
        draws = pd.concat([pd.read_csv(p) for p in pieces], ignore_index=True)
        if draws.duplicated(["outcome", "model", "replicate"]).any():
            raise SystemExit("some refits appear in more than one piece")
        log(f"read {draws['replicate'].nunique()} refits from {len(pieces)} pieces")
    else:
        draws = pd.concat([refit_draw(inputs, args.seed, r) for r in range(args.refit_resamples)], ignore_index=True)

    rng = np.random.default_rng(args.seed + 2300)
    rows = []
    for outcome, levels in OUTCOMES.items():
        names, losses = fit_and_score(
            table, fit.labels, fit.responsibilities, trait.scores, table_2025, labels_2025, probs_2025, scores_2025, outcome, levels, flags
        )
        point = improvement(losses, names)
        n_test = losses.shape[1]
        log(f"--- {outcome}: {n_test} children in 2025; " + ", ".join(f"{m} {v:+.1f}%" for m, v in zip(names, point, strict=True)))
        test_draws = np.array([improvement(losses[:, rng.integers(0, n_test, n_test)], names) for _ in range(args.test_resamples)])
        for m, name in enumerate(names):
            refits = draws.loc[(draws["outcome"] == outcome) & (draws["model"] == name), "improvement"].to_numpy()
            rows.append(
                {
                    "outcome": outcome,
                    "model": name,
                    "n_test": n_test,
                    "improvement": point[m],
                    "test_low": np.percentile(test_draws[:, m], 2.5),
                    "test_high": np.percentile(test_draws[:, m], 97.5),
                    "refits": len(refits),
                    "refit_low": np.percentile(refits, 2.5) if len(refits) else np.nan,
                    "refit_high": np.percentile(refits, 97.5) if len(refits) else np.nan,
                    "share_refits_above_count": float(np.mean(refits > 0)) if len(refits) else np.nan,
                }
            )
    out = pd.DataFrame(rows)
    out.to_csv(args.results / "outcome_heldout_2025_intervals.csv", index=False)
    save_json(
        {
            "test_resamples": args.test_resamples,
            "refits": int(draws["replicate"].nunique()) if len(draws) else 0,
            "seed": args.seed,
            "interval": "percentile, 95%",
        },
        args.results / "outcome_heldout_2025_intervals.json",
    )
    log(out.round(2).to_string(index=False))
    log(f"wrote outcome_heldout_2025_intervals.csv to {args.results}")


def refit_draw(inputs, seed: int, r: int) -> pd.DataFrame:
    """One refit resample: both samples drawn again (seed fixed by ``r``), every outcome model refit, improvements returned."""
    table, fit, trait, table_2025, labels_2025, probs_2025, scores_2025, flags = inputs
    rng = np.random.default_rng([seed, 2301, r])
    i = rng.integers(0, len(table), len(table))
    j = rng.integers(0, len(table_2025), len(table_2025))
    rows = []
    for outcome, levels in OUTCOMES.items():
        names, losses = fit_and_score(
            table.iloc[i].reset_index(drop=True),
            fit.labels[i],
            fit.responsibilities[i],
            trait.scores[i],
            table_2025.iloc[j].reset_index(drop=True),
            labels_2025[j],
            probs_2025[j],
            scores_2025[j],
            outcome,
            levels,
            flags,
        )
        rows += [{"outcome": outcome, "model": n, "replicate": r, "improvement": v} for n, v in zip(names, improvement(losses, names), strict=True)]
    log(f"   refit {r} done")
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main()

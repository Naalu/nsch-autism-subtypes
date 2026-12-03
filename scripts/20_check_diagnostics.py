"""Step 20. How much can each check tell apart, and where do the fitted models miss?

Why this step exists
--------------------
Steps 15 and 18 compare the real children with simulated surveys of several
kinds. Readers asked four questions those steps do not answer directly:

1. If you were handed a simulated survey and its clumping score, how often
   would the score name the kind of survey correctly?
2. How much more likely is a replication pass with types than without, as a
   ratio?
3. Where do the fitted models fail to reproduce which diagnoses go together
   (local dependence)?
4. What do the four scales of the best-fitting model load on?

What happens here
-----------------
1. Clumping recovery. From the matched (age-and-era) clumping tables, each
   simulated survey is assigned to the kind whose median clumping score is
   nearest, leaving that survey out of its own kind's median. The confusion
   matrix and accuracy are reported with six and eight types apart and
   merged, and the real children's rank within each kind.
2. Replication pass rates. From step 15's tables, the share of surveys of
   each kind passing all four replication tests at the pass mark, each test
   alone, and the ratios between kinds.
3. Local dependence. For the four- and eight-group latent class models and
   the four-scale latent trait model, the model-implied rate of every pair of
   the 18 diagnoses against the observed rate, as a standardized residual.
4. Loadings. The four-scale model's varimax-rotated slopes and intercepts.

Outputs, under ``--results`` (and copied to ``reports/tables``)::

    check_diagnostics.json    everything below, with settings
    clumping_recovery.csv     confusion matrix, kinds apart and merged
    replication_ratios.csv    pass rates per kind and per test
    local_dependence.csv      every pair under every model
    loadings_4scales.csv      18 diagnoses by 4 scales, with intercepts

Usage::

    python scripts/20_check_diagnostics.py
"""

from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, load_lca_fit, log, make_parser, save_json
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait, latent_trait_pair_probabilities
from nsch_subtypes.validate import ARI_PASS

TABLES = REPO / "reports" / "tables"
TESTS = ("held-out years", "2025 forward test", "age 6-11 refit", "age 12-17 refit")


# ---------------------------------------------------------------------------- #
# 1. Clumping recovery
# ---------------------------------------------------------------------------- #
def clumping_scores() -> tuple[dict[str, np.ndarray], float]:
    kinds = {}
    types = pd.read_csv(TABLES / "lumpiness_types_age-year.csv")
    for name, label in (("4 types", "four types"), ("6 types", "six types"), ("8 types", "eight types")):
        values = types.loc[types["data"] == name, "improvement"].to_numpy()
        if len(values):
            kinds[label] = values
    kinds["scales, smooth bell"] = pd.read_csv(TABLES / "lumpiness_scales_age-year.csv")["improvement"].to_numpy()
    blurred = TABLES / "lumpiness_blurred4_2d.csv"
    if blurred.exists():
        kinds["scales, uneven spread"] = pd.read_csv(blurred)["improvement"].to_numpy()
    density = pd.read_csv(TABLES / "latent_density.csv")
    real = float(density.loc[density["data"] == "real", "improvement"].iloc[0])
    return kinds, real


def recover(kinds: dict[str, np.ndarray]) -> tuple[pd.DataFrame, float]:
    """Assign each survey to the kind with the nearest median, leaving it out of its own kind's median."""
    names = list(kinds)
    medians = {k: float(np.median(v)) for k, v in kinds.items()}
    confusion = pd.DataFrame(0, index=names, columns=names)
    for true, values in kinds.items():
        for i, v in enumerate(values):
            own = float(np.median(np.delete(values, i)))
            centers = {k: (own if k == true else medians[k]) for k in names}
            guess = min(centers, key=lambda k: abs(v - centers[k]))
            confusion.loc[true, guess] += 1
    accuracy = float(np.trace(confusion.to_numpy()) / confusion.to_numpy().sum())
    return confusion, accuracy


# ---------------------------------------------------------------------------- #
# 2. Replication pass rates
# ---------------------------------------------------------------------------- #
REPLICATION = (
    ("four types, changing with age and era", "replication_calibration_types4_age-year.csv", "4 types"),
    ("eight types, changing with age and era", "replication_calibration_types8_age-year.csv", "8 types"),
    ("four scales, changing with age and era", "replication_calibration_scales4_age-year.csv", "continuum"),
    ("four scales, same for all", "replication_calibration_scales4.csv", "continuum"),
    ("two scales, same for all", "replication_calibration.csv", "continuum"),
    ("four types, fitted to everyone", "replication_calibration.csv", "4 classes"),
)


def replication_rates() -> tuple[pd.DataFrame, dict]:
    rows, real = [], None
    for label, file, name in REPLICATION:
        path = TABLES / file
        if not path.exists():
            continue
        table = pd.read_csv(path)
        if real is None and (table["data"] == "real").any():
            real = table[table["data"] == "real"].set_index("check")["ari"].reindex(TESTS)
        wide = table[(table["data"] == name) & table["check"].isin(TESTS)].pivot(index="replicate", columns="check", values="ari")[list(TESTS)]
        passes = wide >= ARI_PASS
        row = {"kind": label, "sets": len(wide), "pass_all_four": float(passes.all(axis=1).mean())}
        row |= {f"pass {t}": float(passes[t].mean()) for t in TESTS}
        row["pass_both_true_replications"] = float(passes[["held-out years", "2025 forward test"]].all(axis=1).mean())
        rows.append(row)
    out = pd.DataFrame(rows)
    by_kind = out.set_index("kind")["pass_all_four"]
    ratios = {f"{a} / {b}": float(by_kind[a] / by_kind[b]) for a, b in combinations(by_kind.index, 2) if by_kind[b] > 0}
    return out, {"ratios": ratios, "real": None if real is None else real.round(4).to_dict()}


# ---------------------------------------------------------------------------- #
# 3. Local dependence
# ---------------------------------------------------------------------------- #
def pair_residuals(observed: np.ndarray, expected: np.ndarray, n: int, flags: list[str], model: str) -> pd.DataFrame:
    rows = []
    for j, k in combinations(range(len(flags)), 2):
        e = float(np.clip(expected[j, k], 1e-9, 1 - 1e-9))
        o = float(observed[j, k])
        rows.append({"model": model, "pair": f"{flags[j]} + {flags[k]}", "observed": o, "expected": e, "z": (o - e) / np.sqrt(e * (1 - e) / n)})
    return pd.DataFrame(rows)


def main() -> None:
    parser = make_parser("Recovery, pass-rate ratios, local dependence and loadings for the story's checks", backend=False)
    args = parser.parse_args()
    summary: dict = {"pass_mark": ARI_PASS}

    # 1
    kinds, real = clumping_scores()
    confusion, accuracy = recover(kinds)
    merged = {}
    for k, v in kinds.items():
        key = "overlapping types" if k in ("six types", "eight types") else k
        merged[key] = np.concatenate([merged[key], v]) if key in merged else v
    confusion_merged, accuracy_merged = recover(merged)
    log(f"clumping names the kind correctly {accuracy:.0%} of the time (kinds apart), {accuracy_merged:.0%} (six and eight merged)")
    log("\n" + confusion.to_string())
    rank = {
        k: {"sets": len(v), "below_real": int((v < real).sum()), "median": float(np.median(v)), "range": [float(v.min()), float(v.max())]}
        for k, v in kinds.items()
    }
    summary["clumping"] = {
        "real": real,
        "accuracy": accuracy,
        "accuracy_merged": accuracy_merged,
        "confusion": confusion.to_dict(),
        "confusion_merged": confusion_merged.to_dict(),
        "real_rank": rank,
    }

    def melt(matrix: pd.DataFrame, grouping: str) -> pd.DataFrame:
        return matrix.rename_axis("true").reset_index().melt(id_vars="true", var_name="assigned", value_name="sets").assign(grouping=grouping)

    long = pd.concat([melt(confusion, "kinds apart"), melt(confusion_merged, "six and eight merged")])

    # 2
    rates, extra = replication_rates()
    log("\n" + rates.round(3).to_string(index=False))
    summary["replication"] = {"rates": rates.to_dict(orient="records"), **extra}

    # 3 and 4
    table, flags = load_analysis(MAIN_YEARS)
    X = to_flag_matrix(table, flags).astype(float)
    n = X.shape[0]
    observed = (X.T @ X) / n
    frames = []
    for k in (4, 8):
        fit = load_lca_fit(args.results, k, table, flags)
        expected = (fit.condition_rates.T * fit.class_sizes) @ fit.condition_rates
        frames.append(pair_residuals(observed, expected, n, flags, f"{k} groups"))
    trait = fit_latent_trait(X, n_dims=4, seed=args.seed)
    _, joint = latent_trait_pair_probabilities(trait)
    frames.append(pair_residuals(observed, joint, n, flags, "4 scales"))
    residuals = pd.concat(frames, ignore_index=True)
    local = {}
    for model, group in residuals.groupby("model", sort=False):
        worst = group.reindex(group["z"].abs().sort_values(ascending=False).index).head(5)
        local[model] = {
            "pairs": len(group),
            "mean_abs_z": float(group["z"].abs().mean()),
            "pairs_over_3": int((group["z"].abs() > 3).sum()),
            "worst": worst[["pair", "observed", "expected", "z"]].round(4).to_dict(orient="records"),
        }
        log(f"   {model}: mean |z| {local[model]['mean_abs_z']:.2f}, {local[model]['pairs_over_3']} of {len(group)} pairs with |z| > 3")
    summary["local_dependence"] = local

    loadings = pd.DataFrame(trait.slopes, index=flags, columns=[f"scale {d + 1}" for d in range(4)]).assign(intercept=trait.intercepts)
    summary["loadings"] = {
        "estimation": "marginal maximum likelihood by EM, finished with bounded L-BFGS, on a 7-point Gauss-Hermite grid per scale; slopes bounded at 10",
        "rotation": "varimax, signs set so each scale's largest slope is positive",
        "at_bound": trait.at_bound,
        "log_likelihood": trait.log_likelihood,
        "table": loadings.round(3).to_dict(orient="index"),
    }
    log("\n" + loadings.round(2).to_string())

    for out in (args.results, TABLES):
        long.to_csv(out / "clumping_recovery.csv", index=False)
        rates.to_csv(out / "replication_ratios.csv", index=False)
        residuals.to_csv(out / "local_dependence.csv", index=False)
        loadings.rename_axis("diagnosis").to_csv(out / "loadings_4scales.csv")
        save_json(summary, out / "check_diagnostics.json")
    log(f"wrote check_diagnostics.json and four tables to {args.results} and {TABLES}")


if __name__ == "__main__":
    main()

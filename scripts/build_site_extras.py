"""Write ``extras.json``, the additional numbers and pictures the story page draws from.

``build_site_data.py`` writes the site's main data files. This script adds one
file with the pieces that compare the real children with simulated children
in pictures, and the descriptive numbers that use the survey's weights:

``sorted``
    Three sets of children (real, simulated with no types, simulated from
    four types), each sorted into four groups by a fresh latent class fit and
    binned into tiles: for every tile, how many children and which group most
    of them were put in. This is the opening picture: sorting gives four tidy
    corners whether or not types exist.
``spread``
    The estimated spread of positions with no bell-curve assumption
    (``fit_latent_density``) for the real children and for one simulated set
    of each kind (two scales, four scales, four types), on the site's axes,
    and the diagnoses that mark the densest spots of the real children.
``lumpiness``
    The gain of that estimate over a bell curve for every simulated set of
    every kind (steps 14 and 18), and the real value.
``thresholds``
    For each pass mark, the share of simulated sets of each kind that pass
    all four replication checks, and whether the real children do; and the
    count of sets passing each check at the mark fixed in advance.
``outcomes``
    Weighted outcome rates by group with design-based 95% intervals
    (strata: survey year, state and the survey's stratum; one sampled child
    per household), the same rates by number of reported diagnoses, and by
    thirds of each child's average position on each of the two scales.
``scales_bic``
    Penalized misfit (BIC) of the latent trait model with two to five scales.
``group_ages``
    Mean age, share aged 12 to 17 and share of boys, by group.
``followed``
    For the one row of answers the story follows (ADHD and anxiety only), the
    number of bootstrap resamples in which a fresh four-group sorting puts that
    row in each group, and the group in each resample in order (for the replay).

Usage::

    python scripts/build_site_extras.py --results results
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, backend_or_exit, load_analysis, load_lca_fit, log, make_parser, save_json
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import draw_positions, fit_latent_density, fit_latent_trait, simulate_latent_trait
from nsch_subtypes.lca import simulate_classes
from nsch_subtypes.site_data import axis_alignment
from nsch_subtypes.validate import class_probabilities, match_classes

DEVELOPMENTAL = ("dev_delay", "learning", "speech", "intellectual")
PSYCHIATRIC = ("anxiety", "depression", "adhd", "behavior")
ORDER = [(False, False), (True, False), (False, True), (True, True)]  # fewer, developmental, mental health, both
PASS_MARK = 0.65
REPLICATION = ["held-out years", "2025 forward test", "age 6-11 refit", "age 12-17 refit"]
TILE, LIMIT = 0.3, 3.3
FOLLOWED = ("adhd", "anxiety")  # the row of answers the story follows: these two and no others
FOLLOWED_RESAMPLES = 200


def site_order(rates: np.ndarray, flags: list[str]) -> np.ndarray:
    """For each class of a four-class fit, its place in the site's order (fewer, developmental, mental health, both)."""
    dev = rates[:, [flags.index(f) for f in DEVELOPMENTAL]].mean(axis=1)
    psy = rates[:, [flags.index(f) for f in PSYCHIATRIC]].mean(axis=1)
    pattern = list(zip(dev > (dev.min() + dev.max()) / 2, psy > (psy.min() + psy.max()) / 2, strict=True))
    if sorted(pattern) != sorted(ORDER):
        # Not the four combinations: order by developmental then mental-health level instead.
        return np.argsort(np.argsort(dev + 2 * psy))
    return np.array([ORDER.index((bool(d), bool(p))) for d, p in pattern])


def sorted_tiles(X: np.ndarray, flags: list[str], fit_lca, seed: int, trait=None) -> dict:
    """One dataset sorted into four groups and binned into tiles on the site's axes."""
    trait = trait if trait is not None else fit_latent_trait(X, n_dims=2, seed=seed)
    positions = draw_positions(trait, X, n_draws=1, seed=seed)[:, 0, :] @ axis_alignment(trait.slopes, flags)
    classes = fit_lca(X, 4, n_starts=10, seed=seed)
    group = site_order(classes.condition_rates, flags)[classes.labels]
    edges = np.arange(-LIMIT, LIMIT + TILE / 2, TILE)
    ix = np.clip(np.digitize(positions[:, 0], edges) - 1, 0, len(edges) - 2)
    iy = np.clip(np.digitize(positions[:, 1], edges) - 1, 0, len(edges) - 2)
    frame = pd.DataFrame({"ix": ix, "iy": iy, "g": group})
    tiles = []
    for (i, j), cell in frame.groupby(["ix", "iy"]):
        counts = np.bincount(cell["g"], minlength=4)
        if counts.sum() >= 3:
            tiles.append([int(i), int(j), int(counts.sum()), int(counts.argmax())])
    return {"tile": TILE, "limit": LIMIT, "n": len(edges) - 1, "tiles": tiles, "shares": np.bincount(group, minlength=4).tolist()}


def spread_panel(X: np.ndarray, flags: list[str], seed: int, trait=None) -> tuple[dict, object, object]:
    """The estimated spread of one dataset on the site's axes: grid points with a visible share of children."""
    trait = trait if trait is not None else fit_latent_trait(X, n_dims=2, seed=seed)
    density = fit_latent_density(trait, X)
    where = density.nodes @ axis_alignment(trait.slopes, flags)
    keep = density.weights > 2e-4
    points = [[round(float(x), 2), round(float(y), 2), round(float(w), 5)] for (x, y), w in zip(where[keep], density.weights[keep], strict=True)]
    top = float(np.sort(density.weights)[::-1][:20].sum())
    return {"points": points, "gain": float(density.improvement), "densest20": top, "step": float(np.diff(np.unique(density.nodes[:, 0]))[0])}, trait, density


def dense_spots(trait, density, flags: list[str], n_spots: int = 4) -> list[dict]:
    """The densest spots of an estimated spread, each named by the diagnoses most children there would report."""
    nodes, weights = density.nodes, density.weights
    where = nodes @ axis_alignment(trait.slopes, flags)
    used = np.zeros(len(weights), bool)
    spots = []
    for i in np.argsort(weights)[::-1]:
        if used[i]:
            continue
        near = (((nodes - nodes[i]) ** 2).sum(axis=1) < 0.45**2) & ~used
        used |= near
        centre = nodes[near].T @ weights[near] / weights[near].sum()
        p = 1 / (1 + np.exp(-(trait.slopes @ centre + trait.intercepts)))
        common = [flags[j] for j in np.argsort(-p) if p[j] >= 0.5]
        at = where[near].T @ weights[near] / weights[near].sum()
        spots.append({"x": float(at[0]), "y": float(at[1]), "share": float(weights[near].sum()), "common": common, "expected_count": float(p.sum())})
        if len(spots) == n_spots:
            break
    return spots


def design_mean(frame: pd.DataFrame, outcome: str, inside: np.ndarray) -> dict:
    """A weighted share within a subgroup, with a design-based 95% interval (linearized ratio estimator)."""
    d = frame[frame[outcome].notna()]
    member = inside[d.index.to_numpy()].astype(float)
    num, den = d["weight"] * member * d[outcome], d["weight"] * member
    ratio = num.sum() / den.sum()
    z = (num - ratio * den) / den.sum()
    variance = 0.0
    for _, stratum in pd.DataFrame({"z": z, "year": d["year"], "state": d["state"], "stratum": d["stratum"]}).groupby(["year", "state", "stratum"]):
        m = len(stratum)
        if m > 1:
            variance += m / (m - 1) * ((stratum["z"] - stratum["z"].mean()) ** 2).sum()
    half = 1.96 * np.sqrt(variance)
    return {"share": float(ratio), "low": float(max(ratio - half, 0)), "high": float(min(ratio + half, 1)), "n": int(member.sum())}


def followed_row(X: np.ndarray, flags: list[str], four, fit_lca, seed: int) -> dict:
    """Resample the children, sort again, and count which group the followed row of answers lands in each time."""
    row = np.zeros((1, len(flags)), dtype=np.uint8)
    row[0, [flags.index(f) for f in FOLLOWED]] = 1
    to_site = site_order(four.condition_rates, flags)
    rng = np.random.default_rng(seed + 3000)
    by_group = np.zeros(4, dtype=int)
    sequence = []
    for b in range(FOLLOWED_RESAMPLES):
        fit = fit_lca(X[rng.integers(0, len(X), len(X))], 4, n_starts=5, seed=seed + b)
        perm = match_classes(four.condition_rates, fit.condition_rates)  # the resample's class for each original class
        probabilities = class_probabilities(row, fit.class_sizes, fit.condition_rates)[0][perm]
        group = to_site[int(probabilities.argmax())]
        by_group[group] += 1
        sequence.append(group)
    return {"resamples": FOLLOWED_RESAMPLES, "by_group": by_group.tolist(), "sequence": sequence}


def main() -> None:
    parser = make_parser("Write extras.json for the story page")
    parser.add_argument("--tables", type=Path, default=REPO / "reports" / "tables", help="the committed summary tables")
    parser.add_argument("--out", type=Path, default=REPO / "site" / "static" / "data", help="where extras.json goes")
    args = parser.parse_args()
    fit_lca = backend_or_exit(args.backend, "lca")["lca"]

    table, flags = load_analysis(MAIN_YEARS)
    table = table.reset_index(drop=True)
    X = to_flag_matrix(table, flags)
    n = len(X)
    four = load_lca_fit(args.results, 4, table, flags)
    trait = fit_latent_trait(X, n_dims=2, seed=args.seed)
    trait4 = fit_latent_trait(X, n_dims=4, seed=args.seed)
    log("fitting three and five scales for the fit comparison (five takes about ten minutes)")
    scales_bic = {2: trait.bic(), 4: trait4.bic()}
    for d in (3, 5):
        scales_bic[d] = fit_latent_trait(X, n_dims=d, seed=args.seed).bic()
    # Two and three scales: show the fits the papers' fit table reports (step 11), so the site and
    # the papers print the same numbers; a refit here lands within a few points of them.
    comparison_file = args.results.parent / "results" / "model_comparison.csv"
    if comparison_file.exists():
        step11 = pd.read_csv(comparison_file)
        step11 = step11[step11["family"] == "latent trait"].set_index("size")["bic"]
        scales_bic.update({d: float(step11[d]) for d in (2, 3) if d in step11.index})

    no_types = simulate_latent_trait(trait, n, seed=args.seed + 500)
    four_scales = simulate_latent_trait(trait4, n, seed=args.seed + 2000)
    types = simulate_classes(four.class_sizes, four.condition_rates, n, seed=args.seed + 700)

    log("sorting each set into four groups")
    sorted_sets = {
        "real": sorted_tiles(X, flags, fit_lca, args.seed, trait=trait),
        "no_types": sorted_tiles(no_types, flags, fit_lca, args.seed),
        "four_types": sorted_tiles(types, flags, fit_lca, args.seed),
    }

    log("estimating the spread of each set")
    real_panel, real_trait, real_density = spread_panel(X, flags, args.seed, trait=trait)
    spread = {
        "real": real_panel,
        "two_scales": spread_panel(no_types, flags, args.seed)[0],
        "four_scales": spread_panel(four_scales, flags, args.seed)[0],
        "four_types": spread_panel(types, flags, args.seed)[0],
        "spots": dense_spots(real_trait, real_density, flags),
    }

    lumpiness: dict[str, list[float]] = {}
    nulls = args.results / "smooth_nulls.csv"
    if nulls.exists():
        by_kind = pd.read_csv(nulls).groupby("data")["improvement"]
        kinds = {"continuum": "two_scales", "three scales": "three_scales", "four scales": "four_scales", "smooth 0.5": "smooth", "classes": "four_types"}
        for name, key in kinds.items():
            if name in by_kind.groups:
                lumpiness[key] = by_kind.get_group(name).round(1).tolist()
    lumpiness_real = float(real_density.improvement)

    calibration = pd.read_csv(args.tables / "replication_calibration.csv")
    checks = calibration[calibration["check"].isin(REPLICATION)]
    real_scores = checks[checks["data"] == "real"].set_index("check")["ari"]
    thresholds = []
    for mark in [0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9]:
        row = {"mark": mark, "real": bool((real_scores >= mark).all())}
        for data, key in [("continuum", "no_types"), ("4 classes", "four_types")]:
            sets = checks[checks["data"] == data]
            row[key] = float(sets.assign(ok=sets["ari"] >= mark).groupby("replicate")["ok"].all().mean())
        thresholds.append(row)
    pass_counts = {}
    for data, key in [("continuum", "no_types"), ("4 classes", "four_types")]:
        sets = calibration[calibration["data"] == data]
        pass_counts[key] = {check: [int((g["ari"] >= PASS_MARK).sum()), int(len(g))] for check, g in sets.groupby("check")}
        replication_sets = sets[sets["check"].isin(REPLICATION)]
        all_four = replication_sets.assign(ok=replication_sets["ari"] >= PASS_MARK).groupby("replicate")["ok"].all()
        pass_counts[key]["all four"] = [int(all_four.sum()), int(len(all_four))]

    group = site_order(four.condition_rates, flags)[four.labels]
    frame = table.copy()
    frame["y_severity"] = np.where(frame["severity"].isna(), np.nan, (frame["severity"] == "severe").astype(float))
    frame["y_forgone_care"] = np.where(frame["forgone_care"].isna(), np.nan, (frame["forgone_care"] == "yes").astype(float))
    frame["y_er_visits"] = np.where(frame["er_visits"].isna(), np.nan, (frame["er_visits"] != "none").astype(float))
    count = X.sum(axis=1)
    bands = [("0 or 1", count <= 1), ("2 or 3", (count >= 2) & (count <= 3)), ("4 or 5", (count >= 4) & (count <= 5)), ("6 or more", count >= 6)]
    # Each child's average position on the two scales, cut into thirds, to show which scale an outcome follows.
    where = trait.scores @ axis_alignment(trait.slopes, flags)
    thirds = {}
    for axis, key in enumerate(["by_developmental", "by_mental_health"]):
        low, high = np.quantile(where[:, axis], [1 / 3, 2 / 3])
        at = where[:, axis]
        thirds[key] = [("lowest third", at <= low), ("middle third", (at > low) & (at <= high)), ("highest third", at > high)]
    outcomes = {}
    for outcome in ["severity", "forgone_care", "er_visits"]:
        outcomes[outcome] = {
            "by_group": [design_mean(frame, f"y_{outcome}", group == g) for g in range(4)],
            "by_count": [{"label": name, **design_mean(frame, f"y_{outcome}", mask)} for name, mask in bands],
            **{key: [{"label": name, **design_mean(frame, f"y_{outcome}", mask)} for name, mask in cuts] for key, cuts in thirds.items()},
        }
    age = [
        {
            "mean_age": float(frame.loc[group == g, "age"].mean()),
            "share_12_17": float((frame.loc[group == g, "age"] >= 12).mean()),
            "share_boys": float((frame.loc[group == g, "sex"] == "male").mean()),
        }
        for g in range(4)
    ]
    age_all = {"mean_age": float(frame["age"].mean()), "share_12_17": float((frame["age"] >= 12).mean()), "share_boys": float((frame["sex"] == "male").mean())}

    log(f"resampling {FOLLOWED_RESAMPLES} times to see where the followed row lands")
    followed = followed_row(X, flags, four, fit_lca, args.seed)

    save_json(
        {
            "sorted": sorted_sets,
            "spread": spread,
            "lumpiness": {"real": lumpiness_real, **lumpiness},
            "thresholds": thresholds,
            "pass_counts": pass_counts,
            "pass_mark": PASS_MARK,
            "scales_bic": {str(d): float(b) for d, b in scales_bic.items()},
            "outcomes": outcomes,
            "group_ages": {"by_group": age, "all": age_all},
            "followed": followed,
        },
        args.out / "extras.json",
    )
    log(f"wrote extras.json to {args.out}")


if __name__ == "__main__":
    main()

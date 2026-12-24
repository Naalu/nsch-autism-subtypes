"""Step 15 of 17. What do the replication checks score when there are no groups to find?

Why this step exists
--------------------
Steps 4, 5, 8 and 9 report how well the K classes come back in other
children (later survey years, the 2025 file, each age band) and under a
second method (k-means). On the real data those scores pass the 0.65 line.
Step 14 showed that bootstrap stability also passes on data simulated from a
smooth two-dimensional continuum with no classes in it, so "stable" does not
mean "groups". The same question has to be asked of the replication checks:
if the children were a continuum, would a four-class partition of one set of
them still reproduce in another set? If it would, then replication tells us
the partition is reproducible, which is worth knowing, but it does not tell
us the pieces are groups. If it would not, the real data have more
class-like structure than the map suggests.

What happens here
-----------------
1. Fit the two-dimensional latent trait model to the real 2016 to 2024
   children (as in steps 12 and 14) and load the K-class model from step 3.
2. For each of ``--replicates`` rounds and each of the two models, simulate
   flags for every real child (2016 to 2024 and 2025), keeping each child's
   real survey year and age so the splits below are the real splits. The
   continuum data contain no classes; the class data contain exactly K.
3. On each simulated dataset run the four checks exactly as the real steps
   do: a K-class fit on the pooled 2016 to 2024 rows (the analogue of step
   3), then held-out years (step 5), the 2025 forward test (step 8), age
   bands (step 9) and k-means against the classes (step 4).
4. Write every ARI beside the real values read from this folder's
   ``replicate.json``, ``forward_2025.json``, ``age_bands.json`` and
   ``crosscheck_kmeans.json``.

Reading the table: a real ARI inside the range the continuum produces says
the check cannot separate groups from a continuum at this K. A real ARI
below the continuum's range says the real partition reproduces less well
than a smooth cloud would; above the class model's range would be
surprising and worth a second look.

Answers that depend on age and survey year
------------------------------------------
By default a simulated child's answers do not depend on the child's age or
survey year, although the real answers do (older children have more
mental-health diagnoses, for one). The checks split children by year and by
age, so a simulation without that dependence makes those splits easier to
pass than they are for real children. ``--depend-on age`` fits the no-classes
model separately to ages 6 to 11 and 12 to 17 and draws each child's answers
from the model for the child's own band; ``--depend-on age-year`` does the
same within each band for 2016 to 2021 and 2022 onwards (the 2025 children
use the later model). There are still no classes anywhere: only the way
diagnoses vary with age and year is carried over (Hennig and Lin 2015: the
reference model should hold every feature of the data that is not
clustering).

Data with types, matched to the data without
---------------------------------------------
By default the sets with types come from the K-class model the checks
themselves use, fitted to everyone. ``--types-k J`` instead simulates only
sets with types, drawn from a J-class model (for example the number of
classes the BIC prefers), fitted within each cell of ``--depend-on`` so that
class sizes and condition rates change with age band and survey era exactly
as the answers do in the no-types sets. The checks still sort every set into
K groups. Outputs gain ``_types<J>``.

Outputs, under ``--results``::

    replication_calibration.csv      one row per (data, replicate, check): ari, n
    replication_calibration.json     the real values, the simulated ranges and the settings

Scales with an uneven spread
----------------------------
``--blurred-scales`` simulates only sets with no classes whose children sit
on four scales with a lopsided spread: the four-scale model is fitted to the
real children, their spread along the scales is estimated with no assumed
shape, blurred (``--blur-width``, as step 18 does), and children are drawn
from it. This is the replication check for the story's "scales with an
uneven spread". With ``--depend-on age-year`` the model, the spread and the
blur are fitted separately in each age band and survey era, as the other
matched kinds are. Outputs are named replication_calibration_blurred4.*
(``_blurred4_age-year.*`` when fitted by cell).

Scales with a two-bell spread
-----------------------------
``--mixture-scales`` simulates only sets from the four-scale model whose
spread is a mix of two bell curves (step 21), fitted to all the children,
or separately in each age band and survey era with ``--depend-on age-year``.
Outputs are named replication_calibration_mixture4.* (``_mixture4_age-year.*``
when fitted by cell).

Types moved toward each other
-----------------------------
``--separation s`` (with ``--types-k``) moves every class's condition rates
a fraction ``s`` of the way from its cell's overall rates: 1 keeps the fitted
types, 0 makes every class identical (no types and no co-occurrence beyond
chance), and values between give types that overlap more. Class sizes and
each condition's overall rate in the cell stay as fitted. Each simulated set
uses the same random draws at every ``s``, so the sets differ only in how far
apart the types are. Outputs gain ``_sep<s>``.

Running a kind in pieces
------------------------
``--replicate-start N`` numbers the first simulated set N, so ``--replicates
5 --replicate-start 20`` makes sets 20 to 24, exactly the sets 20 to 24 of a
single long run (every set's seed comes from its number). Outputs gain
``_from<N>``; ``scripts/merge_shards.py`` joins the pieces into the file a
single run writes. This is how ``hpc/`` spreads a kind across a cluster.

``--bell-gap g`` (with ``--mixture-scales``) moves the two bells apart
(g > 1) or together (g < 1) around their weighted center before simulating
(``mixture_spread.separate_bells``); outputs gain ``_gap<g>``. It is the
scale-model counterpart of ``--separation``.

``--select-k`` also applies the stability rule that chose K for the real
children to the 2016 to 2024 part of every simulated set: for K = 2, 3, ...
it fits K groups (``--n-starts`` starts), refits ``--stability-boot``
resamples (``--stability-starts`` starts each), and records each K's least
stable group (mean Jaccard). The chosen K is the largest K whose groups all
reach 0.75; the search stops after two unstable K in a row or at
``--select-k-max``. Rows with check ``stability K=<k>`` hold the least stable
group's Jaccard and the row ``selected K`` holds the choice, so the whole
pipeline (choose K, then replicate) can be scored against the real children,
who chose K = 4 and passed all four tests. Outputs gain ``_selectk``.

Usage::

    python scripts/15_replication_calibration.py --results results_k4 --k 4
    python scripts/15_replication_calibration.py --results results_k4 --k 4 --scales 4 --depend-on age-year --replicates 100
    python scripts/15_replication_calibration.py --results results_k4 --k 4 --mixture-scales --depend-on age-year --replicates 100
    python scripts/15_replication_calibration.py --results results_k4 --k 4 --types-k 4 --depend-on age-year --separation 0.5 --replicates 100
    python scripts/15_replication_calibration.py --results results_k4 --k 4 --replicates 2 --n-starts 5 --kmeans-starts 20 --kmeans-seeds 1   # quicker
"""

from __future__ import annotations

import dataclasses
import importlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, backend_or_exit, load_analysis, load_lca_fit, log, make_parser, resolve_k, save_json
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_density, fit_latent_trait, simulate_latent_trait
from nsch_subtypes.lca import simulate_classes
from nsch_subtypes.validate import ARI_PASS, JACCARD_STABLE, adjusted_rand_index, bootstrap_stability, class_probabilities, match_classes, relabel_to_match

FIT_YEARS = range(2016, 2022)  # step 5's model A
HELD_OUT_YEARS = range(2022, 2025)  # step 5's model B and the children both label
BANDS = ((6, 11), (12, 17))  # step 9
CHECKS = ("held-out years", "2025 forward test", "age 6-11 refit", "age 12-17 refit", "second method (k-means)")

# Where the real steps leave each check's ARI, relative to the results folder.
REAL_SOURCES = {
    "held-out years": ("replicate.json", ("ari",)),
    "2025 forward test": ("forward_2025.json", ("ari",)),
    "age 6-11 refit": ("age_bands.json", ("bands", "6_11", "ari")),
    "age 12-17 refit": ("age_bands.json", ("bands", "12_17", "ari")),
    "second method (k-means)": ("crosscheck_kmeans.json", ("ari",)),
}


def matched_ari(reference_rates: np.ndarray, reference_labels: np.ndarray, fit, mask=None) -> float:
    """ARI between a reference labeling and a fresh fit's labels, after matching the fit's classes to the reference profiles.

    ARI itself does not depend on class numbering; the matching is kept so
    the procedure is the one the real steps use.
    """
    perm = match_classes(reference_rates, fit.condition_rates)
    labels = relabel_to_match(fit.labels, perm)
    return adjusted_rand_index(reference_labels, labels)


def run_checks(
    X: np.ndarray, X_2025: np.ndarray, table: pd.DataFrame, k: int, backend, n_starts: int, kmeans_starts: int, kmeans_seeds: int, seed: int
) -> dict[str, tuple[float, int]]:
    """The four replication checks on one dataset. Returns {check: (ari, n children compared)}."""
    fit_lca, kmeans = backend["lca"], backend["kmeans"]
    out = {}

    # The analogue of step 3: the pooled K-class model these checks are about.
    pooled = fit_lca(X, k, n_starts=n_starts, seed=seed)

    # Step 5: model A on the early years labels the late children; model B is fit on them.
    early = table["year"].isin(list(FIT_YEARS)).to_numpy()
    late = table["year"].isin(list(HELD_OUT_YEARS)).to_numpy()
    model_a = fit_lca(X[early], k, n_starts=n_starts, seed=seed)
    model_b = fit_lca(X[late], k, n_starts=n_starts, seed=seed)
    labels_from_a = class_probabilities(X[late], model_a.class_sizes, model_a.condition_rates).argmax(axis=1)
    out["held-out years"] = (matched_ari(model_a.condition_rates, labels_from_a, model_b), int(late.sum()))

    # Step 8: the frozen pooled model labels the 2025 children; a fresh model is fit on them.
    frozen_labels = class_probabilities(X_2025, pooled.class_sizes, pooled.condition_rates).argmax(axis=1)
    refit = fit_lca(X_2025, k, n_starts=n_starts, seed=seed)
    out["2025 forward test"] = (matched_ari(pooled.condition_rates, frozen_labels, refit), int(X_2025.shape[0]))

    # Step 9: the pooled model's labels for each age band against a fit on the band alone.
    for lo, hi in BANDS:
        in_band = table["age"].between(lo, hi).to_numpy()
        pooled_labels = class_probabilities(X[in_band], pooled.class_sizes, pooled.condition_rates).argmax(axis=1)
        band_fit = fit_lca(X[in_band], k, n_starts=n_starts, seed=seed)
        out[f"age {lo}-{hi} refit"] = (matched_ari(pooled.condition_rates, pooled_labels, band_fit), int(in_band.sum()))

    # Step 4: k-means on the flags against the pooled classes; lowest inertia across seeds.
    runs = [kmeans(X, k, n_starts=kmeans_starts, seed=seed + i) for i in range(kmeans_seeds)]
    best = min(runs, key=lambda run: run.inertia)
    out["second method (k-means)"] = (adjusted_rand_index(pooled.labels, best.labels), int(X.shape[0]))
    return out


def strata(table: pd.DataFrame, depend_on: str) -> np.ndarray:
    """An integer cell for every child: 0 for all with ``none``; age band with ``age``; age band and era with ``age-year``."""
    cell = np.zeros(len(table), dtype=int)
    if depend_on in ("age", "age-year"):
        cell += table["age"].between(*BANDS[1]).to_numpy().astype(int)
    if depend_on == "age-year":
        cell += 2 * (table["year"] >= HELD_OUT_YEARS[0]).to_numpy().astype(int)
    return cell


def simulate_by_cell(models: dict, cells: np.ndarray, n_flags: int, seed: int) -> np.ndarray:
    """Draw every child's answers from the no-classes model fitted to the child's own cell."""
    out = np.zeros((len(cells), n_flags), dtype=np.uint8)
    for cell, model in models.items():
        rows = np.flatnonzero(cells == cell)
        out[rows] = simulate_latent_trait(model, len(rows), seed=seed + 7919 * cell)
    return out


def simulate_classes_by_cell(models: dict, cells: np.ndarray, n_flags: int, seed: int) -> np.ndarray:
    """Draw every child's answers from the class model fitted to the child's own cell."""
    out = np.zeros((len(cells), n_flags), dtype=np.uint8)
    for cell, model in models.items():
        rows = np.flatnonzero(cells == cell)
        out[rows] = simulate_classes(model.class_sizes, model.condition_rates, len(rows), seed=seed + 7919 * cell)
    return out


def separate(model, s: float):
    """The class model with every class's condition rates moved a fraction ``s`` of the way from the overall rates.

    The overall rate of each condition (class sizes times class rates) is the
    same at every ``s``, so only how far apart the classes sit changes.
    """
    sizes = np.asarray(model.class_sizes, dtype=float)
    rates = np.asarray(model.condition_rates, dtype=float)
    overall = (sizes / sizes.sum()) @ rates
    return dataclasses.replace(model, condition_rates=overall[None, :] + s * (rates - overall[None, :]))


def simulate_each_cell(draw, models: dict, cells: np.ndarray, n_flags: int, seed: int) -> np.ndarray:
    """Draw every child's answers with ``draw(model, n, seed)``, using the model fitted to the child's own cell."""
    out = np.zeros((len(cells), n_flags), dtype=np.uint8)
    for cell, model in models.items():
        rows = np.flatnonzero(cells == cell)
        out[rows] = draw(model, len(rows), seed + 7919 * cell)
    return out


def select_k(X: np.ndarray, fit_lca, k_max: int, n_starts: int, n_boot: int, boot_starts: int, seed: int) -> tuple[int, list[tuple[int, float]]]:
    """The stability rule of step 6 on one dataset: the largest K whose groups all have mean bootstrap Jaccard >= 0.75.

    K runs from 2 up; the search stops after two unstable K in a row (as for the
    real children, unstable at K = 5 to 8) or at ``k_max``. Returns the chosen K
    (1 if no K is stable) and each K tried with its least stable group's Jaccard.
    """
    chosen, misses, tried = 1, 0, []
    for k in range(2, k_max + 1):
        reference = fit_lca(X, k, n_starts=n_starts, seed=seed)

        def refit(resampled: np.ndarray, n_classes: int) -> np.ndarray:
            return fit_lca(resampled, n_classes, n_starts=boot_starts, seed=seed).labels

        least = float(bootstrap_stability(X, reference.labels, refit, k, n_boot=n_boot, seed=seed + 1).mean.min())
        tried.append((k, least))
        if least >= JACCARD_STABLE:
            chosen, misses = k, 0
        else:
            misses += 1
            if misses == 2:
                break
    return chosen, tried


def real_values(results_dir: Path) -> dict[str, float | None]:
    """The real checks' ARIs from the step outputs in ``results_dir``; None where a step has not run."""
    values = {}
    for check, (file, keys) in REAL_SOURCES.items():
        path = results_dir / file
        value = None
        if path.exists():
            value = json.loads(path.read_text())
            for key in keys:
                value = value.get(key) if isinstance(value, dict) else None
        values[check] = value
    return values


def main() -> None:
    parser = make_parser("The replication checks on data simulated from a continuum and from the class model")
    parser.add_argument("--k", type=int, default=None, help="number of classes (default: step 13's choice)")
    parser.add_argument("--replicates", type=int, default=5, help="simulated datasets per kind")
    parser.add_argument(
        "--scales",
        type=int,
        default=2,
        help="continuous scales in the no-classes simulation (default 2). With another number only the no-classes "
        "sets are simulated and the outputs are named replication_calibration_scales<N>.*, so the main files are untouched",
    )
    parser.add_argument(
        "--depend-on",
        choices=("none", "age", "age-year"),
        default="none",
        help="let simulated no-classes answers depend on the child's age band, or on age band and survey era (see the module docstring). "
        "With anything but none only the no-classes sets are simulated and the output name gains the choice",
    )
    parser.add_argument(
        "--types-k",
        type=int,
        default=None,
        help="simulate only sets with types, from a model with this many classes fitted within each --depend-on cell (see the docstring)",
    )
    parser.add_argument(
        "--linked",
        choices=("A", "B"),
        default=None,
        help="with --types-k, link the diagnoses of this block inside each class (step 39 and docs/linked-groups-plan.md)",
    )
    parser.add_argument("--blurred-scales", action="store_true", help="simulate only sets from four scales with a blurred real spread (see the docstring)")
    parser.add_argument("--mixture-scales", action="store_true", help="simulate only sets from four scales with a two-bell spread (see the docstring)")
    parser.add_argument("--blur-width", type=float, default=1.0, help="with --blurred-scales, how far to blur the real spread, in scale units")
    parser.add_argument(
        "--separation", type=float, default=None, help="with --types-k, move the types this fraction of the way from the overall rates (see the docstring)"
    )
    parser.add_argument("--replicate-start", type=int, default=None, help="number the first simulated set this, to run a kind in pieces (see the docstring)")
    parser.add_argument("--bell-gap", type=float, default=None, help="with --mixture-scales, multiply the gap between the two bells by this (see docstring)")
    parser.add_argument("--select-k", action="store_true", help="also apply the stability rule for K to every simulated set (see the docstring)")
    parser.add_argument("--select-k-max", type=int, default=8, help="with --select-k, the largest K tried")
    parser.add_argument("--stability-boot", type=int, default=50, help="with --select-k, bootstrap resamples per K")
    parser.add_argument("--stability-starts", type=int, default=5, help="with --select-k, random starts per bootstrap refit")
    parser.add_argument("--n-starts", type=int, default=20)
    parser.add_argument("--kmeans-starts", type=int, default=200, help="k-means starts per seed, as in step 4")
    parser.add_argument("--kmeans-seeds", type=int, default=5, help="k-means seeds per dataset; the lowest-inertia solution is scored, as in step 4")
    args = parser.parse_args()
    if args.separation is not None and args.types_k is None:
        parser.error("--separation needs --types-k")
    if args.linked is not None and (args.types_k is None or args.separation is not None):
        parser.error("--linked needs --types-k and no --separation")
    if args.bell_gap is not None and not args.mixture_scales:
        parser.error("--bell-gap needs --mixture-scales")

    backend = backend_or_exit(args.backend, "lca", "kmeans")
    k = resolve_k(args)
    table, flags = load_analysis(MAIN_YEARS)
    table_2025, _ = load_analysis([2025])
    X, X_2025 = to_flag_matrix(table, flags), to_flag_matrix(table_2025, flags)
    class_model = load_lca_fit(args.results, k, table, flags)
    log(f"{X.shape[0]} children 2016-2024 and {X_2025.shape[0]} in 2025; K={k}; {args.replicates} replicates per kind")

    cells, cells_2025 = strata(table, args.depend_on), strata(table_2025, args.depend_on)
    log(f"fitting the {args.scales}-dimensional latent trait model to the real data, in {len(np.unique(cells))} cell(s) of children")
    traits = {int(cell): fit_latent_trait(X[cells == cell], n_dims=args.scales, seed=args.seed) for cell in np.unique(cells)}
    for cell in traits:
        log(f"   cell {cell}: {int((cells == cell).sum())} children, {int((cells_2025 == cell).sum())} in 2025")
    main_run = args.scales == 2 and args.depend_on == "none" and args.types_k is None and not args.blurred_scales and not args.mixture_scales
    stem = "replication_calibration"
    if args.mixture_scales:
        from nsch_subtypes.mixture_spread import fit_latent_trait_mixture, separate_bells, simulate_mixture_spread

        stem += "_mixture4" + ("" if args.depend_on == "none" else f"_{args.depend_on}")
        log(f"fitting four scales with a two-bell spread, in {len(np.unique(cells))} cell(s)")
        mixtures = {}
        for cell in np.unique(cells):
            Xc = X[cells == cell]
            mixtures[int(cell)] = fit_latent_trait_mixture(Xc, fit_latent_trait(Xc, n_dims=4, seed=args.seed), n_components=2, seed=args.seed)
            log(f"   cell {cell}: shares {mixtures[int(cell)].shares.round(3).tolist()}, BIC {mixtures[int(cell)].bic():.1f}")
        if args.bell_gap is not None:
            stem += f"_gap{args.bell_gap:g}"
            mixtures = {cell: separate_bells(model, args.bell_gap) for cell, model in mixtures.items()}
            log(f"   bells moved to {args.bell_gap:g} times their fitted distance apart")
    elif args.blurred_scales:
        step18 = importlib.import_module("18_smooth_nulls")
        stem += "_blurred4" + ("" if args.depend_on == "none" else f"_{args.depend_on}")
        log(f"fitting four scales and the real children's free-shape spread along them, then blurring it, in {len(np.unique(cells))} cell(s)")
        copies = {}
        for cell in np.unique(cells):
            Xc = X[cells == cell]
            trait4 = fit_latent_trait(Xc, n_dims=4, seed=args.seed)
            spread = fit_latent_density(trait4, Xc, n_points=11)
            copies[int(cell)] = (trait4, spread.nodes, step18.blur_axes(spread.nodes, spread.weights, args.blur_width))
    elif args.linked is not None:
        from nsch_subtypes.linked_lca import fit_linked_lca, simulate_linked

        stem += f"_linked{args.linked}{args.types_k}" + ("" if args.depend_on == "none" else f"_{args.depend_on}")
        block = importlib.import_module("39_linked_groups").columns(args.linked, flags)
        linked_models = {int(cell): fit_linked_lca(X[cells == cell], args.types_k, block, n_starts=args.n_starts, seed=args.seed) for cell in np.unique(cells)}
    elif args.types_k is not None:
        stem += f"_types{args.types_k}" + ("" if args.depend_on == "none" else f"_{args.depend_on}")
        log(f"fitting {args.types_k}-class models within each cell, to simulate sets with types")
        type_models = {int(cell): backend["lca"](X[cells == cell], args.types_k, n_starts=args.n_starts, seed=args.seed) for cell in np.unique(cells)}
        if args.separation is not None:
            stem += f"_sep{args.separation:g}"
            type_models = {cell: separate(model, args.separation) for cell, model in type_models.items()}
            log(f"   types moved to {args.separation:g} of their fitted distance from each cell's overall rates")
    elif not main_run:
        stem += f"_scales{args.scales}" + ("" if args.depend_on == "none" else f"_{args.depend_on}")
    if args.select_k:
        stem += "_selectk"
    first = args.replicate_start or 0
    if args.replicate_start is not None:
        stem += f"_from{first:03d}"

    rows = []
    for r in range(first, first + args.replicates):
        if args.mixture_scales:
            simulated = {
                "two-bell spread": (
                    simulate_each_cell(simulate_mixture_spread, mixtures, cells, X.shape[1], seed=args.seed + 1300 + r),
                    simulate_each_cell(simulate_mixture_spread, mixtures, cells_2025, X.shape[1], seed=args.seed + 1400 + r),
                )
            }
        elif args.blurred_scales:

            def draw_copy(copy, n, seed):
                trait4, nodes, weights = copy
                return step18.simulate_from_grid(trait4, nodes, weights, n, seed=seed)

            simulated = {
                "blurred spread": (
                    simulate_each_cell(draw_copy, copies, cells, X.shape[1], seed=args.seed + 1100 + r),
                    simulate_each_cell(draw_copy, copies, cells_2025, X.shape[1], seed=args.seed + 1200 + r),
                )
            }
        elif args.linked is not None:
            simulated = {
                f"{args.types_k} linked types": (
                    simulate_each_cell(simulate_linked, linked_models, cells, X.shape[1], seed=args.seed + 1500 + r),
                    simulate_each_cell(simulate_linked, linked_models, cells_2025, X.shape[1], seed=args.seed + 1600 + r),
                )
            }
        elif args.types_k is not None:
            simulated = {
                f"{args.types_k} types": (
                    simulate_classes_by_cell(type_models, cells, X.shape[1], seed=args.seed + 900 + r),
                    simulate_classes_by_cell(type_models, cells_2025, X.shape[1], seed=args.seed + 1000 + r),
                )
            }
        else:
            simulated = {
                "continuum": (
                    simulate_by_cell(traits, cells, X.shape[1], seed=args.seed + 500 + r),
                    simulate_by_cell(traits, cells_2025, X.shape[1], seed=args.seed + 600 + r),
                ),
            }
        if main_run:
            simulated[f"{k} classes"] = (
                simulate_classes(class_model.class_sizes, class_model.condition_rates, X.shape[0], seed=args.seed + 700 + r),
                simulate_classes(class_model.class_sizes, class_model.condition_rates, X_2025.shape[0], seed=args.seed + 800 + r),
            )
        for name, (fake, fake_2025) in simulated.items():
            scores = run_checks(fake, fake_2025, table, k, backend, args.n_starts, args.kmeans_starts, args.kmeans_seeds, args.seed)
            for check, (ari, n) in scores.items():
                rows.append({"data": name, "replicate": r, "check": check, "ari": ari, "n": n})
            log(f"   {name} {r}: " + ", ".join(f"{check} {ari:.3f}" for check, (ari, _) in scores.items()))
            if args.select_k:
                chosen, tried = select_k(fake, backend["lca"], args.select_k_max, args.n_starts, args.stability_boot, args.stability_starts, args.seed + r)
                for kk, least in tried:
                    rows.append({"data": name, "replicate": r, "check": f"stability K={kk}", "ari": least, "n": fake.shape[0]})
                rows.append({"data": name, "replicate": r, "check": "selected K", "ari": float(chosen), "n": fake.shape[0]})
                log(f"   {name} {r}: stability rule chooses K={chosen} (" + ", ".join(f"K={kk} {least:.2f}" for kk, least in tried) + ")")

    results = pd.DataFrame(rows)
    real = real_values(args.results)
    for check, value in real.items():
        if value is not None:
            rows.append({"data": "real", "replicate": 0, "check": check, "ari": value, "n": None})
    table_out = pd.DataFrame(rows)
    table_out.to_csv(args.results / f"{stem}.csv", index=False)

    ranges = {}
    for (name, check), group in results.groupby(["data", "check"], sort=False):
        ranges.setdefault(name, {})[check] = {"min": float(group["ari"].min()), "median": float(group["ari"].median()), "max": float(group["ari"].max())}
    summary = results.pivot_table(index="check", columns="data", values="ari", aggfunc=["min", "max"], sort=False)
    summary.insert(0, "real", pd.Series(real))
    log("ARI by check, real against simulated ranges:\n" + summary.round(3).to_string())

    reading = []
    for check, value in real.items():
        if value is None or "continuum" not in ranges:
            continue
        lo, hi = ranges["continuum"][check]["min"], ranges["continuum"][check]["max"]
        v, lo3, hi3 = (round(x, 3) for x in (value, lo, hi))  # compare at the precision the tables report
        where = "inside" if lo3 <= v <= hi3 else ("below" if v < lo3 else "above")
        reading.append(f"{check}: real {value:.3f} is {where} the continuum's range {lo:.3f} to {hi:.3f}")
    for line in reading:
        log("   " + line)

    save_json(
        {
            "k": k,
            "real": real,
            "simulated_ranges": ranges,
            "reading": reading,
            "pass_line": ARI_PASS,
            "settings": {
                "replicates": args.replicates,
                "scales": args.scales,
                "depend_on": args.depend_on,
                "types_k": args.types_k,
                "blurred_scales": args.blurred_scales,
                "mixture_scales": args.mixture_scales,
                "separation": args.separation,
                "replicate_start": first,
                "blur_width": args.blur_width,
                "n_starts": args.n_starts,
                "kmeans_starts": args.kmeans_starts,
                "kmeans_seeds": args.kmeans_seeds,
                "seed": args.seed,
            },
            "backend": args.backend,
        },
        args.results / f"{stem}.json",
    )
    log(f"wrote {stem}.csv and .json to {args.results}")


if __name__ == "__main__":
    main()

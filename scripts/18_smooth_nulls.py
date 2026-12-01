"""Step 18 of 18. Is the lumpiness of the real children clumps, or only a spread that is not bell-shaped?

Why this step exists
--------------------
Step 14 measures how much better a free-form distribution of positions fits
than a bell curve ("lumpiness"). The real children score far above data
simulated from the two-scale model. But that model draws positions from a
bell curve, so its simulations score near the floor by construction, and the
statistic rises for any departure from a bell curve: a lopsided spread, a
pile of children at the low end, or a third scale left out of the model.
None of those is a group. This step asks how high lumpiness goes for data
that have no groups and are not bell-shaped either.

What happens here
-----------------
Several kinds of data with no groups are simulated, each the size of the real
sample, and each is scored exactly as step 14 scores a dataset (refit the
two-scale model, estimate the free-form distribution, record the gain over
the bell curve):

``smooth h``
    Positions are drawn from the real children's estimated distribution after
    it has been blurred with a round Gaussian kernel of width ``h`` (in units
    of one standard deviation of a scale). Blurring keeps the overall shape
    (lopsidedness, a heavy low end) and removes local clumps narrower than
    about ``h``. Answers are then drawn from the fitted two-scale model.
``three scales``, ``four scales``
    Positions and answers are drawn from the fitted three-scale or four-scale
    model with bell-curve positions, then scored with the two-scale
    statistic. This is the lumpiness that scales left out of the two-scale
    picture produce: diagnoses that go together in more ways than two scales
    describe pile children up when they are drawn on two.

Each simulated set is also sorted into K classes, and the share of children
whose best class has probability below 0.8 is recorded, next to the same
share for the bell-curve continuum and for data simulated from K real
classes. That gives the real children's share a reference.

Measuring on the best-fitting number of scales
----------------------------------------------
Everything above scores lumpiness on two scales, because that is the picture
the site draws. Four scales fit the real answers best, so ``--direct 4``
asks the question there instead: fit the four-scale model, estimate the
free-form distribution over all four scales (on a coarser grid, 11 points a
side), and compare the real children with sets simulated from four bell-curve
scales and from the real children's own four-scale distribution after
blurring (``--direct-width``, default 1 standard deviation, a little more
than one grid step). It writes ``lumpiness_direct_scales4.csv`` and
``.json`` and does nothing else.

Scales, unevenly filled, on the story's measure
-------------------------------------------------
``--blurred-2d N`` fits the four-scale model and its free-shape spread (as
``--direct 4`` does), blurs that spread by ``--direct-width``, draws N sets
from it, and scores each with the story's two-scale clumping measure. It
writes ``lumpiness_blurred4_2d.csv`` and ``.json``: the comparison for
children who vary along four scales whose spread is lopsided but smooth.

Scales with a two-bell spread, on the story's measure
------------------------------------------------------
``--mixture-2d N`` fits the four-scale model whose spread is a mix of two
bell curves (step 21, the best-fitting model so far), draws N sets from it,
and scores each with the two-scale clumping measure, writing
``lumpiness_mixture2_2d.csv`` and ``.json``.

Worlds with more types
----------------------
``--class-k J [J ...]`` scores lumpiness for sets simulated from the J-class
models step 3 saved (for example 6 and 8, around the number the BIC
prefers), the same way as everything above, and writes
``lumpiness_types.csv`` and ``.json``. It does nothing else. With
``--depend-on age-year`` the J-class models are instead fitted within each
age band and survey era, as in step 15's matched worlds, and the files are
``lumpiness_types_age-year.csv`` and ``.json``.

``--scales-k D [D ...]`` does the same for sets with no types, simulated from
D-scale latent trait models, and writes ``lumpiness_scales.csv`` (or
``lumpiness_scales_age-year.csv`` with ``--depend-on age-year``, the
comparison that matches the age-and-era type sets).

``--mixture-2d`` and ``--blurred-2d`` also take ``--depend-on age-year``: the
two-bell model, or the four-scale model and its blurred spread, is then fitted
within each age band and survey era and every child is drawn from the model
for the child's own cell, as step 15 does. Outputs gain ``_age-year``.

Options shared by these four kinds
----------------------------------
``--separation s`` (with ``--class-k``) moves the types a fraction ``s`` of
the way apart from the overall rates, as in step 15; outputs gain
``_sep<s>``. ``--measure-scales D`` scores clumping on D scales instead of
two (the four-scale measure uses an 11-point grid a side, as ``--direct``
does); outputs gain ``_measure<D>``. ``--replicate-start N`` numbers the
first set N so a kind can run in pieces, as in step 15; outputs gain
``_from<N>`` and ``scripts/merge_shards.py`` joins them.

Outputs, under ``--results``::

    smooth_nulls.csv     one row per (data, replicate): improvement, uncertain_share
    smooth_nulls.json    the real values, the range for each kind and the settings

Usage::

    python scripts/18_smooth_nulls.py --results results --replicates 100
    python scripts/18_smooth_nulls.py --results results --replicates 2   # quicker
"""

from __future__ import annotations

import importlib

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, backend_or_exit, load_analysis, load_lca_fit, log, make_parser, resolve_k, save_json
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_density, fit_latent_trait, simulate_latent_trait
from nsch_subtypes.lca import simulate_classes

UNCERTAIN_BELOW = 0.8
step15 = importlib.import_module("15_replication_calibration")


def blur(nodes: np.ndarray, weights: np.ndarray, width: float) -> np.ndarray:
    """Blur a distribution on a grid with a round Gaussian kernel of the given width; the result sums to 1."""
    squared = ((nodes[:, None, :] - nodes[None, :, :]) ** 2).sum(axis=2)
    kernel = np.exp(-0.5 * squared / width**2)
    blurred = kernel @ weights
    return blurred / blurred.sum()


def blur_axes(nodes: np.ndarray, weights: np.ndarray, width: float) -> np.ndarray:
    """The same round Gaussian blur as ``blur``, applied one axis at a time so a grid in several dimensions fits in memory."""
    axis_points = np.unique(nodes[:, 0])
    kernel = np.exp(-0.5 * (axis_points[:, None] - axis_points[None, :]) ** 2 / width**2)
    n_dims = nodes.shape[1]
    cube = weights.reshape((len(axis_points),) * n_dims)
    for axis in range(n_dims):
        cube = np.moveaxis(np.tensordot(kernel, cube, axes=([1], [axis])), 0, axis)
    return (cube / cube.sum()).reshape(-1)


def direct(X: np.ndarray, n_dims: int, width: float, replicates: int, seed: int, n_points: int = 11) -> pd.DataFrame:
    """Lumpiness measured on ``n_dims`` scales: the real children, bell-curve sets and blurred sets with no groups."""
    n = X.shape[0]
    trait = fit_latent_trait(X, n_dims=n_dims, seed=seed)
    real = fit_latent_density(trait, X, n_points=n_points)
    log(f"   real children: lumpiness {real.improvement:.1f} on {n_dims} scales")
    rows = [{"data": "real", "replicate": 0, "improvement": real.improvement}]
    blurred = blur_axes(real.nodes, real.weights, width)
    for r in range(replicates):
        kinds = {
            "bell": simulate_latent_trait(trait, n, seed=seed + 2000 + r),
            "smooth": simulate_from_grid(trait, real.nodes, blurred, n, seed=seed + 4000 + r),
        }
        for name, fake in kinds.items():
            refit = fit_latent_trait(fake, n_dims=n_dims, seed=seed)
            gain = fit_latent_density(refit, fake, n_points=n_points).improvement
            rows.append({"data": name, "replicate": r, "improvement": gain})
            log(f"   {name} {r}: lumpiness {gain:.1f}")
    return pd.DataFrame(rows)


def simulate_from_grid(trait, nodes: np.ndarray, weights: np.ndarray, n: int, seed: int) -> np.ndarray:
    """Draw n children: a position from a distribution on a grid (with jitter inside the cell), then answers from the trait model."""
    rng = np.random.default_rng(seed)
    step = np.diff(np.unique(nodes[:, 0]))[0]
    picked = rng.choice(len(weights), size=n, p=weights)
    theta = nodes[picked] + rng.uniform(-step / 2, step / 2, size=(n, nodes.shape[1]))
    p = 1 / (1 + np.exp(-(theta @ trait.slopes.T + trait.intercepts[None, :])))
    return (rng.random(p.shape) < p).astype(np.uint8)


def score(name: str, replicate: int, X: np.ndarray, fit_lca, k: int, n_starts: int, seed: int, trait=None) -> dict:
    """Lumpiness as in step 14, and the share of children a K-class fit cannot place with confidence."""
    fit = trait if trait is not None else fit_latent_trait(X, n_dims=2, seed=seed)
    density = fit_latent_density(fit, X)
    classes = fit_lca(X, k, n_starts=n_starts, seed=seed)
    uncertain = float((classes.responsibilities.max(axis=1) < UNCERTAIN_BELOW).mean())
    log(f"   {name} {replicate}: lumpiness {density.improvement:.1f}; {uncertain:.0%} of children below {UNCERTAIN_BELOW} for their best class")
    return {"data": name, "replicate": replicate, "improvement": density.improvement, "uncertain_share": uncertain}


def clumping(fake: np.ndarray, measure_scales: int, seed: int) -> float:
    """The clumping score of one simulated set: refit the latent trait model on ``measure_scales`` scales and take the free-shape gain."""
    n_points = 41 if measure_scales == 2 else 11
    return fit_latent_density(fit_latent_trait(fake, n_dims=measure_scales, seed=seed), fake, n_points=n_points).improvement


def stem_for(base: str, args) -> str:
    """The output name for a kind, with the options that change what it holds."""
    stem = base + ("" if args.depend_on == "none" else f"_{args.depend_on}")
    if args.separation is not None:
        stem += f"_sep{args.separation:g}"
    if getattr(args, "bell_gap", None) is not None:
        stem += f"_gap{args.bell_gap:g}"
    if args.measure_scales != 2:
        stem += f"_measure{args.measure_scales}"
    if args.replicate_start is not None:
        stem += f"_from{args.replicate_start:03d}"
    return stem


def summarize(out: pd.DataFrame, args, results_dir) -> None:
    """Write a kind's table and its min, median and max by kind, with the settings."""
    stem = stem_for(out.attrs["base"], args)
    out.to_csv(results_dir / f"{stem}.csv", index=False)
    summary = {name: [float(g.min()), float(g.median()), float(g.max())] for name, g in out.groupby("data")["improvement"]}
    settings = {
        "depend_on": args.depend_on,
        "separation": args.separation,
        "bell_gap": getattr(args, "bell_gap", None),
        "measure_scales": args.measure_scales,
        "replicate_start": args.replicate_start or 0,
    }
    save_json({"replicates": int(out.groupby("data").size().max()), **settings, "summary": summary}, results_dir / f"{stem}.json")
    log(f"wrote {stem}.csv and {stem}.json to {results_dir}")


def main() -> None:
    parser = make_parser("Lumpiness and class uncertainty for data with no groups that are not bell-shaped")
    parser.add_argument("--k", type=int, default=None, help="number of classes (default: step 13's choice)")
    parser.add_argument("--replicates", type=int, default=25, help="simulated datasets per kind")
    parser.add_argument("--widths", type=float, nargs="+", default=[0.25, 0.5, 1.0], help="blur widths, in standard deviations of a scale")
    parser.add_argument("--n-starts", type=int, default=5, help="starting points for each class fit")
    parser.add_argument("--class-k", type=int, nargs="+", default=None, help="score lumpiness for sets from these J-class models and stop")
    parser.add_argument("--scales-k", type=int, nargs="+", default=None, help="score lumpiness for no-type sets from these D-scale models and stop")
    parser.add_argument(
        "--depend-on",
        choices=("none", "age-year"),
        default="none",
        help="with --class-k, --scales-k, --mixture-2d or --blurred-2d, fit the models within age band and survey era cells",
    )
    parser.add_argument("--direct", type=int, default=None, help="measure lumpiness on this many scales directly and stop (see the module docstring)")
    parser.add_argument("--mixture-2d", type=int, default=None, help="score N sets from the four-scale two-bell model on the two-scale measure and stop")
    parser.add_argument("--blurred-2d", type=int, default=None, help="score N sets from the blurred four-scale spread on the two-scale measure and stop")
    parser.add_argument("--direct-width", type=float, default=1.0, help="blur width for --direct, in standard deviations of a scale")
    parser.add_argument("--separation", type=float, default=None, help="with --class-k, move the types this fraction of the way apart (see the docstring)")
    parser.add_argument(
        "--bell-gap", type=float, default=None, help="with --mixture-2d, multiply the distance between the two bells by this (mixture_spread.separate_bells)"
    )
    parser.add_argument("--measure-scales", type=int, default=2, help="with the four kinds above, score clumping on this many scales")
    parser.add_argument("--replicate-start", type=int, default=None, help="number the first simulated set this, to run a kind in pieces")
    args = parser.parse_args()
    if args.separation is not None and not args.class_k:
        parser.error("--separation needs --class-k")
    if args.bell_gap is not None and not args.mixture_2d:
        parser.error("--bell-gap needs --mixture-2d")
    first = args.replicate_start or 0

    if args.class_k:
        table, flags = load_analysis(MAIN_YEARS)
        X = to_flag_matrix(table, flags)
        cells = step15.strata(table, args.depend_on)
        fit_lca = backend_or_exit(args.backend, "lca")["lca"] if args.depend_on != "none" else None
        rows = []
        for j in args.class_k:
            if args.depend_on == "none":
                models = {0: load_lca_fit(args.results, j, table, flags)}
            else:
                log(f"fitting {j}-class models within {len(np.unique(cells))} age and era cells")
                models = {int(c): fit_lca(X[cells == c], j, n_starts=args.n_starts, seed=args.seed) for c in np.unique(cells)}
            if args.separation is not None:
                models = {c: step15.separate(m, args.separation) for c, m in models.items()}
            for r in range(first, first + args.replicates):
                seed = args.seed + 3000 + 100 * j + r
                fake = step15.simulate_classes_by_cell(models, cells, X.shape[1], seed=seed)
                gain = clumping(fake, args.measure_scales, args.seed)
                rows.append({"data": f"{j} types", "replicate": r, "improvement": gain})
                log(f"   {j} types {r}: lumpiness {gain:.1f}")
        out = pd.DataFrame(rows)
        out.attrs["base"] = "lumpiness_types"
        summarize(out, args, args.results)
        return

    if args.scales_k:
        table, flags = load_analysis(MAIN_YEARS)
        X = to_flag_matrix(table, flags)
        cells = step15.strata(table, args.depend_on)
        rows = []
        for d in args.scales_k:
            log(f"fitting {d}-scale models within {len(np.unique(cells))} cell(s)")
            traits = {int(c): fit_latent_trait(X[cells == c], n_dims=d, seed=args.seed) for c in np.unique(cells)}
            for r in range(first, first + args.replicates):
                fake = step15.simulate_by_cell(traits, cells, X.shape[1], seed=args.seed + 5000 + 100 * d + r)
                gain = clumping(fake, args.measure_scales, args.seed)
                rows.append({"data": f"{d} scales", "replicate": r, "improvement": gain})
                log(f"   {d} scales {r}: lumpiness {gain:.1f}")
        out = pd.DataFrame(rows)
        out.attrs["base"] = "lumpiness_scales"
        summarize(out, args, args.results)
        return

    if args.mixture_2d or args.blurred_2d:
        table, flags = load_analysis(MAIN_YEARS)
        X = to_flag_matrix(table, flags)
        cells = step15.strata(table, args.depend_on)
        models = {}
        if args.mixture_2d:
            from nsch_subtypes.mixture_spread import fit_latent_trait_mixture, separate_bells, simulate_mixture_spread

            name, base, count, offset, draw = "four scales, two-bell spread", "lumpiness_mixture2_2d", args.mixture_2d, 6000, simulate_mixture_spread
            log(f"fitting four scales with a two-bell spread, in {len(np.unique(cells))} cell(s)")
            for c in np.unique(cells):
                Xc = X[cells == c]
                models[int(c)] = fit_latent_trait_mixture(Xc, fit_latent_trait(Xc, n_dims=4, seed=args.seed), n_components=2, seed=args.seed)
                log(f"   cell {c}: shares {models[int(c)].shares.round(3).tolist()}, BIC {models[int(c)].bic():.1f}")
            if args.bell_gap is not None:
                models = {c: separate_bells(m, args.bell_gap) for c, m in models.items()}
                log(f"   bells moved to {args.bell_gap:g} times their fitted distance apart")
        else:

            def draw(copy, n, seed):
                trait4, nodes, weights = copy
                return simulate_from_grid(trait4, nodes, weights, n, seed=seed)

            name, base, count, offset = "four scales, blurred real spread", "lumpiness_blurred4_2d", args.blurred_2d, 4000
            log(f"fitting four scales and their blurred free-shape spread, in {len(np.unique(cells))} cell(s)")
            for c in np.unique(cells):
                Xc = X[cells == c]
                trait4 = fit_latent_trait(Xc, n_dims=4, seed=args.seed)
                spread = fit_latent_density(trait4, Xc, n_points=11)
                models[int(c)] = (trait4, spread.nodes, blur_axes(spread.nodes, spread.weights, args.direct_width))
        rows = []
        for r in range(first, first + count):
            fake = step15.simulate_each_cell(draw, models, cells, X.shape[1], seed=args.seed + offset + r)
            gain = clumping(fake, args.measure_scales, args.seed)
            rows.append({"data": name, "replicate": r, "improvement": gain})
            log(f"   {name} {r}: lumpiness {gain:.1f} on {args.measure_scales} scales")
        out = pd.DataFrame(rows)
        out.attrs["base"] = base
        summarize(out, args, args.results)
        return

    if args.direct:
        table, flags = load_analysis(MAIN_YEARS)
        out = direct(to_flag_matrix(table, flags), args.direct, args.direct_width, args.replicates, args.seed)
        stem = f"lumpiness_direct_scales{args.direct}"
        out.to_csv(args.results / f"{stem}.csv", index=False)
        real = float(out.loc[out["data"] == "real", "improvement"].iloc[0])
        summary = {}
        for name, group in out[out["data"] != "real"].groupby("data"):
            values = group["improvement"]
            reach = int((values >= real).sum())
            summary[name] = {"min": float(values.min()), "median": float(values.median()), "max": float(values.max()), "reach_real": reach}
            log(f"{name}: {values.min():.1f} to {values.max():.1f}; {summary[name]['reach_real']} of {len(values)} reach the real {real:.1f}")
        settings = {"scales": args.direct, "width": args.direct_width, "replicates": args.replicates}
        save_json({**settings, "real": real, "summary": summary}, args.results / f"{stem}.json")
        log(f"wrote {stem}.csv and {stem}.json to {args.results}")
        return

    fit_lca = backend_or_exit(args.backend, "lca")["lca"]
    table, flags = load_analysis(MAIN_YEARS)
    X = to_flag_matrix(table, flags)
    n = X.shape[0]
    k = resolve_k(args)
    class_model = load_lca_fit(args.results, k, table, flags)

    log("fitting the two-, three- and four-scale latent trait models to the real children")
    trait = fit_latent_trait(X, n_dims=2, seed=args.seed)
    trait3 = fit_latent_trait(X, n_dims=3, seed=args.seed)
    trait4 = fit_latent_trait(X, n_dims=4, seed=args.seed)
    real_density = fit_latent_density(trait, X)

    rows = [score("real", 0, X, fit_lca, k, args.n_starts, args.seed, trait=trait)]
    blurred = {width: blur(real_density.nodes, real_density.weights, width) for width in args.widths}
    for r in range(args.replicates):
        fake = simulate_latent_trait(trait, n, seed=args.seed + 100 + r)  # the same sets as step 14
        rows.append(score("continuum", r, fake, fit_lca, k, args.n_starts, args.seed))
        fake = simulate_classes(class_model.class_sizes, class_model.condition_rates, n, seed=args.seed + 200 + r)
        rows.append(score("classes", r, fake, fit_lca, k, args.n_starts, args.seed))
        for width, weights in blurred.items():
            fake = simulate_from_grid(trait, real_density.nodes, weights, n, seed=args.seed + 600 + r)
            rows.append(score(f"smooth {width:g}", r, fake, fit_lca, k, args.n_starts, args.seed))
        fake = simulate_latent_trait(trait3, n, seed=args.seed + 700 + r)
        rows.append(score("three scales", r, fake, fit_lca, k, args.n_starts, args.seed))
        fake = simulate_latent_trait(trait4, n, seed=args.seed + 2000 + r)
        rows.append(score("four scales", r, fake, fit_lca, k, args.n_starts, args.seed))

    out = pd.DataFrame(rows)
    out.to_csv(args.results / "smooth_nulls.csv", index=False)
    summary = out.groupby("data")[["improvement", "uncertain_share"]].agg(["min", "median", "max"])
    log("lumpiness and uncertain share by kind of data:\n" + summary.round(3).to_string())
    save_json(
        {
            "k": k,
            "replicates": args.replicates,
            "widths": args.widths,
            "uncertain_below": UNCERTAIN_BELOW,
            "summary": {
                name: {
                    "improvement": [float(g["improvement"].min()), float(g["improvement"].median()), float(g["improvement"].max())],
                    "uncertain_share": [float(g["uncertain_share"].min()), float(g["uncertain_share"].median()), float(g["uncertain_share"].max())],
                }
                for name, g in out.groupby("data")
            },
        },
        args.results / "smooth_nulls.json",
    )
    log(f"wrote smooth_nulls.csv and smooth_nulls.json to {args.results}")


if __name__ == "__main__":
    main()

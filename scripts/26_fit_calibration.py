"""Step 26. Would the fit score prefer scales even if the children came in groups?

Why this step exists
--------------------
On the real children, four scales beat our four groups by about 1,550 BIC
points and eight groups by about 780 (Table 2), and the paper reads that as
the fit score preferring scales. Readers asked whether that gap means
anything: a latent class model with conditions independent inside each group
might lose to scales by that much even when the data do have groups, for
example groups that overlap as much as the bunching check suggests. This step
calibrates the gap the same way steps 15 and 18 calibrate replication and
bunching: simulate surveys from fitted models, fit the same models to each,
and see where the real gaps fall.

What happens here
-----------------
1. Fit the generating model named by ``--generator`` to all 8,891 children
   of 2016 to 2024 (one pooled fit, the model whose BIC Table 2 reports):
     ``groups``    our four groups as fitted (step 3)
     ``tuned``     the same groups moved to 0.9 of their fitted distance from
                   the overall rates (``separate`` in step 15)
     ``bell``      four scales with one normal spread
     ``twobells``  four scales with a spread of two normals (the BIC-best model)
     ``eight``     eight groups as fitted (step 3, K = 8; the best group model by BIC).
                   Its fit is read from ``--eight-results`` (default ``results``),
                   since ``results_k4`` holds only K = 4
2. Simulate ``--replicates`` surveys of 8,891 children from it; survey r uses
   seed ``--seed + 2600 + r`` (and ``--replicate-start`` numbers the first, as
   in steps 15 and 18, so a run can be split across a cluster).
3. Fit to every simulated survey, and to the real children with the same
   settings: four scales with one normal spread, four groups and eight groups
   (``--n-starts`` starts each). Record each model's BIC.

The quantities of interest are the gaps, four groups minus four scales and
eight groups minus four scales, read against the real children's gaps.

Writes ``<results>/fit_calibration_<generator>.csv`` (columns data,
replicate, check, bic, log_likelihood; ``check`` names the fitted model, and
rows with data ``real`` hold the real children) and a ``.json`` summary.

Usage::

    python scripts/26_fit_calibration.py --results results_k4 --generator tuned --replicates 50
    python scripts/26_fit_calibration.py --results results_k4 --generator groups --replicates 2 --n-starts 5   # quicker
"""

from __future__ import annotations

import importlib
from pathlib import Path

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, backend_or_exit, load_analysis, load_lca_fit, log, make_parser, save_json
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait, simulate_latent_trait
from nsch_subtypes.lca import simulate_classes

GENERATORS = ("groups", "tuned", "bell", "twobells", "eight", "threescales")
SCALE_NAMES = {3: "three scales", 4: "four scales"}
TUNED = 0.9


def fits(X: np.ndarray, fit_lca, n_starts: int, seed: int, scale_dims: int = 4, scales_only: bool = False) -> dict[str, tuple[float, float]]:
    """BIC and log-likelihood of the compared models fitted to one dataset."""
    out = {}
    scales = fit_latent_trait(X, n_dims=scale_dims, seed=seed)
    out[SCALE_NAMES[scale_dims]] = (scales.bic(), scales.log_likelihood)
    for k in () if scales_only else (4, 8):
        groups = fit_lca(X, k, n_starts=n_starts, seed=seed)
        out[f"{k} groups"] = (groups.bic(), groups.log_likelihood)
    return out


def main() -> None:
    parser = make_parser("Calibrate the BIC gap between groups and scales by simulation")
    parser.add_argument("--generator", choices=GENERATORS, required=True, help="the model the simulated surveys come from")
    parser.add_argument("--replicates", type=int, default=5, help="simulated surveys")
    parser.add_argument("--replicate-start", type=int, default=None, help="number the first simulated survey this, to run in pieces")
    parser.add_argument("--n-starts", type=int, default=10, help="random starts for each group model")
    parser.add_argument("--eight-results", type=Path, default=Path("results"), help="folder with step 3's lca_k8.npz (generator eight)")
    parser.add_argument(
        "--scale-dims", type=int, choices=(3, 4), default=4, help="scales in the scale model fitted to every survey (3 was added during revision of the paper)"
    )
    parser.add_argument("--scales-only", action="store_true", help="fit only the scale model, to add it to surveys whose group fits are already stored")
    parser.add_argument("--skip-real", action="store_true", help="do not refit the real children (pieces after the first)")
    parser.add_argument("--bell-gap", type=float, default=None, help="with --generator twobells, move the bells this many times their fitted distance apart")
    args = parser.parse_args()
    if args.bell_gap is not None and args.generator != "twobells":
        parser.error("--bell-gap needs --generator twobells")

    fit_lca = backend_or_exit(args.backend, "lca")["lca"]
    table, flags = load_analysis(MAIN_YEARS)
    X = to_flag_matrix(table, flags)
    n = X.shape[0]

    log(f"fitting the '{args.generator}' generating model to the {n} children of 2016 to 2024")
    if args.generator in ("groups", "tuned", "eight"):
        model = load_lca_fit(args.eight_results, 8, table, flags) if args.generator == "eight" else load_lca_fit(args.results, 4, table, flags)
        if args.generator == "tuned":
            model = importlib.import_module("15_replication_calibration").separate(model, TUNED)

        def draw(seed: int) -> np.ndarray:
            return simulate_classes(model.class_sizes, model.condition_rates, n, seed=seed)

    elif args.generator in ("bell", "threescales"):
        model = fit_latent_trait(X, n_dims=4 if args.generator == "bell" else 3, seed=args.seed)

        def draw(seed: int) -> np.ndarray:
            return simulate_latent_trait(model, n, seed=seed)

    else:
        from nsch_subtypes.mixture_spread import fit_latent_trait_mixture, separate_bells, simulate_mixture_spread

        model = fit_latent_trait_mixture(X, fit_latent_trait(X, n_dims=4, seed=args.seed), n_components=2, seed=args.seed)
        if args.bell_gap is not None:
            model = separate_bells(model, args.bell_gap)
        log(f"   shares {model.shares.round(3).tolist()}, BIC {model.bic():.1f}")

        def draw(seed: int) -> np.ndarray:
            return simulate_mixture_spread(model, n, seed=seed)

    first = args.replicate_start or 0
    scale_name = SCALE_NAMES[args.scale_dims]
    stem = (
        f"fit_calibration_{args.generator}"
        + ("" if args.bell_gap is None else f"_gap{args.bell_gap:g}")
        + ("" if args.scale_dims == 4 else f"_scales{args.scale_dims}")
        + (f"_from{first:03d}" if args.replicate_start is not None else "")
    )
    rows = []
    if not args.skip_real:
        for name, (bic, ll) in fits(X, fit_lca, args.n_starts, args.seed, args.scale_dims, args.scales_only).items():
            rows.append({"data": "real", "replicate": 0, "check": name, "bic": bic, "log_likelihood": ll})
        log("   real: " + ", ".join(f"{r['check']} {r['bic']:.1f}" for r in rows))
    for r in range(first, first + args.replicates):
        fake = draw(args.seed + 2600 + r)
        found = fits(fake, fit_lca, args.n_starts, args.seed, args.scale_dims, args.scales_only)
        for name, (bic, ll) in found.items():
            rows.append({"data": args.generator, "replicate": r, "check": name, "bic": bic, "log_likelihood": ll})
        scales = found[scale_name][0]
        if args.scales_only:
            log(f"   {args.generator} {r}: {scale_name} {scales:.1f}")
        else:
            four, eight = found["4 groups"][0] - scales, found["8 groups"][0] - scales
            log(f"   {args.generator} {r}: four groups minus {scale_name} {four:+.1f}, eight groups minus {scale_name} {eight:+.1f}")
        pd.DataFrame(rows).to_csv(args.results / f"{stem}.partial.csv", index=False)

    out = pd.DataFrame(rows)
    out.to_csv(args.results / f"{stem}.csv", index=False)
    if args.scales_only:
        log(f"wrote {stem}.csv (scale fits only; join with the group fits of the same surveys)")
        return
    wide = out.pivot_table(index=["data", "replicate"], columns="check", values="bic")
    gaps = {f"{k} groups minus {scale_name}": (wide[f"{k} groups"] - wide[scale_name]) for k in (4, 8)}
    summary = {name: {d: [float(g.min()), float(g.median()), float(g.max())] for d, g in gap.groupby(level="data")} for name, gap in gaps.items()}
    save_json(
        {
            "generator": args.generator,
            "tuned_separation": TUNED,
            "replicates": args.replicates,
            "replicate_start": first,
            "n_starts": args.n_starts,
            "gaps": summary,
        },
        args.results / f"{stem}.json",
    )
    log(f"wrote {stem}.csv")


if __name__ == "__main__":
    main()

"""Step 22. Spread maps for one typical simulated survey of each matched kind.

Why this step exists
--------------------
The story's clumping figure (step 18's scores) shows numbers. A reader also
needs to see what "too clumped" and "too smooth" look like. The maps that
``build_site_extras.py`` draws use simulated surveys fitted to everyone at
once, so they do not match the surveys the story scores. This step draws the
same kind of map for the matched kinds: four types fitted within each age band
and survey era, four scales with a smooth bell fitted the same way, and the
four-scale model whose spread is a mix of two bells (step 21).

What happens here
-----------------
For each kind, pick the simulated survey whose clumping score is closest to
its kind's median in step 18's table, regenerate it from the same seed, and
estimate its spread on the story's two scales (``spread_panel`` in
``build_site_extras.py``). For the two-bell kind, step 18's table must come
from ``--mixture-2d``; without it, the first survey is used.

Outputs, under ``--results``::

    spread_matched.json   one map per kind, with its clumping score and replicate

Usage::

    python scripts/22_spread_maps.py
"""

from __future__ import annotations

import importlib
import pickle

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, backend_or_exit, load_analysis, log, make_parser, save_json
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait

step15 = importlib.import_module("15_replication_calibration")
extras = importlib.import_module("build_site_extras")


def typical(path, name: str) -> int:
    """The replicate whose score is closest to the median of its kind, or 0 if the table is missing."""
    if not path.exists():
        return 0
    table = pd.read_csv(path)
    rows = table[table["data"] == name]
    gap = (rows["improvement"] - rows["improvement"].median()).abs()
    return int(rows.loc[gap.idxmin(), "replicate"])


def main() -> None:
    parser = make_parser("Spread maps for one typical simulated survey of each matched kind")
    parser.add_argument("--n-starts", type=int, default=5, help="starting points for each class fit")
    args = parser.parse_args()

    table, flags = load_analysis(MAIN_YEARS)
    X = to_flag_matrix(table, flags)
    n = X.shape[0]
    cells = step15.strata(table, "age-year")
    maps = {}

    r = typical(args.results / "lumpiness_types_age-year.csv", "4 types")
    log(f"four types by age and era: replicate {r}")
    fit_lca = backend_or_exit(args.backend, "lca")["lca"]
    models = {int(c): fit_lca(X[cells == c], 4, n_starts=args.n_starts, seed=args.seed) for c in np.unique(cells)}
    fake = step15.simulate_classes_by_cell(models, cells, X.shape[1], seed=args.seed + 3000 + 400 + r)
    maps["four_types"] = {**extras.spread_panel(fake, flags, args.seed)[0], "replicate": r}

    r = typical(args.results / "lumpiness_scales_age-year.csv", "4 scales")
    log(f"four scales, smooth bell, by age and era: replicate {r}")
    traits = {int(c): fit_latent_trait(X[cells == c], n_dims=4, seed=args.seed) for c in np.unique(cells)}
    fake = step15.simulate_by_cell(traits, cells, X.shape[1], seed=args.seed + 5000 + 400 + r)
    maps["smooth_bell"] = {**extras.spread_panel(fake, flags, args.seed)[0], "replicate": r}

    from nsch_subtypes.mixture_spread import fit_latent_trait_mixture, simulate_mixture_spread

    saved = args.results / "mixture_two_bells.pkl"
    if saved.exists():
        mixture = pickle.loads(saved.read_bytes())
    else:
        log("fitting four scales with a two-bell spread")
        mixture = fit_latent_trait_mixture(X, fit_latent_trait(X, n_dims=4, seed=args.seed), n_components=2, seed=args.seed)
        saved.write_bytes(pickle.dumps(mixture))
    r = typical(args.results / "lumpiness_mixture2_2d.csv", "four scales, two-bell spread")
    log(f"four scales, two bells: replicate {r}")
    fake = simulate_mixture_spread(mixture, n, seed=args.seed + 6000 + r)
    maps["two_bells"] = {**extras.spread_panel(fake, flags, args.seed)[0], "replicate": r}

    for key, panel in maps.items():
        log(f"   {key}: clumping {panel['gain']:.1f}")
    save_json(maps, args.results / "spread_matched.json")
    log(f"wrote spread_matched.json to {args.results}")


if __name__ == "__main__":
    main()

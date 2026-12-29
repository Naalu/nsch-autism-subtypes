"""Step 59. How distinct subtypes must be, and how strong dimensions must be, before four groups replicate.

The plan is the entry of 2026-12-29 on strength in docs/planned-procedure-plan.md.

The fitted models of ``--results``/cells are weakened or strengthened by one number, 1 being the model as fitted:

    four_groups, linked_groups   every group's rates are moved to that share of their distance from the overall rates
                                 (linked: the overall rates are then restored, which the extra pairs would otherwise move)
    three_scales                 every slope is multiplied by it, and the intercepts are set so that the overall rates stay

``--model NAME`` runs 100 surveys at each strength: always four groups, and the planned analysis on the first 50.
Output: ``--results``/step59/<model>.csv, one row per survey; a survey already on file is skipped.
``--collect`` joins the files into reports/tables/strength.csv.
"""

from __future__ import annotations

import dataclasses
import importlib
import pickle

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes import linked_lca

planned = importlib.import_module("40_planned_procedure")
matched = importlib.import_module("44_matched_models")
more = importlib.import_module("45_more_surveys")
step55 = importlib.import_module("55_size_advice_adhd")
STRENGTHS = {
    "four_groups": (0.6, 0.7, 0.8, 0.9),
    "linked_groups": (0.6, 0.8, 1.2, 1.4),
    "three_scales": (0.6, 0.8, 1.2, 1.4),
}
PLANNED_SURVEYS = 50


def rates(slopes: np.ndarray, intercepts: np.ndarray, points: np.ndarray) -> np.ndarray:
    return (1 / (1 + np.exp(-(points @ slopes.T + intercepts)))).mean(axis=0)


def stretched(model, strength: float):
    """Slopes times ``strength``; each intercept moved until the item's overall rate is what it was (extra pairs are not in this model)."""
    unit = matched.on_unit_axes(model)
    points = np.random.default_rng(0).standard_normal((20_000, unit.n_dims))
    target, slopes = rates(unit.slopes, unit.intercepts, points), unit.slopes * strength
    low, high = (np.full(len(target), v) for v in (-40.0, 40.0))
    for _ in range(60):
        middle = (low + high) / 2
        above = rates(slopes, middle, points) > target
        low, high = np.where(above, low, middle), np.where(above, middle, high)
    return dataclasses.replace(unit, slopes=slopes, intercepts=(low + high) / 2)


def closer_same_rates(model, strength: float):
    """``matched.closer`` for a model with extra pairs, with each item's overall rate put back."""

    def overall(m) -> np.ndarray:
        return np.clip(linked_lca.simulate_linked(m, 60_000, 0).mean(axis=0), 1e-5, 1 - 1e-5)

    target, moved = overall(model), matched.closer(model, strength)
    for _ in range(60):  # small steps, because the linked items pull each other along
        now = overall(moved)
        moved = dataclasses.replace(moved, main=moved.main + 0.3 * (np.log(target / (1 - target)) - np.log(now / (1 - now))))
    if np.abs(overall(moved) - target).max() > 0.01:
        raise RuntimeError(f"overall rates not restored at strength {strength:g}")
    return moved


CHANGE = {"four_groups": matched.closer, "linked_groups": closer_same_rates, "three_scales": stretched}


def main() -> None:
    parser = make_parser(__doc__)
    parser.add_argument("--model", choices=tuple(STRENGTHS))
    parser.add_argument("--surveys", type=int, default=100)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    folder = args.results / "step59"
    folder.mkdir(parents=True, exist_ok=True)
    if args.collect:
        pd.concat([pd.read_csv(p) for p in sorted(folder.glob("*.csv"))]).to_csv(REPO / "reports" / "tables" / "strength.csv", index=False)
        return
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis((2025,))
    cell, cell_new = planned.cells_of(table), planned.cells_of(new)
    models = pickle.loads((args.results / "cells" / f"{args.model}.pkl").read_bytes())["partly"]
    rows, add = step55.saver(folder / f"{args.model}.csv")
    done = {(float(r["strength"]), int(r["replicate"])) for r in rows}
    for strength in STRENGTHS[args.model]:
        made = {c: CHANGE[args.model](models[c], strength) for c in models}
        for r in range(args.surveys):
            if (strength, r) in done:
                continue
            X, X_new = (planned.draw(made, c, len(flags), args.seed + base + 13 * r) for c, base in ((cell, 41_000), (cell_new, 47_000)))
            row = {"model": args.model, "strength": strength, "replicate": r}
            row |= step55.scores("four", planned.tests(X, X_new, table, 4, args.seed, more.STARTS["four"]))
            add(row | (step55.planned_analysis(X, X_new, table, args.seed) if r < PLANNED_SURVEYS else {}))
        log(f"   {args.model} at {strength:g}: {len(rows)} surveys on file")


if __name__ == "__main__":
    main()

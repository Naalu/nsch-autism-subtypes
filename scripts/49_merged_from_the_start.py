"""Step 49. The whole simulation again with the four overlapping diagnoses counted as one from the start.

The plan is the entry "after the first author's yes" in docs/planned-procedure-plan.md.
Step 44 (part merged) drew surveys with 18 diagnoses and merged four of them afterwards.
Here every generating model is fitted to the 15 merged items, so nothing knows the 18.

``--part fit --model NAME``   sharing between ages and periods by cross-validation, then the fitted model
``--part second``             the second solution of the linked subtypes, from 100 starts
``--part uneven``             three and four dimensions with an uneven spread that bunches as the children do
``--part real``               the real children through all four analyses
``--part four --model NAME``  the four tests with four groups on 100 surveys
``--part all --model NAME``   all four analyses on the first 50 surveys (settings and seeds of step 45)
``--part collect``            reports/tables/merged_start_{four,all,models}.csv
"""

from __future__ import annotations

import importlib
import pickle

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes import class_cells
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait
from nsch_subtypes.mixture_spread import fit_latent_trait_mixture

planned = importlib.import_module("40_planned_procedure")
equal = importlib.import_module("41_equal_terms")
matched = importlib.import_module("44_matched_models")
more = importlib.import_module("45_more_surveys")
linked = importlib.import_module("39_linked_groups")
scale_links = planned.scale_links
TABLES = REPO / "reports" / "tables"
FITTED = ("four_groups", "six_groups", "linked_groups", "three_scales", "four_scales", "three_scales_linked", "hybrid")
NAMES = (*FITTED, "linked_second", "free_scales", "free_scales4")


def merge(data: np.ndarray, columns: list[int]) -> np.ndarray:
    """The four overlapping diagnoses become the last column: any of them."""
    return np.column_stack([np.delete(data, columns, axis=1), data[:, columns].max(axis=1)])


def part_fit(X: np.ndarray, cell: np.ndarray, name: str, block: list[int], seed: int, folder) -> None:
    if name != "hybrid":
        planned.part_cells(X, cell, name, block, seed, folder)
        return
    everyone = scale_links.from_mixture(fit_latent_trait_mixture(X, fit_latent_trait(X, n_dims=4, seed=seed), n_components=2, seed=seed))
    pull = pickle.loads((folder / "four_scales.pkl").read_bytes())["pull"]
    partly = {c: scale_links.fit_toward(X[cell == c], everyone, pull) for c in range(4)}
    (folder / "hybrid.pkl").write_bytes(pickle.dumps({"shared": dict.fromkeys(range(4), everyone), "partly": partly, "pull": pull}))


def part_second(X: np.ndarray, cell: np.ndarray, block: list[int], folder) -> None:
    saved = pickle.loads((folder / "linked_groups.pkl").read_bytes())
    best = saved["shared"][0]
    alike = [(fit, planned.adjusted_rand_index(fit.labels, best.labels)) for fit in equal.many_starts(X, block, 100)]
    log(f"   best of 100 starts {max(f.log_likelihood for f, _ in alike):.2f}, the saved fit {best.log_likelihood:.2f}")
    second, agreement = max((pair for pair in alike if pair[1] < 0.9), key=lambda pair: pair[0].log_likelihood)
    log(f"   second solution {second.log_likelihood:.2f}, agreement with the best {agreement:.2f}, sizes {np.round(np.sort(second.class_sizes)[::-1], 2)}")
    partly = {c: class_cells.fit_toward(X[cell == c], second, saved["pull"]) for c in range(4)}
    (folder / "linked_second.pkl").write_bytes(pickle.dumps({"shared": dict.fromkeys(range(4), second), "partly": partly, "pull": saved["pull"]}))


UNEVEN = (("free_scales", "three_scales"), ("free_scales4", "four_scales"))


def part_uneven(X: np.ndarray, cell: np.ndarray, seed: int, folder, models=UNEVEN) -> None:
    real, rows = matched.bunching(X, seed), []
    for name, source in models:
        scales = pickle.loads((folder / f"{source}.pkl").read_bytes())["partly"]
        free = {c: matched.free_spread(scales[c], X[cell == c]) for c in range(4)}
        medians = {}
        for width in matched.WIDTHS:
            drawn = {c: matched.smoothed(*free[c], width) for c in range(4)}
            scores = [matched.bunching(planned.draw(drawn, cell, X.shape[1], seed + 91_000 + 13 * r), seed) for r in range(10)]
            medians[width] = float(np.median(scores))
            rows.append({"model": name, "setting": width, "median": medians[width], "low": min(scores), "high": max(scores), "real": real})
            log(f"   {name}, width {width:g}: bunching {medians[width]:.1f}; real {real:.1f}")
        width = min(medians, key=lambda w: abs(medians[w] - real))
        (folder / f"{name}.pkl").write_bytes(pickle.dumps({"partly": {c: matched.smoothed(*free[c], width) for c in range(4)}, "setting": width}))
    pd.DataFrame(rows).round(3).to_csv(folder / "uneven_settings.csv", index=False)


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("fit", "second", "uneven", "real", "four", "all", "collect"), required=True)
    parser.add_argument("--model", choices=NAMES)
    parser.add_argument("--surveys", type=int, nargs=2, help="first survey and one past the last (default 0 100 for four, 0 50 for all)")
    args = parser.parse_args()
    folder, seed = args.results / "merged", args.seed
    folder.mkdir(parents=True, exist_ok=True)
    if args.part == "collect":
        for stem in ("four", "all"):
            joined = pd.concat({m: pd.read_csv(folder / f"{stem}_{m}.csv") for m in NAMES}, names=["data"]).reset_index(level=0)
            if stem == "all":
                joined = pd.concat([pd.read_csv(folder / "all_real.csv").assign(data="real"), joined])
            joined.sort_values(["data", "replicate"]).to_csv(TABLES / f"merged_start_{stem}.csv", index=False)
        pd.read_csv(folder / "uneven_settings.csv").to_csv(TABLES / "merged_start_settings.csv", index=False)
        return
    table, flags = load_analysis(MAIN_YEARS)
    table = table.reset_index(drop=True)
    new, _ = load_analysis([2025])
    overlapping = linked.columns("A", flags)
    X, X_new = (merge(to_flag_matrix(t, flags), overlapping) for t in (table, new))
    kept = [f for f in flags if f not in linked.DEVELOPMENTAL]
    block = [*(kept.index(f) for f in linked.BLOCKS["B"] if f in kept), len(kept)]  # the merged item with the four behavioral ones
    cell, cell_new = planned.cells_of(table), planned.cells_of(new)
    if args.part == "fit":
        part_fit(X, cell, args.model, block, seed, folder)
    elif args.part == "second":
        part_second(X, cell, block, folder)
    elif args.part == "uneven":
        part_uneven(X, cell, seed, folder)
    elif args.part == "real":
        row = more.one_survey(X, X_new, table, 0, seed)
        pd.DataFrame([row]).to_csv(folder / "all_real.csv", index=False)
        log(str(row))
    else:
        make = planned.surveys_from(args.model, "partly", folder, cell, cell_new, X.shape[1], seed)
        path = folder / f"{args.part}_{args.model}.csv"
        rows = pd.read_csv(path).to_dict("records") if path.exists() else []
        done = {int(row["replicate"]) for row in rows}
        for r in range(*(args.surveys or ((0, 100) if args.part == "four" else (0, 50)))):
            if r in done:
                continue
            data = make(r)
            if args.part == "four":
                scores = planned.tests(*data, table, 4, seed, more.STARTS["four"])
                rows.append({"replicate": r, **{t: round(a, 4) for t, a in scores.items()}})
            else:
                rows.append(more.one_survey(*data, table, r, seed))
            pd.DataFrame(rows).to_csv(path, index=False)
        log(f"   {args.part}, {args.model}: {len(rows)} surveys")


if __name__ == "__main__":
    main()

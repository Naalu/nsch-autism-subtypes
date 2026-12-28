"""Step 54. Dimensions with extra pairs of diagnoses and a spread of any shape that has a single peak.

The plan is the entry "smooth dimensions" in docs/planned-procedure-plan.md.

    smooth_linked3, smooth_linked4    three and four dimensions

``--part peaks`` counts the peaks in the spreads of the four earlier models and of these two and writes
reports/tables/spread_peaks.csv. ``--part make`` fits the two models. ``--part run --model NAME`` and
``--part checks --model NAME`` do what step 48 does. ``--part collect`` writes
reports/tables/smooth_dimensions{,_checks,_settings}.csv.
"""

from __future__ import annotations

import dataclasses
import importlib
import pickle

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes import scale_links
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import _even_grid

planned = importlib.import_module("40_planned_procedure")
matched = importlib.import_module("44_matched_models")
more = importlib.import_module("45_more_surveys")
two = importlib.import_module("48_two_more_models")
pairs = importlib.import_module("51_pairs_and_spread")
TABLES = REPO / "reports" / "tables"
SOURCES = {"smooth_linked3": "three_scales_linked", "smooth_linked4": "four_scales_linked"}
EARLIER = ("free_scales", "free_scales4", "free_linked3", "free_linked4")
SHARES = np.arange(1, 21) / 20
COARSE = {3: 11, 4: 7}  # grid points per dimension when the items are refitted under a smooth spread


def peaks(centers: np.ndarray, weights: np.ndarray, noise: np.ndarray, starts: int | None = None) -> np.ndarray:
    """Shares of children around each peak of a mixture of normals with the same ``noise``, by mean shift from every center.

    With ``starts``, only from that many centers, the heaviest and the farthest out: enough to find a second peak quickly."""
    x, keep = centers / noise, weights > 1e-5
    x, w = x[keep], weights[keep] / weights[keep].sum()
    if starts and len(x) > 2 * starts:
        some = np.unique(np.concatenate([np.argsort(-w)[:starts], np.argsort(-(x**2).sum(axis=1))[:starts]]))
    else:
        some = np.arange(len(x))
    at = x[some]
    for _ in range(5000):
        far = ((at[:, None] - x[None]) ** 2).sum(axis=-1) / 2
        pull = w * np.exp(far.min(axis=1, keepdims=True) - far)
        moved = pull @ x / pull.sum(axis=1, keepdims=True)
        if np.abs(moved - at).max() < 1e-6:
            break
        at = moved
    found, shares = [], []
    for place, share in zip(at, w[some], strict=True):
        near = [i for i, f in enumerate(found) if np.linalg.norm(place - f) < 0.05]
        if near:
            shares[near[0]] += share
        else:
            found.append(place)
            shares.append(share)
    return np.sort(shares)[::-1]


def drawn_in(nodes: np.ndarray, weights: np.ndarray, share: float) -> tuple[np.ndarray, np.ndarray]:
    """Centers and noise when noise carries ``share`` of the variance in each dimension; mean and variance are kept."""
    center = weights @ nodes
    return center + (nodes - center) * np.sqrt(1 - share), np.sqrt(share * (weights @ (nodes - center) ** 2))


def single_peaked(nodes: np.ndarray, weights: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """The least smoothing that leaves one peak."""
    for share in SHARES[:-1]:
        centers, noise = drawn_in(nodes, weights, share)
        if len(peaks(centers, weights, noise, starts=40)) == 1 and len(peaks(centers, weights, noise)) == 1:
            return centers, noise, float(share)
    return *drawn_in(nodes, weights, 1.0), 1.0


def on_nodes(nodes: np.ndarray, centers: np.ndarray, weights: np.ndarray, noise: np.ndarray) -> np.ndarray:
    """The smooth density at ``nodes``, as weights that add up to one."""
    out = np.array([weights @ np.exp(-0.5 * (((node - centers) / noise) ** 2).sum(axis=1)) for node in nodes])
    return out / out.sum()


def fit_cell(X: np.ndarray, start, pull: float) -> tuple:
    rows, counts, _ = scale_links.patterns(X)
    model = matched.on_unit_axes(start)
    d = model.n_dims
    fine, coarse = _even_grid(d, pairs.POINTS, pairs.LIMIT_GRID), _even_grid(d, COARSE[d], pairs.LIMIT_GRID)
    weights = np.exp(-0.5 * (fine**2).sum(axis=1))
    weights, values, used = weights / weights.sum(), [], []
    for _ in range(pairs.ROUNDS):
        weights = pairs.free_weights(pairs.on_grid(rows, model, fine), counts, np.maximum(weights, 1e-12))
        keep = weights > 1e-6
        w = weights[keep] / weights[keep].sum()
        centers, noise, share = single_peaked(fine[keep], w)
        smooth = on_nodes(coarse, centers, w, noise)
        some = smooth > 1e-7
        model = pairs.refit_items(rows, counts, model, coarse[some], smooth[some] / smooth[some].sum(), pull)
        lik = pairs.on_grid(rows, model, coarse[some])
        top = lik.max(axis=1)
        values.append(float(counts @ (top + np.log(np.exp(lik - top[:, None]) @ (smooth[some] / smooth[some].sum())))))
        used.append(share)
    return dataclasses.replace(model, mean=np.zeros(d), spread=noise, shares=w, means=centers / noise), values, used


def part_make(X: np.ndarray, cell: np.ndarray, folder, name: str, only: int | None) -> None:
    """All four sets of children, or one of them; the model is saved when all four are there."""
    saved = pickle.loads((folder / f"{SOURCES[name]}.pkl").read_bytes())
    done = folder / f"{name}_parts"
    done.mkdir(exist_ok=True)
    for c in range(4) if only is None else [only]:
        model, values, used = fit_cell(X[cell == c], saved["partly"][c], saved["pull"])
        left = len(peaks(model.means * model.spread, model.shares, model.spread))
        row = {"model": name, "cell": c, "normal": saved["partly"][c].log_likelihood, "smooth": values[-1], "noise_share": used[-1], "peaks": left}
        (done / f"{c}.pkl").write_bytes(pickle.dumps((model, row)))
        log(f"   {name}, cell {c}: {row['normal']:.1f} before, then {np.round(values, 1)}; noise shares {used}, peaks {left}")
    if all((done / f"{c}.pkl").exists() for c in range(4)):
        parts = [pickle.loads((done / f"{c}.pkl").read_bytes()) for c in range(4)]
        models, rows = {c: m for c, (m, _) in enumerate(parts)}, [r for _, r in parts]
        pd.DataFrame(rows).round(3).to_csv(folder / f"{name}_settings.csv", index=False)
        (folder / f"{name}.pkl").write_bytes(pickle.dumps({"partly": models, "setting": max(r["noise_share"] for r in rows)}))


def part_peaks(folder) -> None:
    rows = []
    for name in (*EARLIER, *SOURCES):
        path = folder / f"{name}.pkl"
        if not path.exists():
            continue
        saved = pickle.loads(path.read_bytes())
        for c in range(4):
            m = saved["partly"][c]
            shares = peaks(m.means * m.spread, m.shares / m.shares.sum(), m.spread)
            ordered = np.sort(m.shares / m.shares.sum())[::-1]
            points = int(np.searchsorted(np.cumsum(ordered), 0.9)) + 1
            rows.append({"model": name, "cell": c, "peaks": len(shares), "largest": shares[0], "points_90": points})
            log(f"   {name}, cell {c}: {len(shares)} peaks, the largest with {100 * shares[0]:.0f}% of children; {points} points hold 90%")
    pd.DataFrame(rows).round(3).to_csv(TABLES / "spread_peaks.csv", index=False)


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("make", "peaks", "run", "checks", "collect"), required=True)
    parser.add_argument("--model", choices=tuple(SOURCES))
    parser.add_argument("--cell", type=int, choices=range(4), help="fit only this set of children")
    parser.add_argument("--surveys", type=int, nargs=2, default=(0, 100), help="first survey and one past the last")
    args = parser.parse_args()
    folder = args.results / "cells"
    if args.part == "peaks":
        return part_peaks(folder)
    if args.part == "collect":
        for stem, target in (("smooth", "smooth_dimensions"), ("smoothchecks", "smooth_dimensions_checks")):
            parts = {m: pd.concat([pd.read_csv(p) for p in sorted(folder.glob(f"{stem}_{m}_from*.csv"))]) for m in SOURCES}
            joined = pd.concat(parts, names=["data"]).reset_index(level=0).drop_duplicates(["data", "replicate"])
            joined.sort_values(["data", "replicate"]).to_csv(TABLES / f"{target}.csv", index=False)
            log(joined.groupby("data").size().to_string())
        pd.concat([pd.read_csv(folder / f"{m}_settings.csv") for m in SOURCES]).to_csv(TABLES / "smooth_dimensions_settings.csv", index=False)
        return None
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis([2025])
    X, cell = to_flag_matrix(table, flags), planned.cells_of(table)
    if args.part == "make":
        return part_make(X, cell, folder, args.model, args.cell)
    make = planned.surveys_from(args.model, "partly", folder, cell, planned.cells_of(new), len(flags), args.seed)
    checks = args.part == "checks"
    path = folder / f"{'smoothchecks' if checks else 'smooth'}_{args.model}_from{args.surveys[0]:03d}.csv"
    rows = pd.read_csv(path).to_dict("records") if path.exists() else []
    done = {int(row["replicate"]) for row in rows}
    for r in range(*args.surveys):
        if r in done:
            continue
        rows.append((two.one_check if checks else two.short_survey if r < 50 else more.one_survey)(*make(r), table, r, args.seed))
        pd.DataFrame(rows).to_csv(path, index=False)
        log(f"   {args.model} {r}: " + ", ".join(f"{k} {v:g}" for k, v in rows[-1].items() if k in ("rule_k", "bic_k", "gap", "bunching")))
    return None


if __name__ == "__main__":
    main()

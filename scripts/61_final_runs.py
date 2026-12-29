"""Step 61. The final runs behind the main text, started only after the public freeze.

The rules are the entry "the final runs" in docs/planned-procedure-plan.md. Every random number comes from a
seed range that no earlier step uses. Every part can be stopped and started again: what is on file is skipped.

``--part refits --model NAME``     each model fitted again to resamples of the children (``--first``, ``--count``),
                                   and 20 surveys drawn from every refit, put through all three procedures
                                   and the table of checks (severity, separation)
``--part checksreal``              those two checks on the real children
``--part adhd --model NAME``       the planned analysis and the stability rule in ADHD samples of the autism sample's size
``--part adhdreal``                the same for samples of that size drawn from the real children with ADHD
``--part bicreal``                the BIC of the same four models in the real children
``--part sizes --model NAME``      1,000 and 2,000 children: four groups, the stability rule, and correlated profiles
``--part reference --model NAME``  the advice test: models fitted to one very large survey, and their pass rates
``--part advice --model NAME``     the advice test: models fitted to each survey, and their pass rates

``--first`` and ``--count`` choose the resamples, surveys or blocks of surveys to run.
Output: ``--results``/step61/<part>_<model>_from<first>.csv, and fitted models beside them.
"""

from __future__ import annotations

import importlib
import pickle

import numpy as np
import pandas as pd
from scipy.stats import kruskal

from _common import MAIN_YEARS, load_analysis, log, make_parser
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.hidden_outcome import draw_hidden_outcome, fit_hidden_outcome
from nsch_subtypes.lca_fast import fit_lca_fast
from nsch_subtypes.linked_lca import class_scores
from nsch_subtypes.validate import SEVERITY_ORDER, adjusted_rand_index

step15 = importlib.import_module("15_replication_calibration")
planned = importlib.import_module("40_planned_procedure")
linked = importlib.import_module("39_linked_groups")
more = importlib.import_module("45_more_surveys")
smooth = importlib.import_module("54_smooth_dimensions")
step55 = importlib.import_module("55_size_advice_adhd")
profiles = importlib.import_module("56_profile_check")

WITHOUT = ("three_scales", "four_scales", "three_scales_linked", "smooth_linked3", "smooth_linked4")
WITH = ("four_groups", "eight_groups", "linked_groups")
SIZE_MODELS = ("three_scales", "three_scales_linked", "smooth_linked4", "four_groups", "eight_groups", "linked_groups")
SIZES = (1000, 2000)
TRUTHS = ("four_groups", "linked_groups", "three_scales", "smooth_linked4", "hybrid")  # the last two are outside the fitted family
FITTED = ("three_scales", "three_scales_linked", "four_groups", "linked_groups")
RESAMPLES = {name: 50 for name in (*WITHOUT, *WITH)} | {"linked_groups": 100}
PER_REFIT, LARGE, SIMULATIONS, AT_ONCE = 20, 200_000, 50, 50
SERIES = 1  # 1 while the code is tried out; set to 2 in the commit that freezes it, so that no survey seen before is used
PARTS = ("refits", "adhd", "sizes", "reference", "advice")
ORDER = (*WITHOUT, *WITH, "hybrid")


def seed_for(part: str, name: str, first: int, second: int = 0) -> int:
    """A seed of its own for every survey, far above those of earlier steps. A survey uses up to 64,000 numbers from it on
    (four cells, two sets of children), and one at 90,000 for severity, so seeds are 100,000 apart."""
    place = 100 * SERIES + 10 * PARTS.index(part) + ORDER.index(name)
    return ((place * 2_000_000 + first) * 2_000 + second) * 100_000


def draw_both(models: dict, cell, cell_new, n_flags: int, seed: int):
    return planned.draw(models, cell, n_flags, seed), planned.draw(models, cell_new, n_flags, seed + 40_000)


def with_tag(tag: str, found: dict) -> dict:
    return {f"{tag} {t}": round(a, 4) for t, a in found.items()}


def stability_rule(X, X_new, table, seed: int) -> dict:
    k, tried = step15.select_k(X, fit_lca_fast, k_max=8, n_starts=more.STARTS["rule"], n_boot=50, boot_starts=5, seed=seed)
    return {"rule_k": k, **with_tag("rule", planned.tests(X, X_new, table, k, seed, more.STARTS["rule"])), "tried": len(tried)}


def four_fixed(X, X_new, table, seed: int) -> dict:
    return with_tag("four", planned.tests(X, X_new, table, 4, seed, more.STARTS["four"]))


def severity_of(table: pd.DataFrame) -> np.ndarray:
    """0 mild, 1 moderate, 2 severe, -1 not answered."""
    return table["severity"].map({s: i for i, s in enumerate(SEVERITY_ORDER)}).fillna(-1).astype(int).to_numpy()


def two_checks(X: np.ndarray, severity: np.ndarray) -> dict:
    """With four groups in all children: does severity differ between them, and how many children are placed with 80% certainty?

    The difference is the Kruskal-Wallis statistic over n - 1 (epsilon squared): 0 for none, 1 for the most there can be."""
    four = fit_lca_fast(X, 4, n_starts=more.STARTS["four"], seed=0)
    known = severity >= 0
    h, p = kruskal(*[severity[known & (four.labels == k)] for k in range(4)])
    return {"severity difference": round(h / (known.sum() - 1), 5), "severity p": p, "certain": round((four.responsibilities.max(axis=1) >= 0.8).mean(), 4)}


def fit_as_paper(X: np.ndarray, cell: np.ndarray, name: str, block: list[int], pull: float, seed: int) -> tuple[object, dict]:
    """One model of all children, and each of the four cells pulled toward it, as for the paper's own generating models."""
    everyone = planned.fit_everyone(X, name, block, seed)
    return everyone, {c: planned.tools(name)[0].fit_toward(X[cell == c], everyone, pull) for c in range(4)}


def slim(models: dict) -> dict:
    """Without the table of single children that a model with classes carries."""
    for m in models.values():
        if hasattr(m, "responsibilities"):
            m.responsibilities = np.zeros((0, len(m.class_sizes)))
    return models


def refit(X, cell, severity, name: str, b: int, block, cells) -> tuple:
    """The model fitted to resample ``b``: children drawn with replacement within each of the four cells."""
    seed = seed_for("refits", name, 10_000 + b)
    rng = np.random.default_rng(seed)
    rows = np.concatenate([rng.choice(np.flatnonzero(cell == c), (cell == c).sum()) for c in range(4)])
    Xb, cb, note = X[rows], cell[rows], {}
    source = smooth.SOURCES.get(name, name)
    pull = pickle.loads((cells / f"{source}.pkl").read_bytes())["pull"]
    everyone, partly = fit_as_paper(Xb, cb, source, block, pull, seed)
    if name in smooth.SOURCES:
        partly = {c: smooth.fit_cell(Xb[cb == c], partly[c], pull)[0] for c in range(4)}
    if name == "linked_groups":  # which of the two known solutions this refit is, judged on the real children
        own = class_scores(X, everyone).argmax(axis=1)
        for tag, file in (("best", "linked_groups"), ("second", "linked_second")):
            known = pickle.loads((cells / f"{file}.pkl").read_bytes())["shared"][0]
            note[f"like {tag}"] = round(adjusted_rand_index(own, class_scores(X, known).argmax(axis=1)), 4)
    # Severity is tied to this refit's hidden variable in the same resampled children.
    return slim(partly), note, fit_hidden_outcome(partly, Xb, cb, severity[rows])


def part_refits(table, new, flags, folder, cells, name: str, which: range) -> None:
    severity = severity_of(table)
    X, cell, cell_new, block = to_flag_matrix(table, flags), planned.cells_of(table), planned.cells_of(new), linked.columns("B", flags)
    rows, add = step55.saver(folder / f"refits_{name}_from{which.start:03d}.csv")
    done = {(int(r["resample"]), int(r["replicate"])) for r in rows}
    for b in which:
        path = folder / f"refit_{name}_{b:03d}.pkl"
        if not path.exists():
            path.write_bytes(pickle.dumps(refit(X, cell, severity, name, b, block, cells)))
        models, note, outcome = pickle.loads(path.read_bytes())
        for r in range(PER_REFIT):
            if (b, r) not in done:
                seed = seed_for("refits", name, b, r)
                data = draw_both(models, cell, cell_new, len(flags), seed)
                drawn = np.where(severity < 0, -1, draw_hidden_outcome(outcome, models, data[0], cell, seed + 90_000))
                row = {"resample": b, "replicate": r, **note, **four_fixed(*data, table, 0), **stability_rule(*data, table, seed)}
                add(row | step55.planned_analysis(*data, table, 0) | two_checks(data[0], drawn))
        log(f"   {name}, resample {b}: done {note or ''}")


def part_adhd(home, folder, name: str, which: range, rule_surveys: int = 300) -> None:
    table, new, _, flags = step55.adhd_children(home, None, True, 0)
    models = pickle.loads((home / f"{name}.pkl").read_bytes())["partly"]
    rows, add = step55.saver(folder / f"adhd_{name}_from{which.start:04d}.csv")
    done = {int(r["replicate"]) for r in rows}
    for r in which:
        if r not in done:
            seed = seed_for("adhd", name, r)
            data = draw_both(models, planned.cells_of(table), planned.cells_of(new), len(flags), seed)
            add({"replicate": r, **step55.planned_analysis(*data, table, 0), **(stability_rule(*data, table, seed) if r < rule_surveys else {})})


def part_adhd_real(home, folder, which: range) -> None:
    rows, add = step55.saver(folder / f"adhdreal_from{which.start:04d}.csv")
    done = {int(r["replicate"]) for r in rows}
    everyone = pd.read_parquet(home / "sample.parquet")
    flags = [c for c in everyone.columns if c not in ("year", "age")]
    for r in which:
        if r in done:
            continue
        rng = np.random.default_rng([61, SERIES, r])
        parts = []
        for frame, n in ((everyone[everyone.year < 2025], 8891), (everyone[everyone.year == 2025], 1505)):
            parts.append(frame.iloc[np.sort(rng.choice(len(frame), n, replace=False))].reset_index(drop=True))
        data = tuple(to_flag_matrix(p, flags) for p in parts)
        add({"replicate": r, **step55.planned_analysis(*data, parts[0], 0), **stability_rule(*data, parts[0], r)})


def part_sizes(table, new, flags, folder, cells, name: str, which: range) -> None:
    models = pickle.loads((cells / f"{name}.pkl").read_bytes())["partly"]
    rows, add = step55.saver(folder / f"sizes_{name}_from{which.start:03d}.csv")
    done = {(int(r["children"]), int(r["replicate"])) for r in rows}
    for size in SIZES:
        for r in which:
            if (size, r) in done:
                continue
            seed = seed_for("sizes", name, size, r)
            rng = np.random.default_rng(seed)
            few, few_new = (
                t.iloc[np.sort(rng.choice(len(t), n, replace=False))].reset_index(drop=True)
                for t, n in ((table, size), (new, round(size * len(new) / len(table))))
            )
            data = draw_both(models, planned.cells_of(few), planned.cells_of(few_new), len(flags), seed)
            alike = profiles.one(*data, (few["year"] >= 2022).to_numpy(), 0)
            add({"children": size, "replicate": r, **four_fixed(*data, few, 0), **alike, **stability_rule(*data, few, seed)})


def fitted_family(X, cell, block, cells, path, seed: int) -> tuple[dict, dict]:
    """The four models of the advice test fitted to one survey, and the BIC of each as one model of all children.

    Saved, because this takes about two minutes."""
    if not path.exists():
        pulls = {m: pickle.loads((cells / f"{m}.pkl").read_bytes())["pull"] for m in FITTED}
        fits = {m: fit_as_paper(X, cell, m, block, pulls[m], seed) for m in FITTED}
        path.write_bytes(
            pickle.dumps(
                ({f"bic {m}": round(float(everyone.bic()), 2) for m, (everyone, _) in fits.items()}, {m: slim(partly) for m, (_, partly) in fits.items()})
            )
        )
    return pickle.loads(path.read_bytes())


def part_reference(table, new, flags, folder, cells, name: str, which: range) -> None:
    """``which`` counts blocks of 50 surveys; blocks 0 to 19 are the 1,000 surveys of each fitted model."""
    cell, cell_new, block = planned.cells_of(table), planned.cells_of(new), linked.columns("B", flags)
    truth = pickle.loads((cells / f"{name}.pkl").read_bytes())["partly"]
    path = folder / f"reference_{name}.pkl"
    if not path.exists():
        big = np.repeat(cell, int(np.ceil(LARGE / len(cell))))
        fitted_family(planned.draw(truth, big, len(flags), seed_for("reference", name, 10**6)), big, block, cells, path, 0)
    rows, add = step55.saver(folder / f"reference_{name}_from{which.start:02d}.csv")
    done = {(r["fitted"], int(r["replicate"])) for r in rows}
    for m, models in pickle.loads(path.read_bytes())[1].items():
        for r in (AT_ONCE * b + i for b in which for i in range(AT_ONCE)):
            if (m, r) not in done:
                data = draw_both(models, cell, cell_new, len(flags), seed_for("reference", name, FITTED.index(m), r))
                add({"fitted": m, "replicate": r, **step55.planned_analysis(*data, table, 0)})


def part_advice(table, new, flags, folder, cells, name: str, which: range, simulations: int) -> None:
    cell, cell_new, block = planned.cells_of(table), planned.cells_of(new), linked.columns("B", flags)
    truth = pickle.loads((cells / f"{name}.pkl").read_bytes())["partly"]
    rows, add = step55.saver(folder / f"advice_{name}_from{which.start:03d}.csv")
    done = {(int(r["survey"]), r["fitted"], int(r["replicate"])) for r in rows}
    for s in which:
        X, X_new = draw_both(truth, cell, cell_new, len(flags), seed_for("advice", name, s))
        bics, family = fitted_family(X, cell, block, cells, folder / f"advice_{name}_{s:03d}.pkl", 0)
        if (s, "itself", -1) not in done:  # the survey's own result, and which kind of model fits it better
            add({"survey": s, "fitted": "itself", "replicate": -1, **step55.planned_analysis(X, X_new, table, 0), **bics})
        for m, models in family.items():
            for r in range(simulations):
                if (s, m, r) not in done:
                    data = draw_both(models, cell, cell_new, len(flags), seed_for("advice", name, 1000 + 10 * s + FITTED.index(m), r))
                    add({"survey": s, "fitted": m, "replicate": r, **step55.planned_analysis(*data, table, 0)})
        log(f"   {name}, survey {s}: done")


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("refits", "adhd", "adhdreal", "checksreal", "bicreal", "sizes", "reference", "advice"), required=True)
    parser.add_argument("--model", choices=(*WITHOUT, *WITH, "hybrid"))
    parser.add_argument("--first", "--replicate-start", type=int, default=0)
    parser.add_argument("--count", "--replicates", type=int, default=1)
    parser.add_argument("--simulations", type=int, default=SIMULATIONS, help="advice test: surveys from each fitted model")
    args = parser.parse_args()
    folder, cells, home, which = args.results / "step61", args.results / "cells", args.results / "adhd", range(args.first, args.first + args.count)
    folder.mkdir(parents=True, exist_ok=True)
    if args.part == "adhd":
        return part_adhd(home, folder, args.model, which)
    if args.part == "adhdreal":
        return part_adhd_real(home, folder, which)
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis([2025])
    if args.part == "refits":
        return part_refits(table, new, flags, folder, cells, args.model, which)
    if args.part == "checksreal":
        found = two_checks(to_flag_matrix(table, flags), severity_of(table))
        pd.DataFrame([found]).to_csv(folder / "checksreal.csv", index=False)
        return log(str(found))
    if args.part == "bicreal":
        X, block = to_flag_matrix(table, flags), linked.columns("B", flags)
        found = {m: round(float(planned.fit_everyone(X, m, block, 0).bic()), 2) for m in FITTED}
        pd.DataFrame([found]).to_csv(folder / "bicreal.csv", index=False)
        return log(str(found))
    if args.part == "sizes":
        return part_sizes(table, new, flags, folder, cells, args.model, which)
    if args.part == "reference":
        return part_reference(table, new, flags, folder, cells, args.model, which)
    return part_advice(table, new, flags, folder, cells, args.model, which, args.simulations)


if __name__ == "__main__":
    main()

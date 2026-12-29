"""Step 55. Sample size, the paper's advice tried on surveys whose truth is known, and a smooth model for the children with ADHD.

The plan is the entry of 2026-12-29 in docs/planned-procedure-plan.md.

``--part size --model NAME``    always four groups and the planned analysis in surveys of 500 to 20,000 children
``--part advice --model NAME``  surveys from NAME treated as real: models of both kinds are fitted, and surveys drawn from the best of each
``--part adhd``                 children with ADHD: three dimensions with extra pairs and a smooth spread (``--variant merged`` too)
``--part adhdplanned --model NAME``  the planned analysis on 100 ADHD samples of the size of the autism sample
``--part collect``              reports/tables/{sample_size,advice,adhd_smooth,adhd_planned}*.csv
"""

from __future__ import annotations

import importlib
import pickle

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes.data import to_flag_matrix
from nsch_subtypes.latent_trait import fit_latent_trait
from nsch_subtypes.lca_fast import fit_lca_fast

planned = importlib.import_module("40_planned_procedure")
matched = importlib.import_module("44_matched_models")
more = importlib.import_module("45_more_surveys")
linked = importlib.import_module("39_linked_groups")
smooth = importlib.import_module("54_smooth_dimensions")
TABLES = REPO / "reports" / "tables"
TESTS = ("Years", "2025", "Ages 6 to 11", "Ages 12 to 17")
SIZES = (500, 1000, 2000, 4000, 20000)
SIZE_MODELS = ("four_groups", "eight_groups", "linked_groups", "free_linked3", "three_scales", "smooth_linked4")
TRUTHS = ("four_groups", "linked_groups", "free_linked3", "three_scales", "smooth_linked4")
WITH, WITHOUT = ("four_groups", "eight_groups", "linked_groups"), ("three_scales", "three_scales_linked")
ADHD = ("three_scales", "four_scales", "four_groups", "linked_groups", "smooth_linked3")


def scores(tag: str, found: dict[str, float]) -> dict[str, float]:
    return {f"{tag} {t}": round(a, 4) for t, a in found.items()}


def planned_analysis(X, X_new, table, seed: int) -> dict:
    fits = {k: fit_lca_fast(X, k, n_starts=more.STARTS["bic"], seed=seed) for k in range(1, 13)}
    k = min(fits, key=lambda k: fits[k].bic())
    found = planned.tests(X, X_new, table, k, seed, more.STARTS["bic"], fits[k]) or dict.fromkeys(TESTS, 0.0)
    return {"bic_k": k, **scores("bic", found)}  # one group cannot replicate, so it counts as a failure


def saver(path):
    rows = pd.read_csv(path).to_dict("records") if path.exists() else []

    def add(row: dict) -> None:
        rows.append(row)
        pd.DataFrame(rows).to_csv(path, index=False)

    return rows, add


def part_size(table, new, n_flags: int, folder, name: str, surveys: range, seed: int) -> None:
    models = pickle.loads((folder.parent / "cells" / f"{name}.pkl").read_bytes())["partly"]
    rows, add = saver(folder / f"size_{name}_from{surveys.start:03d}.csv")
    done = {(int(r["children"]), int(r["replicate"])) for r in rows}
    for size in SIZES:
        for r in surveys:
            if (size, r) in done or (size == 20000 and r >= 50):  # 50 of the largest surveys, for time
                continue
            rng = np.random.default_rng([seed + 55, size, r])
            few, few_new = (
                t.iloc[np.sort(rng.choice(len(t), n, replace=n > len(t)))].reset_index(drop=True)
                for t, n in ((table, size), (new, round(size * len(new) / len(table))))
            )
            X, X_new = (planned.draw(models, planned.cells_of(t), n_flags, base + size + 13 * r) for t, base in ((few, 5_100_000), (few_new, 5_700_000)))
            four = scores("four", planned.tests(X, X_new, few, 4, seed, more.STARTS["four"]))
            add({"children": size, "replicate": r, **four, **planned_analysis(X, X_new, few, seed)})
        log(f"   {name}, {size} children: {len(rows)} surveys on file")


def part_advice(table, new, flags: list[str], folder, name: str, surveys: range, seed: int) -> None:
    block = linked.columns("B", flags)
    cell, cell_new = planned.cells_of(table), planned.cells_of(new)
    make = planned.surveys_from(name, "partly", folder.parent / "cells", cell, cell_new, len(flags), seed)
    rows, add = saver(folder / f"advice_{name}_from{surveys.start:03d}.csv")
    done = {(int(r["survey"]), r["kind"], int(r["replicate"])) for r in rows}
    for s in surveys:
        X, X_new = make(s)
        if (s, "real", -1) not in done:
            own = scores("four", planned.tests(X, X_new, table, 4, seed, more.STARTS["four"])) | planned_analysis(X, X_new, table, seed)
            add({"survey": s, "kind": "real", "replicate": -1, **own})
        path = folder / f"advice_{name}_{s}.pkl"
        if path.exists():
            kept = pickle.loads(path.read_bytes())
        else:
            kept = {}
            for kind, names in (("with", WITH), ("without", WITHOUT)):
                fits = {m: planned.fit_everyone(X, m, block, seed) for m in names}
                best = min(fits, key=lambda m: fits[m].bic())
                kept[kind] = (best, float(fits[best].bic()), fits[best])
            path.write_bytes(pickle.dumps(kept))
        for kind, (best, bic, model) in kept.items():
            for r in range(50):
                if (s, kind, r) in done:
                    continue
                at = 6_000_000 + 100_000 * (kind == "with") + 1000 * s + 13 * r
                Z, Z_new = (planned.draw(dict.fromkeys(range(4), model), c, len(flags), at + extra) for c, extra in ((cell, 0), (cell_new, 7)))
                row = {"survey": s, "kind": kind, "replicate": r, "model": best, "bic": round(bic, 2)}
                row |= scores("four", planned.tests(Z, Z_new, table, 4, seed, more.STARTS["four"]))
                add(row | (planned_analysis(Z, Z_new, table, seed) if r < 20 else {}))
        log(f"   {name}, survey {s}: best with subtypes {kept['with'][0]} ({kept['with'][1]:.0f}), without {kept['without'][0]} ({kept['without'][1]:.0f})")


def adhd_children(home, variant: str | None, thin: bool, seed: int):
    """The sample as in step 50."""
    everyone = pd.read_parquet(home / "sample.parquet")
    flags = [c for c in everyone.columns if c not in ("year", "age")]
    table, new = (everyone[m].reset_index(drop=True) for m in (everyone.year < 2025, everyone.year == 2025))
    X, X_new = to_flag_matrix(table, flags), to_flag_matrix(new, flags)
    if variant == "merged":
        step50 = importlib.import_module("50_children_with_adhd")
        columns = [flags.index(f) for f in linked.DEVELOPMENTAL]
        X, X_new = step50.merge(X, columns), step50.merge(X_new, columns)
        flags = [f for f in flags if f not in linked.DEVELOPMENTAL] + ["any of four"]
    if thin:
        rng = np.random.default_rng(seed + 50)
        few, few_new = (np.sort(rng.choice(len(t), n, replace=False)) for t, n in ((table, 8891), (new, 1505)))
        table, new = table.iloc[few].reset_index(drop=True), new.iloc[few_new].reset_index(drop=True)
    return table, new, X, flags


def part_adhd(home, variant: str | None, seed: int) -> None:
    table, new, X, flags = adhd_children(home, variant, False, seed)
    folder = home / variant if variant else home
    cell, cell_new, name = planned.cells_of(table), planned.cells_of(new), "smooth_linked3"
    path = folder / f"{name}.pkl"
    if not path.exists():
        start = pickle.loads((folder / "three_scales_linked.pkl").read_bytes())
        models, settings = {}, []
        for c in range(4):
            models[c], values, used = smooth.fit_cell(X[cell == c], start["partly"][c], start["pull"])
            settings.append({"cell": c, "normal": start["partly"][c].log_likelihood, "smooth": values[-1], "noise_share": used[-1]})
            log(f"   {variant or 'all'}, cell {c}: {settings[-1]}")
        pd.DataFrame(settings).to_csv(folder / f"{name}_settings.csv", index=False)
        path.write_bytes(pickle.dumps({"partly": models}))
    make = planned.surveys_from(name, "partly", folder, cell, cell_new, len(flags), seed)
    rows, add = saver(folder / f"four_{name}.csv")
    for r in range(len(rows), 100):
        add({"replicate": r, **{t: round(a, 4) for t, a in planned.tests(*make(r), table, 4, seed, more.STARTS["four"]).items()}})
    log(f"   {variant or 'all'}: four groups done")
    if variant is None:
        rows, add = saver(folder / f"checks_{name}.csv")
        for r in range(len(rows), 20):
            data = make(r)[0]
            gap = fit_lca_fast(data, 8, n_starts=10, seed=seed).bic() - fit_latent_trait(data, n_dims=3, seed=seed).bic()
            add({"replicate": r, "gap": round(gap, 2), "bunching": round(matched.bunching(data, seed), 3)})
            log(f"   comparison {r}: {rows[-1]}")


def part_adhd_planned(home, name: str, surveys: range, seed: int) -> None:
    table, new, _, flags = adhd_children(home, None, True, seed)
    make = planned.surveys_from(name, "partly", home, planned.cells_of(table), planned.cells_of(new), len(flags), seed)
    rows, add = saver(home / "third" / f"planned_{name}_from{surveys.start:03d}.csv")
    for r in surveys:
        if r not in {int(row["replicate"]) for row in rows}:
            add({"replicate": r, **planned_analysis(*make(r), table, seed)})
    log(f"   {name}: {len(rows)} surveys")


def collect(home, folder) -> None:
    def join(paths, key: str):
        return pd.concat([pd.read_csv(p).assign(**{key: p.stem.split("_from")[0].split("_", 1)[1]}) for p in sorted(paths)])

    for stem, key, order in (("size", "model", ["model", "children", "replicate"]), ("advice", "truth", ["truth", "survey", "kind", "replicate"])):
        t = join(folder.glob(f"{stem}_*_from*.csv"), key).drop_duplicates(order).sort_values(order)
        t[[*order, *(c for c in t if c not in order)]].to_csv(TABLES / f"{'sample_size' if stem == 'size' else stem}.csv", index=False)
        log(t.groupby(order[:2]).size().to_string())
    pd.concat({v: pd.read_csv(p / "four_smooth_linked3.csv") for v, p in (("all", home), ("merged", home / "merged"))}, names=["variant"]).reset_index(
        level=0
    ).to_csv(TABLES / "adhd_smooth.csv", index=False)
    pd.read_csv(home / "checks_smooth_linked3.csv").to_csv(TABLES / "adhd_smooth_checks.csv", index=False)
    join((home / "third").glob("planned_*_from*.csv"), "data").sort_values(["data", "replicate"]).to_csv(TABLES / "adhd_planned.csv", index=False)


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("size", "advice", "adhd", "adhdplanned", "collect"), required=True)
    parser.add_argument("--model", choices=tuple(dict.fromkeys((*SIZE_MODELS, *TRUTHS, *ADHD))))
    parser.add_argument("--variant", choices=("merged",))
    parser.add_argument("--surveys", type=int, nargs=2, help="first survey and one past the last")
    args = parser.parse_args()
    home, folder = args.results / "adhd", args.results / "step55"
    folder.mkdir(parents=True, exist_ok=True)
    if args.part == "collect":
        return collect(home, folder)
    if args.part == "adhd":
        return part_adhd(home, args.variant, args.seed)
    if args.part == "adhdplanned":
        return part_adhd_planned(home, args.model, range(*(args.surveys or (0, 100))), args.seed)
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis([2025])
    if args.part == "size":
        return part_size(table, new, len(flags), folder, args.model, range(*(args.surveys or (0, 100))), args.seed)
    return part_advice(table, new, flags, folder, args.model, range(*(args.surveys or (300, 320))), args.seed)


if __name__ == "__main__":
    main()

"""Step 53. The fitted models of the main simulation as plain files, and a full rerun that starts from them.

``--part export``   writes the fourteen models to verify/models/*.json (parameters only, nothing about single
                    children) and every survey's scores to verify/paper_surveys.csv, from ``--results`` and
                    reports/tables.
``--part restore``  writes ``--results``/cells/*.pkl from those files, so that steps 44 to 51 can be run
                    without fitting the models again.
``--part rerun``    draws the paper's surveys from the saved models and repeats all analyses of Figure 4 on
                    them with this project's code: always four groups, the planned analysis, and the stability
                    rule. ``--jobs`` surveys run at once, a stopped run goes on where it was, and the end
                    compares every number with the one on record.

verify/README.md says how to use these and how long they take.
"""

from __future__ import annotations

import dataclasses
import importlib
import json
import pickle
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, REPO, load_analysis, log, make_parser
from nsch_subtypes.linked_lca import LinkedLCAResult
from nsch_subtypes.scale_links import ScaleModel

VERIFY = REPO / "verify"
TESTS = ("Years", "2025", "Ages 6 to 11", "Ages 12 to 17")


def to_plain(model) -> dict:
    """One fitted model as lists of numbers. Python writes them with every digit, so the draws stay the same."""
    if isinstance(model, LinkedLCAResult):
        return {
            "kind": "subtypes",
            "shares": model.class_sizes.tolist(),
            "logits": model.main.tolist(),
            "linked": [int(i) for i in model.block],
            "links": model.links.tolist(),
            "log_likelihood": float(model.log_likelihood),
            "children": int(model.n_children),
        }
    uneven = model.shares is not None  # these keep the log-likelihood of the model they started from, which is not their own
    return {
        "kind": "dimensions",
        "slopes": model.slopes.tolist(),
        "intercepts": model.intercepts.tolist(),
        "mean": model.mean.tolist(),
        "spread": model.spread.tolist(),
        "bump_shares": [] if model.shares is None else model.shares.tolist(),
        "bump_centers": [] if model.means is None else model.means.tolist(),
        "linked": [int(i) for i in model.block],
        "links": model.links.tolist(),
        "log_likelihood": None if uneven else float(model.log_likelihood),
        "children": int(model.n_children),
    }


def from_plain(m: dict):
    shared = {
        "links": np.array(m["links"]),
        "block": m["linked"],
        "log_likelihood": np.nan if m["log_likelihood"] is None else m["log_likelihood"],
        "n_children": m["children"],
    }
    if m["kind"] == "subtypes":
        shares = np.array(m["shares"])
        empty = np.zeros((0, len(shares)))  # the children's own probabilities are not in the files
        fields = {"class_sizes": shares, "main": np.array(m["logits"]), "responsibilities": empty, "converged": True, "start_log_likelihoods": []}
        return LinkedLCAResult(**shared, **fields)
    bumps = {"shares": np.array(m["bump_shares"]), "means": np.array(m["bump_centers"])} if m["bump_shares"] else {}
    names = {f.name for f in dataclasses.fields(ScaleModel)}
    fields = {k: np.array(m[k]) for k in ("slopes", "intercepts", "mean", "spread")} | {"converged": True, "start_log_likelihoods": []}
    return ScaleModel(**{k: v for k, v in {**shared, **fields, **bumps}.items() if k in names})


def family(name: str) -> str:
    displays = importlib.import_module("make_main_displays")
    if name == "hybrid":
        return "Subtypes and dimensions"
    return "With subtypes" if name in displays.SUBTYPES else "Many small clusters" if name in displays.CLUSTERS else "Without subtypes"


STARTS = {"four_scales_linked": "Four dimensions, extra pairs"}  # not in Figure 4; step 54 starts from it


def part_export(folder) -> None:
    displays = importlib.import_module("make_main_displays")
    (VERIFY / "models").mkdir(parents=True, exist_ok=True)
    (VERIFY / "starts").mkdir(parents=True, exist_ok=True)
    _, flags = load_analysis(MAIN_YEARS)
    keys = list(displays.ROWS)
    for name, label in {**displays.ROWS, **STARTS}.items():
        saved = pickle.loads((folder / f"{name}.pkl").read_bytes())
        plain = {
            "name": label,
            "family": family(name),
            "diagnoses": flags,
            "cells_are": ["ages 6 to 11, 2016 to 2021", "ages 12 to 17, 2016 to 2021", "ages 6 to 11, 2022 on", "ages 12 to 17, 2022 on"],
            "pull": saved.get("pull"),
            "setting": saved.get("setting"),
            "cells": [to_plain(saved["partly"][c]) for c in range(4)],
            "all_children": [to_plain(saved["shared"][c]) for c in range(4)] if saved.get("shared") else [],
        }
        (VERIFY / ("starts" if name in STARTS else "models") / f"{name}.json").write_text(json.dumps(plain))
    (VERIFY / "models" / "order.txt").write_text(json.dumps(keys))
    recorded().round(4).to_csv(VERIFY / "paper_surveys.csv", index=False)
    log(f"   {len(keys)} models and {len(recorded())} surveys written to verify/")


def recorded() -> pd.DataFrame:
    """The scores behind Figure 4: every survey with four groups and with the number BIC chose, and the rule's choice where it was run."""
    displays, planned = importlib.import_module("make_main_displays"), importlib.import_module("make_planned_tables")
    d, tests = planned.load(), list(TESTS)
    index = ["model", "survey"]
    four = d["scores"].loc["partly"][tests].add_prefix("four ").rename_axis(index)
    bic = d["chosen"].loc["partly"][tests].add_prefix("bic ").rename_axis(index)
    k = d["k"].set_index(["data", "replicate"]).k.rename("bic_k").rename_axis(index)
    first = pd.concat([four, k, bic], axis=1).reset_index()
    first = first[first.model.isin(displays.ROWS)]
    new = displays.added("models").rename(columns={"replicate": "survey", "data": "model"})[first.columns]
    real = {"model": "real", "survey": -1, "bic_k": 8} | {f"four {t}": s for t, s in zip(tests, d["real_four"], strict=True)}
    real |= {f"bic {t}": d["real"][t] for t in tests}
    return pd.concat([pd.DataFrame([real]), first, new]).sort_values(index)


def part_restore(folder) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for source in sorted((*(VERIFY / "models").glob("*.json"), *(VERIFY / "starts").glob("*.json"))):
        name, path = source.stem, folder / f"{source.stem}.pkl"
        if path.exists():
            log(f"   {name}: kept the file that is there")
            continue
        plain = json.loads(source.read_text())
        saved = {"partly": {c: from_plain(m) for c, m in enumerate(plain["cells"])}}
        if plain["all_children"]:
            saved["shared"] = {c: from_plain(m) for c, m in enumerate(plain["all_children"])}
        saved |= {k: plain[k] for k in ("pull", "setting") if plain[k] is not None}
        path.write_bytes(pickle.dumps(saved))
    log(f"   models ready in {folder}")


def one(job: tuple) -> dict:
    name, r, seed = job
    planned, more = importlib.import_module("40_planned_procedure"), importlib.import_module("45_more_surveys")
    table, flags = load_analysis(MAIN_YEARS)
    new, _ = load_analysis([2025])
    plain = json.loads((VERIFY / "models" / f"{name}.json").read_text())
    models = {c: from_plain(m) for c, m in enumerate(plain["cells"])}
    X, X_new = (planned.draw(models, planned.cells_of(t), len(flags), seed + base + 13 * r) for t, base in ((table, 41_000), (new, 47_000)))
    return {"model": name, "survey": r, **more.one_survey(X, X_new, table, r, seed)}


def part_rerun(folder, names: list[str], surveys: int, jobs: int, seed: int) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "rerun.csv"
    rows = pd.read_csv(path).to_dict("records") if path.exists() else []
    done = {(row["model"], int(row["survey"])) for row in rows}
    todo = [(m, r, seed) for r in range(surveys) for m in names if (m, r) not in done]
    log(f"   {len(todo)} surveys to run, {len(done)} on file")
    with ProcessPoolExecutor(jobs) as pool:
        for i, job in enumerate(as_completed([pool.submit(one, j) for j in todo]), 1):
            rows.append(job.result())
            pd.DataFrame(rows).to_csv(path, index=False)
            log(f"   {i} of {len(todo)}: {rows[-1]['model']} {rows[-1]['survey']}")
    found, paper = (t.set_index(["model", "survey"]) for t in (pd.DataFrame(rows), pd.read_csv(VERIFY / "paper_surveys.csv")))
    columns = [f"{tag} {t}" for tag in ("four", "bic") for t in TESTS]
    gap = (found[columns] - paper.loc[found.index, columns]).abs()
    many = int((gap > 1.01e-4).sum().sum())
    log(f"   {len(found)} surveys compared: largest difference {gap.max().max():.4f}; {many} of {gap.size} scores differ by more than 0.0001")
    passed = pd.DataFrame({tag: (found[[f"{tag} {t}" for t in TESTS]] >= 0.65).all(axis=1) for tag in ("four", "bic", "rule")})
    passed["rule, four chosen"] = passed.rule & (found.rule_k == 4)
    log(passed.groupby("model").agg(["sum", "size"]).to_string())


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--part", choices=("export", "restore", "rerun"), required=True)
    parser.add_argument("--models", nargs="+", default=None)
    parser.add_argument("--surveys", type=int, default=100)
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    folder = args.results / "cells"
    if args.part == "export":
        part_export(folder)
    elif args.part == "restore":
        part_restore(folder)
    else:
        part_rerun(folder, args.models or json.loads((VERIFY / "models" / "order.txt").read_text()), args.surveys, args.jobs, args.seed)


if __name__ == "__main__":
    main()

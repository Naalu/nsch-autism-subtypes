"""Check the main result of the paper on your own computer.

The paper says: four groups of autistic children replicate in the real survey, but four groups replicate
about as well in many simulated surveys in which there are no subtypes. This file repeats that test. It
uses none of the project's own code, so that a mistake there would show up here as a difference. You can
read it from top to bottom in about ten minutes.

    python verify/check.py                       the real children and 5 surveys from each of 12 models
    python verify/check.py --surveys 100         all 100 surveys from each model, as in the paper
    python verify/check.py --new-seeds           different random surveys from the same models
    python verify/check.py --planned             also the planned analysis, where BIC chooses the number of groups

It needs Python 3.11 or later with numpy, pandas and pyarrow, and no download: the children (public,
de-identified survey answers) are in data/processed/analysis.parquet and the fourteen fitted models in
verify/models/. Results go to verify/output/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")  # one thread for each process: the surveys run side by side

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
TESTS = ["Years", "2025", "Ages 6 to 11", "Ages 12 to 17"]
PASS = 0.65  # a survey passes if all four agreement scores reach this


# ---------------------------------------------------------------------------- 1. The children


def load_children() -> tuple[np.ndarray, pd.DataFrame]:
    """The 0/1 answers on 18 diagnoses, and the age and survey year, of every autistic child without a blank."""
    diagnoses = json.loads((HERE / "models" / "three_scales.json").read_text())["diagnoses"]
    table = pd.read_parquet(HERE.parent / "data" / "processed" / "analysis.parquet")
    table = table.dropna(subset=diagnoses)
    table = pd.concat([table[table.year < 2025], table[table.year == 2025]], ignore_index=True)
    return table[diagnoses].to_numpy(dtype=np.uint8), table[["age", "year"]].astype(int)


# ---------------------------------------------------------------------------- 2. Simulated surveys


def linked_answers(main: np.ndarray, links: np.ndarray, u: np.ndarray) -> np.ndarray:
    """Answers on m diagnoses that go together. Every pattern of the m answers has a weight: the sum of the
    diagnoses' own terms and of a term for every pair that is present. ``u`` picks a pattern for each child."""
    m = main.shape[1]
    patterns = (np.arange(2**m)[:, None] >> np.arange(m)) & 1
    first, second = np.triu_indices(m, 1)
    score = main @ patterns.T + links @ (patterns[:, first] * patterns[:, second]).T
    weight = np.exp(score - score.max(axis=1, keepdims=True)).cumsum(axis=1)
    chosen = (u[:, None] * weight[:, -1:] > weight).sum(axis=1)
    return patterns[np.minimum(chosen, 2**m - 1)]


def simulate(model: dict, n: int, seed: int) -> np.ndarray:
    """Answers of ``n`` made-up children. The random numbers are used in the same order as in the paper's code."""
    rng = np.random.default_rng(seed)
    if model["kind"] == "subtypes":
        shares = np.array(model["shares"])
        subtype = rng.choice(len(shares), size=n, p=shares / shares.sum())  # every child belongs to one subtype
        logit = np.array(model["logits"])[subtype]
    else:
        place = rng.standard_normal((n, len(model["mean"])))  # every child has a place on each dimension
        if model["bump_shares"]:  # an uneven spread: many small bumps
            shares = np.array(model["bump_shares"])
            place += np.array(model["bump_centers"])[rng.choice(len(shares), size=n, p=shares / shares.sum())]
        place = place * model["spread"] + model["mean"]
        logit = place @ np.array(model["slopes"]).T + model["intercepts"]
    answers = (rng.random(logit.shape) < 1 / (1 + np.exp(-logit))).astype(np.uint8)
    if model["linked"]:
        answers[:, model["linked"]] = linked_answers(logit[:, model["linked"]], np.array(model["links"]), rng.random(n))
    return answers


def draw_survey(cells: list[dict], who: pd.DataFrame, survey: int) -> np.ndarray:
    """One simulated survey with the ages and years of the real one. Each model has a version for younger and older
    children, before and from 2022. Children of 2025 are drawn apart from the others."""
    cell = ((who.age >= 12).astype(int) + 2 * (who.year >= 2022)).to_numpy()
    out = np.zeros((len(who), 18), dtype=np.uint8)
    for new, start in ((False, 41_000), (True, 47_000)):
        for c, model in enumerate(cells):
            rows = np.flatnonzero((cell == c) & ((who.year == 2025).to_numpy() == new))
            if len(rows):
                out[rows] = simulate(model, len(rows), start + 13 * survey + 7919 * c)
    return out


# ---------------------------------------------------------------------------- 3. Sorting children into groups


def sort_children(X: np.ndarray, k: int, rng: np.random.Generator, starts: int = 40, keep: int = 6):
    """Latent class analysis with ``k`` groups by the EM algorithm: many short runs, then the best few to the end.

    Returns the group shares, the rate of every diagnosis in every group, and the log-likelihood."""
    rows, counts = np.unique(X, axis=0, return_counts=True)
    rows, n = rows.astype(float), counts.sum()

    def improve(shares, rates, steps, tolerance):
        last = -np.inf
        for _ in range(steps):
            joint = np.log(shares) + rows @ np.log(rates).T + (1 - rows) @ np.log(1 - rates).T
            top = joint.max(axis=1, keepdims=True)
            belongs = np.exp(joint - top)  # how well each child fits each group ...
            total = belongs.sum(axis=1, keepdims=True)
            loglik = float(counts @ (top + np.log(total)).ravel())
            belongs *= counts[:, None] / total  # ... as shares that add up to one, times the number of such children
            size = belongs.sum(axis=0) + 1e-10
            shares, rates = size / size.sum(), np.clip((belongs.T @ rows) / size[:, None], 1e-6, 1 - 1e-6)
            if loglik - last < tolerance:
                break
            last = loglik
        return loglik, shares, rates

    overall = np.clip(counts @ rows / n, 0.01, 0.99)
    begin = [(np.full(k, 1 / k), np.clip(overall * rng.uniform(0.3, 2.0, size=(k, rows.shape[1])), 0.01, 0.95)) for _ in range(starts)]
    short = sorted((improve(*b, 40, 0) for b in begin), key=lambda f: -f[0])[:keep]
    loglik, shares, rates = max((improve(s, r, 20_000, 1e-6) for _, s, r in short), key=lambda f: f[0])
    return shares, rates, loglik


def group_of(X: np.ndarray, fit) -> np.ndarray:
    """The most likely group of every child."""
    shares, rates, _ = fit
    return (np.log(shares) + X @ np.log(rates).T + (1.0 - X) @ np.log(1 - rates).T).argmax(axis=1)


def agreement(a: np.ndarray, b: np.ndarray) -> float:
    """Adjusted Rand index of two ways to sort the same children: 0 is chance, 1 is perfect."""

    def pairs(x):
        return (x * (x - 1.0) / 2).sum()

    table = np.zeros((a.max() + 1, b.max() + 1))
    np.add.at(table, (a, b), 1)
    both, one, other, every = pairs(table), pairs(table.sum(axis=1)), pairs(table.sum(axis=0)), len(a) * (len(a) - 1) / 2
    expected = one * other / every
    return 1.0 if one + other == 2 * expected else float((both - expected) / ((one + other) / 2 - expected))


# ---------------------------------------------------------------------------- 4. The four replication tests


def four_tests(X: np.ndarray, who: pd.DataFrame, k: int, seed: int) -> dict[str, float]:
    """Find groups in some children, use them to sort others, sort those afresh, and compare the two."""
    rng = np.random.default_rng([seed + 1, k])
    old = (who.year < 2025).to_numpy()
    late = (who.year.between(2022, 2024)).to_numpy()
    everyone = sort_children(X[old], k, rng)
    out = {}
    for test, found_in, tried_on in (
        ("Years", sort_children(X[old & ~late], k, rng), late),
        ("2025", everyone, ~old),
        ("Ages 6 to 11", everyone, old & (who.age <= 11).to_numpy()),
        ("Ages 12 to 17", everyone, old & (who.age >= 12).to_numpy()),
    ):
        afresh = sort_children(X[tried_on], k, rng)
        out[test] = agreement(group_of(X[tried_on], found_in), group_of(X[tried_on], afresh))
    return out


def number_by_bic(X: np.ndarray, who: pd.DataFrame, seed: int) -> int:
    """The number of groups, from 1 to 12, with the lowest Bayesian information criterion."""
    old, rng = X[(who.year < 2025).to_numpy()], np.random.default_rng([seed + 1, 99])
    bic = [(k * 18 + k - 1) * np.log(len(old)) - 2 * sort_children(old, k, rng)[2] for k in range(1, 13)]
    return int(np.argmin(bic)) + 1


def analyze(job: tuple) -> dict:
    name, survey, seed_shift, planned = job
    X, who = load_children()
    if name != "real":
        X = draw_survey(json.loads((HERE / "models" / f"{name}.json").read_text())["cells"], who, survey + seed_shift)
    row = {"model": name, "survey": survey} | {f"four {t}": s for t, s in four_tests(X, who, 4, survey).items()}
    if planned:
        row["bic_k"] = number_by_bic(X, who, survey)
        row |= {f"bic {t}": s for t, s in four_tests(X, who, row["bic_k"], survey).items()}
    return row


# ---------------------------------------------------------------------------- 5. Compare with the paper


def interval(passed: int, n: int) -> tuple[float, float]:
    """95% Wilson interval for a share, in percent."""
    p, z = passed / n, 1.96
    middle, half = p + z * z / (2 * n), z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, 100 * (middle - half) / (1 + z * z / n)), 100 * (middle + half) / (1 + z * z / n)


def report(found: pd.DataFrame, analysis: str, new_seeds: bool) -> list[str]:
    columns = [f"{analysis} {t}" for t in TESTS]
    paper = pd.read_csv(HERE / "paper_surveys.csv").set_index(["model", "survey"])[columns]
    title = "Always four groups" if analysis == "four" else "Planned analysis (BIC chooses the number of groups)"
    lines = [
        "",
        title,
        f"{'model':38s}{'passed here':>14s}{'same, paper' if not new_seeds else 'paper, of 100':>16s}{'typical difference':>21s}"
        f"{'largest':>9s}{'over 0.01':>11s}{'verdicts that differ':>22s}",
    ]
    names = {p.stem: json.loads(p.read_text())["name"] for p in (HERE / "models").glob("*.json")}
    order = ["real", *json.loads((HERE / "models" / "order.txt").read_text())]
    for name in [m for m in order if m in set(found.model)]:
        own = found[found.model == name].set_index(["model", "survey"])[columns]
        ok = (own >= PASS).all(axis=1)
        if new_seeds and name != "real":
            ours = (paper.loc[[name]] >= PASS).all(axis=1)
            low, high = interval(int(ok.sum()), len(ok))
            lines.append(f"{names[name]:38s}{f'{ok.sum()} of {len(ok)}':>14s}{f'{ours.sum()}':>16s}      95% interval here {low:.0f}% to {high:.0f}%")
            continue
        same = paper.loc[own.index]
        theirs, difference = (same >= PASS).all(axis=1), (own - same).abs().to_numpy()
        cells = f"{f'{ok.sum()} of {len(ok)}':>14s}{f'{theirs.sum()} of {len(ok)}':>16s}{np.median(difference):>21.3f}"
        cells += f"{difference.max():>9.3f}{(difference > 0.01).sum():>11d}"
        lines.append(f"{names.get(name, 'Real children'):38s}{cells}{(ok != theirs).sum():>22d}")
    real = found[found.model == "real"]
    if len(real):
        lines += ["", "Scores of the real children (Table 3): " + ", ".join(f"{t} {real[f'{analysis} {t}'].iloc[0]:.2f}" for t in TESTS)]
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description="Repeat the main simulation of the paper with separate code.")
    parser.add_argument("--surveys", type=int, default=5, help="simulated surveys from each model (the paper: 100)")
    parser.add_argument("--models", nargs="+", help="only these models (file names in verify/models without .json)")
    parser.add_argument("--new-seeds", action="store_true", help="draw other random surveys than the paper did")
    parser.add_argument("--planned", action="store_true", help="also let BIC choose the number of groups (about eight times slower)")
    parser.add_argument("--jobs", type=int, default=os.cpu_count(), help="surveys to run at once (default: all processor cores)")
    args = parser.parse_args()
    models = args.models or json.loads((HERE / "models" / "order.txt").read_text())
    jobs = [("real", -1, 0, args.planned)] + [(m, s, 1_000_000 * args.new_seeds, args.planned) for s in range(args.surveys) for m in models]
    folder = HERE / "output"
    folder.mkdir(exist_ok=True)
    sources = [Path(__file__), *sorted((HERE / "models").glob("*.json"))]
    version = hashlib.sha256(b"".join(p.read_bytes() for p in sources)).hexdigest()[:8]  # changed code or models start afresh
    path = folder / f"surveys{'_new' if args.new_seeds else ''}{'_planned' if args.planned else ''}_{version}.csv"
    rows = pd.read_csv(path).to_dict("records") if path.exists() else []  # go on where an earlier run stopped
    done = {(r["model"], int(r["survey"])) for r in rows}
    todo = [j for j in jobs if (j[0], j[1]) not in done]
    print(f"{len(todo)} surveys to sort, {len(jobs) - len(todo)} already in {path.relative_to(HERE.parent)}")
    begun = time.time()
    with ProcessPoolExecutor(args.jobs) as pool:
        for i, row in enumerate(pool.map(analyze, todo), 1):
            rows.append(row)
            if i % 10 == 0 or i == len(todo):
                pd.DataFrame(rows).to_csv(path, index=False)
                spent = time.time() - begun
                print(f"  {i} of {len(todo)} done, about {spent / i * (len(todo) - i) / 60:.0f} minutes left", flush=True)
    wanted = {(j[0], j[1]) for j in jobs}
    found = pd.DataFrame([r for r in rows if (r["model"], int(r["survey"])) in wanted])
    lines = report(found, "four", args.new_seeds) + (report(found, "bic", args.new_seeds) if args.planned else [])
    print("\n".join(lines))
    (folder / "report.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()

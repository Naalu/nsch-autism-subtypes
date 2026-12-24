"""Step 35. Lew and Xian 2019: what do their checks do on surveys with and without classes?

Why this step exists
--------------------
Lew and Xian 2019 chose four adversity classes from a table of BIC values and
an elbow plot, with no other check on the classes. This step asks what those
numbers, and the replication test our paper uses, look like on simulated
surveys where the truth is known: surveys drawn from the four classes as
fitted, and surveys drawn from the best-fitting scale model, which has no
classes at all (step 3 of ``docs/reanalysis-plan.md``, entry of 2026-12-24
for this paper).

What happens here
-----------------
1. Fit the two generating models to the real 17,170 children: four classes
   (step 32's model) and the scale model with the lowest BIC in step 34.
2. Simulate ``--replicates`` surveys of 17,170 children from each. A child
   with no "yes" is redrawn, because the paper's sample holds only children
   with at least one adversity. Simulated children have every item answered.
3. On every simulated survey and on the real children:
   - BIC at 1 to 7 classes (the paper's table), 20 starts each;
   - split-half replication at four classes (pass mark 0.65);
   - on the first ``--gap-replicates`` surveys of each kind, BIC of four
     classes minus BIC of the scale model.
4. Summarize: where each real value falls against the two simulated ranges,
   judged by the rule fixed in the plan.

Survey r from a generator uses seed ``--seed + r``; reruns skip surveys
already done (one small file per survey under ``results/``).

Outputs::

    reports/tables/lew2019_calibration.csv          one row per survey and quantity
    reports/tables/lew2019_calibration_summary.csv  real value, simulated ranges, verdict
    results/lew2019_simulated_surveys.npz           pattern counts of every simulated survey (not in git)

Usage::

    uv run python scripts/35_lew2019_calibration.py                 # about an hour on two cores
    uv run python scripts/35_lew2019_calibration.py --replicates 4 --gap-replicates 2   # a quick look
"""

from __future__ import annotations

import argparse
import importlib
import json
from multiprocessing import Pool

import numpy as np
import pandas as pd

from _common import REPO, RESULTS_DIR, log
from nsch_subtypes.latent_trait import simulate_latent_trait
from nsch_subtypes.lca import simulate_classes
from nsch_subtypes.reanalysis import fit_lca_patterns, simulate_with_at_least_one_yes, split_half_ari
from nsch_subtypes.validate import ARI_PASS

step32 = importlib.import_module("32_reproduce_lew2019")
step34 = importlib.import_module("34_lew2019_scales")
TABLES = REPO / "reports" / "tables"
K = step34.PUBLISHED_K
K_RANGE = range(1, 8)
# The run's settings; ``main`` changes them for --sample all and passes them to the worker processes.
SETTINGS = {"k": K, "k_range": K_RANGE, "cut": True}
N_ITEMS = len(step32.ITEMS)
POWERS = 2 ** np.arange(N_ITEMS)

# Set in each worker by ``_start_worker``: the generating models and run settings.
STATE: dict = {}


def measure(X: np.ndarray, seed: int, n_starts: int, scale_dims: int | None, scale_starts: int) -> dict[str, float]:
    """Every quantity of this step on one survey (real or simulated)."""
    k_published, k_range = SETTINGS["k"], SETTINGS["k_range"]
    fits = {k: fit_lca_patterns(X, k, n_starts=n_starts, seed=seed) for k in k_range}
    bic = {k: fits[k].bic() for k in k_range}
    out = {f"bic {k} classes": bic[k] for k in k_range}
    out["lowest-BIC number of classes"] = float(min(bic, key=bic.get))
    out["BIC drop, 3 to 4 classes"] = bic[3] - bic[4]
    out["BIC drop, 4 to 5 classes"] = bic[4] - bic[5]
    out["split-half replication"] = split_half_ari(X, k_published, n_starts=n_starts, seed=seed)
    if scale_dims is not None:
        scale = step34.best_scale_fit(X, scale_dims, scale_starts)
        out["BIC, classes minus scales"] = bic[k_published] - scale.bic(len(X))
    return out


def _start_worker(state: dict) -> None:
    STATE.update(state)
    SETTINGS.update(state["settings"])


def _one_survey(task: tuple[str, int]) -> None:
    generator, r = task
    path = STATE["parts"] / f"{generator}_{r:03d}.json"
    if path.exists():
        return
    seed = STATE["seed"] + r
    if generator == "classes":

        def draw(n, s):
            return simulate_classes(STATE["class_sizes"], STATE["condition_rates"], n, seed=s)
    else:

        def draw(n, s):
            return simulate_latent_trait(STATE["scale_fit"], n, seed=s)

    if SETTINGS["cut"]:  # the paper's sample: only children with at least one adversity
        X = simulate_with_at_least_one_yes(draw, STATE["n"], seed=seed).astype(float)
    else:
        X = np.asarray(draw(STATE["n"], seed), dtype=float)
    with_gap = r < STATE["gap_replicates"]
    values = measure(X, seed, STATE["n_starts"], STATE["scale_dims"] if with_gap else None, STATE["scale_starts"])
    counts = np.bincount((X.astype(int) @ POWERS), minlength=2**N_ITEMS).tolist()
    path.write_text(json.dumps({"generator": generator, "replicate": r, "seed": seed, "values": values, "pattern_counts": counts}))


def verdict(real: float, classes: pd.Series, scales: pd.Series) -> str:
    """The plan's rule: inside one family's simulated range and outside the other's, or not distinguished."""
    in_classes = classes.min() <= real <= classes.max()
    in_scales = scales.min() <= real <= scales.max()
    if in_classes and not in_scales:
        return "as in surveys with classes"
    if in_scales and not in_classes:
        return "as in surveys from scales"
    return "not distinguished (inside both ranges)" if in_classes else "not distinguished (outside both ranges)"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--replicates", type=int, default=100)
    parser.add_argument("--gap-replicates", type=int, default=50)
    parser.add_argument("--n-starts", type=int, default=20)
    parser.add_argument("--scale-starts", type=int, default=3)
    parser.add_argument("--seed", type=int, default=3500)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument(
        "--sample", choices=["at-least-one", "all"], default="at-least-one", help="the paper's sample, or all children (added later; see the plan)"
    )
    args = parser.parse_args()
    tag = step34.suffix(args.sample)
    parts = RESULTS_DIR / f"lew2019_calibration_parts{tag}"
    if args.sample == "all":  # five groups (the paper's four plus no adversity), 1 to 8 fitted, no cut on simulated children
        SETTINGS.update(k=step34.PUBLISHED_K_ALL, k_range=range(1, 9), cut=False)
    k_published = SETTINGS["k"]

    X = step34.load_items(args.sample)
    n = len(X)
    comparison = pd.read_csv(TABLES / f"lew2019_fit_comparison{tag}.csv")
    scales = comparison[comparison["kind"] == "scales"]
    scale_dims = int(scales.loc[scales["bic"].idxmin(), "size"])
    log(f"{n:,} real children; generating scale model: {scale_dims} scale(s), the lowest BIC in step 34")

    class_fit = fit_lca_patterns(X, k_published, n_starts=100, seed=0)
    scale_fit = step34.best_scale_fit(X, scale_dims, args.scale_starts)
    real = measure(X, args.seed, args.n_starts, scale_dims, args.scale_starts)
    log("real children: " + ", ".join(f"{name} {value:,.3f}" for name, value in real.items() if not name.startswith("bic ")))

    parts.mkdir(parents=True, exist_ok=True)
    state = dict(
        seed=args.seed, n=n, n_starts=args.n_starts, scale_starts=args.scale_starts, scale_dims=scale_dims,
        gap_replicates=args.gap_replicates, class_sizes=class_fit.class_sizes, condition_rates=class_fit.condition_rates, scale_fit=scale_fit,
        settings=dict(SETTINGS), parts=parts,
    )  # fmt: skip
    # Surveys with the slower scale fit first, so an interrupted run has the gap results.
    tasks = sorted(((g, r) for g in ("classes", "scales") for r in range(args.replicates)), key=lambda t: (t[1] >= args.gap_replicates, t[1], t[0]))
    with Pool(args.workers, initializer=_start_worker, initargs=(state,)) as pool:
        for done, _ in enumerate(pool.imap_unordered(_one_survey, tasks), start=1):
            if done % 20 == 0:
                log(f"{done} of {len(tasks)} simulated surveys done")

    rows = [{"data": "real", "replicate": -1, "quantity": name, "value": value} for name, value in real.items()]
    survey_counts = {}
    for generator in ("classes", "scales"):
        for r in range(args.replicates):
            part = json.loads((parts / f"{generator}_{r:03d}.json").read_text())
            rows += [{"data": generator, "replicate": r, "quantity": name, "value": value} for name, value in part["values"].items()]
            survey_counts[f"{generator}_{r:03d}"] = np.array(part["pattern_counts"], dtype=np.int32)
    long = pd.DataFrame(rows)
    long.round({"value": 4}).to_csv(TABLES / f"lew2019_calibration{tag}.csv", index=False)
    np.savez_compressed(RESULTS_DIR / f"lew2019_simulated_surveys{tag}.npz", **survey_counts)

    summary = []
    for name in [q for q in real if not q.startswith("bic ")]:
        c = long[(long["data"] == "classes") & (long["quantity"] == name)]["value"]
        s = long[(long["data"] == "scales") & (long["quantity"] == name)]["value"]
        summary.append(
            {
                "quantity": name,
                "real children": real[name],
                "surveys with classes: low": c.min(),
                "surveys with classes: high": c.max(),
                "surveys from scales: low": s.min(),
                "surveys from scales: high": s.max(),
                "surveys": len(c),
                "real value falls": verdict(real[name], c, s),
            }
        )
    for generator in ("classes", "scales"):
        ari = long[(long["data"] == generator) & (long["quantity"] == "split-half replication")]["value"]
        best_k = long[(long["data"] == generator) & (long["quantity"] == "lowest-BIC number of classes")]["value"]
        passes, at_k = int((ari >= ARI_PASS).sum()), int((best_k == k_published).sum())
        at_top = int((best_k == max(SETTINGS["k_range"])).sum())
        log(
            f"surveys from {generator}: replication passes {passes} of {len(ari)}; "
            f"BIC lowest at the most classes fitted in {at_top}, at {k_published} in {at_k}"
        )
    table = pd.DataFrame(summary).round(3)
    table.to_csv(TABLES / f"lew2019_calibration_summary{tag}.csv", index=False)
    log(table.to_string(index=False))


if __name__ == "__main__":
    main()

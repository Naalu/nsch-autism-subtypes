"""Join the pieces of a simulation run that was split across a cluster.

Steps 15 and 18 take ``--replicate-start N``: a piece run with
``--replicates 5 --replicate-start 20`` makes simulated sets 20 to 24, the
same sets a single long run makes, and writes ``<stem>_from020.csv`` and
``.json``. This script finds every ``<stem>_from*.csv`` in a results folder,
checks that each simulated set appears exactly once and that no set is
missing between the first and the last, and writes ``<stem>.csv`` and
``<stem>.json`` in the form a single run writes them.

Step 15 and step 26 tables carry the real children's values as rows with
``data`` equal to ``real``; pieces may repeat them, so they are kept once.
Step 18 tables hold only simulated sets.

The pieces are left in place; delete them once the merged files are checked.

Usage::

    python scripts/merge_shards.py --results results_k4 --stem replication_calibration_mixture4_age-year
    python scripts/merge_shards.py --results results --all        # every stem that has pieces
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

PIECE = re.compile(r"^(?P<stem>.+)_from(?P<start>\d+)\.csv$")


def pieces(results: Path, stem: str) -> list[Path]:
    """The piece files for ``stem``, in order of their first set."""
    found = [p for p in results.glob(f"{stem}_from*.csv") if (m := PIECE.match(p.name)) and m["stem"] == stem]
    return sorted(found, key=lambda p: int(PIECE.match(p.name)["start"]))


def ranges(simulated: pd.DataFrame, by: list[str], value: str) -> dict:
    """Min, median and max of ``value`` for each group, nested by the ``by`` columns."""
    out: dict = {}
    for keys, group in simulated.groupby(by, sort=False):
        keys = keys if isinstance(keys, tuple) else (keys,)
        node = out
        for key in keys[:-1]:
            node = node.setdefault(key, {})
        node[keys[-1]] = {"min": float(group[value].min()), "median": float(group[value].median()), "max": float(group[value].max())}
    return out


def merge(results: Path, stem: str) -> None:
    parts = pieces(results, stem)
    if not parts:
        raise SystemExit(f"no pieces named {stem}_from*.csv in {results}")
    tables = [pd.read_csv(p) for p in parts]
    table = pd.concat(tables, ignore_index=True)
    if "data" not in table or "replicate" not in table:
        # Pieces of another kind (step 23's outcome_refit_draws, which step 23 joins itself) share the _from naming.
        print(f"{stem}: not a step 15, 18 or 26 table (no data and replicate columns); skipped")
        return
    is_real = table["data"] == "real"
    simulated = table[~is_real]

    # Every set once, and no gap between the first and the last.
    per_set = simulated.drop_duplicates(["data", "replicate"]) if "check" in table else simulated
    counts = per_set.groupby("data")["replicate"].agg(["min", "max", "count", "nunique"])
    for name, row in counts.iterrows():
        if row["count"] != row["nunique"]:
            raise SystemExit(f"{stem}: some sets of '{name}' appear in more than one piece")
        if row["nunique"] != row["max"] - row["min"] + 1:
            missing = sorted(set(range(row["min"], row["max"] + 1)) - set(per_set.loc[per_set["data"] == name, "replicate"]))
            raise SystemExit(f"{stem}: '{name}' is missing sets {missing[:20]}{' ...' if len(missing) > 20 else ''}")

    real = table[is_real].drop_duplicates(subset=[c for c in ("data", "check") if c in table])
    merged = pd.concat([simulated.sort_values(["data", "replicate"], kind="stable"), real], ignore_index=True)
    merged.to_csv(results / f"{stem}.csv", index=False)

    first_json = parts[0].with_suffix(".json")
    meta = json.loads(first_json.read_text()) if first_json.exists() else {}
    n_sets = int(counts["nunique"].max())
    if "check" in table:  # step 15 (agreement scores) or step 26 (BIC of each fitted model)
        meta["simulated_ranges"] = ranges(simulated, ["data", "check"], "ari" if "ari" in table else "bic")
        meta.setdefault("settings", {})["replicates"] = n_sets
        meta["settings"]["replicate_start"] = int(counts["min"].min())
        meta.pop("reading", None)
    else:  # step 18
        meta["summary"] = {name: [float(g.min()), float(g.median()), float(g.max())] for name, g in simulated.groupby("data")["improvement"]}
        meta["replicates"] = n_sets
        meta["replicate_start"] = int(counts["min"].min())
    meta["merged_from"] = [p.name for p in parts]
    (results / f"{stem}.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"{stem}: {len(parts)} pieces, {n_sets} sets per kind -> {stem}.csv")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--stem", action="append", default=[], help="the file name without _from<N>.csv; repeat for several")
    parser.add_argument("--all", action="store_true", help="merge every stem that has pieces in --results")
    args = parser.parse_args()
    stems = list(args.stem)
    if args.all:
        stems += sorted({PIECE.match(p.name)["stem"] for p in args.results.glob("*_from*.csv") if PIECE.match(p.name)})
    if not stems:
        parser.error("give --stem or --all")
    problems = []
    for stem in dict.fromkeys(stems):
        try:
            merge(args.results, stem)
        except SystemExit as stop:  # report every stem that cannot be merged, not just the first
            problems.append(str(stop))
    if problems:
        raise SystemExit("not merged:\n   " + "\n   ".join(problems))


if __name__ == "__main__":
    main()

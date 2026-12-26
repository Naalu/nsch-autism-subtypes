"""Step 42. Do the same groups appear in children without autism?

Part 6 of docs/planned-procedure-plan.md. Children aged 6 to 17 with current
ADHD or developmental delay and every flag answered, 2016 to 2024: those with
current autism, matched one to one with children never told they have autism on
age in years, sex, survey era and number of the 18 conditions. Four ordinary
groups are fitted to each side, and each side's model sorts the other side's
children. Needs the raw survey files (step 1 downloads them).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, RAW_DIR, kept_flags, load_analysis, log, make_parser
from nsch_subtypes import class_cells, linked_lca
from nsch_subtypes.config import load_config
from nsch_subtypes.data import AGE_MAX, AGE_MIN, NO, YES, encode_flag, read_year, to_flag_matrix
from nsch_subtypes.lca_fast import fit_lca_fast
from nsch_subtypes.validate import adjusted_rand_index

TABLES = RAW_DIR.parents[1] / "reports" / "tables"
MATCH = ["age", "sex", "era", "count"]


def children(raw, config, flags: list[str]) -> pd.DataFrame:
    """Every child aged 6 to 17 with ADHD or developmental delay, all flags answered, and a clear answer about autism."""
    key = config.keys
    conditions = [c for c in config.included if c.name in flags]
    needed = [key["age"], key["sex"], key["asd_ever"], key["asd_current"], *(v for c in conditions for v in (c.ever, c.currently) if v)]
    out = []
    for year in MAIN_YEARS:
        frame = read_year(year, raw, list(dict.fromkeys(needed)))
        frame = frame[frame[key["age"]].between(AGE_MIN, AGE_MAX)]
        table = pd.DataFrame({"year": year, "age": frame[key["age"]].astype(int), "sex": frame[key["sex"]].astype(int)})
        table["autism"] = np.where(frame[key["asd_current"]] == YES, 1.0, np.where(frame[key["asd_ever"]] == NO, 0.0, np.nan))
        for c in conditions:
            table[c.name] = encode_flag(frame, c)
        table = table.dropna()
        out.append(table[(table["adhd"] == 1) | (table["dev_delay"] == 1)])
    table = pd.concat(out, ignore_index=True)
    table["era"] = (table["year"] >= 2022).astype(int)
    table["count"] = table[flags].sum(axis=1).astype(int)
    return table


def match(table: pd.DataFrame, seed: int) -> pd.DataFrame:
    """One child without autism for each child with autism, at random within exact cells, without replacement."""
    rng = np.random.default_rng(seed)
    kept = []
    for _, group in table.groupby(MATCH):
        sides = [group.index[group["autism"] == a].to_numpy() for a in (1, 0)]
        n = min(map(len, sides))
        kept += [rng.permutation(side)[:n] for side in sides]
    return table.loc[np.sort(np.concatenate(kept))].reset_index(drop=True)


def cross(A: np.ndarray, B: np.ndarray, k: int, seed: int) -> dict[str, float]:
    """Fit K groups to A and to B; each model sorts the other's children, compared with their own sorting."""
    a, b = (fit_lca_fast(X, k, seed=seed) for X in (A, B))
    from_a = linked_lca.class_scores(B, class_cells.from_lca(a)).argmax(axis=1)
    from_b = linked_lca.class_scores(A, class_cells.from_lca(b)).argmax(axis=1)
    return {"first sorts second": adjusted_rand_index(from_a, b.labels), "second sorts first": adjusted_rand_index(from_b, a.labels)}


def main() -> None:
    parser = make_parser(__doc__.splitlines()[0], backend=False)
    parser.add_argument("--halves", type=int, default=20, help="random splits of the matched autistic children")
    args = parser.parse_args()
    flags = kept_flags()
    table = children(RAW_DIR, load_config(), flags)
    log(f"   eligible: {int((table.autism == 1).sum()):,} with autism, {int((table.autism == 0).sum()):,} without")
    pairs = match(table, args.seed)
    with_autism, without = (pairs.loc[pairs.autism == a, flags].to_numpy().astype(np.uint8) for a in (1, 0))
    log(f"   matched pairs: {len(with_autism):,}")
    rows = [{"comparison": "with against without autism", "replicate": 0, "n_each": len(with_autism), **cross(with_autism, without, 4, args.seed)}]
    rng = np.random.default_rng(args.seed + 1)
    for r in range(args.halves):
        order, half = rng.permutation(len(with_autism)), len(with_autism) // 2
        rows.append(
            {
                "comparison": "halves of the children with autism",
                "replicate": r,
                "n_each": half,
                **cross(with_autism[order[:half]], with_autism[order[half:]], 4, args.seed),
            }
        )
        order, half = rng.permutation(len(without)), len(without) // 2
        rows.append(
            {
                "comparison": "halves of the children without autism",
                "replicate": r,
                "n_each": half,
                **cross(without[order[:half]], without[order[half:]], 4, args.seed),
            }
        )
    # The paper's four groups, fitted to all autistic children, against the groups fitted to each side here.
    main_table, _ = load_analysis(MAIN_YEARS)
    paper = class_cells.from_lca(fit_lca_fast(to_flag_matrix(main_table, flags), 4, seed=args.seed))
    for side, X in (("with", with_autism), ("without", without)):
        agree = adjusted_rand_index(linked_lca.class_scores(X, paper).argmax(axis=1), fit_lca_fast(X, 4, seed=args.seed).labels)
        rows.append({"comparison": f"the paper's groups against the {side}-autism fit", "replicate": 0, "n_each": len(X), "first sorts second": agree})
    out = pd.DataFrame(rows).round(4)
    log(out.groupby("comparison")[["first sorts second", "second sorts first"]].describe().T.to_string())
    out.to_csv(TABLES / "without_autism.csv", index=False)
    profiles, chosen = [], []
    for side, X in (("with autism", with_autism), ("without autism", without)):
        fit = fit_lca_fast(X, 4, seed=args.seed)
        for k in np.argsort(-fit.class_sizes):
            profiles.append({"side": side, "share": fit.class_sizes[k], **dict(zip(flags, fit.condition_rates[k], strict=True))})
        bic = {k: fit_lca_fast(X, k, seed=args.seed).bic() for k in range(1, 13)}
        chosen.append({"side": side, "n": len(X), "chosen": min(bic, key=bic.get), **{f"bic{k}": v for k, v in bic.items()}})
        log(f"   {side}: BIC chooses {chosen[-1]['chosen']}; shares {np.round(np.sort(fit.class_sizes)[::-1], 2)}")
    pd.DataFrame(profiles).round(4).to_csv(TABLES / "without_autism_profiles.csv", index=False)
    pd.DataFrame(chosen).round(1).to_csv(TABLES / "without_autism_k.csv", index=False)


if __name__ == "__main__":
    main()

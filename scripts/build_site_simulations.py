"""Write ``simulations.json``: every simulated set's replication scores and lumpiness, for the site.

The story and the Evidence page compare the real children with sets of
simulated children. Steps 15 and 18 write one table per kind of simulation;
this script reads those tables from ``reports/tables`` (no model is fit here,
so it runs in a second) and writes them in one file the pages read:

``checks``
    The four replication checks in the order the site shows them.
``real``
    The real children's agreement on each check.
``kinds``
    For each kind of simulated set, a short description and, for each check,
    the agreement of every set in the order they were simulated (so a set can
    be followed across checks). Kinds whose table is missing are left out.
``main``
    The kind the story leads with: the most realistic simulation with no types
    that is present (four scales, answers depending on age and survey era),
    falling back to simpler ones.
``types_main``
    The kind of sets with types the story compares with: four types changing
    with age and survey era when present, else four types fitted to everyone.
``lumpy_types``
    Lumpiness on the two drawn scales for sets from four, six and eight types
    (step 18 ``--class-k``): the version whose types change with age and
    survey era when present, else types fitted to everyone.
``lumpy_matched``
    Whether ``lumpy_types`` is the age-and-era version.
``lumpy_scales``
    Lumpiness on the two drawn scales for sets with no types from four
    scales changing with age and survey era (step 18 ``--scales-k 4
    --depend-on age-year``), when present: the no-type comparison that
    matches the age-and-era type sets.
``lumpy_blurred``
    Lumpiness on the two drawn scales for sets drawn from a blurred copy of
    the real children's four-scale spread (step 18 ``--blurred-2d``), when
    present: scales with an uneven spread.
``lumpy_two_bells``
    Lumpiness on the two drawn scales for sets from four scales whose spread
    is a mix of two bells (step 18 ``--mixture-2d``), when present.
``spread_matched``
    Step 22's spread maps of one typical set for each matched kind.
``bunch``
    Who the smaller bell of the two-bell model holds (step 21
    ``--describe-bunch``): its share and its children's diagnosis rates.
``spread_fit``
    BIC of four scales with a spread of one, two and three bells (step 21).
``copy``
    Step 19's check of the no-types simulation against countable facts and
    its label measurements, when present.
``direct``
    Lumpiness measured on four scales directly (step 18 ``--direct 4``): the
    real value and every bell-shaped and blurred set with no groups.
``matched``
    Every kind fitted within age band and survey era, from
    ``nsch_subtypes.matched_kinds`` (the code the paper's tables use): the
    pass mark and stricter mark, the real children's scores, and for each
    kind its label, family, separation, pass counts with a 95% interval,
    passes on each test, surveys agreeing more closely than the real
    children, and bunching on two and four scales (every survey's score,
    range, and how many score at or above the real children). Counts are
    computed here from the full-precision tables; the pages show them as
    given and never recount from rounded scores. ``fitted_once`` holds the
    same for the kinds fitted once to all children (a sensitivity check).
    ``select_k`` holds the second round's whole-pipeline counts (K chosen by
    the stability rule inside each survey, then the four tests), and ``fit``
    the BIC gaps of four and eight groups over four scales, real and in the
    surveys of each generating model of step 26.
``prediction``, ``care_within``, ``sample``
    Step 23's intervals for the 2025 prediction results, and step 24's
    missed care by count within each group and who the children are, as
    rows of their tables (left out when a table is missing).

Usage::

    python scripts/build_site_simulations.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from _common import REPO, log, make_parser, save_json
from nsch_subtypes.matched_kinds import CHECKS as MATCHED_CHECKS
from nsch_subtypes.matched_kinds import (
    FITTED_ONCE,
    PASS_MARK,
    STRICT_MARK,
    Summary,
    fit_calibration,
    replication_scores,
    select_k,
    summarize,
)
from nsch_subtypes.site_data import assert_no_identifiers, rounded
from nsch_subtypes.validate import ARI_PASS

CHECKS = ("held-out years", "2025 forward test", "age 6-11 refit", "age 12-17 refit")

# (key, table, the table's name for the simulated sets, description). The first no-types kind present is the story's main one.
KINDS = (
    ("no_types_age_year", "replication_calibration_scales4_age-year.csv", "continuum", "No types: four scales, answers change with age and survey era"),
    ("no_types_four_scales", "replication_calibration_scales4.csv", "continuum", "No types: four scales"),
    ("no_types_two_scales", "replication_calibration.csv", "continuum", "No types: two scales"),
    ("four_types", "replication_calibration.csv", "4 classes", "Four types"),
    ("four_types_age_year", "replication_calibration_types4_age-year.csv", "4 types", "Four types, changing with age and survey era"),
    ("six_types_age_year", "replication_calibration_types6_age-year.csv", "6 types", "Six types, changing with age and survey era"),
    ("eight_types_age_year", "replication_calibration_types8_age-year.csv", "8 types", "Eight types, changing with age and survey era"),
    (
        "blurred_scales",
        "replication_calibration_blurred4.csv",
        "blurred spread",
        "No types: four scales, spread blurred from the real children's, fitted once to all the children",
    ),
    (
        "two_bells",
        "replication_calibration_mixture4.csv",
        "two-bell spread",
        "No types: four scales, spread a mix of two bells, fitted once to all the children",
    ),
)


def scores_by_check(table: pd.DataFrame, name: str) -> dict[str, list[float]]:
    """Every simulated set's agreement on each check, ordered by set."""
    rows = table[table["data"] == name].sort_values("replicate")
    return {check: rows.loc[rows["check"] == check, "ari"].tolist() for check in CHECKS}


DIGITS = 6  # enough that no survey's lowest score crosses the pass mark when rounded (at 4, one fitted-once survey did)


def kind_payload(s: Summary, tables: Path) -> dict:
    """One kind for the pages: counts as computed from the tables, and every survey's scores for the charts."""
    scores = replication_scores(tables, s.kind)
    by_check = {c: [round(float(v), DIGITS) for v in scores[c]] for c in MATCHED_CHECKS} if scores is not None else None
    if by_check is not None:
        # The pages draw from these rounded scores; a recount from them must give the same pass count.
        recount = sum(all(by_check[c][i] >= PASS_MARK for c in MATCHED_CHECKS) for i in range(len(scores)))
        if recount != s.passing:
            raise SystemExit(f"{s.kind.key}: rounding the scores changes the pass count ({recount} against {s.passing})")
    return {
        "scores": by_check,
        "key": s.kind.key,
        "label": s.kind.label,
        "family": s.kind.family,
        "separation": s.kind.separation,
        "note": s.kind.note,
        "surveys": s.surveys,
        "pass": s.passing,
        "pass_strict": s.passing_strict,
        "pass_interval": list(s.pass_interval),
        "each_test": s.each_test,
        "above_real": s.above_real,
        "bunching2": s.bunching2,
        "bunching4": s.bunching4,
    }


def matched_payload(tables: Path) -> dict:
    real, rows = summarize(tables)
    _, once = summarize(tables, FITTED_ONCE)
    return {
        "pass_mark": PASS_MARK,
        "strict_mark": STRICT_MARK,
        "real": real,
        "kinds": [kind_payload(s, tables) for s in rows],
        "fitted_once": [kind_payload(s, tables) for s in once],
        "select_k": [select_k_payload(s) for s in select_k(tables)],
        "fit": fit_payload(tables),
    }


def select_k_payload(s) -> dict:
    """The whole pipeline in one kind's surveys: K chosen by the stability rule, then the four tests."""
    return {
        "key": s.key,
        "surveys": s.surveys,
        "chose": {str(k): n for k, n in s.chose.items()},
        "chose_four": s.chose_four,
        "chose_four_and_pass": s.chose_four_and_pass,
        "rerun_pass": s.rerun_pass,
        "interval": list(s.interval),
    }


def fit_payload(tables: Path) -> dict | None:
    """BIC gaps (group model minus four scales; positive favors scales), real and in each generator's surveys.

    Each generator also carries every survey's gaps (``values``), for the story's strip chart."""
    real, by_generator = fit_calibration(tables)
    if not by_generator:
        return None
    for gen, summary in by_generator.items():
        wide = pd.read_csv(tables / f"fit_calibration_{gen}.csv").pivot_table(index=["data", "replicate"], columns="check", values="bic")
        for k, name in ((4, "four"), (8, "eight")):
            gaps = (wide[f"{k} groups"] - wide["four scales"]).loc[gen]
            summary[name]["values"] = [round(float(v), 1) for v in gaps.to_numpy()]
    return {"real": real, "generators": by_generator}


def main() -> None:
    parser = make_parser("Write simulations.json for the site from the simulation tables")
    parser.add_argument("--tables", type=Path, default=REPO / "reports" / "tables", help="the committed summary tables")
    parser.add_argument("--out", type=Path, default=REPO / "site" / "static" / "data", help="where simulations.json goes")
    args = parser.parse_args()

    base = pd.read_csv(args.tables / "replication_calibration.csv")
    real = base[base["data"] == "real"].set_index("check")["ari"]

    kinds = {}
    for key, file, name, description in KINDS:
        path = args.tables / file
        if not path.exists():
            log(f"   {file} not found; leaving out '{key}'")
            continue
        scores = scores_by_check(pd.read_csv(path), name)
        sets = len(scores[CHECKS[0]])
        passing = sum(all(scores[c][i] >= ARI_PASS for c in CHECKS) for i in range(sets))
        log(f"   {key}: {sets} sets, {passing} pass all four at {ARI_PASS}")
        kinds[key] = {"description": description, "sets": sets, "scores": scores}
    main_kind = next(key for key in kinds if key.startswith("no_types"))
    types_main = "four_types_age_year" if "four_types_age_year" in kinds else "four_types"

    lumpy_types, lumpy_matched = None, False
    for name, matched in (("lumpiness_types_age-year.csv", True), ("lumpiness_types.csv", False)):
        path = args.tables / name
        if path.exists():
            table = pd.read_csv(path)
            lumpy_types = {kind: group["improvement"].tolist() for kind, group in table.groupby("data")}
            lumpy_matched = matched
            break

    path = args.tables / "lumpiness_scales_age-year.csv"
    lumpy_scales = None
    if path.exists():
        table = pd.read_csv(path)
        lumpy_scales = table.loc[table["data"] == "4 scales", "improvement"].tolist()

    path = args.tables / "lumpiness_blurred4_2d.csv"
    lumpy_blurred = pd.read_csv(path)["improvement"].tolist() if path.exists() else None

    path = args.tables / "lumpiness_mixture2_2d.csv"
    lumpy_two_bells = pd.read_csv(path)["improvement"].tolist() if path.exists() else None

    path = args.tables / "spread_matched.json"
    spread_matched = json.loads(path.read_text()) if path.exists() else None

    path = args.tables / "mixture_spread.csv"
    spread_fit = None
    if path.exists():
        table = pd.read_csv(path)
        four = table[table["scales"] == 4].set_index("components")["bic"]
        spread_fit = {str(int(k)): float(v) for k, v in four.items()}

    path = args.tables / "mixture_bunch.json"
    bunch = json.loads(path.read_text()) if path.exists() else None

    path = args.tables / "null_checks_summary.json"
    copy = json.loads(path.read_text()) if path.exists() else None

    direct = None
    path = args.tables / "lumpiness_direct_scales4.csv"
    if path.exists():
        table = pd.read_csv(path)
        direct = {
            "scales": 4,
            "real": float(table.loc[table["data"] == "real", "improvement"].iloc[0]),
            **{kind: table.loc[table["data"] == kind, "improvement"].tolist() for kind in ("bell", "smooth")},
        }

    payload = rounded(
        {
            "pass_mark": ARI_PASS,
            "checks": list(CHECKS),
            "real": {check: float(real[check]) for check in CHECKS},
            "kinds": kinds,
            "main": main_kind,
            "types_main": types_main,
            "lumpy_types": lumpy_types,
            "lumpy_matched": lumpy_matched,
            "lumpy_scales": lumpy_scales,
            "lumpy_blurred": lumpy_blurred,
            "lumpy_two_bells": lumpy_two_bells,
            "spread_matched": spread_matched,
            "bunch": bunch,
            "spread_fit": spread_fit,
            "copy": copy,
            "direct": direct,
        }
    )
    payload["matched"] = rounded(matched_payload(args.tables), DIGITS)
    for key, name in (
        ("prediction", "outcome_heldout_2025_intervals.csv"),
        ("care_within", "forgone_care_by_group_count.csv"),
        ("sample", "sample_by_group.csv"),
    ):
        path = args.tables / name
        payload[key] = rounded(pd.read_csv(path).to_dict(orient="records")) if path.exists() else None
    assert_no_identifiers(payload)
    args.out.mkdir(parents=True, exist_ok=True)
    save_json(payload, args.out / "simulations.json")
    log(f"wrote simulations.json to {args.out}; the story leads with '{main_kind}'")


if __name__ == "__main__":
    main()

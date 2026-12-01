"""The matched simulated surveys, in one place: which tables hold each kind, and every number the site and paper report about them.

Steps 15 and 18 write one table per kind of simulated survey (replication
scores, and bunching on two and on four scales). The site builder, the paper
figures, the paper's generated tables and the test that checks
``docs/claims.md`` all read the kinds through :func:`summarize`, so a count
is computed once, from the full-precision tables, and cannot differ between
the site and the paper.

Every kind in ``MATCHED`` is fitted within age band and survey era. Kinds in
``FITTED_ONCE`` are the same models fitted once to all children, reported only
as a sensitivity check.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

CHECKS = ("held-out years", "2025 forward test", "age 6-11 refit", "age 12-17 refit")
PASS_MARK = 0.65
STRICT_MARK = 0.7095  # just above the real children's lowest score (0.709); chosen after seeing it, shown only as a description
REAL_BUNCHING_4 = "lumpiness_direct_scales4.csv"  # holds the real children's four-scale score
SEPARATIONS = (0.6, 0.7, 0.8, 0.85, 0.9, 0.925, 0.95)
TUNED = 0.9  # the separation chosen because its two-scale bunching matches the real children's


@dataclass(frozen=True)
class Kind:
    """One kind of simulated survey and where its numbers are."""

    key: str
    label: str  # the name used on the site and in the paper
    family: str  # "groups" or "scales"
    replication: str | None  # "file.csv" or "file.csv:data label" (the real children's rows are always left out)
    bunching2: str | None  # "file.csv:data label" or "file.csv" for every row
    bunching4: str | None
    separation: float | None = None
    note: str = ""


def _sep(s: float) -> Kind:
    tag = f"{s:g}"
    return Kind(
        key=f"sep_{tag.replace('.', '_')}",
        label=f"Four groups at {tag} of their separation",
        family="groups",
        replication=f"replication_calibration_types4_age-year_sep{tag}.csv",
        bunching2=f"lumpiness_types_age-year_sep{tag}.csv",
        bunching4=f"lumpiness_types_age-year_sep{tag}_measure4.csv",
        separation=s,
        note="tuned: chosen because its two-scale bunching matches" if s == TUNED else "",
    )


FOUR_AS_FITTED = Kind(
    "four_groups",
    "Four groups as fitted",
    "groups",
    "replication_calibration_types4_age-year.csv",
    "lumpiness_types_age-year.csv:4 types",
    "lumpiness_types_age-year_measure4.csv:4 types",
    separation=1.0,
)
MATCHED: tuple[Kind, ...] = (
    FOUR_AS_FITTED,
    *(_sep(s) for s in reversed(SEPARATIONS)),
    Kind(
        "eight_groups",
        "Eight groups",
        "groups",
        "replication_calibration_types8_age-year.csv",
        "lumpiness_types_age-year.csv:8 types",
        "lumpiness_types_age-year_measure4.csv:8 types",
    ),
    Kind(
        "six_groups",
        "Six groups",
        "groups",
        "replication_calibration_types6_age-year.csv",
        "lumpiness_types_age-year.csv:6 types",
        "lumpiness_types_age-year_measure4.csv:6 types",
    ),
    Kind("three_scales", "No groups: three scales", "scales", "replication_calibration_scales3_age-year.csv", "lumpiness_scales_age-year.csv:3 scales", None),
    Kind(
        "two_bells",
        "No groups: two bells",
        "scales",
        "replication_calibration_mixture4_age-year.csv",
        "lumpiness_mixture2_2d_age-year.csv",
        "lumpiness_mixture2_2d_age-year_measure4.csv",
    ),
    Kind(
        "smooth_bell",
        "No groups: smooth bell",
        "scales",
        "replication_calibration_scales4_age-year.csv",
        "lumpiness_scales_age-year.csv:4 scales",
        "lumpiness_scales_age-year_measure4.csv:4 scales",
    ),
    Kind(
        "blurred_copy",
        "No groups: blurred copy",
        "scales",
        "replication_calibration_blurred4_age-year.csv",
        "lumpiness_blurred4_2d_age-year.csv",
        "lumpiness_blurred4_2d_age-year_measure4.csv",
        note="inherits the real children's own estimated spread",
    ),
)
FITTED_ONCE: tuple[Kind, ...] = (
    Kind("four_groups_once", "Four groups, fitted once", "groups", "replication_calibration.csv:4 classes", "lumpiness_types.csv:4 types", None),
    Kind("four_scales_once", "No groups: smooth bell, fitted once", "scales", "replication_calibration_scales4.csv:continuum", None, f"{REAL_BUNCHING_4}:bell"),
    Kind("two_bells_once", "No groups: two bells, fitted once", "scales", "replication_calibration_mixture4.csv", "lumpiness_mixture2_2d.csv", None),
    Kind(
        "blurred_copy_once",
        "No groups: blurred copy, fitted once",
        "scales",
        "replication_calibration_blurred4.csv",
        "lumpiness_blurred4_2d.csv",
        f"{REAL_BUNCHING_4}:smooth",
    ),
)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson interval for k successes in n, as proportions."""
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (centre - half, centre + half)


def _read_rows(tables: Path, spec: str | None) -> pd.DataFrame | None:
    if spec is None:
        return None
    name, _, label = spec.partition(":")
    path = tables / name
    if not path.exists():
        return None
    table = pd.read_csv(path)
    table = table[table["data"] != "real"]
    if name == REAL_BUNCHING_4 and not label:
        return None
    return table[table["data"] == label] if label else table


def replication_scores(tables: Path, kind: Kind) -> pd.DataFrame | None:
    """Each simulated survey's score (rows) on each test (columns)."""
    rows = _read_rows(tables, kind.replication)
    if rows is None:
        return None
    rows = rows[rows["check"].isin(CHECKS)]
    if "data" in rows and rows["data"].nunique() > 1:
        raise ValueError(f"{kind.replication} holds more than one kind of simulated survey; name one")
    return rows.pivot_table(index="replicate", columns="check", values="ari")[list(CHECKS)]


def bunching(tables: Path, spec: str | None) -> np.ndarray | None:
    rows = _read_rows(tables, spec)
    return None if rows is None or rows.empty else rows["improvement"].to_numpy()


def real_scores(tables: Path) -> dict:
    """The real children's replication scores and bunching scores on two and four scales."""
    base = pd.read_csv(tables / "replication_calibration_types4_age-year.csv")
    real = base[base["data"] == "real"].set_index("check")["ari"]
    density = pd.read_csv(tables / "latent_density.csv")
    four = pd.read_csv(tables / REAL_BUNCHING_4)
    return {
        "replication": {c: float(real[c]) for c in CHECKS},
        "bunching2": float(density.loc[density["data"] == "real", "improvement"].iloc[0]),
        "bunching4": float(four.loc[four["data"] == "real", "improvement"].iloc[0]),
    }


@dataclass
class Summary:
    """Every number reported about one kind."""

    kind: Kind
    surveys: int = 0
    passing: int = 0
    passing_strict: int = 0
    pass_interval: tuple[float, float] = (np.nan, np.nan)
    each_test: dict = field(default_factory=dict)  # surveys passing each test alone at the pass mark
    above_real: dict = field(default_factory=dict)  # surveys agreeing more closely than the real children, each test
    test_range: dict = field(default_factory=dict)
    bunching2: dict | None = None  # {n, low, median, high, at_or_above}
    bunching4: dict | None = None


def _bunching_summary(values: np.ndarray | None, real: float) -> dict | None:
    if values is None:
        return None
    return {
        "n": len(values),
        "low": float(values.min()),
        "median": float(np.median(values)),
        "high": float(values.max()),
        "at_or_above": int((values >= real).sum()),
        "values": values.tolist(),
    }


def summarize(tables: Path, kinds: tuple[Kind, ...] = MATCHED) -> tuple[dict, list[Summary]]:
    """The real children's scores and one :class:`Summary` per kind whose tables are present."""
    tables = Path(tables)
    real = real_scores(tables)
    out = []
    for kind in kinds:
        s = Summary(kind)
        scores = replication_scores(tables, kind)
        if scores is not None:
            lowest = scores.min(axis=1)
            s.surveys = len(scores)
            s.passing = int((lowest >= PASS_MARK).sum())
            s.passing_strict = int((lowest >= STRICT_MARK).sum())
            s.pass_interval = wilson(s.passing, s.surveys)
            s.each_test = {c: int((scores[c] >= PASS_MARK).sum()) for c in CHECKS}
            s.above_real = {c: int((scores[c] > real["replication"][c]).sum()) for c in CHECKS}
            s.test_range = {c: (float(scores[c].min()), float(scores[c].max())) for c in CHECKS}
        s.bunching2 = _bunching_summary(bunching(tables, kind.bunching2), real["bunching2"])
        s.bunching4 = _bunching_summary(bunching(tables, kind.bunching4), real["bunching4"])
        if scores is not None or s.bunching2 is not None or s.bunching4 is not None:
            out.append(s)
    return real, out


MATCH_SHARE = 0.1  # a kind matches when at least this share of its surveys falls on each side of the real children


def verdict(at_or_above: int, n: int) -> str:
    """The one match rule used on the site and in the paper.

    A kind matches on a measure when at least one survey in ten scores at or above the real
    children and at least one in ten scores below them. Otherwise its surveys are too bunched
    (nearly all above) or too smooth (nearly all below). The rule was set after the first
    results, and every table shows the counts it is applied to.
    """
    if at_or_above < MATCH_SHARE * n:
        return "too smooth"
    if n - at_or_above < MATCH_SHARE * n:
        return "too bunched"
    return "matches"


def position(at_or_above: int, n: int) -> str:
    """Where the real children sit in a kind's bunching range, in words, on the same rule as `verdict`."""
    if at_or_above == n:
        return "below every survey"
    if at_or_above == 0:
        return "above every survey"
    found = verdict(at_or_above, n)
    if found == "too bunched":
        return "near the low end"
    if found == "too smooth":
        return "near the high end"
    return "inside the range"

"""docs/claims.md against the simulation tables.

The site and the paper are written from docs/claims.md, so its tables of
simulated surveys must agree with ``reports/tables``. Every count here is
recomputed by ``nsch_subtypes.matched_kinds``, the same code the site builder
and the paper's generated tables use.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from nsch_subtypes.matched_kinds import MATCHED, summarize

REPO = Path(__file__).resolve().parents[1]
TABLES = REPO / "reports" / "tables"
CLAIMS = REPO / "docs" / "claims.md"

pytestmark = pytest.mark.skipif(not (TABLES / "replication_calibration_types4_age-year.csv").exists(), reason="simulation tables not present")


def kind_for(label: str):
    """The matched kind a claims-table row names, or None for rows that combine several."""
    label = label.strip()
    sep = re.search(r"at (0\.\d+)", label)
    if sep and "," not in label:
        return next(k for k in MATCHED if k.separation == float(sep.group(1)))
    for kind in MATCHED:
        if kind.label == label:
            return kind
    return None


def table_rows(section: str, header_start: str) -> list[list[str]]:
    """The body rows of the first table in ``section`` whose header starts with ``header_start``."""
    text = CLAIMS.read_text()
    body = text[text.index(section) :]
    start = body.index(header_start)
    rows = []
    for line in body[start:].splitlines()[2:]:
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return rows


def numbers(cell: str) -> list[int]:
    return [int(n) for n in re.findall(r"\d+", cell)]


@pytest.fixture(scope="module")
def summaries():
    _, rows = summarize(TABLES)
    return {s.kind.key: s for s in rows}


def test_replication_table_matches(summaries):
    checked = 0
    for row in table_rows("## Step 2", "| Kind | Pass at 0.65"):
        kind = kind_for(row[0])
        if kind is None:
            continue
        s = summaries[kind.key]
        assert int(row[1]) == s.passing, row[0]
        assert int(row[2]) == s.passing_strict, row[0]
        assert numbers(row[3]) == list(s.each_test.values()), row[0]
        assert numbers(row[4]) == list(s.above_real.values()), row[0]
        checked += 1
    assert checked >= 12


def test_bunching_table_matches(summaries):
    checked = 0
    for row in table_rows("## Step 3", "| Kind | Two scales"):
        kind = kind_for(row[0])
        if kind is None:
            continue
        s = summaries[kind.key]
        for (range_cell, count_cell), b in (((row[1], row[2]), s.bunching2), ((row[3], row[4]), s.bunching4)):
            if b is None:
                assert "not run" in range_cell, row[0]
                continue
            assert numbers(range_cell) == [round(b["low"]), round(b["high"])], row[0]
            assert numbers(count_cell) == [b["at_or_above"], b["n"]], row[0]
        checked += 1
    assert checked >= 10


# The verdicts the story, Evidence and claims state in words, under the one match rule.
STATED_VERDICTS = {
    "four_groups": ("too bunched", "too bunched"),
    "sep_0_9": ("matches", "matches"),
    "eight_groups": ("matches", "too bunched"),
    "six_groups": ("too smooth", "matches"),
    "blurred_copy": ("too bunched", "matches"),
    "two_bells": ("too smooth", "too smooth"),
    "smooth_bell": ("too smooth", "too smooth"),
}


def test_stated_verdicts_follow_the_rule(summaries):
    from nsch_subtypes.matched_kinds import verdict

    for key, (two, four) in STATED_VERDICTS.items():
        s = summaries[key]
        assert verdict(s.bunching2["at_or_above"], s.bunching2["n"]) == two, key
        assert verdict(s.bunching4["at_or_above"], s.bunching4["n"]) == four, key

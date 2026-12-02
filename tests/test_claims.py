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


def _table_after(heading: str) -> list[list[str]]:
    """Rows of the first Markdown table whose header line starts with ``heading``."""
    lines = CLAIMS.read_text().splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(heading))
    rows = []
    for line in lines[start + 2 :]:
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return rows


def test_second_round_select_k_table():
    from nsch_subtypes.matched_kinds import select_k

    found = {s.key: s for s in select_k(TABLES)}
    order = ["four_groups", "sep_0_9", "two_bells", "smooth_bell", "three_scales", "blurred_copy"]
    rows = _table_after("| Kind | Stability rule chose")
    assert len(rows) == len(order)
    for key, row in zip(order, rows, strict=True):
        s = found[key]
        assert row[1] == ", ".join(f"{k} ({n})" for k, n in s.chose.items()), key
        assert int(row[2]) == s.chose_four_and_pass, key
        assert int(row[3]) == s.rerun_pass, key


def test_second_round_fit_table():
    from nsch_subtypes.matched_kinds import fit_calibration

    real, found = fit_calibration(TABLES)
    rows = _table_after("| Surveys from | Four groups minus four scales")
    for key, row in zip(["groups", "tuned", "eight", "bell", "twobells"], rows, strict=False):
        low, high = round(found[key]["four"]["low"]), round(found[key]["four"]["high"])
        assert row[1].startswith(f"{low:+,d} to {high:+,d}".replace("-", "−")), key
    assert rows[-1][1] == f"{round(real['four']):+,d}"

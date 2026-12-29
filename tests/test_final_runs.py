"""The final runs must never reuse a random number, and must not start by accident before the freeze."""

from __future__ import annotations

import importlib
import subprocess
import sys

import numpy as np
import pytest

from nsch_subtypes.config import REPO_ROOT

pytest.importorskip("matplotlib")
sys.path.insert(0, str(REPO_ROOT / "scripts"))
final = importlib.import_module("61_final_runs")


def test_every_survey_has_seeds_of_its_own():
    seeds = [final.seed_for("refits", m, b, r) for m, n in final.RESAMPLES.items() for b in range(n) for r in range(final.PER_REFIT)]
    seeds += [final.seed_for("refits", m, 10_000 + b) for m, n in final.RESAMPLES.items() for b in range(n)]
    seeds += [final.seed_for("adhd", m, r) for m in final.ORDER for r in range(1000)]
    seeds += [final.seed_for("sizes", m, size, r) for m in final.SIZE_MODELS for size in final.SIZES for r in range(300)]
    for m in final.TRUTHS:
        seeds += [final.seed_for("reference", m, f, r) for f in range(4) for r in range(1000)] + [final.seed_for("reference", m, 10**6)]
        seeds += [final.seed_for("advice", m, s) for s in range(100)]
        seeds += [final.seed_for("advice", m, 1000 + 10 * s + f, r) for s in range(100) for f in range(4) for r in range(100)]
    gaps = np.diff(np.sort(np.array(seeds, dtype=np.int64)))
    assert gaps.min() > 90_000 + 3  # what one survey uses, severity included
    assert min(seeds) > 10**9  # above every earlier step


def test_the_two_series_do_not_overlap(monkeypatch):
    before = final.seed_for("advice", "hybrid", 1_999_999, 1_999)
    monkeypatch.setattr(final, "SERIES", final.SERIES + 1)
    assert final.seed_for("refits", "three_scales", 0) > before + 64_000


def test_the_cluster_script_waits_for_the_freeze():
    text = (REPO_ROOT / "hpc" / "submit_final.sh").read_text()
    assert 'grep -q "^SERIES = 2"' in text
    assert subprocess.run(["bash", "-n", str(REPO_ROOT / "hpc" / "submit_final.sh")]).returncode == 0

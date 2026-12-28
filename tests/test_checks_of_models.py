"""The rules behind the figure of checks: which models a comparison with the real survey rules out."""

import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("matplotlib")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from make_main_displays import distances, tail  # noqa: E402


def test_one_sided_check_uses_five_percent():
    values = np.arange(100.0)
    assert tail(values, 95.0, True) == (5, 100, False)
    assert tail(values, 96.0, True) == (4, 100, True)


def test_two_sided_check_counts_the_nearer_side():
    values = np.arange(50.0)
    assert tail(values, 0.0, False) == (1, 50, True)
    assert tail(values, 48.0, False) == (2, 50, False)
    assert tail(values, 100.0, False) == (0, 50, True)


def test_distance_is_measured_from_the_average_of_the_surveys():
    rng = np.random.default_rng(0)
    scores = rng.normal([0.7, 0.8], [0.05, 0.1], size=(400, 2))
    own, real = distances(scores, scores.mean(axis=0))
    assert real == pytest.approx(0, abs=1e-9)
    assert np.mean(own**2) == pytest.approx(2, rel=0.02)  # two dimensions

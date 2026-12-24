"""Tests for the functions inside the reanalysis scripts (steps 30 to 36), on small made-up inputs."""

from __future__ import annotations

import importlib
import math

import numpy as np
import pandas as pd
import pytest

step30 = importlib.import_module("30_reproduce_he2026")
step31 = importlib.import_module("31_diagnose_he2026")
step32 = importlib.import_module("32_reproduce_lew2019")
step33 = importlib.import_module("33_reproduce_krishnan2025")
step35 = importlib.import_module("35_lew2019_calibration")
step36 = importlib.import_module("36_lew2019_label_vs_count")
tables = importlib.import_module("make_reanalysis_tables")


def test_yes_no_coding():
    coded = step30.yes_no(pd.Series([1, 2, np.nan, 3]))
    assert coded.tolist()[:2] == [1.0, 0.0]
    assert coded.isna().tolist() == [False, False, True, True]


def test_implied_parameters_recovers_a_known_count():
    n, parameters, log_likelihood = 30556, 57, -64865.0
    aic = -2 * log_likelihood + 2 * parameters
    bic = -2 * log_likelihood + parameters * math.log(n)
    assert step31.implied_parameters(aic, bic, n) == pytest.approx(parameters)
    # The published table: 25, 41, 57 and 73 parameters, which is 6 more per extra class than a plain model.
    implied = [round(step31.implied_parameters(a, b, step31.N_PUBLISHED)) for a, b in step31.S1.values()]
    assert implied == [25, 41, 57, 73]


def test_lew_item_coding_and_published_totals():
    frame = pd.DataFrame({v: [1, 2, np.nan] for v in step32.ITEMS.values()})
    frame["ace1"] = [3, 2, np.nan]  # "somewhat often" is yes, "rarely" is no
    coded = step32.code_items(frame)
    assert coded.iloc[0].tolist() == [1.0] * 9
    assert coded.iloc[1].tolist() == [0.0] * 9
    assert coded.iloc[2].isna().all()
    assert step32.PUBLISHED_N == 17170
    assert step32.PUBLISHED_AGED - step32.PUBLISHED_NONE - step32.PUBLISHED_N == 462


def test_lew_class_naming():
    items = list(step32.ITEMS)
    rates = pd.DataFrame(0.05, index=range(4), columns=items)
    rates.loc[0, "income_hardship"] = 1.0  # income hardship only
    rates.loc[1, "divorce"] = 1.0  # divorce only
    rates.loc[2, ["mental_illness", "substance_use"]] = 0.3  # mental illness or substance use
    rates.loc[3, :] = 0.6  # high overall
    names = step32.name_classes(rates.to_numpy())
    assert names == ["income hardship only", "divorce only", "mental illness or substance use", "high adversity overall"]
    shuffled = step32.name_classes(rates.to_numpy()[[3, 2, 1, 0]])
    assert shuffled == names[::-1]


def test_krishnan_item_coding_and_class_naming():
    frame = pd.DataFrame({variable: [1, 2] for variable, *_ in step33.ITEMS.values()})
    frame["ace1"] = [4, 1]
    frame["bullied_r"] = [3, 2]  # "1-2 times per month" is yes, "1-2 times" in the year is no
    coded = step33.code_items(frame)
    assert coded.iloc[0].tolist() == [1.0] * 12
    assert coded.iloc[1].tolist() == [0.0] * 12
    assert sum(step33.PUBLISHED_COUNTS.values()) == step33.PUBLISHED_N
    rates = pd.DataFrame(0.03, index=range(3), columns=list(step33.ITEMS))
    rates.loc[1, ["bullied", "unfair_health_or_disability"]] = 0.8
    rates.loc[2, step33.HOUSEHOLD] = 0.7
    assert step33.name_classes(rates.to_numpy()) == ["low", "bullying and discrimination", "household disruption and community violence"]


def test_calibration_verdict_follows_the_plan():
    classes, scales = pd.Series([10.0, 12.0]), pd.Series([1.0, 3.0])
    assert step35.verdict(11.0, classes, scales) == "as in surveys with classes"
    assert step35.verdict(2.0, classes, scales) == "as in surveys from scales"
    assert step35.verdict(6.0, classes, scales).startswith("not distinguished (outside")
    assert step35.verdict(2.0, pd.Series([1.0, 5.0]), scales).startswith("not distinguished (inside")


def test_calibration_measure_on_a_small_survey():
    X = (np.random.default_rng(0).random((600, step35.N_ITEMS)) < 0.3).astype(float)
    X = X[X.sum(axis=1) > 0]
    values = step35.measure(X, seed=1, n_starts=2, scale_dims=None, scale_starts=1)
    assert {f"bic {k} classes" for k in range(1, 8)} <= set(values)
    assert values["BIC drop, 3 to 4 classes"] == pytest.approx(values["bic 3 classes"] - values["bic 4 classes"])
    assert -0.5 <= values["split-half replication"] <= 1.0
    assert "BIC, classes minus scales" not in values


def test_covariates_and_cross_validated_losses():
    raw = pd.DataFrame(
        {
            "sc_sex": [1, 2], "sc_age_years": [7, 16], "sc_hispanic_r": [1, 2], "sc_race_r": [1, 2], "k2q01": [1, 5], "k4q27": [1, 2],
            "currcov": [1, 2], "agepos4": [1, 5], "family": [1, 6], "fpl_i1": [50, 400], "hhcount": [3, 5], "a1_born": [1, 2],
            "a1_k11q50_r": [1, 2], "a1_menthealth": [2, 4],
        }
    )  # fmt: skip
    covariates = step36.covariate_frame(raw)
    assert covariates["race"].tolist() == ["hispanic", "black"]  # Hispanic origin takes precedence over race
    assert covariates["child_health"].tolist() == ["excellent", "fair or poor"]
    assert covariates["family"].tolist() == ["two parents, married", "single mother"]
    assert covariates["poverty"].tolist() == ["50 or less", "400 or more"]
    assert covariates["birth_order"].tolist() == ["only child", "fourth or later"]

    rng = np.random.default_rng(3)
    signal = rng.standard_normal(2000)
    y = (rng.random(2000) < 1 / (1 + np.exp(-2 * signal))).astype(float)
    designs = {"noise": rng.standard_normal((2000, 1)), "signal": signal[:, None]}
    losses = step36.cross_validated_losses(designs, y, n_folds=5, seed=0)
    assert losses.shape == (5, 2)
    assert (losses["signal"] < losses["noise"]).all()
    assert losses["noise"].mean() == pytest.approx(np.log(2), abs=0.02)  # an uninformative model on a balanced outcome


def test_reanalysis_table_formatting():
    assert tables.whole(1474.953) == "1,475"
    assert tables.whole(-3639.4) == "$-$3,639"
    assert tables.macro("LewGapReal", "1,475") == "\\newcommand{\\LewGapReal}{1,475}\n"

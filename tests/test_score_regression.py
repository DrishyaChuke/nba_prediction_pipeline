
"""Tests for NBA score regression baselines."""

import numpy as np
import pandas as pd
import pytest

from nba_pipeline.models.score_regression import (
    REGRESSION_TARGETS,
    build_regression_models,
    evaluate_regression,
)


def make_data():
    X = pd.DataFrame({
        "home_avg_pts_last_5": [
            100.0, 105.0, np.nan, 115.0, 120.0, 125.0
        ],
        "away_avg_pts_last_5": [
            98.0, 101.0, 103.0, 109.0, 112.0, 116.0
        ],
    })

    y = pd.Series([
        101.0, 108.0, 111.0,
        117.0, 122.0, 128.0,
    ])

    return X, y


def test_regression_models_fit_and_predict():
    X, y = make_data()

    for model in build_regression_models().values():
        model.fit(X, y)

        predictions = model.predict(X)

        assert predictions.shape == (len(X),)
        assert np.isfinite(predictions).all()


def test_regression_metrics():
    actual = np.array([100.0, 110.0, 120.0])
    predicted = np.array([102.0, 108.0, 123.0])

    metrics = evaluate_regression(actual, predicted)

    assert metrics["mae"] == pytest.approx(7 / 3)
    assert metrics["rmse"] == pytest.approx(
        np.sqrt(17 / 3)
    )
    assert metrics["bias"] == pytest.approx(1.0)


def test_invalid_predictions_rejected():
    actual = np.array([100.0, 110.0])
    predicted = np.array([101.0, np.nan])

    with pytest.raises(ValueError, match="finite"):
        evaluate_regression(actual, predicted)


def test_regression_targets():
    assert REGRESSION_TARGETS == (
        "home_points",
        "away_points",
        "home_margin",
    )


def test_derived_margin_consistency():
    predicted_home = np.array([110.0, 105.0])
    predicted_away = np.array([100.0, 112.0])

    derived_margin = predicted_home - predicted_away

    np.testing.assert_array_equal(
        derived_margin,
        np.array([10.0, -7.0]),
    )


def test_regression_does_not_mutate_inputs():
    X, y = make_data()
    original_X = X.copy(deep=True)
    original_y = y.copy(deep=True)

    model = build_regression_models()["ridge"]
    model.fit(X, y)

    pd.testing.assert_frame_equal(X, original_X)
    pd.testing.assert_series_equal(y, original_y)

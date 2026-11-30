
"""Tests for advanced models and chronological cross-validation."""

import numpy as np
import pandas as pd
import pytest

from nba_pipeline.models.advanced import (
    build_advanced_model,
    chronological_folds,
    cross_validate_model,
)


def make_data():
    rows = []

    for i, season in enumerate(
        ["2020-21", "2021-22", "2022-23", "2023-24"]
    ):
        for game in range(12):
            rows.append({
                "season": season,
                "game_date": pd.Timestamp(
                    2021 + i, 1, 1
                ) + pd.Timedelta(days=game),
                "feature": float(game + i),
                "home_win": game % 2,
                "home_points": float(100 + game + i),
            })

    return pd.DataFrame(rows)


def test_chronological_folds():
    df = make_data()

    folds = list(chronological_folds(df))

    assert len(folds) == 3

    for train_idx, val_idx in folds:
        assert (
            df.loc[train_idx, "game_date"].max()
            < df.loc[val_idx, "game_date"].min()
        )


def test_classifier_handles_missing_features():
    X = pd.DataFrame({
        "feature": [1.0, np.nan, 2.0, 3.0, 4.0, 5.0]
    })
    y = [0, 1, 0, 1, 0, 1]

    model = build_advanced_model(
        "classification",
        {"max_iter": 10, "min_samples_leaf": 2},
    )
    model.fit(X, y)

    assert np.isfinite(model.predict_proba(X)).all()


def test_regressor_handles_missing_features():
    X = pd.DataFrame({
        "feature": [1.0, np.nan, 2.0, 3.0, 4.0, 5.0]
    })
    y = [100, 105, 110, 115, 120, 125]

    model = build_advanced_model(
        "regression",
        {"max_iter": 10, "min_samples_leaf": 2},
    )
    model.fit(X, y)

    assert np.isfinite(model.predict(X)).all()


def test_cv_regression():
    df = make_data()

    model = build_advanced_model(
        "regression",
        {"max_iter": 10, "min_samples_leaf": 2},
    )

    result = cross_validate_model(
        df,
        ["feature"],
        "home_points",
        model,
        "regression",
    )

    assert len(result["fold_scores"]) == 3
    assert result["mean_score"] >= 0


def test_cv_classification():
    df = make_data()

    model = build_advanced_model(
        "classification",
        {"max_iter": 10, "min_samples_leaf": 2},
    )

    result = cross_validate_model(
        df,
        ["feature"],
        "home_win",
        model,
        "classification",
    )

    assert len(result["fold_scores"]) == 3
    assert result["mean_score"] >= 0


def test_target_leakage_rejected():
    df = make_data()

    model = build_advanced_model(
        "classification",
        {"max_iter": 10},
    )

    with pytest.raises(ValueError, match="leakage"):
        cross_validate_model(
            df,
            ["home_win"],
            "home_win",
            model,
            "classification",
        )


def test_invalid_task_rejected():
    with pytest.raises(ValueError, match="Unsupported"):
        build_advanced_model("invalid", {})

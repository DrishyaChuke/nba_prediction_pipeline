
"""Baseline regression models for NBA scores and margins."""

import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


REGRESSION_TARGETS = (
    "home_points",
    "away_points",
    "home_margin",
)


def build_regression_models() -> dict:
    """Create independent, reproducible regression pipelines."""
    return {
        "historical_mean": DummyRegressor(
            strategy="mean",
        ),
        "ridge": Pipeline(
            steps=[
                (
                    "imputer",
                    SimpleImputer(
                        strategy="median",
                        add_indicator=True,
                    ),
                ),
                ("scaler", StandardScaler()),
                (
                    "regressor",
                    Ridge(alpha=10.0),
                ),
            ]
        ),
    }


def evaluate_regression(y_true, y_pred) -> dict:
    """Calculate regression metrics without fitting anything."""
    actual = np.asarray(y_true, dtype=float)
    predicted = np.asarray(y_pred, dtype=float)

    if actual.ndim != 1 or predicted.ndim != 1:
        raise ValueError("Expected one-dimensional arrays")

    if len(actual) == 0 or len(actual) != len(predicted):
        raise ValueError("Invalid prediction lengths")

    if not np.isfinite(actual).all():
        raise ValueError("Actual values must be finite")

    if not np.isfinite(predicted).all():
        raise ValueError("Predictions must be finite")

    return {
        "mae": float(
            mean_absolute_error(actual, predicted)
        ),
        "rmse": float(
            np.sqrt(mean_squared_error(actual, predicted))
        ),
        "bias": float(
            np.mean(predicted - actual)
        ),
    }

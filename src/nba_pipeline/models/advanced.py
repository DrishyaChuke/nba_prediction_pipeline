
"""Advanced NBA models and chronological cross-validation."""

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
)
from sklearn.metrics import log_loss, mean_absolute_error

CV_SEASONS = ("2021-22", "2022-23", "2023-24")

PARAMETER_GRID = (
    {
        "max_iter": 100,
        "max_leaf_nodes": 15,
        "learning_rate": 0.05,
        "l2_regularization": 1.0,
    },
    {
        "max_iter": 200,
        "max_leaf_nodes": 15,
        "learning_rate": 0.05,
        "l2_regularization": 1.0,
    },
    {
        "max_iter": 150,
        "max_leaf_nodes": 31,
        "learning_rate": 0.03,
        "l2_regularization": 10.0,
    },
)


def chronological_folds(
    frame: pd.DataFrame,
    validation_seasons=CV_SEASONS,
):
    """Yield expanding training and later validation indices."""
    if frame["season"].isna().any():
        raise ValueError("Missing season values")

    available = set(frame["season"].unique())

    for season in validation_seasons:
        if season not in available:
            raise ValueError(f"Missing CV season: {season}")

        train_idx = frame.index[frame["season"] < season]
        val_idx = frame.index[frame["season"] == season]

        if len(train_idx) == 0 or len(val_idx) == 0:
            raise ValueError(f"Empty fold: {season}")

        train_dates = pd.to_datetime(
            frame.loc[train_idx, "game_date"]
        )
        val_dates = pd.to_datetime(
            frame.loc[val_idx, "game_date"]
        )

        if train_dates.max() >= val_dates.min():
            raise ValueError("Chronological leakage detected")

        yield train_idx, val_idx


def build_advanced_model(task: str, params: dict):
    """Build a native-missing-value gradient boosting model."""
    common = {
        **params,
        "random_state": 42,
        "early_stopping": False,
    }

    if task == "classification":
        return HistGradientBoostingClassifier(**common)

    if task == "regression":
        return HistGradientBoostingRegressor(**common)

    raise ValueError(f"Unsupported task: {task}")


def cross_validate_model(
    frame: pd.DataFrame,
    features: list[str],
    target: str,
    model,
    task: str,
) -> dict:
    """Evaluate one configuration using expanding-window folds."""
    if task not in {"classification", "regression"}:
        raise ValueError(f"Unsupported task: {task}")

    missing = set(features + [target]) - set(frame.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    if target in features:
        raise ValueError("Target leakage in predictors")

    if not np.isfinite(
        frame[target].to_numpy(dtype=float)
    ).all():
        raise ValueError("Non-finite target values")

    scores = []

    for train_idx, val_idx in chronological_folds(frame):
        X_train = frame.loc[train_idx, features]
        y_train = frame.loc[train_idx, target]

        X_val = frame.loc[val_idx, features]
        y_val = frame.loc[val_idx, target]

        fitted = clone(model)
        fitted.fit(X_train, y_train)

        if task == "classification":
            probabilities = fitted.predict_proba(X_val)[:, 1]
            score = log_loss(
                y_val, probabilities, labels=[0, 1]
            )
        else:
            predictions = fitted.predict(X_val)
            score = mean_absolute_error(y_val, predictions)

        scores.append(float(score))

    return {
        "mean_score": float(np.mean(scores)),
        "std_score": float(np.std(scores)),
        "fold_scores": scores,
    }


def select_advanced_model(
    frame: pd.DataFrame,
    features: list[str],
    target: str,
    task: str,
):
    """Select hyperparameters using training-period CV only."""
    results = []

    for params in PARAMETER_GRID:
        model = build_advanced_model(task, params)

        metrics = cross_validate_model(
            frame, features, target, model, task
        )

        results.append({
            "params": params,
            **metrics,
        })

    best = min(
        results,
        key=lambda result: result["mean_score"],
    )

    return best, results


"""Unit tests for baseline classification models."""

import numpy as np
import pandas as pd

from nba_pipeline.models.baselines import (
    build_baseline_models,
    evaluate_classifier,
)


def make_data():
    X = pd.DataFrame({
        "feature_a": [0.1, 0.2, 0.8, 0.9, np.nan, 0.7],
        "feature_b": [1, 2, 3, 4, 5, 6],
    })
    y = pd.Series([0, 0, 1, 1, 0, 1])
    return X, y


def test_models_fit_and_predict():
    X, y = make_data()

    for model in build_baseline_models().values():
        model.fit(X, y)

        probabilities = model.predict_proba(X)

        assert probabilities.shape == (len(X), 2)
        assert np.isfinite(probabilities).all()


def test_probability_bounds():
    X, y = make_data()

    for model in build_baseline_models().values():
        model.fit(X, y)
        probabilities = model.predict_proba(X)[:, 1]

        assert np.all(probabilities >= 0)
        assert np.all(probabilities <= 1)


def test_evaluation_metrics():
    X, y = make_data()
    model = build_baseline_models()["logistic_regression"]
    model.fit(X, y)

    metrics = evaluate_classifier(model, X, y)

    assert 0 <= metrics["accuracy"] <= 1
    assert metrics["log_loss"] >= 0
    assert 0 <= metrics["brier_score"] <= 1
    assert 0 <= metrics["roc_auc"] <= 1


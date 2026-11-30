
"""Baseline models for NBA game-winner prediction."""

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    log_loss,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def build_baseline_models():
    """Create reproducible classification baselines."""
    return {
        "home_team_baseline": DummyClassifier(
            strategy="prior"
        ),
        "logistic_regression": Pipeline(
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
                    "classifier",
                    LogisticRegression(
                        max_iter=2000,
                        random_state=42,
                    ),
                ),
            ]
        ),
    }


def evaluate_classifier(model, X, y):
    """Evaluate a fitted binary probabilistic classifier."""
    probabilities = model.predict_proba(X)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)

    return {
        "accuracy": float(
            accuracy_score(y, predictions)
        ),
        "log_loss": float(
            log_loss(y, probabilities, labels=[0, 1])
        ),
        "brier_score": float(
            brier_score_loss(y, probabilities)
        ),
        "roc_auc": float(
            roc_auc_score(y, probabilities)
        ) if len(np.unique(y)) == 2 else None,
    }

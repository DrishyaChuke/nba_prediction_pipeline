
"""Tests for paired bootstrap model comparison."""

import numpy as np
import pytest

from nba_pipeline.models.robust_evaluation import paired_bootstrap


def test_identical_regression_predictions():
    actual = [100, 110, 120, 130]
    predicted = [102, 108, 119, 132]

    result = paired_bootstrap(
        actual, predicted, predicted, "regression",
        n_bootstrap=100,
    )

    assert result["difference"] == 0
    assert result["ci_lower"] == 0
    assert result["ci_upper"] == 0


def test_better_regression_challenger():
    result = paired_bootstrap(
        [100, 110, 120, 130],
        [90, 100, 110, 120],
        [99, 109, 119, 129],
        "regression",
        n_bootstrap=100,
    )

    assert result["difference"] < 0
    assert result["ci_upper"] < 0


def test_better_classification_challenger():
    result = paired_bootstrap(
        [0, 1, 0, 1],
        [0.8, 0.2, 0.8, 0.2],
        [0.1, 0.9, 0.1, 0.9],
        "classification",
        n_bootstrap=100,
    )

    assert result["difference"] < 0


def test_reproducibility():
    arguments = (
        [100, 110, 120, 130],
        [95, 115, 110, 135],
        [99, 109, 118, 128],
        "regression",
    )

    first = paired_bootstrap(
        *arguments, n_bootstrap=100, random_state=42
    )
    second = paired_bootstrap(
        *arguments, n_bootstrap=100, random_state=42
    )

    assert first == second


def test_mismatched_lengths():
    with pytest.raises(ValueError, match="lengths"):
        paired_bootstrap(
            [1, 2], [1], [1, 2], "regression"
        )


def test_nonfinite_values():
    with pytest.raises(ValueError, match="Non-finite"):
        paired_bootstrap(
            [1, np.nan], [1, 2], [1, 2], "regression"
        )


def test_invalid_task():
    with pytest.raises(ValueError, match="Unsupported"):
        paired_bootstrap(
            [1, 2], [1, 2], [1, 2], "invalid"
        )


def test_invalid_probability():
    with pytest.raises(ValueError, match="Probabilities"):
        paired_bootstrap(
            [0, 1], [1.2, 0.5], [0.2, 0.8],
            "classification",
        )


def test_empty_predictions():
    with pytest.raises(ValueError, match="empty"):
        paired_bootstrap(
            [], [], [], "regression"
        )


def test_invalid_bootstrap_count():
    with pytest.raises(ValueError, match="n_bootstrap"):
        paired_bootstrap(
            [1, 2], [1, 2], [1, 2],
            "regression", n_bootstrap=1,
        )

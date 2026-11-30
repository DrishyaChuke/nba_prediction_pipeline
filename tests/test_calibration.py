
"""Tests for validation calibration summaries."""

import numpy as np
import pandas as pd

from scripts.evaluate_calibration import calibration_table


def test_calibration_counts():
    actual = np.array([0, 1, 1, 0])
    probabilities = np.array([0.1, 0.4, 0.8, 0.9])

    result = calibration_table(
        actual, probabilities, bins=5
    )

    assert result["games"].sum() == 4


def test_calibration_rate_bounds():
    actual = np.array([0, 1, 1, 0])
    probabilities = np.array([0.1, 0.4, 0.8, 0.9])

    result = calibration_table(
        actual, probabilities, bins=5
    )

    observed = result["actual_win_rate"].dropna()

    assert observed.between(0, 1).all()


def test_calibration_handles_empty_bins():
    actual = np.array([0, 1])
    probabilities = np.array([0.1, 0.9])

    result = calibration_table(
        actual, probabilities, bins=10
    )

    assert len(result) == 10
    assert result["games"].sum() == 2
    assert pd.isna(
        result.loc[
            result["games"] == 0,
            "actual_win_rate",
        ]
    ).all()

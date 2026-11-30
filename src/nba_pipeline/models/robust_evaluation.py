
"""Statistical comparison utilities for NBA prediction models."""

import numpy as np
from sklearn.metrics import log_loss, mean_absolute_error


def paired_bootstrap(
    y_true,
    baseline_predictions,
    challenger_predictions,
    task,
    n_bootstrap=2000,
    confidence=0.95,
    random_state=42,
):
    """Bootstrap the difference: challenger error minus baseline error.

    Negative differences favour the challenger.
    Positive differences favour the baseline.
    """
    actual = np.asarray(y_true, dtype=float)
    baseline = np.asarray(baseline_predictions, dtype=float)
    challenger = np.asarray(challenger_predictions, dtype=float)

    if task not in {"classification", "regression"}:
        raise ValueError("Unsupported task")

    if actual.ndim != 1 or baseline.ndim != 1 or challenger.ndim != 1:
        raise ValueError("Predictions must be one-dimensional")

    if not (len(actual) == len(baseline) == len(challenger)):
        raise ValueError("Prediction lengths do not match")

    if len(actual) == 0:
        raise ValueError("Cannot bootstrap empty predictions")

    if not (
        np.isfinite(actual).all()
        and np.isfinite(baseline).all()
        and np.isfinite(challenger).all()
    ):
        raise ValueError("Non-finite values detected")

    if n_bootstrap < 2:
        raise ValueError("n_bootstrap must be at least 2")

    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")

    if task == "classification":
        if not np.isin(actual, [0, 1]).all():
            raise ValueError("Classification labels must be binary")

        if (
            ((baseline < 0) | (baseline > 1)).any()
            or ((challenger < 0) | (challenger > 1)).any()
        ):
            raise ValueError("Probabilities must be between 0 and 1")

        epsilon = 1e-15
        p_base = np.clip(baseline, epsilon, 1 - epsilon)
        p_chal = np.clip(challenger, epsilon, 1 - epsilon)

        baseline_errors = -(
            actual * np.log(p_base)
            + (1 - actual) * np.log1p(-p_base)
        )
        challenger_errors = -(
            actual * np.log(p_chal)
            + (1 - actual) * np.log1p(-p_chal)
        )
        metric = "log_loss"
    else:
        baseline_errors = np.abs(actual - baseline)
        challenger_errors = np.abs(actual - challenger)
        metric = "mae"

    differences = challenger_errors - baseline_errors
    observed = float(np.mean(differences))

    rng = np.random.default_rng(random_state)
    estimates = np.empty(n_bootstrap, dtype=float)

    for iteration in range(n_bootstrap):
        indices = rng.integers(0, len(actual), size=len(actual))
        estimates[iteration] = np.mean(differences[indices])

    alpha = 1 - confidence
    lower, upper = np.quantile(
        estimates,
        [alpha / 2, 1 - alpha / 2],
    )

    return {
        "metric": metric,
        "baseline_score": float(np.mean(baseline_errors)),
        "challenger_score": float(np.mean(challenger_errors)),
        "difference": observed,
        "ci_lower": float(lower),
        "ci_upper": float(upper),
        "confidence": confidence,
        "n_bootstrap": n_bootstrap,
        "resampling_unit": "game",
        "method": "paired_iid_percentile_bootstrap",
        "interval_excludes_zero": bool(lower > 0 or upper < 0),
    }

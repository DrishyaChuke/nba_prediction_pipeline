
"""Evaluate validation-set probability calibration."""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve

from nba_pipeline.models.baselines import (
    build_baseline_models,
    evaluate_classifier,
)
from nba_pipeline.models.data_split import (
    build_chronological_splits,
    load_split_config,
    split_features_and_target,
)

SOURCE = Path(
    "data/processed/nba/features/"
    "team_pregame_features_2015-16_to_2025-26.parquet"
)
CONFIG = Path("configs/model_splits.json")


def calibration_table(y_true, probabilities, bins=10):
    """Calculate observed win rates within probability intervals."""
    frame = pd.DataFrame({
        "actual": np.asarray(y_true),
        "probability": np.asarray(probabilities),
    })

    frame["bin"] = pd.cut(
        frame["probability"],
        bins=np.linspace(0, 1, bins + 1),
        include_lowest=True,
    )

    return frame.groupby(
        "bin", observed=False
    ).agg(
        games=("actual", "size"),
        mean_predicted=("probability", "mean"),
        actual_win_rate=("actual", "mean"),
    ).reset_index()


def main():
    df = pd.read_parquet(SOURCE)
    config = load_split_config(CONFIG)
    splits = build_chronological_splits(df, config)

    X_train, y_train = split_features_and_target(
        splits["train"]
    )
    X_val, y_val = split_features_and_target(
        splits["validation"]
    )

    model = build_baseline_models()["logistic_regression"]
    model.fit(X_train, y_train)

    probabilities = model.predict_proba(X_val)[:, 1]

    print("VALIDATION CALIBRATION ANALYSIS")
    print("-" * 55)
    print("Games:", len(y_val))
    print("Mean predicted home-win probability:",
          round(float(probabilities.mean()), 4))
    print("Actual home-win rate:",
          round(float(y_val.mean()), 4))

    print("\nPROBABILITY BIN ANALYSIS")
    print(calibration_table(
        y_val, probabilities
    ).to_string(index=False))

    observed, predicted = calibration_curve(
        y_val,
        probabilities,
        n_bins=10,
        strategy="quantile",
    )

    print("\nQUANTILE CALIBRATION POINTS")
    for p, o in zip(predicted, observed):
        print(
            f"Predicted: {p:.3f} | Observed: {o:.3f}"
        )

    print("\nVALIDATION METRICS")
    print(evaluate_classifier(
        model, X_val, y_val
    ))

    print("\nTest season not evaluated.")
    print("No model artifacts written.")


if __name__ == "__main__":
    main()

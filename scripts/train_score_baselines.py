
"""Train NBA score and margin regression baselines.

Uses the validation season only for evaluation.
Does not access the held-out test partition or write artifacts.
"""

from pathlib import Path

import pandas as pd

from nba_pipeline.models.data_split import (
    build_chronological_splits,
    get_feature_columns,
    load_split_config,
)
from nba_pipeline.models.score_regression import (
    REGRESSION_TARGETS,
    build_regression_models,
    evaluate_regression,
)

SOURCE = Path(
    "data/processed/nba/features/"
    "team_pregame_features_2015-16_to_2025-26.parquet"
)

CONFIG = Path("configs/model_splits.json")


def main() -> None:
    df = pd.read_parquet(SOURCE)
    config = load_split_config(CONFIG)

    splits = build_chronological_splits(df, config)

    train = splits["train"]
    validation = splits["validation"]

    features = get_feature_columns()

    X_train = train[features].copy()
    X_val = validation[features].copy()

    results = []
    predictions = {}

    for target in REGRESSION_TARGETS:
        y_train = train[target]
        y_val = validation[target]

        for model_name, model in build_regression_models().items():
            model.fit(X_train, y_train)

            predicted = model.predict(X_val)

            metrics = evaluate_regression(
                y_val, predicted
            )

            results.append({
                "target": target,
                "model": model_name,
                **metrics,
            })

            predictions[(model_name, target)] = predicted

    # Compare directly predicted margins with margins
    # calculated from independent score predictions.
    for model_name in build_regression_models():
        predicted_margin = (
            predictions[(model_name, "home_points")]
            - predictions[(model_name, "away_points")]
        )

        metrics = evaluate_regression(
            validation["home_margin"],
            predicted_margin,
        )

        results.append({
            "target": "home_margin",
            "model": f"{model_name}_derived",
            **metrics,
        })

    report = pd.DataFrame(results)

    print("NBA SCORE REGRESSION BASELINE EVALUATION")
    print("-" * 65)
    print("Training games:", len(train))
    print("Validation games:", len(validation))
    print("Predictors:", len(features))
    print()

    print(
        report.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}",
        )
    )

    print("\nMARGIN PREDICTION COMPARISON")
    print("-" * 65)

    margin_report = report[
        report["target"] == "home_margin"
    ].sort_values("mae")

    print(
        margin_report.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}",
        )
    )

    print("\nValidation evaluation completed.")
    print("Held-out test season not evaluated.")
    print("No model artifacts written.")


if __name__ == "__main__":
    main()


"""Compare CV-selected advanced NBA models with fixed baselines."""

from pathlib import Path

import numpy as np
import pandas as pd

from nba_pipeline.models.advanced import (
    build_advanced_model,
    select_advanced_model,
)
from nba_pipeline.models.baselines import (
    build_baseline_models,
    evaluate_classifier,
)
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


def main():
    df = pd.read_parquet(SOURCE)
    config = load_split_config(CONFIG)
    splits = build_chronological_splits(df, config)

    train = splits["train"]
    validation = splits["validation"]
    features = get_feature_columns()

    X_train = train[features]
    X_val = validation[features]

    print("STAGE 8.5 — ADVANCED MODEL COMPARISON")
    print("-" * 65)
    print("Training games:", len(train))
    print("Validation games:", len(validation))
    print("Features:", len(features))

    # Classification benchmark
    baseline = build_baseline_models()["logistic_regression"]
    baseline.fit(X_train, train["home_win"])

    baseline_metrics = evaluate_classifier(
        baseline, X_val, validation["home_win"]
    )

    best, cv_results = select_advanced_model(
        train, features, "home_win", "classification"
    )

    classifier = build_advanced_model(
        "classification", best["params"]
    )
    classifier.fit(X_train, train["home_win"])

    advanced_metrics = evaluate_classifier(
        classifier, X_val, validation["home_win"]
    )

    print("\nCLASSIFICATION CV RESULTS")
    for result in cv_results:
        print(
            result["params"],
            "folds:",
            np.round(result["fold_scores"], 4),
            "mean:",
            round(result["mean_score"], 4),
        )

    print("\nCLASSIFICATION VALIDATION")
    classification = pd.DataFrame([
        {"model": "logistic_regression", **baseline_metrics},
        {"model": "hist_gradient_boosting", **advanced_metrics},
    ])
    print(classification.to_string(index=False))

    # Regression comparisons
    regression_results = []
    advanced_predictions = {}
    ridge_predictions = {}

    for target in REGRESSION_TARGETS:
        ridge = build_regression_models()["ridge"]
        ridge.fit(X_train, train[target])

        ridge_pred = ridge.predict(X_val)
        ridge_predictions[target] = ridge_pred

        regression_results.append({
            "target": target,
            "model": "ridge",
            **evaluate_regression(
                validation[target], ridge_pred
            ),
        })

        best, cv_results = select_advanced_model(
            train, features, target, "regression"
        )

        advanced = build_advanced_model(
            "regression", best["params"]
        )
        advanced.fit(X_train, train[target])

        advanced_pred = advanced.predict(X_val)
        advanced_predictions[target] = advanced_pred

        regression_results.append({
            "target": target,
            "model": "hist_gradient_boosting",
            **evaluate_regression(
                validation[target], advanced_pred
            ),
        })

        print(f"\n{target.upper()} CV RESULTS")
        for result in cv_results:
            print(
                result["params"],
                "folds:",
                np.round(result["fold_scores"], 4),
                "mean:",
                round(result["mean_score"], 4),
            )

    # Score-derived margins for both approaches
    for model_name, predictions in (
        ("ridge_derived", ridge_predictions),
        ("hist_gradient_boosting_derived", advanced_predictions),
    ):
        derived_margin = (
            predictions["home_points"]
            - predictions["away_points"]
        )

        regression_results.append({
            "target": "home_margin",
            "model": model_name,
            **evaluate_regression(
                validation["home_margin"],
                derived_margin,
            ),
        })

    print("\nREGRESSION VALIDATION")
    report = pd.DataFrame(regression_results)
    print(
        report.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}",
        )
    )

    print("\nHeld-out 2025-26 test season not evaluated.")
    print("No model artifacts written.")


if __name__ == "__main__":
    main()


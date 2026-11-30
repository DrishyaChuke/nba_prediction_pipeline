
"""Train and evaluate game-winner baselines on validation only."""

from pathlib import Path

import pandas as pd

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

    results = []

    for name, model in build_baseline_models().items():
        model.fit(X_train, y_train)

        metrics = evaluate_classifier(
            model, X_val, y_val
        )

        results.append({
            "model": name,
            **metrics,
        })

    report = pd.DataFrame(results)

    print("GAME-WINNER BASELINE EVALUATION")
    print("-" * 55)
    print("Training games:", len(X_train))
    print("Validation games:", len(X_val))
    print("Predictors:", X_train.shape[1])
    print()
    print(report.to_string(index=False))
    print()
    print("Test season not accessed for model evaluation.")
    print("No model artifacts written.")


if __name__ == "__main__":
    main()

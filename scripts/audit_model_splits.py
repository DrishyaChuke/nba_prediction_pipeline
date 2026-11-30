
"""Audit historical season splits without training or writing files."""

from pathlib import Path

import pandas as pd

from nba_pipeline.models.data_split import (
    build_chronological_splits,
    get_feature_columns,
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

    print("SEASON COVERAGE")
    print("-" * 55)

    coverage = df.groupby("season").agg(
        games=("game_id", "count"),
        first_date=("game_date", "min"),
        last_date=("game_date", "max"),
    )

    print(coverage.to_string())

    splits = build_chronological_splits(df, config)

    print("\nCHRONOLOGICAL SPLIT AUDIT")
    print("-" * 55)

    for name, part in splits.items():
        X, y = split_features_and_target(part)

        print(f"\n{name.upper()}")
        print("Games:", len(part))
        print("Seasons:", sorted(part["season"].unique()))
        print("Date range:", part["game_date"].min(),
              "to", part["game_date"].max())
        print("Predictors:", X.shape[1])
        print("Home-win rate:", round(y.mean(), 4))
        print("Rows with missing predictors:",
              int(X.isna().any(axis=1).sum()))

        assert X.columns.tolist() == get_feature_columns()
        assert X.shape[1] == 22

    print("\nSplit audit passed")
    print("No models trained or files written.")


if __name__ == "__main__":
    main()


"""Chronological season-based splits for NBA model development."""

import json
from pathlib import Path

import pandas as pd

from nba_pipeline.features.game_pregame import (
    IDENTIFIER_COLUMNS,
    TARGET_COLUMNS,
    TEAM_FEATURE_COLUMNS,
)


def load_split_config(path: Path) -> dict:
    """Load a season-split configuration."""
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def get_feature_columns() -> list[str]:
    """Return the explicitly approved pregame predictors."""
    return [
        f"{side}_{feature}"
        for side in ("home", "away")
        for feature in TEAM_FEATURE_COLUMNS
    ]


def validate_split_config(config: dict) -> None:
    """Validate split membership and chronological ordering."""
    keys = (
        "train_seasons",
        "validation_seasons",
        "test_seasons",
    )

    for key in keys:
        if not isinstance(config.get(key), list) or not config[key]:
            raise ValueError(f"Invalid or empty {key}")

    partitions = [config[key] for key in keys]
    seasons = [season for group in partitions for season in group]

    if len(seasons) != len(set(seasons)):
        raise ValueError("Seasons overlap between partitions")

    for group in partitions:
        if any(
            not isinstance(season, str)
            or len(season) != 7
            or season[4] != "-"
            or not season[:4].isdigit()
            or not season[5:].isdigit()
            or int(season[5:]) != (int(season[:4]) + 1) % 100
            for season in group
        ):
            raise ValueError("Invalid season format")

    train = sorted(config["train_seasons"])
    validation = sorted(config["validation_seasons"])
    test = sorted(config["test_seasons"])

    if train != config["train_seasons"]:
        raise ValueError("Training seasons must be sorted")

    if validation != config["validation_seasons"]:
        raise ValueError("Validation seasons must be sorted")

    if test != config["test_seasons"]:
        raise ValueError("Test seasons must be sorted")

    if not (train[-1] < validation[0] < test[0]):
        raise ValueError("Partitions are not chronological")

    if validation[-1] >= test[0]:
        raise ValueError("Validation overlaps test chronology")


def build_chronological_splits(
    df: pd.DataFrame,
    config: dict,
) -> dict[str, pd.DataFrame]:
    """Split complete game records by configured seasons."""
    validate_split_config(config)

    required = (
        IDENTIFIER_COLUMNS
        + TARGET_COLUMNS
        + get_feature_columns()
    )

    missing = set(required) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    if df.empty:
        raise ValueError("Feature dataset is empty")

    if df["game_id"].isna().any() or df["game_id"].duplicated().any():
        raise ValueError("Invalid game identifiers")

    if df[IDENTIFIER_COLUMNS + TARGET_COLUMNS].isna().any().any():
        raise ValueError("Missing identifiers or targets")

    if not df["home_win"].isin([0, 1]).all():
        raise ValueError("Invalid home-win labels")

    configured = set(
        config["train_seasons"]
        + config["validation_seasons"]
        + config["test_seasons"]
    )
    observed = set(df["season"].unique())

    if configured != observed:
        raise ValueError(
            f"Season coverage mismatch: "
            f"missing={sorted(configured - observed)}, "
            f"unexpected={sorted(observed - configured)}"
        )

    splits = {}

    for name, key in (
        ("train", "train_seasons"),
        ("validation", "validation_seasons"),
        ("test", "test_seasons"),
    ):
        part = df[df["season"].isin(config[key])].copy()

        if part.empty:
            raise ValueError(f"Empty {name} partition")

        splits[name] = part.sort_values(
            ["game_date", "game_id"]
        ).reset_index(drop=True)

    if sum(len(part) for part in splits.values()) != len(df):
        raise ValueError("Split row count mismatch")

    if not (
        splits["train"]["game_date"].max()
        < splits["validation"]["game_date"].min()
        and splits["validation"]["game_date"].max()
        < splits["test"]["game_date"].min()
    ):
        raise ValueError("Game dates violate split chronology")

    return splits


def split_features_and_target(
    partition: pd.DataFrame,
    target: str = "home_win",
) -> tuple[pd.DataFrame, pd.Series]:
    """Separate pregame predictors from one supervised target."""
    if target not in TARGET_COLUMNS:
        raise ValueError(f"Unsupported target: {target}")

    columns = get_feature_columns()
    missing = set(columns + [target]) - set(partition.columns)

    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    X = partition[columns].copy()
    y = partition[target].copy()

    if set(X.columns) & set(TARGET_COLUMNS):
        raise ValueError("Target leakage in predictors")

    return X, y

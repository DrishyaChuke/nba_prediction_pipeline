
"""Tests for chronological splitting and feature/target isolation."""

import pandas as pd
import pytest

from nba_pipeline.models.data_split import (
    build_chronological_splits,
    get_feature_columns,
    split_features_and_target,
    validate_split_config,
)


def make_config():
    return {
        "train_seasons": ["2022-23"],
        "validation_seasons": ["2023-24"],
        "test_seasons": ["2024-25"],
    }


def make_dataset():
    rows = []

    for i, season in enumerate(
        ["2022-23", "2023-24", "2024-25"]
    ):
        row = {
            "game_id": f"G{i}",
            "season": season,
            "game_date": pd.Timestamp(
                year=2022 + i, month=10, day=20
            ),
            "home_team_id": 1,
            "away_team_id": 2,
            "home_win": 1,
            "home_points": 110,
            "away_points": 100,
            "home_margin": 10,
        }

        for col in get_feature_columns():
            row[col] = 0.5

        rows.append(row)

    return pd.DataFrame(rows)


def test_chronological_split():
    splits = build_chronological_splits(
        make_dataset(), make_config()
    )

    assert len(splits["train"]) == 1
    assert len(splits["validation"]) == 1
    assert len(splits["test"]) == 1

    assert (
        splits["train"]["game_date"].max()
        < splits["validation"]["game_date"].min()
    )


def test_target_excluded_from_features():
    X, y = split_features_and_target(make_dataset())

    assert X.shape[1] == 22
    assert "home_win" not in X.columns
    assert "home_points" not in X.columns
    assert "away_points" not in X.columns
    assert "home_margin" not in X.columns
    assert y.name == "home_win"


def test_overlapping_seasons_rejected():
    config = make_config()
    config["test_seasons"] = ["2023-24"]

    with pytest.raises(ValueError, match="overlap"):
        validate_split_config(config)


def test_reversed_chronology_rejected():
    config = make_config()
    config["train_seasons"] = ["2024-25"]
    config["test_seasons"] = ["2022-23"]

    with pytest.raises(ValueError, match="chronological"):
        validate_split_config(config)


def test_missing_season_rejected():
    config = make_config()
    config["test_seasons"] = ["2025-26"]

    with pytest.raises(ValueError, match="coverage mismatch"):
        build_chronological_splits(make_dataset(), config)


def test_duplicate_game_rejected():
    df = make_dataset()
    df.loc[1, "game_id"] = df.loc[0, "game_id"]

    with pytest.raises(ValueError, match="identifiers"):
        build_chronological_splits(df, make_config())


def test_input_not_modified():
    df = make_dataset()
    original = df.copy(deep=True)

    build_chronological_splits(df, make_config())

    pd.testing.assert_frame_equal(df, original)


def test_missing_feature_values_preserved():
    df = make_dataset()
    df.loc[0, "home_win_pct_last_10"] = float("nan")

    splits = build_chronological_splits(df, make_config())
    X, _ = split_features_and_target(splits["train"])

    assert pd.isna(X.iloc[0]["home_win_pct_last_10"])

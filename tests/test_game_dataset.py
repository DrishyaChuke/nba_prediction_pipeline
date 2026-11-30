
"""Tests for processed game dataset validation and publication."""

import json

import pandas as pd
import pytest

from nba_pipeline.processing.game_dataset import (
    DATASET_NAME,
    EXPECTED_GAMES,
    save_processed_dataset,
    validate_processed_games,
)


def make_dataset():
    rows = []

    for season, count in EXPECTED_GAMES.items():
        for i in range(count):
            rows.append({
                "game_id": f"{season}-{i}",
                "season": season,
                "game_date": pd.Timestamp("2024-01-01"),
                "home_team_id": 1,
                "away_team_id": 2,
                "home_team_abbreviation": "BOS",
                "away_team_abbreviation": "NYK",
                "home_points": 110,
                "away_points": 100,
                "home_win": 1,
                "home_margin": 10,
            })

    return pd.DataFrame(rows)


def make_sources():
    return [
        {"season": season, "source": "NBA.com Stats"}
        for season in EXPECTED_GAMES
    ]


def test_valid_dataset():
    validate_processed_games(make_dataset())


def test_duplicate_game_rejected():
    df = make_dataset()
    df.loc[1, "game_id"] = df.loc[0, "game_id"]

    with pytest.raises(ValueError, match="Duplicate"):
        validate_processed_games(df)


def test_margin_mismatch_rejected():
    df = make_dataset()
    df.loc[0, "home_margin"] = 5

    with pytest.raises(ValueError, match="Point-margin"):
        validate_processed_games(df)


def test_missing_season_rejected():
    df = make_dataset()
    df = df[df["season"] != "2019-20"]

    with pytest.raises(ValueError, match="Season counts"):
        validate_processed_games(df)


def test_save_and_prevent_overwrite(tmp_path):
    df = make_dataset()
    sources = make_sources()

    path = save_processed_dataset(df, sources, tmp_path)

    assert path.exists()

    metadata_path = tmp_path / f"{DATASET_NAME}.json"
    assert metadata_path.exists()

    restored = pd.read_parquet(path)
    assert len(restored) == 13209

    metadata = json.loads(
        metadata_path.read_text(encoding="utf-8")
    )
    assert metadata["rows"] == 13209
    assert len(metadata["sources"]) == 11

    with pytest.raises(FileExistsError):
        save_processed_dataset(df, sources, tmp_path)

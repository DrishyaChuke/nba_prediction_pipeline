
"""Tests for historical feature dataset publication."""

import json

import pandas as pd
import pytest

from nba_pipeline.features.feature_dataset import (
    save_feature_dataset,
    sha256_file,
    validate_feature_dataset,
)
from nba_pipeline.features.game_pregame import (
    IDENTIFIER_COLUMNS,
    TARGET_COLUMNS,
    TEAM_FEATURE_COLUMNS,
)


def make_valid_features():
    """Build a minimal valid-shaped historical test fixture."""
    columns = (
        IDENTIFIER_COLUMNS
        + TARGET_COLUMNS
        + [f"home_{c}" for c in TEAM_FEATURE_COLUMNS]
        + [f"away_{c}" for c in TEAM_FEATURE_COLUMNS]
    )

    rows = []
    for i in range(13209):
        row = dict.fromkeys(columns)
        row.update({
            "game_id": f"{i:010d}",
            "season": f"{2015 + i % 11}-{16 + i % 11!s}",
            "game_date": pd.Timestamp("2020-01-01"),
            "home_team_id": 1,
            "away_team_id": 2,
            "home_points": 110,
            "away_points": 100,
            "home_win": 1,
            "home_margin": 10,
        })

        for side in ("home", "away"):
            row[f"{side}_games_played_before"] = 0
            row[f"{side}_rest_days"] = None
            row[f"{side}_back_to_back"] = None

        rows.append(row)

    return pd.DataFrame(rows, columns=columns)


def test_valid_schema():
    validate_feature_dataset(make_valid_features())


def test_duplicate_game_rejected():
    df = make_valid_features()
    df.loc[1, "game_id"] = df.loc[0, "game_id"]

    with pytest.raises(ValueError, match="identifiers"):
        validate_feature_dataset(df)


def test_inconsistent_margin_rejected():
    df = make_valid_features()
    df.loc[0, "home_margin"] = 999

    with pytest.raises(ValueError, match="margins"):
        validate_feature_dataset(df)


def test_missing_window_rejected():
    df = make_valid_features()
    df.loc[0, "home_games_played_before"] = 10

    with pytest.raises(ValueError, match="missing values"):
        validate_feature_dataset(df)


def test_safe_save_and_checksum(tmp_path):
    df = make_valid_features()

    source = tmp_path / "source.parquet"
    df.to_parquet(source, index=False)

    output = tmp_path / "features"

    parquet, manifest = save_feature_dataset(
        df, source, output
    )

    metadata = json.loads(manifest.read_text())

    assert parquet.exists()
    assert metadata["parquet_sha256"] == sha256_file(parquet)
    assert metadata["source_sha256"] == sha256_file(source)

    with pytest.raises(FileExistsError):
        save_feature_dataset(df, source, output)

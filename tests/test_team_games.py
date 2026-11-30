
"""Tests for NBA team-game ingestion validation."""
import os

import pandas as pd
import pytest

from nba_pipeline.ingestion.team_games import (
    save_snapshot,
    validate_game_outcomes,
    validate_team_games,
)


@pytest.fixture
def sample_games():
    return pd.DataFrame(
        [
            {
                "GAME_ID": "001",
                "GAME_DATE": "2024-10-22",
                "TEAM_ID": 1,
                "TEAM_ABBREVIATION": "AAA",
                "MATCHUP": "AAA vs. BBB",
                "WL": "W",
                "PTS": 110,
            },
            {
                "GAME_ID": "001",
                "GAME_DATE": "2024-10-22",
                "TEAM_ID": 2,
                "TEAM_ABBREVIATION": "BBB",
                "MATCHUP": "BBB @ AAA",
                "WL": "L",
                "PTS": 100,
            },
        ]
    )


def test_valid_games(sample_games):
    validate_team_games(sample_games, expected_games=1)


def test_duplicate_team_game(sample_games):
    duplicate = pd.concat(
        [sample_games, sample_games.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(ValueError, match="Duplicate"):
        validate_team_games(duplicate)


def test_missing_score(sample_games):
    sample_games.loc[0, "PTS"] = None

    with pytest.raises(ValueError, match="null"):
        validate_team_games(sample_games)


def test_incorrect_game_count(sample_games):
    with pytest.raises(ValueError, match="Expected"):
        validate_team_games(sample_games, expected_games=2)


def test_save_snapshot(sample_games, tmp_path):
    validate_team_games(sample_games, expected_games=1)

    path = save_snapshot(
        sample_games,
        season="2024-25",
        output_dir=tmp_path,
    )

    assert path.exists()
    assert (tmp_path / "team_games_2024-25.json").exists()

    restored = pd.read_parquet(path)
    pd.testing.assert_frame_equal(sample_games, restored)


def test_snapshot_cannot_be_overwritten(sample_games, tmp_path):
    save_snapshot(sample_games, "2024-25", tmp_path)

    with pytest.raises(FileExistsError):
        save_snapshot(sample_games, "2024-25", tmp_path)


def test_valid_game_outcomes(sample_games):
    validate_game_outcomes(sample_games)


def test_two_winners_rejected(sample_games):
    sample_games.loc[1, "WL"] = "W"

    with pytest.raises(ValueError, match="winner/loser"):
        validate_game_outcomes(sample_games)


def test_incorrect_winner_score_rejected(sample_games):
    sample_games.loc[0, "PTS"] = 90

    with pytest.raises(ValueError, match="Winner score"):
        validate_game_outcomes(sample_games)


def test_two_home_teams_rejected(sample_games):
    sample_games.loc[1, "MATCHUP"] = "BBB vs. AAA"

    with pytest.raises(ValueError, match="inconsistent home/away assignments"):
        validate_game_outcomes(sample_games)


def test_invalid_matchup_format_rejected(sample_games):
    sample_games.loc[0, "MATCHUP"] = "AAA - BBB"

    with pytest.raises(ValueError, match="invalid matchup"):
        validate_game_outcomes(sample_games)

def test_snapshot_parquet_failure_cleanup(
    monkeypatch,
    tmp_path,
    sample_games,
):
    def fail_parquet(*args, **kwargs):
        raise OSError("Simulated Parquet write failure")

    monkeypatch.setattr(
        pd.DataFrame,
        "to_parquet",
        fail_parquet,
    )

    with pytest.raises(OSError, match="Simulated"):
        save_snapshot(sample_games, "2024-25", tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_snapshot_metadata_publish_failure_cleanup(
    monkeypatch,
    tmp_path,
    sample_games,
):
    original_replace = os.replace

    def fail_metadata_replace(src, dst):
        if str(dst).endswith(".json"):
            raise OSError("Simulated metadata publish failure")
        return original_replace(src, dst)

    monkeypatch.setattr(
        os,
        "replace",
        fail_metadata_replace,
    )

    with pytest.raises(OSError, match="Simulated"):
        save_snapshot(sample_games, "2024-25", tmp_path)

    assert list(tmp_path.iterdir()) == []
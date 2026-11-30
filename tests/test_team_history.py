
"""Tests for team-perspective game transformation."""

import pandas as pd
import pytest

from nba_pipeline.features.team_history import (
    build_team_history,
)


def make_games():
    return pd.DataFrame([
        {
            "game_id": "001",
            "season": "2024-25",
            "game_date": "2024-10-22",
            "home_team_id": 1,
            "away_team_id": 2,
            "home_points": 110,
            "away_points": 100,
            "home_win": 1,
        },
        {
            "game_id": "002",
            "season": "2024-25",
            "game_date": "2024-10-24",
            "home_team_id": 2,
            "away_team_id": 1,
            "home_points": 105,
            "away_points": 115,
            "home_win": 0,
        },
    ])


def test_two_rows_per_game():
    result = build_team_history(make_games())
    assert len(result) == 4


def test_home_team_perspective():
    result = build_team_history(make_games())
    row = result[
        (result["game_id"] == "001")
        & (result["team_id"] == 1)
    ].iloc[0]

    assert row["is_home"] == 1
    assert row["win"] == 1
    assert row["points_scored"] == 110
    assert row["points_allowed"] == 100
    assert row["point_margin"] == 10


def test_away_team_perspective():
    result = build_team_history(make_games())
    row = result[
        (result["game_id"] == "001")
        & (result["team_id"] == 2)
    ].iloc[0]

    assert row["is_home"] == 0
    assert row["win"] == 0
    assert row["point_margin"] == -10


def test_duplicate_game_rejected():
    games = make_games()
    games.loc[1, "game_id"] = "001"

    with pytest.raises(ValueError, match="Duplicate game IDs"):
        build_team_history(games)


def test_same_day_team_duplicate_rejected():
    games = make_games()
    games.loc[1, "game_date"] = "2024-10-22"

    with pytest.raises(ValueError, match="Multiple games"):
        build_team_history(games)


def test_input_not_modified():
    games = make_games()
    original = games.copy(deep=True)

    build_team_history(games)

    pd.testing.assert_frame_equal(games, original)

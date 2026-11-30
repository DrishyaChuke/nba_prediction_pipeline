
"""Tests for game-level NBA data transformation."""

import pandas as pd
import pytest

from nba_pipeline.processing.game_level import build_game_level


def make_game(
    home_points=110,
    away_points=100,
    game_level_matchup=False,
):
    home_matchup = "BOS vs. NYK"
    away_matchup = "NYK @ BOS"

    if game_level_matchup:
        home_matchup = "NYK @ BOS"

    return pd.DataFrame([
        {
            "GAME_ID": "0022400001",
            "GAME_DATE": "2024-10-22",
            "TEAM_ID": 1610612738,
            "TEAM_ABBREVIATION": "BOS",
            "MATCHUP": home_matchup,
            "WL": "W" if home_points > away_points else "L",
            "PTS": home_points,
        },
        {
            "GAME_ID": "0022400001",
            "GAME_DATE": "2024-10-22",
            "TEAM_ID": 1610612752,
            "TEAM_ABBREVIATION": "NYK",
            "MATCHUP": away_matchup,
            "WL": "W" if away_points > home_points else "L",
            "PTS": away_points,
        },
    ])


def test_standard_game_transformation():
    result = build_game_level(make_game(), "2024-25")

    assert len(result) == 1
    assert result.loc[0, "home_team_abbreviation"] == "BOS"
    assert result.loc[0, "away_team_abbreviation"] == "NYK"
    assert result.loc[0, "home_points"] == 110
    assert result.loc[0, "away_points"] == 100
    assert result.loc[0, "home_win"] == 1
    assert result.loc[0, "home_margin"] == 10


def test_away_team_wins():
    result = build_game_level(
        make_game(home_points=95, away_points=108),
        "2024-25",
    )

    assert result.loc[0, "home_win"] == 0
    assert result.loc[0, "home_margin"] == -13


def test_repeated_game_level_matchup():
    result = build_game_level(
        make_game(game_level_matchup=True),
        "2025-26",
    )

    assert result.loc[0, "home_team_abbreviation"] == "BOS"
    assert result.loc[0, "away_team_abbreviation"] == "NYK"


def test_inconsistent_game_dates_rejected():
    df = make_game()
    df.loc[1, "GAME_DATE"] = "2024-10-23"

    with pytest.raises(ValueError, match="inconsistent game dates"):
        build_game_level(df, "2024-25")


def test_duplicate_team_game_rejected():
    df = make_game()
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)

    with pytest.raises(ValueError, match="Duplicate team-game"):
        build_game_level(df, "2024-25")


def test_input_not_modified():
    df = make_game()
    original = df.copy(deep=True)

    build_game_level(df, "2024-25")

    pd.testing.assert_frame_equal(df, original)


def test_equal_scores_rejected():
    df = make_game(home_points=100, away_points=100)

    with pytest.raises(
        ValueError,
        match="Invalid winner/loser assignments",
    ):
        build_game_level(df, "2024-25")

def test_equal_scores_with_valid_wl_labels_rejected():
    df = make_game(home_points=100, away_points=100)

    df.loc[0, "WL"] = "W"
    df.loc[1, "WL"] = "L"

    with pytest.raises(
        ValueError,
        match="Winner score must exceed loser score",
    ):
        build_game_level(df, "2024-25")
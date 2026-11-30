import pandas as pd
import pytest

from nba_pipeline.ingestion.team_games import validate_game_outcomes


def make_game(home_matchup, away_matchup):
    return pd.DataFrame([
        {
            "GAME_ID": "0022500147",
            "TEAM_ID": 1,
            "TEAM_ABBREVIATION": "DET",
            "WL": "W",
            "PTS": 122,
            "MATCHUP": home_matchup,
        },
        {
            "GAME_ID": "0022500147",
            "TEAM_ID": 2,
            "TEAM_ABBREVIATION": "DAL",
            "WL": "L",
            "PTS": 110,
            "MATCHUP": away_matchup,
        },
    ])


def test_standard_matchup_format():
    df = make_game("DET vs. DAL", "DAL @ DET")
    validate_game_outcomes(df)


def test_game_level_matchup_format():
    df = make_game("DAL @ DET", "DAL @ DET")
    validate_game_outcomes(df)


def test_inconsistent_matchup_rejected():
    df = make_game("DET vs. DAL", "DET @ DAL")

    with pytest.raises(ValueError, match="inconsistent"):
        validate_game_outcomes(df)


def test_wrong_team_abbreviation_rejected():
    df = make_game("BOS @ DET", "BOS @ DET")

    with pytest.raises(ValueError, match="do not match"):
        validate_game_outcomes(df)


def test_duplicate_vs_format_rejected():
    df = make_game("DET vs. DAL", "DET vs. DAL")

    with pytest.raises(ValueError, match="unsupported"):
        validate_game_outcomes(df)
        
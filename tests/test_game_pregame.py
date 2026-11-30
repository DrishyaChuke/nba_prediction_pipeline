
"""Tests for game-level pregame feature assembly."""

import pandas as pd

from nba_pipeline.features.game_pregame import (
    build_game_pregame_features,
)


def make_games(n=12):
    rows = []

    for i in range(n):
        rows.append({
            "game_id": f"G{i:03d}",
            "season": "2024-25",
            "game_date": pd.Timestamp("2024-10-01")
            + pd.Timedelta(days=i * 2),
            "home_team_id": 1,
            "away_team_id": 2,
            "home_points": 110 + i,
            "away_points": 100,
            "home_win": 1,
            "home_margin": 10 + i,
        })

    return pd.DataFrame(rows)


def test_one_row_per_game():
    games = make_games()
    result = build_game_pregame_features(games)

    assert len(result) == len(games)
    assert result["game_id"].is_unique


def test_expected_column_count():
    result = build_game_pregame_features(make_games())

    assert len(result.columns) == 31


def test_home_and_away_history():
    result = build_game_pregame_features(make_games())

    sixth = result.iloc[5]

    assert sixth["home_games_played_before"] == 5
    assert sixth["away_games_played_before"] == 5
    assert sixth["home_win_pct_last_5"] == 1.0
    assert sixth["away_win_pct_last_5"] == 0.0


def test_first_game_missing_history():
    result = build_game_pregame_features(make_games())

    first = result.iloc[0]

    assert pd.isna(first["home_win_pct_last_5"])
    assert pd.isna(first["away_win_pct_last_5"])


def test_current_game_results_do_not_leak():
    games = make_games()
    baseline = build_game_pregame_features(games)

    modified_games = games.copy()
    modified_games.loc[10, "home_points"] = 200
    modified_games.loc[10, "home_margin"] = 100

    changed = build_game_pregame_features(modified_games)

    feature_columns = [
        col for col in baseline.columns
        if col.startswith(("home_", "away_"))
        and col not in {
            "home_team_id", "away_team_id",
            "home_points", "away_points",
            "home_win", "home_margin",
        }
    ]

    pd.testing.assert_series_equal(
        baseline.loc[10, feature_columns],
        changed.loc[10, feature_columns],
    )


def test_future_results_do_not_change_past_features():
    games = make_games()
    baseline = build_game_pregame_features(games)

    modified_games = games.copy()
    modified_games.loc[10, "home_points"] = 200
    modified_games.loc[10, "home_margin"] = 100

    changed = build_game_pregame_features(modified_games)

    past = baseline["game_date"] < games.loc[10, "game_date"]

    pd.testing.assert_frame_equal(
        baseline.loc[past].reset_index(drop=True),
        changed.loc[past].reset_index(drop=True),
    )

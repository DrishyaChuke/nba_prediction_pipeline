
"""Tests for leakage-safe rolling team features."""

import pandas as pd
import pytest

from nba_pipeline.features.rolling_team import (
    build_rolling_team_features,
)


def make_history(n=12):
    rows = []

    for i in range(n):
        scored = 100 + i
        allowed = 90

        rows.append({
            "game_id": f"G{i:03d}",
            "season": "2024-25",
            "game_date": pd.Timestamp("2024-10-01")
            + pd.Timedelta(days=i * 2),
            "team_id": 1,
            "opponent_id": 2,
            "is_home": 1,
            "points_scored": scored,
            "points_allowed": allowed,
            "win": 1,
            "point_margin": scored - allowed,
        })

    return pd.DataFrame(rows)


def test_first_game_has_no_history():
    result = build_rolling_team_features(make_history())
    first = result.iloc[0]

    assert first["games_played_before"] == 0
    assert pd.isna(first["win_pct_last_5"])
    assert pd.isna(first["rest_days"])


def test_five_game_window():
    result = build_rolling_team_features(make_history())
    sixth = result.iloc[5]

    assert sixth["games_played_before"] == 5
    assert sixth["win_pct_last_5"] == 1.0
    assert sixth["avg_pts_last_5"] == 102.0


def test_ten_game_window():
    result = build_rolling_team_features(make_history())
    eleventh = result.iloc[10]

    assert eleventh["win_pct_last_10"] == 1.0
    assert eleventh["avg_pts_last_10"] == 104.5


def test_current_game_excluded():
    history = make_history()

    baseline = build_rolling_team_features(history)

    changed = history.copy()
    changed.loc[10, "points_scored"] = 200
    changed.loc[10, "point_margin"] = 110

    modified = build_rolling_team_features(changed)

    assert (
        baseline.loc[10, "avg_pts_last_10"]
        == modified.loc[10, "avg_pts_last_10"]
    )


def test_rest_days():
    result = build_rolling_team_features(make_history())

    assert result.iloc[1]["rest_days"] == 1
    assert result.iloc[1]["back_to_back"] == 0


def test_season_reset():
    history = make_history(6)
    new_season = history.iloc[[0]].copy()

    new_season["season"] = "2025-26"
    new_season["game_id"] = "NEW"
    new_season["game_date"] = pd.Timestamp("2025-10-01")

    combined = pd.concat(
        [history, new_season],
        ignore_index=True,
    )

    result = build_rolling_team_features(combined)
    row = result[result["game_id"] == "NEW"].iloc[0]

    assert row["games_played_before"] == 0
    assert pd.isna(row["win_pct_last_5"])
    assert pd.isna(row["rest_days"])


def test_duplicate_team_date_rejected():
    history = make_history()
    history.loc[1, "game_date"] = history.loc[0, "game_date"]

    with pytest.raises(ValueError, match="Duplicate team/date"):
        build_rolling_team_features(history)


def test_input_not_modified():
    history = make_history()
    original = history.copy(deep=True)

    build_rolling_team_features(history)

    pd.testing.assert_frame_equal(history, original)

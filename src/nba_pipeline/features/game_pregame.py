
"""Assemble leakage-safe game-level pregame features."""

import pandas as pd

from nba_pipeline.features.rolling_team import build_rolling_team_features
from nba_pipeline.features.team_history import build_team_history

TARGET_COLUMNS = [
    "home_win",
    "home_points",
    "away_points",
    "home_margin",
]

IDENTIFIER_COLUMNS = [
    "game_id",
    "season",
    "game_date",
    "home_team_id",
    "away_team_id",
]

TEAM_FEATURE_COLUMNS = [
    "games_played_before",
    "rest_days",
    "back_to_back",
    "win_pct_last_5",
    "avg_pts_last_5",
    "avg_allowed_last_5",
    "avg_margin_last_5",
    "win_pct_last_10",
    "avg_pts_last_10",
    "avg_allowed_last_10",
    "avg_margin_last_10",
]


def build_game_pregame_features(
    games: pd.DataFrame,
) -> pd.DataFrame:
    """Join historical team features to their scheduled games."""
    if games.empty:
        raise ValueError("Game dataset is empty")

    required = set(IDENTIFIER_COLUMNS + TARGET_COLUMNS)
    missing = required - set(games.columns)

    if missing:
        raise ValueError(f"Missing game columns: {sorted(missing)}")

    if games["game_id"].duplicated().any():
        raise ValueError("Duplicate game IDs")

    history = build_team_history(games)
    team_features = build_rolling_team_features(history)

    home = team_features.rename(
        columns={
            "team_id": "home_team_id",
            **{
                col: f"home_{col}"
                for col in TEAM_FEATURE_COLUMNS
            },
        }
    ).drop(columns=["game_date"])

    away = team_features.rename(
        columns={
            "team_id": "away_team_id",
            **{
                col: f"away_{col}"
                for col in TEAM_FEATURE_COLUMNS
            },
        }
    ).drop(columns=["game_date"])

    result = games[
        IDENTIFIER_COLUMNS + TARGET_COLUMNS
    ].copy()

    result = result.merge(
        home,
        on=["game_id", "season", "home_team_id"],
        how="left",
        validate="one_to_one",
        indicator=True,
    )

    if not result["_merge"].eq("both").all():
        raise ValueError("Missing home-team feature records")

    result = result.drop(columns="_merge")

    result = result.merge(
        away,
        on=["game_id", "season", "away_team_id"],
        how="left",
        validate="one_to_one",
        indicator=True,
    )

    if not result["_merge"].eq("both").all():
        raise ValueError("Missing away-team feature records")

    result = result.drop(columns="_merge")

    if len(result) != len(games):
        raise ValueError("Game-level row count changed")

    if result["game_id"].duplicated().any():
        raise ValueError("Duplicate assembled game IDs")

    expected = set(
        IDENTIFIER_COLUMNS
        + TARGET_COLUMNS
        + [f"home_{c}" for c in TEAM_FEATURE_COLUMNS]
        + [f"away_{c}" for c in TEAM_FEATURE_COLUMNS]
    )

    if set(result.columns) != expected:
        raise ValueError("Unexpected assembled feature schema")

    return result.sort_values(
        ["game_date", "game_id"]
    ).reset_index(drop=True)

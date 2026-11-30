
"""Create team-perspective records from historical NBA games."""

import pandas as pd

REQUIRED_COLUMNS = {
    "game_id",
    "season",
    "game_date",
    "home_team_id",
    "away_team_id",
    "home_points",
    "away_points",
    "home_win",
}

TEAM_HISTORY_COLUMNS = [
    "game_id",
    "season",
    "game_date",
    "team_id",
    "opponent_id",
    "is_home",
    "points_scored",
    "points_allowed",
    "win",
    "point_margin",
]


def build_team_history(games: pd.DataFrame) -> pd.DataFrame:
    """Convert one game row into two team-perspective rows.

    This is a historical results table, NOT a pregame feature table.
    """
    if games.empty:
        raise ValueError("Game dataset is empty")

    missing = REQUIRED_COLUMNS - set(games.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    if games[list(REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError("Required game columns contain nulls")

    if games["game_id"].duplicated().any():
        raise ValueError("Duplicate game IDs")

    if not games["home_win"].isin([0, 1]).all():
        raise ValueError("Invalid home-win values")

    if not games["home_team_id"].ne(
        games["away_team_id"]
    ).all():
        raise ValueError("Home and away teams must differ")

    dates = pd.to_datetime(games["game_date"], errors="coerce")
    if dates.isna().any():
        raise ValueError("Invalid game dates")

    home = pd.DataFrame({
        "game_id": games["game_id"],
        "season": games["season"],
        "game_date": dates,
        "team_id": games["home_team_id"],
        "opponent_id": games["away_team_id"],
        "is_home": 1,
        "points_scored": games["home_points"],
        "points_allowed": games["away_points"],
        "win": games["home_win"],
    })

    away = pd.DataFrame({
        "game_id": games["game_id"],
        "season": games["season"],
        "game_date": dates,
        "team_id": games["away_team_id"],
        "opponent_id": games["home_team_id"],
        "is_home": 0,
        "points_scored": games["away_points"],
        "points_allowed": games["home_points"],
        "win": 1 - games["home_win"],
    })

    history = pd.concat(
        [home, away],
        ignore_index=True,
    )

    history["point_margin"] = (
        history["points_scored"] - history["points_allowed"]
    )

    history = history[TEAM_HISTORY_COLUMNS].copy()

    if history.duplicated(["game_id", "team_id"]).any():
        raise ValueError("Duplicate team-game records")

    if history.duplicated(
        ["season", "game_date", "team_id"]
    ).any():
        raise ValueError(
            "Multiple games for the same team on one date"
        )

    if not history["points_scored"].gt(
        history["points_allowed"]
    ).eq(history["win"].astype(bool)).all():
        raise ValueError("Scores and win labels disagree")

    if len(history) != 2 * len(games):
        raise ValueError("Team-history row count mismatch")

    return history.sort_values(
        ["team_id", "season", "game_date", "game_id"]
    ).reset_index(drop=True)

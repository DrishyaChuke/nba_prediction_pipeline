
"""Transform validated NBA team-game records into one row per game."""

import re

import pandas as pd

from nba_pipeline.ingestion.team_games import (
    validate_game_outcomes,
    validate_team_games,
)

MATCHUP_PATTERN = re.compile(r"^([A-Z]{2,3}) (vs\.|@) ([A-Z]{2,3})$")

GAME_COLUMNS = [
    "game_id",
    "season",
    "game_date",
    "home_team_id",
    "away_team_id",
    "home_team_abbreviation",
    "away_team_abbreviation",
    "home_points",
    "away_points",
    "home_win",
    "home_margin",
]


def build_game_level(df: pd.DataFrame, season: str) -> pd.DataFrame:
    """Convert one season of team-game rows to one row per game.

    The output contains historical targets, not pregame features.
    The input DataFrame is not modified.
    """
    validate_team_games(df)
    validate_game_outcomes(df)

    records = []

    for game_id, game in df.groupby("GAME_ID", sort=False):
        rows = game.to_dict("records")

        match = MATCHUP_PATTERN.fullmatch(str(rows[0]["MATCHUP"]))
        if match is None:
            raise ValueError(f"Game {game_id}: invalid matchup")

        left, separator, right = match.groups()
        home_abbr = left if separator == "vs." else right
        away_abbr = right if separator == "vs." else left

        home_rows = [
            row for row in rows
            if row["TEAM_ABBREVIATION"] == home_abbr
        ]
        away_rows = [
            row for row in rows
            if row["TEAM_ABBREVIATION"] == away_abbr
        ]

        if len(home_rows) != 1 or len(away_rows) != 1:
            raise ValueError(f"Game {game_id}: cannot resolve home/away")

        home = home_rows[0]
        away = away_rows[0]

        home_date = pd.to_datetime(home["GAME_DATE"], errors="coerce")
        away_date = pd.to_datetime(away["GAME_DATE"], errors="coerce")

        if pd.isna(home_date) or pd.isna(away_date):
            raise ValueError(f"Game {game_id}: invalid game date")

        if home_date != away_date:
            raise ValueError(f"Game {game_id}: inconsistent game dates")

        home_points = int(home["PTS"])
        away_points = int(away["PTS"])

        if home_points != float(home["PTS"]):
            raise ValueError(f"Game {game_id}: non-integer home score")

        if away_points != float(away["PTS"]):
            raise ValueError(f"Game {game_id}: non-integer away score")

        records.append({
            "game_id": str(game_id),
            "season": season,
            "game_date": home_date,
            "home_team_id": int(home["TEAM_ID"]),
            "away_team_id": int(away["TEAM_ID"]),
            "home_team_abbreviation": home_abbr,
            "away_team_abbreviation": away_abbr,
            "home_points": home_points,
            "away_points": away_points,
            "home_win": int(home["WL"] == "W"),
            "home_margin": home_points - away_points,
        })

    result = pd.DataFrame.from_records(records, columns=GAME_COLUMNS)

    if result["game_id"].duplicated().any():
        raise ValueError("Duplicate game IDs in transformed dataset")

    if not (
        (result["home_margin"] > 0)
        == result["home_win"].astype(bool)
    ).all():
        raise ValueError("Home-win and margin targets disagree")

    return result.sort_values(
        ["game_date", "game_id"]
    ).reset_index(drop=True)


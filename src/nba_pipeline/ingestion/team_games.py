
"""Ingest NBA regular-season team game logs."""

import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from nba_api.stats.endpoints import LeagueGameFinder

logger = logging.getLogger(__name__)

SOURCE = "NBA.com Stats"
ENDPOINT = "LeagueGameFinder"

REQUIRED_COLUMNS = {
    "GAME_ID",
    "GAME_DATE",
    "TEAM_ID",
    "TEAM_ABBREVIATION",
    "MATCHUP",
    "WL",
    "PTS",
}


def fetch_team_games(
    season: str,
    timeout: int = 30,
) -> pd.DataFrame:
    """Fetch one NBA regular season of team-game logs."""
    logger.info("Fetching NBA team games for %s", season)

    try:
        response = LeagueGameFinder(
            league_id_nullable="00",
            season_nullable=season,
            season_type_nullable="Regular Season",
            timeout=timeout,
        )
        frames = response.get_data_frames()
    except Exception:
        logger.exception("NBA API request failed")
        raise

    if not frames:
        raise ValueError("NBA API returned no result tables")

    return frames[0]


def validate_team_games(
    df: pd.DataFrame,
    expected_games: int | None = None,
) -> None:
    """Validate basic structural integrity."""
    if df.empty:
        raise ValueError("Dataset is empty")

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    if df[list(REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError("Required columns contain null values")

    if df.duplicated(["GAME_ID", "TEAM_ID"]).any():
        raise ValueError("Duplicate team-game records found")

    game_counts = df.groupby("GAME_ID").size()
    if not game_counts.eq(2).all():
        raise ValueError("Every game must have two team rows")

    teams_per_game = df.groupby("GAME_ID")["TEAM_ID"].nunique()
    if not teams_per_game.eq(2).all():
        raise ValueError("Every game must have two distinct teams")

    if not df["WL"].isin(["W", "L"]).all():
        raise ValueError("Invalid win/loss values found")

    scores = pd.to_numeric(df["PTS"], errors="coerce")
    if scores.isna().any() or scores.lt(0).any():
        raise ValueError("Invalid scores found")

    if expected_games is not None:
        actual_games = df["GAME_ID"].nunique()
        if actual_games != expected_games:
            raise ValueError(
                f"Expected {expected_games} games, "
                f"found {actual_games}"
            )

    logger.info(
        "Validation passed: %s rows, %s games",
        len(df),
        df["GAME_ID"].nunique(),
    )


def validate_game_outcomes(df: pd.DataFrame) -> None:
    """Validate paired team results, scores and home/away labels."""
    required = {"GAME_ID", "TEAM_ID", "WL", "PTS", "MATCHUP"}
    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing outcome columns: {sorted(missing)}"
        )

    if df[list(required)].isna().any().any():
        raise ValueError("Outcome columns contain null values")

    if df.duplicated(["GAME_ID", "TEAM_ID"]).any():
        raise ValueError("Duplicate team-game records found")

    game_counts = df.groupby("GAME_ID").size()
    if not game_counts.eq(2).all():
        raise ValueError("Every game must have two team rows")

    teams_per_game = df.groupby("GAME_ID")["TEAM_ID"].nunique()
    if not teams_per_game.eq(2).all():
        raise ValueError("Every game must have two distinct teams")

    results = df.groupby("GAME_ID")["WL"].agg(list)

    invalid_results = results[
        ~results.apply(lambda values: sorted(values) == ["L", "W"])
    ]

    if not invalid_results.empty:
        raise ValueError(
            f"Invalid winner/loser assignments in "
            f"{len(invalid_results)} games"
        )

    scores = pd.to_numeric(df["PTS"], errors="coerce")

    if scores.isna().any() or scores.lt(0).any():
        raise ValueError("Invalid game scores")

    scored = df.assign(_validated_pts=scores)

    winners = scored[scored["WL"] == "W"].set_index("GAME_ID")
    losers = scored[scored["WL"] == "L"].set_index("GAME_ID")

    score_pairs = winners[["_validated_pts"]].join(
    losers[["_validated_pts"]],
    suffixes=("_winner", "_loser"),
    how="inner",
    )

    if not score_pairs["_validated_pts_winner"].gt(
        score_pairs["_validated_pts_loser"]
    ).all():
        raise ValueError("Winner score must exceed loser score")

    matchups = df["MATCHUP"].astype(str)
    home = matchups.str.contains(" vs. ", regex=False)
    away = matchups.str.contains(" @ ", regex=False)

    if not (home ^ away).all():
        raise ValueError("Invalid home/away matchup format")

    locations = df.assign(_home=home).groupby("GAME_ID")["_home"].sum()

    if not locations.eq(1).all():
        raise ValueError("Every game must have one home and one away team")

    logger.info(
        "Game-outcome validation passed: %s games",
        df["GAME_ID"].nunique(),
    )


def save_snapshot(
    df: pd.DataFrame,
    season: str,
    output_dir: Path,
) -> Path:
    """Save a retrieved table and provenance metadata."""
    output_dir.mkdir(parents=True, exist_ok=True)

    destination = output_dir / f"team_games_{season}.parquet"
    metadata_path = output_dir / f"team_games_{season}.json"

    if destination.exists() or metadata_path.exists():
        raise FileExistsError(
            f"Snapshot already exists for {season}"
        )

    retrieved_at = datetime.now(UTC).isoformat()

    metadata = {
        "source": SOURCE,
        "endpoint": ENDPOINT,
        "season": season,
        "season_type": "Regular Season",
        "retrieved_at_utc": retrieved_at,
        "rows": len(df),
        "columns": df.columns.tolist(),
        "unique_games": int(df["GAME_ID"].nunique()),
        "validation": "basic_structural_checks_passed",
    }

    df.to_parquet(destination, index=False)
    metadata_path.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    logger.info("Saved snapshot: %s", destination)
    return destination

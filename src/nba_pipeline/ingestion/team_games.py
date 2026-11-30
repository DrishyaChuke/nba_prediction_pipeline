
"""Ingest NBA regular-season team game logs."""

import json
import logging
import os
import tempfile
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
        
    # Validate matchup strings and infer home/away assignments.
    # Supported formats:
    # 1. Team-relative:
    #       Home: DET vs. DAL
    #       Away: DAL @ DET
    # 2. Game-level:
    #       Both rows: DAL @ DET

    if "TEAM_ABBREVIATION" not in df.columns:
        raise ValueError("Missing TEAM_ABBREVIATION column")

    if df["TEAM_ABBREVIATION"].isna().any():
        raise ValueError("Null team abbreviations found")

    import re

    pattern = re.compile(
        r"^([A-Z]{2,3}) (vs\.|@) ([A-Z]{2,3})$"
    )

    for game_id, game in df.groupby("GAME_ID"):
        rows = game.to_dict("records")

        abbreviations = {
            row["TEAM_ABBREVIATION"] for row in rows
        }

        if len(abbreviations) != 2:
            raise ValueError(
                f"Game {game_id}: expected two distinct team abbreviations"
            )

        parsed = []

        for row in rows:
            match = pattern.fullmatch(row["MATCHUP"])

            if match is None:
                raise ValueError(
                    f"Game {game_id}: invalid matchup {row['MATCHUP']!r}"
                )

            left, separator, right = match.groups()

            if {left, right} != abbreviations:
                raise ValueError(
                    f"Game {game_id}: matchup teams do not match "
                    "the recorded teams"
                )

            home_team = left if separator == "vs." else right
            away_team = right if separator == "vs." else left

            parsed.append({
                "team": row["TEAM_ABBREVIATION"],
                "home": home_team,
                "away": away_team,
                "separator": separator,
                "matchup": row["MATCHUP"],
            })

        # Both rows must describe the same home/away assignment.
        assignments = {
            (item["home"], item["away"]) for item in parsed
        }

        if len(assignments) != 1:
            raise ValueError(
                f"Game {game_id}: inconsistent home/away assignments"
            )

        home_team, away_team = next(iter(assignments))

        # A standard pair has a home-relative and away-relative row.
        standard_format = (
            sum(
                item["separator"] == "vs."
                for item in parsed
            ) == 1
            and all(
                (
                    item["team"] == item["home"]
                    and item["separator"] == "vs."
                )
                or (
                    item["team"] == item["away"]
                    and item["separator"] == "@"
                )
                for item in parsed
            )
        )

        # Some NBA records repeat the same game-level matchup
        # on both team rows.
        game_level_format = (
            parsed[0]["matchup"] == parsed[1]["matchup"]
            and parsed[0]["separator"] == "@"
            and parsed[1]["separator"] == "@"
        )

        if not (standard_format or game_level_format):
            raise ValueError(
                f"Game {game_id}: unsupported matchup representation"
            )
    logger.info(
        "Game-outcome validation passed: %s games",
        df["GAME_ID"].nunique(),
    )



def save_snapshot(
    df: pd.DataFrame,
    season: str,
    output_dir: Path,
) -> Path:
    """Save a retrieved table and provenance metadata safely."""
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

    temp_parquet = None
    temp_metadata = None
    published_parquet = False
    published_metadata = False

    try:
        # Prepare temporary files in the destination directory.
        with tempfile.NamedTemporaryFile(
            dir=output_dir,
            suffix=".parquet.tmp",
            delete=False,
        ) as file:
            temp_parquet = Path(file.name)

        with tempfile.NamedTemporaryFile(
            dir=output_dir,
            suffix=".json.tmp",
            delete=False,
        ) as file:
            temp_metadata = Path(file.name)

        # Write both files before publishing either.
        df.to_parquet(temp_parquet, index=False)
        temp_metadata.write_text(
            json.dumps(metadata, indent=2),
            encoding="utf-8",
        )

        # Refuse to publish if a snapshot appeared meanwhile.
        if destination.exists() or metadata_path.exists():
            raise FileExistsError(
                f"Snapshot already exists for {season}"
            )

        # Publish completed files.
        os.replace(temp_parquet, destination)
        published_parquet = True

        os.replace(temp_metadata, metadata_path)
        published_metadata = True

    except Exception:
        # Remove only files published by this attempt.
        if published_parquet:
            destination.unlink(missing_ok=True)

        if published_metadata:
            metadata_path.unlink(missing_ok=True)

        raise

    finally:
        # Clean up temporary files if they still exist.
        if temp_parquet is not None:
            temp_parquet.unlink(missing_ok=True)

        if temp_metadata is not None:
            temp_metadata.unlink(missing_ok=True)

    logger.info("Saved snapshot: %s", destination)
    return destination


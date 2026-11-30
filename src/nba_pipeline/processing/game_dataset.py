
"""Build and publish the historical game-level dataset."""

import hashlib
import json
import logging
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from nba_pipeline.processing.game_level import (
    GAME_COLUMNS,
    build_game_level,
)

logger = logging.getLogger(__name__)

SEASONS = [
    f"{year}-{str(year + 1)[-2:]}"
    for year in range(2015, 2026)
]

EXPECTED_GAMES = dict.fromkeys(SEASONS, 1230)
EXPECTED_GAMES["2019-20"] = 1059
EXPECTED_GAMES["2020-21"] = 1080

DATASET_NAME = "games_2015-16_to_2025-26"


def sha256_file(path: Path) -> str:
    """Calculate the SHA-256 digest of a source file."""
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def validate_processed_games(df: pd.DataFrame) -> None:
    """Validate the combined historical game-level table."""
    if df.empty:
        raise ValueError("Processed dataset is empty")

    if list(df.columns) != GAME_COLUMNS:
        raise ValueError("Processed dataset schema mismatch")

    if df[GAME_COLUMNS].isna().any().any():
        raise ValueError("Processed dataset contains null values")

    if df.duplicated(["season", "game_id"]).any():
        raise ValueError("Duplicate season/game identifiers")

    if not df["season"].isin(SEASONS).all():
        raise ValueError("Unexpected season values")

    counts = df.groupby("season").size().to_dict()
    if counts != EXPECTED_GAMES:
        raise ValueError(f"Season counts mismatch: {counts}")

    if not df["home_team_id"].ne(df["away_team_id"]).all():
        raise ValueError("Identical home and away teams")

    if not df["home_win"].isin([0, 1]).all():
        raise ValueError("Invalid home-win targets")

    if not (
        (df["home_points"] - df["away_points"])
        == df["home_margin"]
    ).all():
        raise ValueError("Point-margin mismatch")

    if not (
        (df["home_margin"] > 0)
        == df["home_win"].astype(bool)
    ).all():
        raise ValueError("Home-win target mismatch")


def build_historical_dataset(
    raw_dir: Path,
) -> tuple[pd.DataFrame, list[dict]]:
    """Transform all season snapshots and collect provenance."""
    frames = []
    sources = []

    for season in SEASONS:
        parquet_path = raw_dir / f"team_games_{season}.parquet"
        metadata_path = raw_dir / f"team_games_{season}.json"

        if not parquet_path.is_file():
            raise FileNotFoundError(parquet_path)

        if not metadata_path.is_file():
            raise FileNotFoundError(metadata_path)

        source_metadata = json.loads(
            metadata_path.read_text(encoding="utf-8")
        )

        if source_metadata.get("season") != season:
            raise ValueError(f"{season}: source metadata mismatch")

        raw = pd.read_parquet(parquet_path)

        expected = EXPECTED_GAMES[season]
        if len(raw) != expected * 2:
            raise ValueError(f"{season}: unexpected raw row count")

        if source_metadata.get("rows") != len(raw):
            raise ValueError(f"{season}: metadata row-count mismatch")

        if source_metadata.get("unique_games") != expected:
            raise ValueError(f"{season}: metadata game-count mismatch")

        games = build_game_level(raw, season)

        if len(games) != expected:
            raise ValueError(f"{season}: unexpected game count")

        frames.append(games)

        sources.append({
            "season": season,
            "parquet_path": parquet_path.as_posix(),
            "metadata_path": metadata_path.as_posix(),
            "parquet_sha256": sha256_file(parquet_path),
            "metadata_sha256": sha256_file(metadata_path),
            "source": source_metadata.get("source"),
            "endpoint": source_metadata.get("endpoint"),
            "retrieved_at_utc": source_metadata.get(
                "retrieved_at_utc"
            ),
            "raw_rows": len(raw),
            "games": len(games),
        })

        logger.info("Transformed %s: %s games", season, len(games))

    combined = pd.concat(frames, ignore_index=True)
    combined = combined.sort_values(
        ["game_date", "game_id"]
    ).reset_index(drop=True)

    validate_processed_games(combined)

    return combined, sources


def save_processed_dataset(
    df: pd.DataFrame,
    sources: list[dict],
    output_dir: Path,
) -> Path:
    """Publish validated Parquet and provenance without overwriting."""
    validate_processed_games(df)

    if len(sources) != len(SEASONS):
        raise ValueError("Expected provenance for all 11 seasons")

    if {item["season"] for item in sources} != set(SEASONS):
        raise ValueError("Source season coverage mismatch")

    output_dir.mkdir(parents=True, exist_ok=True)

    destination = output_dir / f"{DATASET_NAME}.parquet"
    metadata_path = output_dir / f"{DATASET_NAME}.json"

    if destination.exists() or metadata_path.exists():
        raise FileExistsError("Processed dataset already exists")

    metadata = {
        "dataset": DATASET_NAME,
        "created_at_utc": datetime.now(UTC).isoformat(),
        "transformation": (
            "nba_pipeline.processing.game_level.build_game_level"
        ),
        "season_type": "Regular Season",
        "seasons": SEASONS,
        "rows": len(df),
        "columns": list(df.columns),
        "home_wins": int(df["home_win"].sum()),
        "away_wins": int((1 - df["home_win"]).sum()),
        "validation": "processed_game_checks_passed",
        "sources": sources,
    }

    temp_parquet = None
    temp_metadata = None
    published_parquet = False
    published_metadata = False

    try:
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

        df.to_parquet(temp_parquet, index=False)
        metadata["parquet_sha256"] = sha256_file(temp_parquet)

        temp_metadata.write_text(
            json.dumps(metadata, indent=2),
            encoding="utf-8",
        )

        if destination.exists() or metadata_path.exists():
            raise FileExistsError("Processed dataset already exists")

        os.replace(temp_parquet, destination)
        published_parquet = True

        os.replace(temp_metadata, metadata_path)
        published_metadata = True

    except Exception:
        if published_parquet:
            destination.unlink(missing_ok=True)

        if published_metadata:
            metadata_path.unlink(missing_ok=True)

        raise

    finally:
        if temp_parquet is not None:
            temp_parquet.unlink(missing_ok=True)

        if temp_metadata is not None:
            temp_metadata.unlink(missing_ok=True)

    logger.info("Saved processed dataset: %s", destination)
    return destination


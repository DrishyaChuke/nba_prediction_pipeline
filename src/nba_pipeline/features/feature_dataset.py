
"""Validate and publish the historical pregame feature dataset."""

import hashlib
import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from nba_pipeline.features.game_pregame import (
    IDENTIFIER_COLUMNS,
    TARGET_COLUMNS,
    TEAM_FEATURE_COLUMNS,
    build_game_pregame_features,
)

DATASET_NAME = "team_pregame_features_2015-16_to_2025-26"
EXPECTED_ROWS = 13209
EXPECTED_SEASONS = 11


def sha256_file(path: Path) -> str:
    """Calculate the SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_feature_dataset(df: pd.DataFrame) -> None:
    """Validate the fixed historical feature dataset."""
    expected_columns = (
        IDENTIFIER_COLUMNS
        + TARGET_COLUMNS
        + [f"home_{col}" for col in TEAM_FEATURE_COLUMNS]
        + [f"away_{col}" for col in TEAM_FEATURE_COLUMNS]
    )

    if df.columns.tolist() != expected_columns:
        raise ValueError("Unexpected feature dataset schema")

    if len(df) != EXPECTED_ROWS:
        raise ValueError("Unexpected feature dataset row count")

    if df["season"].nunique() != EXPECTED_SEASONS:
        raise ValueError("Unexpected season coverage")

    if df["game_id"].isna().any() or not df["game_id"].is_unique:
        raise ValueError("Invalid game identifiers")

    required = IDENTIFIER_COLUMNS + TARGET_COLUMNS
    if df[required].isna().any().any():
        raise ValueError("Null identifiers or targets")

    if df["home_team_id"].eq(df["away_team_id"]).any():
        raise ValueError("Identical home and away teams")

    if not df["home_win"].isin([0, 1]).all():
        raise ValueError("Invalid home-win targets")

    if not (
        df["home_points"] - df["away_points"]
        == df["home_margin"]
    ).all():
        raise ValueError("Inconsistent target margins")

    if not (
        df["home_margin"].gt(0)
        == df["home_win"].eq(1)
    ).all():
        raise ValueError("Inconsistent win targets")

    for side in ("home", "away"):
        count = df[f"{side}_games_played_before"]

        if count.isna().any() or count.lt(0).any():
            raise ValueError(f"Invalid {side} history count")

        for window in (5, 10):
            col = f"{side}_win_pct_last_{window}"
            values = df[col]

            if values[count < window].notna().any():
                raise ValueError(f"Early-history leakage: {col}")

            if values[count >= window].isna().any():
                raise ValueError(f"Unexpected missing values: {col}")

            if values.dropna().lt(0).any() or values.dropna().gt(1).any():
                raise ValueError(f"Invalid win percentage: {col}")


def build_feature_dataset(source_path: Path) -> pd.DataFrame:
    """Build and validate features from an existing source file."""
    games = pd.read_parquet(source_path)
    features = build_game_pregame_features(games)
    validate_feature_dataset(features)
    return features


def save_feature_dataset(
    features: pd.DataFrame,
    source_path: Path,
    output_dir: Path,
) -> tuple[Path, Path]:
    """Publish Parquet and provenance without overwriting files."""
    validate_feature_dataset(features)

    if not source_path.is_file():
        raise FileNotFoundError(source_path)

    output_dir.mkdir(parents=True, exist_ok=True)

    parquet_path = output_dir / f"{DATASET_NAME}.parquet"
    manifest_path = output_dir / f"{DATASET_NAME}.json"

    if parquet_path.exists() or manifest_path.exists():
        raise FileExistsError("Feature dataset already exists")

    temporary_paths = []
    published_paths = []

    try:
        with tempfile.NamedTemporaryFile(
            dir=output_dir, suffix=".parquet.tmp", delete=False
        ) as temp:
            temp_parquet = Path(temp.name)
        temporary_paths.append(temp_parquet)

        features.to_parquet(temp_parquet, index=False)

        manifest = {
            "dataset_name": DATASET_NAME,
            "created_at_utc": datetime.now(UTC).isoformat(),
            "source_path": source_path.as_posix(),
            "source_sha256": sha256_file(source_path),
            "source": "NBA.com Stats / LeagueGameFinder",
            "transformation": "build_game_pregame_features",
            "seasons": sorted(features["season"].unique().tolist()),
            "rows": len(features),
            "columns": features.columns.tolist(),
            "feature_columns": [
                f"{side}_{col}"
                for side in ("home", "away")
                for col in TEAM_FEATURE_COLUMNS
            ],
            "target_columns": TARGET_COLUMNS,
            "parquet_sha256": sha256_file(temp_parquet),
            "validation": "passed",
        }

        with tempfile.NamedTemporaryFile(
            dir=output_dir, suffix=".json.tmp", delete=False
        ) as temp:
            temp_json = Path(temp.name)
        temporary_paths.append(temp_json)

        temp_json.write_text(
            json.dumps(manifest, indent=2),
            encoding="utf-8",
        )

        if parquet_path.exists() or manifest_path.exists():
            raise FileExistsError("Feature dataset already exists")

        os.replace(temp_parquet, parquet_path)
        published_paths.append(parquet_path)

        os.replace(temp_json, manifest_path)
        published_paths.append(manifest_path)

        return parquet_path, manifest_path

    except Exception:
        for path in published_paths:
            path.unlink(missing_ok=True)
        raise

    finally:
        for path in temporary_paths:
            path.unlink(missing_ok=True)

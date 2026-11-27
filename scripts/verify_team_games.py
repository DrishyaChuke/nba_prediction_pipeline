
"""Verify the saved 2024-25 team-game snapshot."""

import json
from pathlib import Path

import pandas as pd

from nba_pipeline.ingestion.team_games import validate_team_games

DATA_DIR = Path("data/raw/nba/team_games")
PARQUET_PATH = DATA_DIR / "team_games_2024-25.parquet"
METADATA_PATH = DATA_DIR / "team_games_2024-25.json"


def main() -> None:
    if not PARQUET_PATH.is_file():
        raise FileNotFoundError(PARQUET_PATH)

    if not METADATA_PATH.is_file():
        raise FileNotFoundError(METADATA_PATH)

    df = pd.read_parquet(PARQUET_PATH)
    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))

    validate_team_games(df, expected_games=1230)

    assert len(df) == 2460, "Unexpected number of team-game rows"
    assert metadata["rows"] == len(df), "Metadata row count mismatch"
    assert metadata["columns"] == df.columns.tolist(), (
        "Metadata schema mismatch"
    )
    assert metadata["unique_games"] == df["GAME_ID"].nunique(), (
        "Metadata game count mismatch"
    )

    print("Parquet verification passed")
    print(f"Rows: {len(df)}")
    print(f"Columns: {len(df.columns)}")
    print(f"Unique games: {df['GAME_ID'].nunique()}")
    print(f"Unique teams: {df['TEAM_ID'].nunique()}")
    print(f"Date range: {df['GAME_DATE'].min()} to {df['GAME_DATE'].max()}")
    print(f"Source: {metadata['source']}")
    print(f"Retrieved at: {metadata['retrieved_at_utc']}")


if __name__ == "__main__":
    main()

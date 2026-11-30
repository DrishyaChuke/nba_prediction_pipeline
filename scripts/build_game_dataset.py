
"""Build the combined historical NBA game dataset."""

import argparse
import logging
from pathlib import Path

from nba_pipeline.processing.game_dataset import (
    DATASET_NAME,
    build_historical_dataset,
    save_processed_dataset,
    validate_processed_games,
)

RAW_DIR = Path("data/raw/nba/team_games")
OUTPUT_DIR = Path("data/processed/nba/games")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--write",
        action="store_true",
        help="Publish Parquet and provenance metadata",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    games, sources = build_historical_dataset(RAW_DIR)
    validate_processed_games(games)

    print(f"Seasons: {len(sources)}")
    print(f"Games: {len(games):,}")
    print(f"Home wins: {games['home_win'].sum():,}")
    print(f"Away wins: {(1 - games['home_win']).sum():,}")

    if not args.write:
        print("Dry run successful. No files written.")
        return

    destination = OUTPUT_DIR / f"{DATASET_NAME}.parquet"
    if destination.exists():
        raise FileExistsError(destination)

    path = save_processed_dataset(
        games,
        sources,
        OUTPUT_DIR,
    )
    print(f"Published: {path}")


if __name__ == "__main__":
    main()

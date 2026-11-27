
"""Run a single-season NBA team-game ingestion."""

import logging
from pathlib import Path

from nba_pipeline.ingestion.team_games import (
    fetch_team_games,
    save_snapshot,
    validate_game_outcomes,
    validate_team_games,
)

logger = logging.getLogger(__name__)

SEASON = "2024-25"
EXPECTED_GAMES = 1230
OUTPUT_DIR = Path("data/raw/nba/team_games")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    # Step 1: Fetch data from NBA.com
    df = fetch_team_games(SEASON)

    # Step 2: Validate dataset structure
    validate_team_games(
        df,
        expected_games=EXPECTED_GAMES,
    )

    # Step 3: Validate game outcomes
    validate_game_outcomes(df)

    # Step 4: Save validated data and provenance
    path = save_snapshot(df, SEASON, OUTPUT_DIR)

    logger.info("Ingestion completed: %s", path)


if __name__ == "__main__":
    main()


"""Backfill historical NBA regular-season team-game snapshots."""

import argparse
import logging
import time
from pathlib import Path

from nba_pipeline.ingestion.team_games import (
    fetch_team_games,
    save_snapshot,
    validate_game_outcomes,
    validate_team_games,
)

logger = logging.getLogger(__name__)

from requests.exceptions import ConnectionError as RequestConnectionError
from requests.exceptions import Timeout

OUTPUT_DIR = Path("data/raw/nba/team_games")
MAX_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 5.0

# Completed seasons only for the initial historical backfill.
SEASONS = [
    f"{year}-{str(year + 1)[-2:]}"
    for year in range(2015, 2026)
]

def fetch_with_retry(
    season: str,
    max_attempts: int = MAX_ATTEMPTS,
    retry_delay: float = RETRY_DELAY_SECONDS,
):
    """Retry transient NBA API connection failures."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    for attempt in range(1, max_attempts + 1):
        try:
            return fetch_team_games(season, timeout=30)
        except (Timeout, RequestConnectionError) as exc:
            logger.warning(
                "NBA API request failed for %s (attempt %s/%s): %s",
                season,
                attempt,
                max_attempts,
                exc,
            )
            if attempt == max_attempts:
                raise

            time.sleep(retry_delay * attempt)

def backfill(
    seasons: list[str],
    delay_seconds: float = 3.0,
    requests_started = 0,
) -> None:
    """Fetch and save validated team-game data by season."""
    if delay_seconds < 0:
        raise ValueError("Request delay cannot be negative")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for season in seasons:
        destination = OUTPUT_DIR / f"team_games_{season}.parquet"
        metadata = OUTPUT_DIR / f"team_games_{season}.json"

        if destination.exists() and metadata.exists():
            logger.info("Skipping existing season: %s", season)
            continue

        if destination.exists() or metadata.exists():
            raise FileExistsError(
                f"Incomplete existing snapshot for {season}"
            )

        if requests_started > 0:
            time.sleep(delay_seconds)

        requests_started += 1

        logger.info("Processing season: %s", season)

        df = fetch_with_retry(season)

        # Do not enforce a universal 1,230-game count:
        # season lengths can differ.
        validate_team_games(df)
        validate_game_outcomes(df)

        saved_path = save_snapshot(df, season, OUTPUT_DIR)

        logger.info(
            "Saved %s: %s rows, %s games -> %s",
            season,
            len(df),
            df["GAME_ID"].nunique(),
            saved_path,
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Backfill NBA regular-season team games"
    )
    parser.add_argument(
        "--season",
        choices=SEASONS,
        help="Process one season; default is all completed seasons",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=3.0,
        help="Delay between season requests in seconds",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    seasons = [args.season] if args.season else SEASONS
    backfill(seasons, delay_seconds=args.delay)


if __name__ == "__main__":
    main()


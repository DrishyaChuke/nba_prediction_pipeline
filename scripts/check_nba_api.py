
import logging
import sys
import time

from nba_api.stats.endpoints import leaguegamefinder

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> int:
    logger.info("Testing NBA API connectivity...")
    logger.info("Endpoint: LeagueGameFinder")
    logger.info("Season: 2024-25")
    logger.info("Season type: Regular Season")

    start = time.perf_counter()

    try:
        response = leaguegamefinder.LeagueGameFinder(
            league_id_nullable="00",
            season_nullable="2024-25",
            season_type_nullable="Regular Season",
            timeout=15,
        )

        frames = response.get_data_frames()
        elapsed = time.perf_counter() - start

        if not frames:
            logger.error("The endpoint returned no result tables.")
            return 1

        df = frames[0]

        logger.info("Request completed in %.2f seconds", elapsed)
        logger.info("Returned rows: %s", len(df))
        logger.info("Returned columns: %s", len(df.columns))
        logger.info("Column names: %s", df.columns.tolist())

        if df.empty:
            logger.warning("The response contains zero rows.")
            return 1

        # Validate the 2024-25 regular-season response.
        expected_columns = {
            "GAME_ID", "GAME_DATE", "TEAM_ID",
            "TEAM_ABBREVIATION", "MATCHUP", "WL", "PTS",
        }

        missing_columns = expected_columns - set(df.columns)
        if missing_columns:
            logger.error("Missing required columns: %s", sorted(missing_columns))
            return 1

        unique_games = df["GAME_ID"].nunique()
        unique_teams = df["TEAM_ID"].nunique()

        duplicate_rows = df.duplicated(
            subset=["GAME_ID", "TEAM_ID"]
        ).sum()

        game_row_counts = df.groupby("GAME_ID").size()
        invalid_games = (game_row_counts != 2).sum()

        missing_required = df[
            ["GAME_ID", "GAME_DATE", "TEAM_ID", "PTS"]
        ].isna().sum()

        logger.info("Unique games: %s", unique_games)
        logger.info("Unique teams: %s", unique_teams)
        logger.info("Duplicate team-game rows: %s", duplicate_rows)
        logger.info("Games without exactly two rows: %s", invalid_games)
        logger.info("Missing required values: %s", missing_required.to_dict())

        checks_passed = (
            len(df) == 2460
            and unique_games == 1230
            and unique_teams == 30
            and duplicate_rows == 0
            and invalid_games == 0
            and missing_required.sum() == 0
        )

        if not checks_passed:
            logger.error("Data completeness checks failed.")
            return 1

        logger.info("Data completeness checks passed.")

        logger.info("Connectivity test passed.")
        return 0

    except Exception:
        logger.exception("NBA API connectivity test failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

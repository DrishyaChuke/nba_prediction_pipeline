
"""Read-only validation of historical game-level transformations."""

from pathlib import Path

import pandas as pd

from nba_pipeline.processing.game_level import build_game_level

RAW_DIR = Path("data/raw/nba/team_games")

EXPECTED_GAMES = {
    f"{year}-{str(year + 1)[-2:]}": 1230
    for year in range(2015, 2026)
}
EXPECTED_GAMES["2019-20"] = 1059
EXPECTED_GAMES["2020-21"] = 1080


def main() -> None:
    all_games = []
    total_raw_rows = 0

    for season, expected in EXPECTED_GAMES.items():
        path = RAW_DIR / f"team_games_{season}.parquet"

        if not path.is_file():
            raise FileNotFoundError(f"Missing snapshot: {path}")

        raw = pd.read_parquet(path)
        games = build_game_level(raw, season)

        if len(raw) != expected * 2:
            raise ValueError(
                f"{season}: expected {expected * 2} raw rows, "
                f"found {len(raw)}"
            )

        if len(games) != expected:
            raise ValueError(
                f"{season}: expected {expected} games, "
                f"found {len(games)}"
            )

        if games["game_id"].nunique() != expected:
            raise ValueError(f"{season}: duplicate game IDs")

        if not games["home_team_id"].ne(
            games["away_team_id"]
        ).all():
            raise ValueError(f"{season}: identical home/away teams")

        if not games["home_win"].isin([0, 1]).all():
            raise ValueError(f"{season}: invalid home-win targets")

        total_raw_rows += len(raw)
        all_games.append(games)

        print(
            f"{season}: PASS | "
            f"{len(raw):,} raw rows | "
            f"{len(games):,} games"
        )

    combined = pd.concat(all_games, ignore_index=True)

    if combined.duplicated(["season", "game_id"]).any():
        raise ValueError("Duplicate season/game identifiers")

    if len(combined) != 13209:
        raise ValueError(
            f"Expected 13,209 total games, found {len(combined)}"
        )

    if total_raw_rows != 26418:
        raise ValueError(
            f"Expected 26,418 raw rows, found {total_raw_rows}"
        )

    print()
    print("HISTORICAL TRANSFORMATION SUMMARY")
    print("-" * 40)
    print(f"Seasons: {len(EXPECTED_GAMES)}")
    print(f"Raw team-game rows: {total_raw_rows:,}")
    print(f"Game-level records: {len(combined):,}")
    print(f"Home wins: {int(combined['home_win'].sum()):,}")
    print(
        f"Away wins: "
        f"{int((1 - combined['home_win']).sum()):,}"
    )
    print("Historical game-level verification passed")


if __name__ == "__main__":
    main()

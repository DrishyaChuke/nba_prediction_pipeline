
"""Audit historical NBA regular-season team-game snapshots."""

import argparse
import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from nba_pipeline.ingestion.team_games import (
    ENDPOINT,
    REQUIRED_COLUMNS,
    SOURCE,
    validate_game_outcomes,
    validate_team_games,
)

logger = logging.getLogger(__name__)

DATA_DIR = Path("data/raw/nba/team_games")
REPORT_PATH = Path("reports/data_quality/team_games_audit.json")

EXPECTED_GAMES = {
    f"{year}-{str(year + 1)[-2:]}": 1230
    for year in range(2015, 2026)
}
EXPECTED_GAMES["2019-20"] = 1059
EXPECTED_GAMES["2020-21"] = 1080


def audit_season(season: str, folder: Path) -> dict:
    """Audit one season without modifying its raw files."""
    parquet_path = folder / f"team_games_{season}.parquet"
    metadata_path = folder / f"team_games_{season}.json"

    result = {
        "season": season,
        "status": "PASS",
        "errors": [],
        "warnings": [],
    }

    def fail(message: str) -> None:
        result["errors"].append(message)
        result["status"] = "FAIL"

    if not parquet_path.is_file():
        fail("Missing Parquet snapshot")
    if not metadata_path.is_file():
        fail("Missing JSON metadata")

    if result["errors"]:
        return result

    try:
        df = pd.read_parquet(parquet_path)
    except (OSError, ValueError, ImportError, TypeError) as exc:
        fail(f"Cannot read Parquet: {exc}")
        return result

    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if not isinstance(metadata, dict):
            raise TypeError("Metadata must be a JSON object")
    except (OSError, ValueError, TypeError) as exc:
        fail(f"Cannot read metadata: {exc}")
        return result

    result["rows"] = len(df)
    result["unique_games"] = int(df["GAME_ID"].nunique()) if "GAME_ID" in df else None
    result["unique_teams"] = int(df["TEAM_ID"].nunique()) if "TEAM_ID" in df else None
    result["columns"] = df.columns.tolist()

    missing_columns = sorted(REQUIRED_COLUMNS - set(df.columns))
    result["missing_required_columns"] = missing_columns

    if missing_columns:
        fail(f"Missing required columns: {missing_columns}")
    else:
        result["required_column_nulls"] = {
            column: int(df[column].isna().sum())
            for column in sorted(REQUIRED_COLUMNS)
        }

        try:
            validate_team_games(
                df, expected_games=EXPECTED_GAMES[season]
            )
        except (ValueError, TypeError, KeyError) as exc:
            fail(f"Structural validation: {exc}")

        try:
            validate_game_outcomes(df)
        except (ValueError, TypeError, KeyError) as exc:
            fail(f"Outcome validation: {exc}")

    if result["unique_teams"] != 30:
        fail(f"Expected 30 teams, found {result['unique_teams']}")

    expected_metadata = {
        "source": SOURCE,
        "endpoint": ENDPOINT,
        "season": season,
        "season_type": "Regular Season",
        "rows": len(df),
        "columns": df.columns.tolist(),
        "unique_games": result["unique_games"],
    }

    for key, expected in expected_metadata.items():
        if metadata.get(key) != expected:
            fail(f"Metadata mismatch: {key}")

    retrieved_at = metadata.get("retrieved_at_utc")
    if not isinstance(retrieved_at, str) or not retrieved_at.strip():
        fail("Missing retrieval timestamp")
    else:
        try:
            parsed = datetime.fromisoformat(retrieved_at)
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                fail("Retrieval timestamp lacks timezone")
        except ValueError:
            fail("Invalid retrieval timestamp")

    if "GAME_DATE" in df and not df.empty:
        dates = pd.to_datetime(df["GAME_DATE"], errors="coerce")
        result["invalid_game_dates"] = int(dates.isna().sum())

        if dates.isna().any():
            fail("Invalid game dates")
        else:
            result["first_game_date"] = dates.min().date().isoformat()
            result["last_game_date"] = dates.max().date().isoformat()

            start_year = int(season[:4])
            start = pd.Timestamp(start_year, 7, 1)

            # The 2019-20 regular season resumed in the Orlando bubble
            # and continued into August 2020.
            if season == "2019-20":
                end = pd.Timestamp(2020, 9, 1)
            else:
                end = pd.Timestamp(start_year + 1, 7, 1)

            if not dates.between(start, end, inclusive="left").all():
                fail("Game dates outside season-year boundaries")

    return result


def audit_all(folder: Path) -> dict:
    """Audit expected seasons and identify unexpected snapshots."""
    results = [
        audit_season(season, folder)
        for season in EXPECTED_GAMES
    ]

    expected_names = {
        f"team_games_{season}.parquet"
        for season in EXPECTED_GAMES
    } | {
        f"team_games_{season}.json"
        for season in EXPECTED_GAMES
    }

    unexpected_files = sorted(
        path.name
        for path in folder.glob("team_games_*")
        if path.name not in expected_names
    )

    if unexpected_files:
        results.append({
            "season": "unexpected_files",
            "status": "FAIL",
            "errors": [f"Unexpected files: {unexpected_files}"],
        })

    # Compare column names and order across successfully read snapshots.
    schemas = [
        (item["season"], item["columns"])
        for item in results
        if "columns" in item
    ]

    if schemas:
        baseline_season, baseline_columns = schemas[0]

        for season, columns in schemas[1:]:
            if columns != baseline_columns:
                item = next(r for r in results if r["season"] == season)
                item["status"] = "FAIL"
                item["errors"].append(
                    f"Schema differs from {baseline_season}"
                )

    passed = sum(item["status"] == "PASS" for item in results)
    failed = sum(item["status"] == "FAIL" for item in results)

    return {
        "audit_timestamp_utc": datetime.now(UTC).isoformat(),
        "expected_seasons": len(EXPECTED_GAMES),
        "passed": passed,
        "failed": failed,
        "total_games": sum(
            item.get("unique_games") or 0 for item in results
        ),
        "total_rows": sum(
            item.get("rows") or 0 for item in results
        ),
        "seasons": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--report", type=Path, default=REPORT_PATH)
    args = parser.parse_args()

    logging.basicConfig(level=logging.WARNING)

    report = audit_all(args.data_dir)

    for item in report["seasons"]:
        print(f"{item['season']}: {item['status']}")
        for error in item["errors"]:
            print(f"  ERROR: {error}")

    print(f"\nPassed: {report['passed']}")
    print(f"Failed: {report['failed']}")
    print(f"Total games: {report['total_games']:,}")
    print(f"Total rows: {report['total_rows']:,}")

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )
    print(f"Report: {args.report}")

    return 1 if report["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())

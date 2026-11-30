
import json

import pandas as pd

from scripts.audit_team_games import EXPECTED_GAMES, audit_season


def sample_games():
    return pd.DataFrame([
        {
            "GAME_ID": "001",
            "GAME_DATE": "2024-10-22",
            "TEAM_ID": 1,
            "TEAM_ABBREVIATION": "AAA",
            "MATCHUP": "AAA vs. BBB",
            "WL": "W",
            "PTS": 110,
        },
        {
            "GAME_ID": "001",
            "GAME_DATE": "2024-10-22",
            "TEAM_ID": 2,
            "TEAM_ABBREVIATION": "BBB",
            "MATCHUP": "BBB @ AAA",
            "WL": "L",
            "PTS": 100,
        },
    ])


def test_missing_snapshot_fails(tmp_path):
    result = audit_season("2024-25", tmp_path)

    assert result["status"] == "FAIL"
    assert "Missing Parquet snapshot" in result["errors"]
    assert "Missing JSON metadata" in result["errors"]


def test_invalid_game_count_fails(tmp_path):
    df = sample_games()

    df.to_parquet(
        tmp_path / "team_games_2024-25.parquet",
        index=False,
    )

    metadata = {
        "source": "NBA.com Stats",
        "endpoint": "LeagueGameFinder",
        "season": "2024-25",
        "season_type": "Regular Season",
        "rows": len(df),
        "columns": df.columns.tolist(),
        "unique_games": 1,
        "retrieved_at_utc": "2026-11-27T08:42:12+00:00",
    }

    (tmp_path / "team_games_2024-25.json").write_text(
        json.dumps(metadata),
        encoding="utf-8",
    )

    result = audit_season("2024-25", tmp_path)

    assert result["status"] == "FAIL"
    assert any(
        "Expected 1230 games" in error
        for error in result["errors"]
    )

def test_2019_20_expected_game_count():
    assert EXPECTED_GAMES["2019-20"] == 1059
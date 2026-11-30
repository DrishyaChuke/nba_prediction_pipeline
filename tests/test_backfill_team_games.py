
"""Offline tests for the NBA historical backfill."""

from pathlib import Path

import pandas as pd
import pytest
from requests.exceptions import Timeout

import scripts.backfill_team_games as backfill_module


@pytest.fixture
def sample_games():
    return pd.DataFrame(
        [
            {
                "GAME_ID": "001",
                "GAME_DATE": "2015-10-27",
                "TEAM_ID": 1,
                "TEAM_ABBREVIATION": "AAA",
                "MATCHUP": "AAA vs. BBB",
                "WL": "W",
                "PTS": 110,
            },
            {
                "GAME_ID": "001",
                "GAME_DATE": "2015-10-27",
                "TEAM_ID": 2,
                "TEAM_ABBREVIATION": "BBB",
                "MATCHUP": "BBB @ AAA",
                "WL": "L",
                "PTS": 100,
            },
        ]
    )


def test_backfill_saves_valid_season(
    monkeypatch,
    tmp_path,
    sample_games,
):
    monkeypatch.setattr(backfill_module, "OUTPUT_DIR", tmp_path)

    def fake_fetch(season, timeout):
        assert season == "2015-16"
        assert timeout == 30
        return sample_games.copy()

    monkeypatch.setattr(
        backfill_module,
        "fetch_team_games",
        fake_fetch,
    )

    backfill_module.backfill(["2015-16"], delay_seconds=0)

    assert (tmp_path / "team_games_2015-16.parquet").exists()
    assert (tmp_path / "team_games_2015-16.json").exists()


def test_existing_snapshot_is_skipped(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(backfill_module, "OUTPUT_DIR", tmp_path)

    (tmp_path / "team_games_2015-16.parquet").touch()
    (tmp_path / "team_games_2015-16.json").touch()

    def fail_if_called(*args, **kwargs):
        pytest.fail("API should not be called for existing snapshot")

    monkeypatch.setattr(
        backfill_module,
        "fetch_team_games",
        fail_if_called,
    )

    backfill_module.backfill(["2015-16"], delay_seconds=0)


def test_incomplete_snapshot_rejected(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(backfill_module, "OUTPUT_DIR", tmp_path)

    (tmp_path / "team_games_2015-16.parquet").touch()

    with pytest.raises(FileExistsError, match="Incomplete"):
        backfill_module.backfill(["2015-16"], delay_seconds=0)


def test_negative_delay_rejected():
    with pytest.raises(ValueError, match="negative"):
        backfill_module.backfill([], delay_seconds=-1)


def test_invalid_data_not_saved(
    monkeypatch,
    tmp_path,
    sample_games,
):
    monkeypatch.setattr(backfill_module, "OUTPUT_DIR", tmp_path)

    invalid = sample_games.copy()
    invalid.loc[1, "WL"] = "W"

    monkeypatch.setattr(
        backfill_module,
        "fetch_team_games",
        lambda season, timeout: invalid,
    )

    with pytest.raises(ValueError, match="winner/loser"):
        backfill_module.backfill(["2015-16"], delay_seconds=0)

    assert not list(Path(tmp_path).glob("*.parquet"))

def test_fetch_retry_succeeds_after_timeout(monkeypatch):
    attempts = []

    def fake_fetch(season, timeout):
        attempts.append(season)
        if len(attempts) == 1:
            raise Timeout("Temporary timeout")
        return "success"

    monkeypatch.setattr(
        backfill_module,
        "fetch_team_games",
        fake_fetch,
    )
    monkeypatch.setattr(
        backfill_module.time,
        "sleep",
        lambda seconds: None,
    )

    result = backfill_module.fetch_with_retry(
        "2015-16",
        max_attempts=3,
        retry_delay=0,
    )

    assert result == "success"
    assert len(attempts) == 2


def test_fetch_retry_exhaustion(monkeypatch):
    attempts = []

    def fake_fetch(season, timeout):
        attempts.append(season)
        raise Timeout("Persistent timeout")

    monkeypatch.setattr(
        backfill_module,
        "fetch_team_games",
        fake_fetch,
    )
    monkeypatch.setattr(
        backfill_module.time,
        "sleep",
        lambda seconds: None,
    )

    with pytest.raises(Timeout):
        backfill_module.fetch_with_retry(
            "2015-16",
            max_attempts=3,
            retry_delay=0,
        )

    assert len(attempts) == 3


def test_fetch_does_not_retry_validation_errors(monkeypatch):
    attempts = []

    def fake_fetch(season, timeout):
        attempts.append(season)
        raise ValueError("Invalid data")

    monkeypatch.setattr(
        backfill_module,
        "fetch_team_games",
        fake_fetch,
    )

    with pytest.raises(ValueError, match="Invalid data"):
        backfill_module.fetch_with_retry(
            "2015-16",
            max_attempts=3,
            retry_delay=0,
        )

    assert len(attempts) == 1

def test_request_pacing(monkeypatch, tmp_path, sample_games):
    monkeypatch.setattr(backfill_module, "OUTPUT_DIR", tmp_path)

    fetched = []
    sleeps = []

    def fake_fetch(season, timeout):
        fetched.append(season)
        return sample_games.copy()

    monkeypatch.setattr(
        backfill_module,
        "fetch_team_games",
        fake_fetch,
    )
    monkeypatch.setattr(
        backfill_module.time,
        "sleep",
        lambda seconds: sleeps.append(seconds),
    )

    backfill_module.backfill(
        ["2015-16", "2016-17", "2017-18"],
        delay_seconds=3,
    )

    assert fetched == ["2015-16", "2016-17", "2017-18"]
    assert sleeps == [3, 3]
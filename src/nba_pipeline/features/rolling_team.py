
"""Compute leakage-safe pregame statistics from team history."""

import pandas as pd

REQUIRED_COLUMNS = {
    "game_id",
    "season",
    "game_date",
    "team_id",
    "opponent_id",
    "is_home",
    "points_scored",
    "points_allowed",
    "win",
    "point_margin",
}

WINDOWS = (5, 10)


def build_rolling_team_features(
    history: pd.DataFrame,
) -> pd.DataFrame:
    """Build pregame features from strictly earlier game dates.

    Rolling statistics reset each season. Incomplete windows
    remain null. The input DataFrame is not modified.
    """
    if history.empty:
        raise ValueError("Team history is empty")

    missing = REQUIRED_COLUMNS - set(history.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    if history[list(REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError("Required history columns contain nulls")

    if history.duplicated(["game_id", "team_id"]).any():
        raise ValueError("Duplicate team-game records")

    if history.duplicated(
        ["season", "team_id", "game_date"]
    ).any():
        raise ValueError("Duplicate team/date records")

    if not history["win"].isin([0, 1]).all():
        raise ValueError("Invalid win values")

    if not history["is_home"].isin([0, 1]).all():
        raise ValueError("Invalid home/away values")

    if not (
        history["points_scored"] - history["points_allowed"]
        == history["point_margin"]
    ).all():
        raise ValueError("Point-margin mismatch")

    if not (
        (history["point_margin"] > 0)
        == history["win"].astype(bool)
    ).all():
        raise ValueError("Win and margin mismatch")

    result = history.copy()
    result["game_date"] = pd.to_datetime(
        result["game_date"], errors="coerce"
    )

    if result["game_date"].isna().any():
        raise ValueError("Invalid game dates")

    result = result.sort_values(
        ["season", "team_id", "game_date", "game_id"]
    ).reset_index(drop=True)

    groups = result.groupby(
        ["season", "team_id"], sort=False
    )

    result["games_played_before"] = groups.cumcount()

    # A missing value indicates that no earlier game exists
    # in the current season.
    previous_date = groups["game_date"].shift(1)
    result["rest_days"] = (
        (result["game_date"] - previous_date).dt.days - 1
    ).astype("Int64")

    result["back_to_back"] = (
        result["rest_days"].eq(0).astype("Int64")
    )

    for window in WINDOWS:
        for source, output in (
            ("win", f"win_pct_last_{window}"),
            ("points_scored", f"avg_pts_last_{window}"),
            ("points_allowed", f"avg_allowed_last_{window}"),
            ("point_margin", f"avg_margin_last_{window}"),
        ):
            # Shift first: the current game's result must
            # never contribute to its own pregame features.
            result[output] = (
                result.groupby(
                    ["season", "team_id"], sort=False
                )[source]
                .transform(
                    lambda series, window=window: (
                        series.shift(1)
                        .rolling(
                            window=window,
                            min_periods=window,
                        )
                        .mean()
                    )
                )
            )

    feature_columns = [
        "games_played_before",
        "rest_days",
        "back_to_back",
    ]

    for window in WINDOWS:
        feature_columns.extend([
            f"win_pct_last_{window}",
            f"avg_pts_last_{window}",
            f"avg_allowed_last_{window}",
            f"avg_margin_last_{window}",
        ])

    return result[
        ["game_id", "season", "game_date", "team_id"]
        + feature_columns
    ].copy()

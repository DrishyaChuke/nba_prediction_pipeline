# NBA Prediction Pipeline — Data Dictionary

**Version:** 1.0  
**Created:** 2026-11-30  
**Dataset:** Historical NBA Regular-Season Game-Level Dataset  
**Status:** Processed dataset verified

## 1. Dataset overview

This dataset contains historical NBA regular-season game outcomes, transformed from team-game records retrieved through NBA.com Stats.

| Property | Value |
|---|---|
| Source | NBA.com Stats |
| Endpoint | LeagueGameFinder |
| Python library | nba_api |
| Coverage | 2015–16 to 2025–26 |
| Seasons | 11 |
| Grain | One row per game |
| Rows | 13,209 |
| Columns | 11 |
| Storage | Parquet |
| Primary key | `game_id` |
| Secondary validation key | (`season`, `game_id`) |

**Processed dataset location:**

`data/processed/nba/games/games_2015-16_to_2025-26.parquet`

**Provenance manifest:**

`data/processed/nba/games/games_2015-16_to_2025-26.json`

## 2. Column definitions

| Column | Logical type | Definition |
|---|---|---|
| `game_id` | String | NBA game identifier, preserved as text |
| `season` | String | NBA season label, e.g. `2024-25` |
| `game_date` | Date/datetime | Official game date from the source |
| `home_team_id` | Integer | NBA identifier of the home team |
| `away_team_id` | Integer | NBA identifier of the away team |
| `home_team_abbreviation` | String | Home team's recorded abbreviation |
| `away_team_abbreviation` | String | Away team's recorded abbreviation |
| `home_points` | Integer | Home team's final points |
| `away_points` | Integer | Away team's final points |
| `home_win` | Integer | 1 if home team wins, otherwise 0 |
| `home_margin` | Integer | Home points minus away points |

## 3. Source-field mapping

| Processed column | Raw source field | Transformation |
|---|---|---|
| `game_id` | `GAME_ID` | Convert to string |
| `season` | Ingestion season parameter | Assign season label |
| `game_date` | `GAME_DATE` | Parse to datetime |
| `home_team_id` | `TEAM_ID` | Select home-team record |
| `away_team_id` | `TEAM_ID` | Select away-team record |
| `home_team_abbreviation` | `TEAM_ABBREVIATION` | Select home-team record |
| `away_team_abbreviation` | `TEAM_ABBREVIATION` | Select away-team record |
| `home_points` | `PTS` | Select home-team final score |
| `away_points` | `PTS` | Select away-team final score |
| `home_win` | `WL` | Map home W to 1, L to 0 |
| `home_margin` | `PTS` | Calculate home score minus away score |

Home and away assignments are inferred from the validated `MATCHUP` field.

Supported source representations include team-relative `vs.`/`@` strings and validated game-level `@` strings.

## 4. Prediction-time availability

| Column | Available before tipoff? | Modelling role |
|---|---|---|
| `game_id` | Generally yes, once scheduled | Identifier |
| `season` | Yes | Context |
| `game_date` | Yes, once scheduled | Temporal context |
| `home_team_id` | Yes, once scheduled | Team identifier |
| `away_team_id` | Yes, once scheduled | Team identifier |
| `home_team_abbreviation` | Yes, once scheduled | Team identifier |
| `away_team_abbreviation` | Yes, once scheduled | Team identifier |
| `home_points` | No | Regression target |
| `away_points` | No | Regression target |
| `home_win` | No | Classification target |
| `home_margin` | No | Regression target |

**Important:** Pregame availability is conditional on the prediction cutoff and the availability of reliable schedule data. This historical outcomes dataset does not itself establish when a schedule or lineup was first known.

## 5. Prediction targets

### Game winner

`home_win = 1` if the home team wins, otherwise `0`.

Used for binary classification and calibrated home-win probability prediction.

### Final scores

- `home_points`
- `away_points`

Used as regression targets for predicting final scores.

### Point margin

`home_margin = home_points - away_points`

Positive values represent home-team victories; negative values represent away-team victories.

## 6. Data validation rules

The implemented validation includes:

1. Required columns must exist.
2. Required source fields must not contain null values.
3. Every game must have two distinct teams.
4. Every game must have exactly one winner and one loser.
5. The winning score must exceed the losing score.
6. Home/away matchup assignments must be consistent.
7. Processed season/game keys must be unique.
8. Expected season counts must match.
9. `home_win` must be binary.
10. `home_margin` must equal `home_points - away_points`.
11. Home-win labels must agree with point-margin signs.

## 7. Season coverage

| Season | Games |
|---|---:|
| 2015–16 | 1,230 |
| 2016–17 | 1,230 |
| 2017–18 | 1,230 |
| 2018–19 | 1,230 |
| 2019–20 | 1,059 |
| 2020–21 | 1,080 |
| 2021–22 | 1,230 |
| 2022–23 | 1,230 |
| 2023–24 | 1,230 |
| 2024–25 | 1,230 |
| 2025–26 | 1,230 |
| **Total** | **13,209** |

These are verified counts for the saved regular-season snapshots, not claims about all NBA competitions or postseason games.

## 8. Provenance

The JSON manifest stores:

- Dataset name and creation timestamp
- Transformation function
- Season coverage
- Processed row count and columns
- Home and away victory counts
- Source snapshot paths
- Original source and endpoint information
- Original retrieval timestamps, where available
- Source-file SHA-256 hashes
- Processed Parquet SHA-256 hash
- Validation status

The manifest supports reproducibility and integrity checks. It does not independently certify the accuracy of the NBA source records.

## 9. Missing-data policy

- Missing data must not be replaced with zero without a documented justification.
- Invalid required values should cause validation failure.
- Future rolling features may contain missing values when insufficient history is available.
- Future injury data must distinguish unknown availability from confirmed active or inactive status.
- Missingness and imputation decisions must be recorded in feature metadata.

## 10. Data leakage prevention

The processed dataset includes final results. These must never be passed directly as features when predicting the same game.

For future rolling features:

- Exclude the current game.
- Use only games completed before the prediction cutoff.
- Account for same-day ordering and unavailable exact tipoff timestamps.
- Avoid using future season totals or final standings.
- Fit preprocessing and imputation procedures on training data only.
- Evaluate models using chronological splits.

## 11. Known limitations

- No independent score reconciliation against a second provider has been completed.
- Exact physical Parquet types should be confirmed from the persisted schema.
- The dataset does not include player box scores, injuries, odds, lineups or advanced team metrics.
- `game_date` alone does not provide an exact prediction-time timestamp.
- Historical team abbreviations may change over time; stable team IDs should be preferred for joins.
- Venue and neutral-site indicators are not included.
- The dataset is a historical outcome table, not yet a feature-complete model-training table.
- Source access, licensing and redistribution terms require verification before public release.

## 12. Planned feature datasets

Stage 7 will introduce a separate pregame feature table.

Candidate features include:

- `home_win_pct_last_10`
- `away_win_pct_last_10`
- `home_avg_pts_last_10`
- `away_avg_pts_last_10`
- `home_avg_allowed_last_10`
- `away_avg_allowed_last_10`
- `home_rest_days`
- `away_rest_days`
- `home_back_to_back`
- `away_back_to_back`

These columns are planned and do not exist in the current processed dataset.

Each feature must receive a definition, lookback window, null policy, source lineage and prediction-time availability rule before implementation.

## 13. Verification history

**2026-11-30**

- 43 automated tests passed.
- Historical transformations passed across 11 seasons.
- 13,209 processed records verified.
- Persisted Parquet verified.
- Provenance manifest verified.
- SHA-256 output integrity check passed.

No machine-learning accuracy results have been established.

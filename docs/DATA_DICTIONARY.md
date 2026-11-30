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

# Historical Game-Level Pregame Feature Dataset

**Documentation updated:** 2026-11-30  
**Status:** Published and verified  
**Dataset version:** Historical snapshot, 2015–16 through 2025–26  
**Granularity:** One row per NBA regular-season game

## 1. Dataset Overview

The historical pregame feature dataset combines home-team and away-team rolling statistics with completed-game prediction targets.

**Parquet location**

`data/processed/nba/features/team_pregame_features_2015-16_to_2025-26.parquet`

**Manifest location**

`data/processed/nba/features/team_pregame_features_2015-16_to_2025-26.json`

### Verified dimensions

| Property | Value |
|---|---|
| Records | 13,209 |
| Seasons | 11 |
| Total columns | 31 |
| Identifier columns | 5 |
| Predictive feature columns | 22 |
| Target columns | 4 |
| Duplicate game IDs | 0 |

## 2. Source and Lineage

**Original source:** NBA.com Stats  
**Endpoint:** `LeagueGameFinder`  
**Access method:** Python `nba_api` package  
**Season type:** Regular Season  
**Coverage:** 2015–16 through 2025–26

### Transformation lineage

`NBA.com Stats`

↓

`data/raw/nba/team_games/`

↓

`data/processed/nba/games/games_2015-16_to_2025-26.parquet`

↓

`build_team_history()`

↓

`build_rolling_team_features()`

↓

`build_game_pregame_features()`

↓

`team_pregame_features_2015-16_to_2025-26.parquet`

### Relevant modules

| Module | Responsibility |
|---|---|
| `features/team_history.py` | Convert games into team-perspective records |
| `features/rolling_team.py` | Calculate historical rolling features |
| `features/game_pregame.py` | Assemble home and away pregame features |
| `features/feature_dataset.py` | Validate and publish feature dataset |
| `scripts/build_feature_dataset.py` | Execute build and publication workflow |

### Provenance metadata

The JSON manifest records:

- Dataset name
- Creation timestamp in UTC
- Source file path
- Source SHA-256 checksum
- Published Parquet SHA-256 checksum
- Season coverage
- Record count
- Column names
- Feature columns
- Target columns
- Transformation identifier
- Validation status

The source retrieval timestamp and original source details should be obtained from the corresponding upstream ingestion manifests.

## 3. Identifier Columns

| Column | Type | Description |
|---|---|---|
| `game_id` | String | Unique NBA game identifier |
| `season` | String | NBA season, e.g. `2024-25` |
| `game_date` | Timestamp | Historical game date |
| `home_team_id` | Integer | NBA identifier of the home team |
| `away_team_id` | Integer | NBA identifier of the away team |

**Primary key:** `game_id`

These columns identify games and teams. They are not automatically included as numeric model predictors.

The game date may be used for chronological splitting and carefully designed calendar features.

## 4. Pregame Feature Definitions

Each feature listed below is generated twice, once with the `home_` prefix and once with the `away_` prefix.

For example:

`home_win_pct_last_5`

`away_win_pct_last_5`

### Historical activity and rest

| Feature suffix | Definition | Missing-value rule |
|---|---|---|
| `games_played_before` | Number of earlier games played by the team within the same season | 0 for first game |
| `rest_days` | Full calendar days between the current and previous team game, excluding both game dates | Missing for first team-season game |
| `back_to_back` | 1 if `rest_days` is 0; otherwise 0 | Missing if rest days are unavailable |

### Previous five games

| Feature suffix | Definition | Missing-value rule |
|---|---|---|
| `win_pct_last_5` | Mean win indicator over the previous five team games | Missing with fewer than 5 previous games |
| `avg_pts_last_5` | Mean team points scored over the previous five games | Missing with fewer than 5 previous games |
| `avg_allowed_last_5` | Mean opponent points scored over the previous five games | Missing with fewer than 5 previous games |
| `avg_margin_last_5` | Mean team point margin over the previous five games | Missing with fewer than 5 previous games |

### Previous ten games

| Feature suffix | Definition | Missing-value rule |
|---|---|---|
| `win_pct_last_10` | Mean win indicator over the previous ten team games | Missing with fewer than 10 previous games |
| `avg_pts_last_10` | Mean team points scored over the previous ten games | Missing with fewer than 10 previous games |
| `avg_allowed_last_10` | Mean opponent points scored over the previous ten games | Missing with fewer than 10 previous games |
| `avg_margin_last_10` | Mean team point margin over the previous ten games | Missing with fewer than 10 previous games |

### Feature data types

- `games_played_before`: non-negative integer
- `rest_days`: nullable integer
- `back_to_back`: nullable integer, values 0 or 1
- Rolling percentages and averages: floating-point values
- Rolling win percentages: range 0.0 to 1.0

The precise physical Parquet types should be checked against the published schema if required for downstream compatibility.

## 5. Rolling Calculation Rules

### Historical exclusion

Rolling features use the previous games only:

`shift(1)` followed by `rolling(window=N, min_periods=N)`

This excludes the current game's completed result from its own feature values.

### Season boundaries

Rolling statistics are calculated independently for each combination of:

`season`, `team_id`

Historical rolling performance does not cross season boundaries.

### Ordering

Team records are ordered by season, team, game date and game ID before rolling calculations.

The historical dataset was validated to contain no multiple games for the same team on the same date.

### Complete-window policy

Rolling features require a full five- or ten-game history.

No zero-filling is performed during feature generation.

Missing history must remain distinguishable from an actual zero value.

## 6. Feature Availability

### Verified team-game availability

| Metric | Count |
|---|---:|
| Team-game records | 26,418 |
| First team-season games | 330 |
| Available 5-game histories | 24,768 |
| Available 10-game histories | 23,118 |

### Verified game-level missingness

| Column | Missing records | Available records |
|---|---:|---:|
| `home_win_pct_last_10` | 1,640 | 11,569 |
| `away_win_pct_last_10` | 1,660 | 11,549 |

These missing values arise from the defined complete-window policy.

They do not indicate that a team lost all its previous games or scored zero points.

### Modelling policy

Missing values must be handled inside the training pipeline.

Potential strategies include:

- Training-only median imputation
- Missingness indicators
- Models with supported native missing-value handling
- Comparing shorter-window and longer-window feature sets

The final approach must be selected using validation data, without fitting transformations on the test set.

## 7. Prediction Targets

| Column | Type | Definition |
|---|---|---|
| `home_win` | Integer, binary | 1 if home team wins, otherwise 0 |
| `home_points` | Integer | Final home-team score |
| `away_points` | Integer | Final away-team score |
| `home_margin` | Integer | Home points minus away points |

### Target consistency rules

`home_margin = home_points - away_points`

`home_win = 1` when `home_margin > 0`

`home_win = 0` when `home_margin < 0`

The published historical dataset has passed target consistency validation.

## 8. Feature and Target Separation

The published dataset contains both predictive features and targets for supervised learning.

**Predictor matrix**

Only explicitly approved pregame feature columns may enter `X`.

**Target matrix**

Targets must be selected separately as `y`.

The following columns are prohibited from the predictor matrix:

- `home_win`
- `home_points`
- `away_points`
- `home_margin`

Completed-game statistics in intermediate team-history records are also prohibited as direct pregame predictors.

Team identifiers and game dates require explicit feature-design decisions before use.

## 9. Leakage Prevention and Remaining Risks

### Implemented safeguards

- Current-game outcome exclusion through shifting
- Season-specific rolling calculations
- Complete-window requirements
- Current-game result modification tests
- Future-result modification tests
- Duplicate game and team-date validation
- Explicit feature/target column definitions

### Outstanding safeguards

A full point-in-time availability audit is still required before live inference.

In particular:

- Establish a precise prediction cutoff.
- Verify all source statistics were available before that cutoff.
- Account for game start times and possible late-night scheduling.
- Prevent training-period contamination during preprocessing.
- Apply chronological train/validation/test splits.
- Audit all future player and injury features independently.

Passing historical leakage tests does not establish that every feature is available at every possible real-world inference timestamp.

## 10. Data Quality and Integrity

### Validated conditions

- 13,209 game records
- 31 columns
- 11 seasons
- Unique game identifiers
- Valid home and away team assignments
- Consistent win and margin targets
- Correct rolling-history missingness
- Persisted Parquet read-back validation
- SHA-256 checksum consistency

### Publication safeguards

The publication process rejects existing output artifacts to prevent accidental overwriting.

It writes temporary files before publication and performs cleanup after errors.

The two-file Parquet/manifest publication is not fully transactional.

## 11. Source Limitations

**Source confidence:** High for internal consistency of the verified historical snapshot.

**Independent verification:** Not complete.

**Licensing/access:** NBA.com Stats access conditions and downstream redistribution permissions require separate review before public data redistribution.

**Player statistics:** Not included.

**Injury and availability data:** Not included.

**Playoff data:** Not included.

**Real-time updates:** Not implemented.

**Feature publication frequency:** Currently a historical batch snapshot; no recurring schedule is configured.

## 12. Intended Downstream Use

This dataset is intended for:

1. Chronological training, validation and testing.
2. Game-winner classification.
3. Win-probability estimation and calibration.
4. Final-score regression.
5. Point-margin regression.
6. Feature importance and model diagnostics.

It is not yet a verified production inference dataset.

The next development milestone is Stage 8.1: reproducible chronological data splitting and baseline model preparation.

# NBA Prediction Model/Pipeline — Project Status

**Last updated:** 2026-11-30  
**Current phase:** Historical team-game ingestion and data-quality assurance completed; preparing model-ready team-game data  
**Current milestone:** Stage 6.7 — Historical data-quality audit completed (user-confirmed)  
**Status confidence:** Local ingestion, audit, and test results are based on terminal output supplied by the project owner. GitHub's default branch was inspected separately and was behind the local working tree; synchronization has not been confirmed.

## 1. Project objective

Build an end-to-end, reproducible NBA prediction system covering:

- Game winners and calibrated win probabilities.
- Final scores and point margins.
- Player box-score statistics, initially points, rebounds, and assists.
- Injury-aware player availability and team forecasts.
- Historical data ingestion, validation, feature engineering, chronological model evaluation, dashboards, and eventual deployment/automation.

**Historical scope:** 2015–16 through the latest verifiable completed regular-season games. The current completed historical team-game collection covers **2015–16 through 2025–26**. The ongoing 2026–27 season is not included in this completed-season snapshot set.

**Project priorities:** Prediction quality and rigorous evaluation, supported by a production-style, maintainable data pipeline. Candidate technologies include Python, SQL, Parquet, GitHub, Databricks, Spark, Delta Lake, MLflow, Docker, and Streamlit; only the technologies documented as implemented below are confirmed.

## 2. Executive status

| Workstream | Status | Evidence / qualification |
| --- | --- | --- |
| Project scope and architecture | Documented | `PROJECT_OVERVIEW.md` and `ARCHITECTURE.md`; architecture includes proposals not yet implemented |
| Local Python development environment | Established | Windows, PowerShell, Python virtual environment; Python 3.12.10 previously reported |
| NBA.com Stats connectivity | Verified | `nba_api` / `LeagueGameFinder` regular-season fetch |
| Historical team-game ingestion | **Complete** | 11 Parquet snapshots, one per season, with JSON provenance |
| Team-game validation | **Complete for current rules** | Structural, outcomes, scores, and matchup checks |
| Historical season audit | **Complete for current audit rules** | 11 PASS / 0 FAIL reported after calendar fix |
| Automated tests | Passing | **29 passed** explicitly observed before final calendar fix; user confirmed subsequent results, but exact final count not supplied |
| Ruff linting | Passing | `All checks passed!` explicitly observed before final calendar fix; user confirmed subsequent results |
| Independent cross-source schedule verification | Not started | Current counts and validations are internal consistency checks |
| Normalized/model-ready team-game dataset | Not started | Next recommended engineering milestone |
| Player statistics ingestion | Not started | Separate source and validation design needed |
| Injury/availability ingestion | Not started | Historical coverage and availability semantics unresolved |
| Baseline models and chronological evaluation | Not started | No verified model metrics |
| Dashboard, scheduling, deployment | Not started | No deployment claims |
| GitHub synchronization | **Unconfirmed** | Inspected remote version lagged verified local implementation |

## 3. Repository and environment

- **Repository:** `https://github.com/DrishyaChuke/nba_prediction_pipeline`
- **Local workspace:** Windows PowerShell; most recent terminal path reported as `C:\Users\User\Desktop\Projects\nba_prediction_pipeline`.
- **Python environment:** Project `.venv`; Python 3.12.10 reported in setup history.
- **Python libraries used:** `nba_api`, `pandas`, `pyarrow`, `pytest`, `ruff`.
- **Storage:** Local Parquet and JSON; no cloud storage or Databricks deployment verified.
- **Package layout:** `src/nba_pipeline/`, `scripts/`, `tests/`, `configs/`, `data/`, `docs/`, `notebooks/` (based on earlier project setup and reported implementation).

### Known implementation paths

| Path | Purpose |
| --- | --- |
| `src/nba_pipeline/ingestion/team_games.py` | NBA team-game fetching, structural/outcome validation, snapshot writing |
| `scripts/check_nba_api.py` | Initial NBA API connectivity check |
| `scripts/ingest_team_games.py` | Single-season ingestion workflow |
| `scripts/verify_team_games.py` | Saved-snapshot verification |
| `scripts/backfill_team_games.py` | Historical season backfill |
| `scripts/audit_team_games.py` | Read-only multi-season audit and JSON report |
| `tests/test_team_games.py` | Team-game ingestion/validation tests |
| `tests/test_matchup_formats.py` | Matchup representation regression tests |
| `tests/test_audit_team_games.py` | Historical audit tests |
| `data/raw/nba/team_games/team_games_<season>.parquet` | Immutable-by-policy raw team-game snapshot |
| `data/raw/nba/team_games/team_games_<season>.json` | Per-season provenance and structural metadata |
| `reports/data_quality/team_games_audit.json` | Generated audit report |

**Source-of-truth caution:** The GitHub copy of `team_games.py` inspected on 2026-11-30 still showed the original matchup validator, and `scripts/backfill_team_games.py` was not found on that remote branch. The working local version has newer, user-tested behavior. Do not replace local files with the stale remote version. Verify `git status`, `git diff`, and the branch before committing or pushing.

## 4. Data inventory and provenance

### 4.1 Source

- **Primary source:** NBA.com Stats, accessed via `nba_api`.
- **Endpoint:** `LeagueGameFinder`.
- **League:** NBA (`00`).
- **Season type:** `Regular Season`.
- **Unit of observation:** One team in one game (two team-game rows per `GAME_ID`).
- **Primary record key:** (`GAME_ID`, `TEAM_ID`).
- **Game identifiers:** `GAME_ID` groups both competing teams; `TEAM_ID` distinguishes rows.
- **Important columns:** `GAME_ID`, `GAME_DATE`, `TEAM_ID`, `TEAM_ABBREVIATION`, `MATCHUP`, `WL`, `PTS`, plus additional endpoint fields.
- **Data preservation:** Raw API values retained in season-level Parquet files; associated JSON stores source, endpoint, season, season type, retrieval timestamp, columns, row count, and game count.
- **Collection dates:** Initial 2015–16 and 2024–25 retrievals reported on 2026-11-27; exact per-season timestamps are recorded in their respective JSON metadata. Do not assume a common timestamp for all seasons.
- **Source licensing/access limitations:** NBA.com Stats usage rights, redistribution terms, API stability, throttling, and long-term access have not yet been formally documented or approved. Preserve source attribution and avoid assuming unrestricted redistribution.

### 4.2 Verified collection totals

| Measure | Verified value |
| --- | ---: |
| Completed regular seasons | 11 |
| First season | 2015–16 |
| Last season | 2025–26 |
| Unique games across season snapshots | **13,209** |
| Team-game records | **26,418** |
| Teams per season | 30 |
| Team-game rows per game | 2 |
| Historical audit result | **11 PASS, 0 FAIL** (user-confirmed after date fix) |

**Season-count expectations used by the audit:**

| Seasons | Games per season |
| --- | ---: |
| 2015–16 to 2018–19 | 1,230 |
| 2019–20 | 1,059 |
| 2020–21 | 1,080 |
| 2021–22 to 2025–26 | 1,230 |

These expectations sum to 13,209 games. The match between expected and observed counts supports **internal consistency**, not independent proof of complete coverage against an authoritative game-by-game schedule.

### 4.3 Initial individually verified snapshots

- **2024–25:** 2,460 rows, 1,230 games, 30 teams, 28 columns; game dates 2024-10-22 through 2025-04-13; retrieval timestamp reported as `2026-11-27T08:42:12.075050+00:00`.
- **2015–16:** 2,460 rows, 1,230 games, 30 teams; game dates 2015-10-27 through 2016-04-13; retrieved 2026-11-27 (exact timestamp is in the metadata file).
- **2025–26:** 2,460 rows, 1,230 games; structural and outcome validation passed; snapshot saved to `data/raw/nba/team_games/team_games_2025-26.parquet`.

## 5. Implemented validation and audit controls

### 5.1 Per-snapshot validation

- Nonempty dataset and required-column presence.
- Required-field null checks.
- No duplicate (`GAME_ID`, `TEAM_ID`) records.
- Exactly two distinct teams per game.
- Valid `WL` values and exactly one winner/one loser per game.
- Numeric, nonnegative scores and winning score strictly greater than losing score.
- Matchup representation validation, including supported team-relative and game-level formats.
- Expected season game counts when provided.

### 5.2 Historical audit (`scripts/audit_team_games.py`)

- Discovers/checks expected snapshots for all 11 seasons.
- Detects missing Parquet and JSON files and unexpected snapshot filenames.
- Reads each Parquet file and its JSON metadata.
- Reuses the established structural and game-outcome validators.
- Checks expected game counts and 30 distinct teams per season.
- Compares metadata fields with saved data, including source, endpoint, season, season type, row count, columns, and game count.
- Checks retrieval timestamp presence, parseability, and timezone awareness.
- Checks required-column null counts and parses `GAME_DATE`.
- Validates broad season date boundaries, with a 2019–20 exception.
- Compares column names and ordering across seasons for schema consistency.
- Produces `reports/data_quality/team_games_audit.json`.
- Returns a nonzero exit status when audit checks fail.

**Scope limitation:** Column-name/order comparison does not yet validate data types, units, semantic definitions, or cross-season value distributions. July-to-June boundaries (and the 2019–20 exception) are broad plausibility checks, not exact official schedule validation.

### 5.3 Confirmed historical audit result

The first complete audit run reported:

- 10 PASS / 1 FAIL; 2019–20 failed the original July-to-June date rule.
- Totals remained 13,209 games and 26,418 team-game rows.

The rule was corrected to allow 2019–20 games through August 2020, consistent with the COVID-19 interruption and Orlando restart. The project owner subsequently **confirmed the rerun results**, including the previously failing season. The exact terminal output from that final rerun was not pasted into this conversation; its successful status is therefore recorded as **user-confirmed**, rather than independently reproduced here.

## 6. Resolved data-quality exceptions and decisions

### 6.1 Five 2025–26 matchup-format exceptions

Five `GAME_ID` values were identified with a shared game-level `MATCHUP` string on both team rows, rather than the usual team-relative `vs.` and `@` strings:

- `0022500147` — DAL / DET.
- `0022501229` — NYK / ORL.
- `0022501230` — SAS / OKC.
- `0022500578` — MEM / ORL.
- `0022500602` — ORL / MEM.

**Decision:** Accept both validated matchup representations, verify consistent team identities and nominal home/away assignment, and **preserve the source's raw strings**. Do not silently rewrite raw records. Nominal home designation should not be assumed to represent the physical venue for neutral-site games.

**Verification:** The 2025–26 ingestion reported 2,460 validated rows, 1,230 validated games, and a saved Parquet snapshot. Regression tests cover accepted and rejected matchup representations.

### 6.2 2019–20 COVID-era season calendar

**Issue:** The original broad calendar rule required all games to occur before July 1 of the season-ending year. This incorrectly rejected 2019–20, when the regular season resumed in the Orlando bubble and extended into August 2020.

**Decision:** Use an explicit 2019–20 end boundary of 2020-09-01 (exclusive) while retaining the normal broad season-year bounds for other seasons. Keep the 2019–20 game-count expectation at 1,059.

**Verification:** Initial failure observed; corrected audit subsequently confirmed by project owner. A dedicated unit test of the date-boundary behavior is still recommended if only the game-count regression test was added.

### 6.3 Raw-data immutability

**Decision:** Treat downloaded Parquet/JSON pairs as immutable raw snapshots; produce audit reports separately in `reports/data_quality/`. Preserve original values and provenance. Snapshot overwrite prevention exists; atomic writes and recovery after partially completed writes remain to be implemented.

## 7. Test and execution evidence

| Check | Result | Evidence |
| --- | --- | --- |
| Initial NBA API connectivity | Passed | 2024–25 `LeagueGameFinder` returned 2,460 rows / 1,230 games |
| 2025–26 ingestion | Passed | Terminal logs showed structural validation, outcome validation, and saved snapshot |
| Historical snapshot verification | Passed | `TOTAL SEASONS: 11`; `TOTAL GAMES: 13,209`; `TOTAL TEAM-GAME ROWS: 26,418` |
| Existing tests after matchup fix | Passed | `27 passed in 1.90s` |
| Tests after audit script added | Passed | `29 passed in 5.84s`, then `29 passed in 1.76s` |
| Ruff after two audit lint fixes | Passed | `All checks passed!` |
| Initial historical audit | Partial | 10 PASS / 1 FAIL; 2019–20 date boundary |
| Historical audit after date fix | Passed | User confirmed final results; expected 11 PASS / 0 FAIL |
| Final exact pytest count after calendar regression test | Not independently captured | User confirmed results; do not assume an exact count without terminal output |
| Independent source-to-source schedule comparison | Not run | Outstanding |
| ML training/evaluation | Not run | Outstanding |

**Last commands used:**

```powershell
python -m pytest -q
python -m ruff check .
python scripts/audit_team_games.py
```

**Quick report inspection:**

```powershell
Get-Content reports/data_quality/team_games_audit.json |
    ConvertFrom-Json |
    Select-Object expected_seasons, passed, failed, total_games, total_rows
```

## 8. Remaining risks, limitations, and open decisions

1. **GitHub divergence:** Local implementation is newer than the inspected remote default branch; synchronization and final commit SHA are not verified.
2. **Independent completeness:** No external authoritative schedule-to-game-ID reconciliation has been completed.
3. **Schema robustness:** Current audit compares column names/order, not physical Parquet dtypes, nullability contracts, allowable ranges for all statistics, or semantic changes.
4. **Date verification:** Calendar bounds are broad. Exact season-specific official schedules and postponed/cancelled-game handling are not yet validated.
5. **Source rights and reliability:** NBA.com Stats licensing/redistribution conditions, rate limits, retry/backoff, and availability need documentation.
6. **Ingestion durability:** Transactional/atomic snapshot writes, checksums, idempotent resume, and recovery from partial outputs remain to be implemented.
7. **Data dictionary:** Complete field definitions, types, provenance, availability timestamps, and quality flags are not yet verified as finished.
8. **Player data:** Player-game box scores, minutes, DNP statuses, roster changes, and injury history are not yet ingested.
9. **Prediction leakage:** Feature cutoffs, as-of joins, team-rest calculations, and postgame data exclusion must be designed before training.
10. **Model targets:** Final priority ordering, prediction cutoff (e.g., pre-tipoff), and handling of lineup/injury uncertainty remain open.
11. **Performance:** No baselines, chronological validation, calibration, or model metrics have been executed and verified.
12. **Infrastructure:** Databricks/Spark/Delta/MLflow/Streamlit/Docker are candidate future tools, not confirmed deployed components.

## 9. Recommended next milestone — Stage 6.8

**Goal:** Build a validated, model-ready **one-row-per-game team matchup table**, derived reproducibly from the raw team-game snapshots, without modifying them.

Suggested sequence:

1. **Synchronize and checkpoint:** Inspect `git status`, `git diff`, and branch; commit the verified ingestion/audit work; confirm the remote branch after pushing. Update this file with the actual commit SHA.
2. **Formalize the data contract:** Document `GAME_ID`, dates, team IDs, nominal home/away status, scores, outcome, provenance, and nullability. Add dtype checks to the audit.
3. **Create a transformation module:** Convert two team-game rows into one game-level record with home/away team IDs, home/away points, winner, and margin. Derive location from validated matchup semantics rather than blindly searching for `vs.`.
4. **Test transformation invariants:** Exactly one output per `GAME_ID`; consistent home/away assignments; no dropped or duplicated games; scores and winners reconcile to raw records; season counts unchanged.
5. **Write processed Parquet:** Save to `data/processed/` with provenance, schema version, and reproducible configuration. Keep raw data unchanged.
6. **Design pregame features separately:** Rolling team performance, rest days, opponent strength, and schedule features must use only information known before the prediction cutoff; avoid using current-game `PTS` or `WL` as features.
7. **After game-level data is stable:** Plan player-game ingestion and historical availability sourcing, then establish chronological baselines and evaluation.

**Acceptance criteria for Stage 6.8:** Reproducible transformation; one row per game; reconciled 13,209 historical games if no legitimate exceptions emerge; automated tests and Ruff passing; documented schema and provenance; no raw-data mutation. These are targets, not yet achieved results.

## 10. Change log and milestone history

| Date | Milestone | Verified outcome |
| --- | --- | --- |
| 2026-11-27 | Initial project setup | Project overview, proposed architecture, local Python environment, GitHub repository, test tooling |
| 2026-11-27 | **Stage 6.4 — First team-game ingestion** | 2024–25 snapshot, 2,460 rows / 1,230 games, 30 teams, Parquet + JSON provenance; initial tests passed |
| 2026-11-27 | **Stage 6.5 — Game-outcome quality** | Winner/loser, score, and home/away checks added; tests expanded from 6 to 11 |
| 2026-11-27 onward | **Stage 6.6 — Historical backfill** | 2015–16 through 2025–26 snapshots created; total 13,209 games / 26,418 rows |
| Late Nov 2026 | **Stage 6.6.9 — Matchup exception handling** | Five 2025–26 unusual matchup records diagnosed; validator extended; 27 tests passed |
| 2026-11-30 | **Stage 6.7 — Automated historical audit** | Audit script/report added; 29 tests passed and Ruff passed before calendar fix; initial 2019–20 calendar failure corrected; user confirmed final successful results |

## 11. Session handoff checklist

At the end of each substantial work session, record:

- **Date and objective:**
- **Changed files and decisions:**
- **Commands executed and actual output:**
- **New/updated datasets and source provenance:**
- **Tests, linting, and audit status:**
- **Open issues and limitations:**
- **Git commit SHA / branch / push confirmation:**
- **Next recommended action:**

---

**Current handoff:** Stage 6.7 is complete based on the project owner's final confirmation. Next: reconcile local code with GitHub, checkpoint the verified audit, and begin Stage 6.8 model-ready game-level transformation. No model training, evaluation, dashboard, or deployment success is claimed.

## Project Status Update — 2026-11-30

**Current phase:** Historical data preparation complete; pregame feature engineering next  
**Latest completed milestone:** Stage 6.9 — Processed Game-Level Dataset  
**Status:** Verified from local execution output

### Project objective

Build an end-to-end NBA prediction pipeline for:

- Game winner and win probability
- Final scores and point margins
- Player points, rebounds and assists
- Injury-aware forecasting
- Automated ingestion, validation, training, evaluation and deployment

### Completed milestones

| Stage | Description | Status |
|---|---|---|
| 6.4 | Initial NBA team-game ingestion | Complete |
| 6.5 | Game-outcome validation | Complete |
| 6.6 | Historical team-game backfill | Complete |
| 6.7 | Historical data-quality audit | Complete |
| 6.8 | Game-level transformation | Complete |
| 6.9 | Processed dataset and provenance | Complete |
| 7 | Pregame feature engineering | Not started |
| 8 | Baseline model development | Not started |
| 9+ | Advanced modelling, evaluation and deployment | Planned |

### Verified historical dataset

**Source:** NBA.com Stats  
**API endpoint:** `LeagueGameFinder` through `nba_api`  
**Coverage:** 2015–16 through 2025–26  
**Season type:** Regular Season  
**Storage format:** Apache Parquet  
**Number of seasons:** 11

| Metric | Verified result |
|---|---:|
| Raw team-game records | 26,418 |
| Unique games | 13,209 |
| Processed game-level records | 13,209 |
| Home-team victories | 7,456 |
| Away-team victories | 5,753 |
| Processed columns | 11 |
| Automated tests | 43 passed |

The processed dataset contains one record per game.

### Verified output artifacts

**Raw source directory:**

`data/raw/nba/team_games/`

**Processed dataset:**

`data/processed/nba/games/games_2015-16_to_2025-26.parquet`

**Provenance manifest:**

`data/processed/nba/games/games_2015-16_to_2025-26.json`

### Implemented processing components

- `src/nba_pipeline/processing/game_level.py`
- `src/nba_pipeline/processing/game_dataset.py`
- `scripts/verify_game_level.py`
- `scripts/build_game_dataset.py`
- `tests/test_game_level.py`
- `tests/test_game_dataset.py`

### Verification results

**Verification date:** 2026-11-30

- Pytest: 43 tests passed.
- Ruff: all checks passed.
- Historical transformation: 11 seasons passed.
- Processed dataset dry run: passed.
- Persisted Parquet: 13,209 records verified.
- Processed schema: 11 expected columns verified.
- Provenance manifest: generated and verified.
- SHA-256 output integrity check: passed.

These results were confirmed through local terminal output.

### Data-quality and engineering decisions

1. Raw source snapshots are preserved separately from processed datasets.
2. One processed record represents one NBA game.
3. Home and away teams are inferred from validated matchup information.
4. Home-win and point-margin targets are derived from final scores.
5. The processed writer validates data before publication.
6. Output publication uses temporary files and overwrite protection.
7. JSON provenance records source snapshots, timestamps and checksums.
8. Pregame features must use only information available before the prediction cutoff.

### Known limitations and outstanding work

- No independent cross-source verification of all historical game scores.
- The 2025–26 snapshot is a historical completed-season snapshot; it does not include ongoing 2026–27 games.
- No player-level historical dataset has been integrated.
- No injury or player-availability dataset has been integrated.
- No pregame features have been generated.
- No predictive model has been trained or evaluated.
- No chronological train/validation/test split has been implemented.
- No dashboard or automated deployment has been verified.
- The two-file Parquet/JSON publication process is not a fully transactional multi-file commit.
- NBA.com Stats access terms and downstream redistribution permissions require review before public dataset distribution.

### Next milestone — Stage 7

**Pregame feature engineering**

Initial candidate features:

- Team win percentage over previous 5 and 10 games
- Rolling average points scored and allowed
- Rolling average point differential
- Home and away team rest days
- Back-to-back game indicators
- Season-to-date team performance
- Home-versus-away team feature differences

**Leakage prevention:** Every rolling statistic must exclude the game being predicted. Historical results may be used only when they would have been available at the defined prediction cutoff.

### Next three actions

1. Finalize `docs/DATA_DICTIONARY.md`.
2. Implement and test leakage-safe team rolling features.
3. Establish chronological training, validation and test periods before model development.

### Change log

**2026-11-30:** Completed Stage 6.8 and Stage 6.9. Verified 13,209 processed games across 11 seasons, persisted the combined Parquet dataset and provenance manifest, and confirmed 43 passing automated tests. No model-training or deployment results are claimed.

# Stage 7 — Historical Pregame Feature Engineering

**Status:** Completed and verified  
**Verification date:** 2026-11-30  
**Source:** NBA.com Stats, via `nba_api` / `LeagueGameFinder`  
**Season type:** Regular Season  
**Coverage:** 2015–16 through 2025–26 (11 seasons)

## Objective

Transform validated historical NBA game records into a reproducible game-level feature dataset for predicting:

- Game winners and win probabilities
- Final scores
- Point margins

The initial feature engineering scope covers team-level historical performance and rest. Player statistics, injury information and player availability remain future work.

## Stage 7.1 — Team-Centric Historical Transformation

**Status:** Completed

Implemented:

`src/nba_pipeline/features/team_history.py`

Function:

`build_team_history()`

The transformation converts each historical NBA game into two team-perspective records, representing the home and away teams.

### Verified results

| Metric | Result |
|---|---:|
| Input games | 13,209 |
| Output team-game records | 26,418 |
| Unique teams | 30 |
| Home records | 13,209 |
| Away records | 13,209 |
| Total wins | 13,209 |

Validation confirmed the expected record counts, winner assignments and home/away balance.

The team-history dataset is an intermediate transformation. It contains completed-game statistics and must not be used directly as a pregame predictor matrix.

## Stage 7.2 — Leakage-Safe Rolling Team Features

**Status:** Completed

Implemented:

`src/nba_pipeline/features/rolling_team.py`

Function:

`build_rolling_team_features()`

Created 11 historical features for each team-game record:

- Games played before the current game
- Rest days
- Back-to-back indicator
- Win percentage over the previous 5 and 10 games
- Average points scored over the previous 5 and 10 games
- Average points allowed over the previous 5 and 10 games
- Average point margin over the previous 5 and 10 games

### Leakage prevention

Rolling calculations use `shift(1)` before computing window statistics.

Consequently, the current game's outcome is excluded from its own rolling statistics.

Features are grouped by season and team, preventing rolling performance windows from crossing season boundaries.

Rolling windows require complete historical observations:

- Five-game features require five previous games.
- Ten-game features require ten previous games.
- Insufficient history produces missing values rather than artificial zeros.

Rest days and the back-to-back indicator are missing when no previous game exists within the season.

### Verified results

| Metric | Result |
|---|---:|
| Team-game records | 26,418 |
| Pregame features per team | 11 |
| First team-season games | 330 |
| Records with available 5-game history | 24,768 |
| Records with available 10-game history | 23,118 |

The 330 first team-season games correspond to 30 teams across 11 seasons.

Unit tests covered rolling calculations, current-game exclusion, season resets, rest days, duplicate detection and input immutability.

## Stage 7.3 — Game-Level Pregame Feature Assembly

**Status:** Completed

Implemented:

`src/nba_pipeline/features/game_pregame.py`

Function:

`build_game_pregame_features()`

Joined home-team and away-team historical features to the validated game-level dataset.

### Verified results

| Metric | Result |
|---|---:|
| Game records | 13,209 |
| Seasons | 11 |
| Total columns | 31 |
| Identifier columns | 5 |
| Pregame feature columns | 22 |
| Target columns | 4 |
| Duplicate game IDs | 0 |
| Missing home 10-game histories | 1,640 |
| Missing away 10-game histories | 1,660 |

### Dataset structure

**Identifiers**

`game_id`, `season`, `game_date`, `home_team_id`, `away_team_id`

**Predictive features**

11 home-team historical features and 11 away-team historical features.

**Prediction targets**

`home_win`, `home_points`, `away_points`, `home_margin`

### Leakage testing

Automated tests verified that changing the current game's score does not change its own pregame features.

An additional test verified that changing a later game's score does not modify records for earlier games.

These checks support the historical leakage-safety design, but do not replace a complete point-in-time availability audit for live inference.

## Stage 7.4 — Feature Dataset Publication

**Status:** Completed

Implemented:

`src/nba_pipeline/features/feature_dataset.py`

`scripts/build_feature_dataset.py`

Published artifacts:

**Parquet**

`data/processed/nba/features/team_pregame_features_2015-16_to_2025-26.parquet`

**JSON manifest**

`data/processed/nba/features/team_pregame_features_2015-16_to_2025-26.json`

### Publication controls

The publication workflow includes:

- Fixed historical dataset schema validation
- Row-count and season-coverage validation
- Unique game identifier validation
- Target consistency checks
- Rolling-history availability checks
- SHA-256 checksums for the source and published Parquet files
- JSON provenance metadata
- Overwrite protection
- Temporary-file publication and error cleanup

The publication mechanism is not a fully transactional multi-file commit.

### Persisted artifact verification

The user reported successful execution of the publication workflow and independent read-back verification.

| Check | Result |
|---|---|
| Persisted records | 13,209 |
| Persisted columns | 31 |
| Predictive features | 22 |
| Targets | 4 |
| Parquet SHA-256 verification | Passed |
| Manifest consistency | Passed |

The exact SHA-256 value is retained in the local JSON manifest and is not duplicated here.

## Quality Assurance

### Automated tests

| Milestone | Reported passing tests |
|---|---:|
| Stage 7.1 | 49 |
| Stage 7.2 | 57 |
| Stage 7.3 | 63 |

Stage 7.4 publication tests and quality checks were reported successful. The exact final pytest count was not supplied.

Ruff identified a B023 loop-variable closure warning during Stage 7.2. The lambda was corrected by binding the rolling-window value as a default argument, and subsequent checks were reported successful.

**Verification scope:** Results were supplied from the user's local environment. No independent execution in this documentation session is claimed.

## Outstanding Limitations

1. The dataset contains only historical team-level pregame features; no player-level or injury-aware features have been implemented.
2. Early-season rolling features contain intentional missing values.
3. Final-game outcomes are included as targets in the published dataset and must be excluded from predictive inputs.
4. A complete prediction-cutoff and source-availability audit remains outstanding.
5. Independent cross-source verification of all historical game records remains outstanding.
6. No machine-learning model has been trained or evaluated.
7. No production inference pipeline, scheduler or dashboard has been deployed.
8. Historical publication validation uses fixed dataset dimensions; future datasets require configurable validation.

## Stage 8 — Baseline Model Development

**Status:** Not started

### Planned milestones

**Stage 8.1 — Chronological Dataset Splitting**

- Confirm season completeness and date coverage.
- Define training, validation and test periods.
- Prevent future information from entering training data.
- Explicitly separate identifiers, predictive features and targets.
- Preserve reproducible split definitions.

**Stage 8.2 — Game-Winner Classification Baselines**

- Majority-class baseline
- Logistic regression
- Comparison against a simple home-team baseline

**Stage 8.3 — Classification Evaluation**

- Accuracy
- Log loss
- Brier score
- Probability calibration
- Season-level performance comparisons

**Stage 8.4 — Score and Margin Regression Baselines**

- Baseline score prediction
- Home and away score regression
- Point-margin prediction
- MAE and RMSE evaluation

### Next Recommended Action

Begin Stage 8.1 by reviewing historical season coverage and creating a chronological train/validation/test split.

Do not fit preprocessing transformations on validation or test data.

## Change Log

- **2026-11-30:** Completed Stage 7.1 team-centric historical transformation.
- **2026-11-30:** Completed Stage 7.2 rolling historical team features.
- **2026-11-30:** Completed Stage 7.3 game-level pregame feature assembly.
- **2026-11-30:** Completed Stage 7.4 validated Parquet publication with JSON provenance and SHA-256 verification.
- **2026-11-30:** Stage 7 marked complete. Stage 8 baseline model development identified as the next milestone.

## Current Project Status — 2026-11-30

**Current phase:** Team-level machine learning and robust evaluation completed  
**Latest completed milestone:** Stage 8.6 — Robust Model Evaluation and Experiment Tracking  
**Next milestone:** Stage 9 — Advanced Pregame Feature Engineering  
**Verification source:** Project owner's local PowerShell execution output  
**GitHub synchronization:** Pending verification

### Executive Summary

The NBA prediction pipeline has progressed from historical NBA data ingestion through game-level processing, leakage-aware pregame feature engineering, baseline modelling, advanced model comparison, and robust chronological evaluation.

The current system supports historical predictions for:

- Home-team win outcomes and probabilities.
- Home-team and away-team final scores.
- Home-team point margins.

Player-level statistics, historical injuries, automated inference, dashboards and deployment remain future work.

### Historical Data and Model Splits

| Dataset | Games |
|---|---:|
| Training: 2015–16 through 2023–24 | 10,749 |
| Validation: 2024–25 | 1,230 |
| Held-out test: 2025–26 | 1,230 |
| Total | 13,209 |

**Features:** 22 pregame predictors.

**Processed feature dataset:**

`data/processed/nba/features/team_pregame_features_2015-16_to_2025-26.parquet`

**Split configuration:**

`configs/model_splits.json`

The held-out test season has not been evaluated.

### Completed Modelling Milestones

| Stage | Description | Status |
|---|---|---|
| 7 | Pregame feature engineering | Completed |
| 8.1 | Chronological data splits | Completed |
| 8.2 | Classification baselines | Completed |
| 8.3 | Probability calibration diagnostics | Completed |
| 8.4 | Score and margin regression | Completed |
| 8.5 | Advanced model comparison | Completed |
| 8.6 | Robust evaluation and experiment tracking | Completed |
| 9 | Advanced pregame feature engineering | Next |
| 10+ | Player statistics, availability, inference and deployment | Planned |

### Stage 8.6 — Verified Results

**Execution date:** 2026-11-30

- Pytest: 105 tests passed in 7.68 seconds.
- Ruff: all checks passed.
- Chronological cross-validation completed.
- Paired bootstrap confidence intervals generated.
- Experiment JSON report written.
- Held-out 2025–26 test season not evaluated.

**Experiment report:**

`reports/experiments/stage_8_6.json`

#### Chronological Cross-Validation

| Target | Baseline CV error | Gradient boosting CV error |
|---|---:|---:|
| Home win — log loss | 0.6528 | 0.6552 |
| Home points — MAE | 9.3900 | 9.4598 |
| Away points — MAE | 9.3270 | 9.3382 |
| Home margin — MAE | 11.1599 | 11.2156 |

Lower error is better.

#### Paired Bootstrap — 2024–25 Validation

Difference = gradient boosting error minus baseline error.

| Target | Difference | Approximate 95% CI |
|---|---:|---|
| Home win | +0.0018 | [-0.0045, +0.0081] |
| Home points | +0.0263 | [-0.0620, +0.1190] |
| Away points | -0.0278 | [-0.1064, +0.0504] |
| Home margin | +0.0908 | [-0.0081, +0.1907] |

All intervals contain zero. The observed validation
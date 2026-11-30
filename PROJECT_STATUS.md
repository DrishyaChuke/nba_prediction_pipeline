# NBA Prediction Model/Pipeline — Project Status

**Last updated:** 2026-11-30  
**Current phase:** Team-level historical modelling and robust validation completed  
**Latest completed milestone:** Stage 8.6 — Robust Model Evaluation  
**Next proposed milestone:** Stage 9 — Advanced Pregame Feature Engineering  
**Evidence standard:** Repository artifacts inspected on GitHub and terminal results supplied by the project owner. No local execution was performed to prepare this document.  
**Git status:** Local commit `df1404d` created; after `git fetch origin`, local `main` was two commits ahead of `origin/main`. A successful push has **not** been confirmed.

## 1. Project mission and scope

Build a reproducible end-to-end NBA prediction system for game winners and win probabilities, final home/away scores and margins, player box-score statistics (initially points, rebounds and assists), and injury-aware forecasts. The broader project includes data ingestion, validation, feature engineering, chronological evaluation, inference, dashboards, automation and deployment.

**Priorities:** Predictive accuracy, honest out-of-time evaluation, leakage prevention, source provenance and maintainable engineering. Python, `nba_api`, Parquet, pandas, scikit-learn, pytest, Ruff and Git are in current use. SQL, Databricks, Spark, Delta Lake, MLflow, Docker and Streamlit are possible future additions, **not confirmed deployed components**.

**Historical collection:** NBA regular-season team games from 2015–16 through 2025–26. The ongoing 2026–27 season is not part of the current completed-season dataset.

## 2. Executive project dashboard

| Workstream | Current status | Evidence / qualification |
| --- | --- | --- |
| Scope and architecture | Documented | `PROJECT_OVERVIEW.md`, `ARCHITECTURE.md`; some architecture remains aspirational |
| Development environment | Established | Windows, PowerShell, Python 3.12.10 and `.venv` reported |
| NBA API connectivity and team-game ingestion | Completed | NBA.com Stats via `nba_api` / `LeagueGameFinder` |
| Raw historical archive | Completed | 11 season-level Parquet/JSON snapshot pairs; 26,418 team-game rows |
| Historical quality audit | Completed for implemented rules | 11 PASS / 0 FAIL, owner-confirmed after 2019–20 date-boundary correction |
| One-row-per-game processing | Completed | 13,209 games; derived home/away scores and outcomes |
| Pregame feature engineering | Completed, initial version | 22 home/away historical features; leakage regression tests |
| Feature dataset publication | Completed | 13,209 rows, 31 columns; Parquet and JSON manifest |
| Chronological model splits | Completed | 10,749 train / 1,230 validation / 1,230 held-out test |
| Classification and score baselines | Completed | Logistic regression and Ridge models |
| Advanced model comparison | Completed | Histogram gradient boosting versus baselines |
| Robust validation and experiment tracking | Completed | Three chronological CV folds, paired bootstrap, JSON report |
| Automated tests and lint | Passing at last reported run | **105 tests passed in 7.68 s**; Ruff `All checks passed!` |
| Player statistics ingestion | Not started / not verified | Player box-score source and contracts still needed |
| Injury and availability ingestion | Not started / not verified | Point-in-time historical reports not yet sourced |
| Production inference, dashboard and automation | Not started / not verified | No deployed prediction service or dashboard claimed |
| GitHub synchronization | Pending confirmation | Local `df1404d`; remote comparison showed two unpublished commits |

## 3. Repository, source and provenance

**Repository:** https://github.com/DrishyaChuke/nba_prediction_pipeline  
**Last reported local workspace:** `C:\Users\User\Desktop\Projects\nba_prediction_pipeline`  
**Branch:** `main`  
**Latest locally committed checkpoint:** `df1404d` — `feat: complete NBA prediction pipeline through stage 8.6`  
**Previous local commit:** `486db56` — `docs: record completed stage 7 feature engineering`

**Primary source:** NBA.com Stats, `LeagueGameFinder`, NBA league (`00`), `Regular Season`. A raw row represents one team's performance in one game, keyed by (`GAME_ID`, `TEAM_ID`); two rows correspond to each `GAME_ID`. Relevant source fields include `GAME_ID`, `GAME_DATE`, `TEAM_ID`, `TEAM_ABBREVIATION`, `MATCHUP`, `WL` and `PTS`.

Raw season snapshots are stored locally under `data/raw/nba/team_games/team_games_<season>.parquet` with adjacent JSON provenance recording source, endpoint, season, retrieval timestamp, row counts and columns. Initial 2015–16 and 2024–25 snapshots were retrieved on 2026-11-27; individual collection timestamps should be read from their metadata, not assumed identical. Generated local datasets are excluded from Git; committed code and small experiment metadata are the portable reproducibility layer.

**Source limitations:** NBA.com Stats availability, rate limits and redistribution/licensing terms require formal review. Dataset totals and structural checks do not constitute an independent game-by-game reconciliation against an official schedule. Missing source values must not be replaced with zero without an explicit semantic rule.

## 4. Data inventory and quality

### 4.1 Historical coverage

| Seasons | Games per season | Notes |
| --- | ---: | --- |
| 2015–16 through 2018–19 | 1,230 | Four regular seasons |
| 2019–20 | 1,059 | COVID-19 interruption / restart |
| 2020–21 | 1,080 | Shortened regular season |
| 2021–22 through 2025–26 | 1,230 | Five regular seasons |
| **Total** | **13,209** | **26,418 team-game rows; 11 seasons** |

Reported season-level validations found 30 teams per season, exactly two team rows per game, no duplicate (`GAME_ID`, `TEAM_ID`) keys, valid winning/losing outcomes and consistent scores. The historical audit ultimately reported **11 PASS / 0 FAIL** after the 2019–20 calendar correction.

### 4.2 Implemented validation controls

- Required fields and null checks; uniqueness and two-team-per-game checks.
- Exactly one winner and one loser; nonnegative numeric scores; winner scores strictly higher.
- Accepted and rejected matchup-format validation, including game-level representations.
- Season game counts, team counts, source/manifest consistency and retrieval timestamps.
- Broad season date-boundary checks, including an explicit 2019–20 exception.
- Cross-season column-name/order consistency and a generated `reports/data_quality/team_games_audit.json` report.
- Processed dataset row-count, game uniqueness, target consistency and published-file SHA-256 checks.

**Known exceptions and decisions:** Five 2025–26 games used a shared game-level `MATCHUP` string rather than the usual team-relative strings: `0022500147`, `0022501229`, `0022501230`, `0022500578`, `0022500602`. Validation was extended to support both representations without rewriting raw values. Nominal home/away designation must not be conflated with physical venue for neutral-site games. The 2019–20 audit calendar was extended through August 2020, with an exclusive upper boundary of 2020-09-01.

**Remaining data-quality gaps:** Independent schedule reconciliation; full dtype and semantic schema contracts; complete data dictionary; atomic multi-file raw snapshot commits; source rights and API reliability documentation.

## 5. Completed engineering milestones

### Stage 6 — Ingestion, historical audit and game-level processing

- **6.4:** Initial NBA API connection and 2024–25 snapshot; 2,460 team-game rows, 1,230 games, 30 teams.
- **6.5:** Game outcome, score and matchup integrity validation.
- **6.6:** Historical backfill across 2015–16 to 2025–26; 11 snapshot pairs, 13,209 games.
- **6.6.9:** Matchup-format exceptions investigated and validator expanded.
- **6.7:** Multi-season read-only audit, JSON report, 2019–20 calendar fix; 11 PASS / 0 FAIL owner-confirmed.
- **6.8–6.9:** Canonical one-row-per-game processing and persisted game-level dataset; implementation includes `src/nba_pipeline/processing/game_level.py`, `game_dataset.py`, `scripts/verify_game_level.py` and `scripts/build_game_dataset.py`. The game-level dataset supports home/away IDs, points, winner and margin. Earlier stage records and tests reported reconciliation to 13,209 games.

### Stage 7 — Pregame feature engineering and publication

| Stage | Implementation | Result |
| --- | --- | --- |
| 7.1 Team history | `features/team_history.py` | 13,209 games transformed into 26,418 team-perspective rows; 13,209 home and away records each |
| 7.2 Rolling features | `features/rolling_team.py` | 11 historical features per team; five- and ten-game windows |
| 7.3 Game assembly | `features/game_pregame.py` | 13,209 game rows, 22 predictors, 4 targets, 5 identifiers; 31 columns |
| 7.4 Publication | `features/feature_dataset.py`; `scripts/build_feature_dataset.py` | Parquet and JSON manifest with checksums, validation and overwrite protection |

**Published feature dataset:** `data/processed/nba/features/team_pregame_features_2015-16_to_2025-26.parquet`  
**Manifest:** `data/processed/nba/features/team_pregame_features_2015-16_to_2025-26.json`

**Identifiers (5):** `game_id`, `season`, `game_date`, `home_team_id`, `away_team_id`.

**Targets (4):** `home_win`, `home_points`, `away_points`, `home_margin`.

**Predictors (22):** For each of home and away teams: prior games played, rest days, back-to-back flag, and rolling win percentage, points scored, points allowed and margin over the previous 5 and 10 games.

**Leakage safeguards:** Rolling values are shifted to exclude the target game and reset by season/team. Insufficient history remains missing, not zero. Tests verify that changing a game's own score does not change its pregame predictors and that changing later results does not change earlier records. These tests establish important historical protections, but do not yet prove a complete real-time point-in-time feature contract.

**Observed availability:** 24,768 team records with five-game history; 23,118 with ten-game history. First team-season games total 330. The game-level dataset has 1,640 missing home ten-game histories and 1,660 missing away ten-game histories.

## 6. Stage 8 — Team prediction model development

### 6.1 Chronological data policy

**Split configuration:** `configs/model_splits.json`  
**Strategy:** Season-chronological; do not shuffle games across temporal partitions.

| Partition | Seasons | Games | Role |
| --- | --- | ---: | --- |
| Train | 2015–16 through 2023–24 | 10,749 | Model fitting and chronological cross-validation |
| Validation | 2024–25 | 1,230 | Model comparison and diagnostic checks |
| **Held-out test** | **2025–26** | **1,230** | **Not evaluated; reserve for final assessment** |
| **Total** | **2015–16 through 2025–26** | **13,209** | |

The experiment uses **22 predictors**. Target-game scores and outcomes are labels, not input features. Preprocessing must be fitted only on the training portion applicable to each fold. The 2024–25 validation season has already influenced model comparison; it is not an untouched final test.

### 6.2 Completed stages

| Stage | Completed work | Key code / evidence |
| --- | --- | --- |
| 8.1 | Chronological split definition and auditing | `models/data_split.py`, `scripts/audit_model_splits.py`, `configs/model_splits.json` |
| 8.2 | Game-winner classification baselines | `models/baselines.py`, `scripts/train_baselines.py` |
| 8.3 | Classification evaluation and calibration diagnostics | `scripts/evaluate_calibration.py`, `tests/test_calibration.py` |
| 8.4 | Home/away points and margin regression baselines | `models/score_regression.py`, `scripts/train_score_baselines.py` |
| 8.5 | Advanced histogram gradient boosting comparison | `models/advanced.py`, `scripts/compare_advanced_models.py` |
| 8.6 | Robust evaluation, chronological CV and bootstrap uncertainty | `models/robust_evaluation.py`, `scripts/evaluate_robustness.py`, `reports/experiments/stage_8_6.json` |

**Note:** The presence of calibration evaluation code/tests is verified in the commit listing; this status document does not assert an uninspected calibration metric or that calibrated probabilities are already production-ready.

### 6.3 Stage 8.6 — Reproducible experiment record

**Experiment report:** `reports/experiments/stage_8_6.json`  
**Report creation timestamp:** `2026-11-30T07:30:18.351872+00:00`  
**Python:** 3.12.10  
**Reported package versions:** pandas 3.1.1; NumPy 2.5.5; scikit-learn 1.9.1  
**Dataset SHA-256:** `12df165c759f231da3f2551e96397da8838dfa0534462e3e888f058c542c66aa`  
**Split configuration SHA-256:** `2f521285d5d91e6671c02562c076b2273445a737ddf7ebcc763f7fbe2e970435`  
**Git SHA recorded at experiment time:** `486db560edef7c0d48fc50d6b9fc11b326b5f1c5` (not the later Stage 8.6 commit).  
**Cross-validation validation seasons:** 2021–22, 2022–23 and 2023–24.  
**Bootstrap:** 2,000 paired game-level IID percentile resamples, nominal 95% confidence intervals.

#### Chronological cross-validation: mean error

| Target | Metric | Baseline | Histogram gradient boosting | Better mean |
| --- | --- | ---: | ---: | --- |
| Home win | Log loss | **0.6528** | 0.6552 | Logistic regression |
| Home points | MAE (points) | **9.3900** | 9.4598 | Ridge |
| Away points | MAE (points) | **9.3270** | 9.3382 | Ridge |
| Home margin | MAE (points) | **11.1599** | 11.2156 | Ridge |

Lower error is better. CV means are computed from three chronological folds; they are not test-set performance.

#### 2024–25 validation: paired bootstrap comparison

The difference below is **boosting error minus baseline error**; positive values favour the baseline.

| Target | Baseline error | Boosting error | Difference | 95% CI for difference |
| --- | ---: | ---: | ---: | --- |
| Home win — log loss | 0.6298 | 0.6316 | +0.0018 | [-0.0045, +0.0081] |
| Home points — MAE | 9.4413 | 9.4676 | +0.0263 | [-0.0620, +0.1190] |
| Away points — MAE | 9.6184 | 9.5906 | -0.0278 | [-0.1064, +0.0504] |
| Home margin — MAE | 11.4078 | 11.4985 | +0.0908 | [-0.0081, +0.1907] |

**Interpretation:** All four intervals include zero. These results do not establish a statistically clear improvement for boosting, nor do they prove the models are equivalent. The paired IID bootstrap treats games as independent resampling units and does not directly model temporal or team-level dependence.

### 6.4 Provisional model selection

Per `docs/decisions/ADR-008-model-selection.md` (**accepted provisionally**):

- **Winner and win probability:** Logistic regression.
- **Home points:** Ridge regression.
- **Away points:** Ridge regression.
- **Displayed margin:** Derive from predicted home minus predicted away points.

A separate Ridge direct-margin baseline was evaluated for comparison; its metrics should not be presented as measured performance of the derived-score margin without an explicit evaluation. Simpler models were retained because boosting did not show a consistent improvement commensurate with added complexity. Model choice may change after feature improvements and further chronological validation.

## 7. Tests, quality gates and verification history

| Evidence | Result | Verification status |
| --- | --- | --- |
| Initial 2024–25 NBA API test | 2,460 rows / 1,230 games | Owner-supplied execution |
| Historical audit | 11 PASS / 0 FAIL | Owner-confirmed after calendar correction |
| Stage 7 transformation/publication | 13,209 games, 22 predictors, checksummed manifest | Owner-supplied execution and repository documentation |
| Stage 8.6 automated tests | **105 passed in 7.68 s** | Owner-supplied terminal output |
| Stage 8.6 Ruff | **All checks passed!** | Owner-supplied terminal output |
| Stage 8.6 experiment | Report JSON exists with hashes and numerical results | GitHub artifact inspected |
| Held-out 2025–26 evaluation | **Not run** | `held_out_test_evaluated: false` in experiment report |
| Dashboard, cloud jobs or deployed inference | No verified run | Outstanding |

Suggested repeatable local checks:

```powershell
python -m pytest -q
python -m ruff check .
python scripts/audit_team_games.py
python scripts/evaluate_robustness.py
```

Execution of these commands in a new environment requires local datasets and installed dependencies; they were **not run** during this documentation update.

## 8. Current repository assets

| Area | Important paths |
| --- | --- |
| Project context | `PROJECT_OVERVIEW.md`, `ARCHITECTURE.md`, `PROJECT_STATUS.md` |
| Raw ingestion | `src/nba_pipeline/ingestion/team_games.py`, `scripts/backfill_team_games.py` |
| Historical auditing | `scripts/audit_team_games.py`, `reports/data_quality/` (generated, ignored) |
| Game-level processing | `src/nba_pipeline/processing/game_level.py`, `game_dataset.py` |
| Pregame features | `src/nba_pipeline/features/team_history.py`, `rolling_team.py`, `game_pregame.py`, `feature_dataset.py` |
| Model implementations | `src/nba_pipeline/models/data_split.py`, `baselines.py`, `score_regression.py`, `advanced.py`, `robust_evaluation.py` |
| Training/evaluation scripts | `scripts/train_baselines.py`, `train_score_baselines.py`, `compare_advanced_models.py`, `evaluate_calibration.py`, `evaluate_robustness.py` |
| Experiment and decisions | `reports/experiments/stage_8_6.json`, `docs/decisions/ADR-008-model-selection.md` |
| Splits | `configs/model_splits.json` |
| Tests | `tests/` (105 passed at last reported run) |
| Local data | `data/raw/`, `data/processed/` (excluded from Git except placeholder files) |

The broad `.gitignore` rule `models/` previously excluded Python model source files. The owner removed the problematic rule and confirmed `src/nba_pipeline/models/` was included in commit `df1404d`. The last reported `git ls-files data .venv` showed only `data/.gitkeep`, not the local datasets or virtual environment.

## 9. Risks, limitations and unresolved decisions

1. **Final generalization unknown:** The 2025–26 held-out test remains unevaluated. Do not use it to iterate on features or models.
2. **Limited model comparison evidence:** Three chronological CV folds; 2024–25 validation reused in development; all bootstrap difference intervals cross zero.
3. **Temporal dependence:** IID game-level bootstrap may understate uncertainty when outcomes are correlated by team or time; consider blocked/season-level sensitivity analyses.
4. **Early-season missingness:** Five- and ten-game rolling statistics are intentionally unavailable until sufficient games have occurred; maintain explicit missing-value handling.
5. **Prediction cutoff not fully operationalized:** Historical shifted features are not a complete live-data availability guarantee. Define as-of timestamps and ensure no post-cutoff data enter inference.
6. **Feature limitations:** No explicit opponent-adjusted strength, pace/possession-normalized efficiency, roster continuity, player availability or injuries in the initial 22 features.
7. **Source reconciliation:** Independent game-ID/schedule comparison and stronger cross-season dtype/semantic contracts remain open.
8. **Licensing and resilience:** NBA source terms, throttling, retry/backoff, atomic snapshot writes and disaster recovery require further documentation and testing.
9. **Player-level work:** Box scores, minutes, DNP status, roster changes and point-in-time historical injury reports are not yet ingested.
10. **No deployment:** No verified automated refresh, production prediction endpoint, Streamlit dashboard, Databricks pipeline, MLflow server or Docker deployment.
11. **GitHub publication:** Local commit exists, but successful `git push origin main` and matching local/remote SHA have not yet been supplied.

## 10. Next recommended milestone — Stage 9

**Goal:** Improve predictive signal using strictly pregame information while preserving the held-out 2025–26 season.

1. **Confirm Git sync:** `git push origin main`; verify `git status` and `git rev-parse HEAD` versus `git rev-parse origin/main`. Do not mark complete without output.
2. **Audit the current feature contract:** Validate feature definitions, chronological ordering, missingness, same-day ordering and game-completion cutoffs.
3. **Add justified pregame signals:** Candidate features include opponent-adjusted team strength, pace/efficiency where source fields support them, strength of schedule, season-to-date trends and home/away splits. Confirm source availability and leakage safety first.
4. **Run ablation experiments:** Compare the 22-feature baseline with feature groups using identical chronological folds and consistent preprocessing.
5. **Assess robustness:** Report log loss, Brier score, calibration, winner accuracy, score/margin MAE and season-level variability where implemented; distinguish validation and CV from test metrics.
6. **Update reproducibility records:** Version feature schema, datasets, configurations, results, decisions and `PROJECT_STATUS.md`.
7. **Only after model selection is frozen:** Run the final held-out 2025–26 assessment once, documenting limitations and any subsequent changes as a new experiment.

**Stage 9 acceptance criteria (planned, not achieved):** leakage-safe new feature definitions and tests; reproducible ablations; documented chronological comparisons; explicit missingness and provenance; no premature held-out test evaluation.

**Subsequent workstreams:** Player-game data and availability history; player points/rebounds/assists models; pre-tipoff inference workflow; dashboard and pipeline scheduling; deployment and monitoring. The sequence and tooling should be chosen based on measured need and available resources.

## 11. Milestone and change log

| Date | Milestone | Outcome |
| --- | --- | --- |
| 2026-11-27 | Repository and environment | Project skeleton, Git, Python environment, initial NBA API connectivity |
| 2026-11-27 onward | Stages 6.4–6.6 | Team-game ingestion and 11-season backfill |
| Late Nov 2026 | Stages 6.6.9–6.7 | Matchup exception handling and historical audit; 2019–20 calendar fix |
| Late Nov 2026 | Stages 6.8–6.9 | Canonical game-level processing and publication |
| 2026-11-30 | Stages 7.1–7.4 | Historical team features, 22 pregame predictors and Parquet publication |
| 2026-11-30 | Stages 8.1–8.5 | Chronological splits, baseline models, calibration diagnostics and boosting comparison |
| 2026-11-30 | Stage 8.6 | Three-fold chronological CV, paired bootstrap, tracked experiment, provisional ADR-008 |
| 2026-11-30 | Local Git checkpoint | `df1404d` created; two local commits ahead of `origin/main`; push not confirmed |

## 12. Session handoff and source-of-truth rules

For each substantial future session, record the date, objective, files changed, source/dataset provenance, commands actually executed, test/lint outputs, experiment hashes and metrics, open issues, decisions, commit SHA, push status and next action. The repository, committed configuration, experiment JSON and approved decision records take precedence over unverified summaries.

**Current handoff:** Stages 6–8.6 are complete to the evidence level above. The provisional team-level models are logistic regression for win probabilities and Ridge for home/away scores, with derived margin. The 2025–26 test remains untouched. Confirm GitHub synchronization, then begin Stage 9 feature audit and controlled improvements. Do not claim player-level, injury-aware or deployed predictions yet.

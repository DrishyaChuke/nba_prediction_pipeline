# NBA Prediction Model/Pipeline --- Architecture

> **Document status:** Initial proposal. This is not evidence that any
> component has been implemented. Verify the repository, environment,
> data sources, and deployment constraints before treating proposals as
> decisions.

## 1. Architecture goals

-   Reproducible ingestion and transformation from raw source records to
    model-ready data.
-   Clear separation between source data, cleaned canonical tables,
    features, model training, inference, and presentation.
-   Traceable data lineage, validation results, model versions, and
    prediction timestamps.
-   Leakage-safe forecasting based only on information available at the
    prediction cutoff.
-   Cost-aware implementation that is appropriate for a portfolio
    project and its actual data volume.

## 2. Proposed end-to-end flow

``` text
Authoritative and supplemental sources
  ├── NBA statistics and game box scores
  ├── Official NBA injury reports
  ├── Basketball-Reference (cross-checks / supplemental aggregates)
  └── Reputable public bulk datasets (bootstrap / cross-checks)
                    |
                    v
          Ingestion and source archive
  ├── Preserve original payloads/files where permitted
  ├── Record source URL, retrieval timestamp, and source version
  └── Log ingestion status and errors
                    |
                    v
            Raw / Bronze layer
                    |
                    v
       Cleaning and quality validation
  ├── Standardise dates, IDs, and data types
  ├── Deduplicate and reconcile records
  ├── Distinguish missing from zero
  └── Record validation failures and provenance
                    |
                    v
       Canonical / Silver tables
  ├── dim_player
  ├── dim_team
  ├── fact_game
  ├── fact_player_game
  ├── fact_injury_report (versioned reports)
  └── fact_player_status (where supported)
                    |
                    v
          Feature / Gold layer
  ├── Rolling player and team performance
  ├── Rest, schedule, home/away, and opponent context
  ├── Pregame availability features
  └── Point-in-time feature snapshots
                    |
                    v
       Training, evaluation, and tracking
  ├── Baselines first
  ├── Chronological splits
  ├── Leakage checks and error analysis
  └── Versioned metrics and model artifacts
                    |
                    v
              Inference layer
  ├── Game winner / probability
  ├── Final scores / margin
  └── Player points, rebounds, assists
                    |
                    v
          Dashboard / reporting
  ├── Upcoming predictions
  ├── Model performance and calibration
  └── Data freshness and pipeline health
```

## 3. Proposed logical components

  ------------------------------------------------------------------------
  Component         Responsibility    Candidate          Status
                                      implementation     
  ----------------- ----------------- ------------------ -----------------
  Source collectors Retrieve game,    Python; documented To verify
                    player, team, and APIs/pages/files   
                    injury data                          

  Raw archive       Preserve original Local files or     To decide
                    source records    object storage     
                    and provenance                       

  Transformations   Clean,            Python with Pandas To decide
                    standardise,      or Polars; SQL as  
                    join, and         useful             
                    validate data                        

  Analytical        Store queryable   Parquet;           Candidate, not
  storage           historical        optionally Delta   confirmed
                    datasets          Lake/Databricks    

  Feature           Create time-aware Python and/or SQL  To implement
  generation        features for each                    
                    prediction cutoff                    

  Model training    Fit baseline and  Scikit-learn and   To decide
                    candidate models  other justified    
                                      libraries          

  Experiment        Track             MLflow or a        Candidate, not
  tracking          configurations,   simpler tracked    confirmed
                    metrics, and      log                
                    artifacts                            

  Inference         Generate          Python module or   To implement
                    reproducible      API/batch job      
                    forecasts                            

  Dashboard         Display           Streamlit or       Candidate, not
                    predictions,      another justified  confirmed
                    metrics, and      UI                 
                    freshness                            

  Automation        Schedule          Simple             To decide
                    ingestion, tests, scheduler/CI       
                    and refreshes     first;             
                                      orchestrator if    
                                      needed             

  CI and version    Review code and   GitHub and GitHub  To verify
  control           run tests         Actions if         
                                      available          
  ------------------------------------------------------------------------

## 4. Proposed canonical data entities

### `dim_player`

One row per canonical player identifier, with source ID mappings and
stable attributes where available. Avoid using player names alone as
join keys.

### `dim_team`

Canonical team identifiers and season-aware team metadata. Preserve
historical abbreviations and names through explicit mappings when
needed.

### `fact_game`

One row per game. Suggested fields include: - `game_id` - `game_date` -
`season` - `season_type` - `home_team_id` - `away_team_id` -
`home_score` - `away_score` - `source_id` or source lineage fields

### `fact_player_game`

One row per player appearance/box-score record, keyed by `game_id` and
`player_id` (and validated for team/trade edge cases). Suggested fields
include minutes, points, rebounds, assists, steals, blocks, turnovers,
shooting attempts/makes, and plus/minus where available.

Important: a source may omit players who did not appear. Do not infer
availability or health from the absence of a player-game row.

### `fact_injury_report`

One row per player, game, and report version. Retain the original report
timestamp, source, status, and detail where published. Do not overwrite
prior versions with the latest status.

### `fact_player_status`

Observed participation and DNP/starter information where the source
provides it. This describes what happened, not necessarily what was
knowable before the game.

## 5. Point-in-time and leakage rules

-   Store timestamps and preserve source publication/retrieval times
    where available.
-   For each prediction, define a clear cutoff timestamp.
-   Injury features must use the latest report available at or before
    that cutoff---not a later update.
-   Rolling player/team features must use games completed before the
    prediction cutoff.
-   Exclude target-game box scores and postgame information from pregame
    features.
-   Separate actual participation outcomes from pregame status features.
-   Record unknown or unavailable status distinctly from confirmed
    available, out, or zero-valued statistics.
-   Use chronological train/validation/test splits and document the date
    ranges.

## 6. Proposed repository layout

This layout is a starting proposal only. Inspect and preserve any
existing repository structure before adopting it.

``` text
nba-prediction-pipeline/
├── README.md
├── PROJECT_OVERVIEW.md
├── ARCHITECTURE.md
├── PROJECT_STATUS.md
├── DATA_DICTIONARY.md
├── DECISIONS_AND_SOURCES.md
├── MODEL_EXPERIMENTS.md
├── pyproject.toml              # or requirements.txt, choose one approach
├── .env.example                # placeholder names only; never real secrets
├── .gitignore
├── configs/
├── data/                       # normally ignored by Git if large/private
│   ├── raw/
│   ├── interim/
│   ├── processed/
│   └── features/
├── src/
│   └── nba_pipeline/
│       ├── ingestion/
│       ├── validation/
│       ├── transformations/
│       ├── features/
│       ├── models/
│       ├── inference/
│       └── dashboard/
├── tests/
├── notebooks/                  # exploratory work only
└── scripts/
```

Do not commit large raw datasets, credentials, or licensed data unless
repository and source terms permit it. The actual directory names should
follow the existing repository if one already exists.

## 7. Data quality and operational controls

-   Validate primary keys and duplicate rates.
-   Check score consistency and winner derivation.
-   Check expected date and season coverage.
-   Track null rates and unexpected category values.
-   Compare selected records with an authoritative source.
-   Log row counts before and after transformations.
-   Make ingestion rerunnable and avoid duplicate inserts.
-   Keep raw source files immutable where permitted.
-   Track last successful refresh and failed batches.
-   Test transformations and point-in-time feature logic.

## 8. Decisions still required

Do not treat these as settled until confirmed: 1. Existing GitHub
repository and current directory structure. 2. Local machine, Python
version, available RAM/storage, and execution environment. 3. Data
already downloaded and current source access constraints. 4. Local-first
versus cloud-first storage. 5. Whether Databricks/Delta Lake is
necessary or Parquet plus local SQL is sufficient initially. 6. Whether
Docker, MLflow, and Streamlit are installed or intended. 7. Initial
modelling priority and prediction cutoff (for example, pregame
predictions at a fixed time). 8. Budget and any free-tier constraints.
9. How the pipeline will be scheduled and deployed.

## 9. Architecture change policy

When a decision changes, record the reason, alternatives considered,
consequences, and date in `DECISIONS_AND_SOURCES.md`. Update this
document only when the architecture actually changes. Clearly
distinguish planned, in-progress, verified, and blocked components.

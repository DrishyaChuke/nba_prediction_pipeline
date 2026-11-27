# NBA Prediction Model/Pipeline --- Project Overview

## 1. Purpose

Build a reproducible, end-to-end NBA prediction pipeline that collects
and validates historical/current NBA data, creates leakage-safe
features, trains and evaluates forecasting models, and presents
predictions through a dashboard.

## 2. Prediction objectives

The intended prediction tasks are: - **Game outcome:** home/away winner
and win probability. - **Game scoring:** predicted home score, away
score, and point margin. - **Player statistics:** predictions for
points, rebounds, assists, and potentially other box-score statistics. -
**Availability-aware forecasting:** incorporate player availability and
injury information that was published before the prediction cutoff.

These are project goals, not claims that models or dashboards have
already been implemented.

## 3. Data scope

-   **League:** NBA.
-   **Target historical coverage:** 2015--16 season through the latest
    verifiable completed games.
-   **Competition types:** regular season and playoffs should be
    identified separately.
-   **Core data domains:** player game statistics, team/game results,
    final scores, player/team identifiers, injury reports,
    availability/status, and relevant pregame context.
-   **Preferred sources:** official NBA statistics and injury reports
    first; Basketball-Reference and reputable public datasets as
    supplements.
-   **Preferred storage/exchange formats:** Parquet for analytical
    datasets; CSV for inspection and interchange.

Historical injury/availability coverage may be incomplete. Missing
information must remain distinguishable from a confirmed
healthy/available status.

## 4. Intended technical outcomes

The planned system should eventually support: 1. Data ingestion and
source provenance. 2. Data cleaning, standardisation, and quality
validation. 3. Canonical player, team, and game tables. 4. Feature
engineering using only information available at prediction time. 5.
Reproducible model training and chronological evaluation. 6. Batch or
on-demand inference. 7. An interactive dashboard for predictions and
evaluation. 8. Documentation, tests, and repeatable setup instructions.

## 5. Machine-learning principles

-   Establish simple baselines before trying complex models.
-   Use chronological train/validation/test splits.
-   Prevent target leakage, including leakage from postgame statistics
    or later injury-report updates.
-   Evaluate game probabilities with suitable metrics such as log loss,
    Brier score, accuracy, and calibration.
-   Evaluate score and player-stat predictions with MAE/RMSE and
    relevant error analysis.
-   Report actual measured results and limitations; do not claim
    experiments passed without evidence.

## 6. Engineering principles

-   Keep ingestion, transformation, features, training, inference, and
    dashboard code modular.
-   Use configuration rather than scattering paths and settings through
    code.
-   Include logging, error handling, validation, and tests.
-   Track source URLs, retrieval timestamps, source versions, and
    processing versions where possible.
-   Do not expose credentials or secrets.
-   Inspect the existing repository before changing code or choosing
    tools.

## 7. Success criteria

The project will be considered demonstrable when it has: - A documented
and validated dataset with known coverage and limitations. - A
reproducible pipeline from raw data to model-ready features. - Baseline
models and leakage-safe chronological evaluation. - Documented metrics
and error analysis. - A working prediction workflow and dashboard. -
Setup instructions, tests, and current project documentation.

## 8. Current state and assumptions

**Status:** Not yet verified in this document. Update after inspecting
the actual repository and environment.

**Assumptions to confirm:** - Whether a GitHub repository already exists
and its URL. - Which data has already been downloaded or collected. -
Which tools are installed and configured. - Whether Databricks, Delta
Lake, Docker, MLflow, and Streamlit are approved choices or still
candidates. - The initial priority among game outcomes, final scores,
and player-stat predictions.

Do not treat proposed tools or planned deliverables as implemented until
verified.

# ADR-008 — Initial Team Prediction Model Selection

**Date:** 2026-11-30  
**Status:** Accepted provisionally  
**Stage:** 8.6 — Robust Model Evaluation

## Context

The NBA prediction pipeline compares logistic regression and Ridge regression against histogram gradient boosting for game winners, final scores and point margins.

Models were evaluated using chronological cross-validation over the 2021–22, 2022–23 and 2023–24 seasons, followed by validation on 2024–25.

The held-out 2025–26 test season was not evaluated.

## Decision

Retain the following models as the preferred candidates:

- Game winner and win probability: Logistic regression.
- Home points: Ridge regression.
- Away points: Ridge regression.
- Home margin: Derived from predicted home and away scores.

## Evidence

| Target | Baseline CV error | Boosting CV error |
|---|---:|---:|
| Home win (log loss) | 0.6528 | 0.6552 |
| Home points (MAE) | 9.3900 | 9.4598 |
| Away points (MAE) | 9.3270 | 9.3382 |
| Home margin (MAE) | 11.1599 | 11.2156 |

Paired bootstrap confidence intervals for all four validation differences included zero.

## Rationale

The simpler models achieved lower average cross-validation error on all four targets. Gradient boosting did not demonstrate a sufficiently consistent improvement to justify increased complexity.

The selected models provide interpretable, reproducible baselines for subsequent feature-engineering experiments.

## Limitations

- Model differences are small.
- Bootstrap intervals assume independent game-level resampling.
- Historical CV covers three validation seasons.
- Validation data has already been used in model development.
- Injury-aware and player-availability features are not yet implemented.
- The final held-out test remains unevaluated.

## Next actions

1. Improve pregame feature quality.
2. Add feature ablation experiments.
3. Evaluate improvements with chronological CV.
4. Preserve the held-out test until final model selection.

## Reproducibility

Experiment report: `reports/experiments/stage_8_6.json`

Dataset and configuration hashes are recorded in the experiment report.
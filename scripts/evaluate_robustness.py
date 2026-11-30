
"""Stage 8.6: chronological CV, bootstrap and experiment tracking."""

import hashlib
import json
import platform
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone

from nba_pipeline.models.advanced import (
    build_advanced_model,
    chronological_folds,
    select_advanced_model,
)
from nba_pipeline.models.baselines import build_baseline_models
from nba_pipeline.models.data_split import (
    build_chronological_splits,
    get_feature_columns,
    load_split_config,
)
from nba_pipeline.models.robust_evaluation import paired_bootstrap
from nba_pipeline.models.score_regression import (
    build_regression_models,
)

DATA_PATH = Path(
    "data/processed/nba/features/"
    "team_pregame_features_2015-16_to_2025-26.parquet"
)
CONFIG_PATH = Path("configs/model_splits.json")
REPORT_PATH = Path("reports/experiments/stage_8_6.json")

TASKS = {
    "home_win": "classification",
    "home_points": "regression",
    "away_points": "regression",
    "home_margin": "regression",
}


def sha256_file(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def git_commit():
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def metric_score(model, X, y, task):
    if task == "classification":
        probabilities = np.clip(
            model.predict_proba(X)[:, 1],
            1e-15,
            1 - 1e-15,
        )
        actual = np.asarray(y, dtype=float)
        return float(
            np.mean(
                -actual * np.log(probabilities)
                - (1 - actual) * np.log1p(-probabilities)
            )
        )

    return float(
        np.mean(np.abs(np.asarray(y) - model.predict(X)))
    )


def predictions(model, X, task):
    if task == "classification":
        return model.predict_proba(X)[:, 1]
    return model.predict(X)


def evaluate_target(train, validation, features, target, task):
    if task == "classification":
        baseline = build_baseline_models()["logistic_regression"]
    else:
        baseline = build_regression_models()["ridge"]

    # Same historical folds for the baseline and advanced model.
    baseline_folds = []

    for train_idx, val_idx in chronological_folds(train):
        model = clone(baseline)
        model.fit(
            train.loc[train_idx, features],
            train.loc[train_idx, target],
        )
        score = metric_score(
            model,
            train.loc[val_idx, features],
            train.loc[val_idx, target],
            task,
        )
        baseline_folds.append(score)

    best, _ = select_advanced_model(
        train, features, target, task
    )

    advanced = build_advanced_model(task, best["params"])

    # Fit both on the complete training partition.
    baseline.fit(train[features], train[target])
    advanced.fit(train[features], train[target])

    baseline_pred = predictions(
        baseline, validation[features], task
    )
    advanced_pred = predictions(
        advanced, validation[features], task
    )

    bootstrap = paired_bootstrap(
        validation[target],
        baseline_pred,
        advanced_pred,
        task,
        n_bootstrap=2000,
    )

    return {
        "target": target,
        "task": task,
        "baseline_model": (
            "logistic_regression"
            if task == "classification"
            else "ridge"
        ),
        "advanced_model": "hist_gradient_boosting",
        "advanced_parameters": best["params"],
        "baseline_cv_folds": baseline_folds,
        "baseline_cv_mean": float(np.mean(baseline_folds)),
        "advanced_cv_folds": best["fold_scores"],
        "advanced_cv_mean": best["mean_score"],
        "validation_bootstrap": bootstrap,
    }


def main():
    frame = pd.read_parquet(DATA_PATH)
    config = load_split_config(CONFIG_PATH)
    splits = build_chronological_splits(frame, config)

    train = splits["train"]
    validation = splits["validation"]
    features = get_feature_columns()

    print("STAGE 8.6 — ROBUST MODEL EVALUATION")
    print("-" * 65)
    print("Training games:", len(train))
    print("Validation games:", len(validation))
    print("Predictors:", len(features))

    results = {}

    for target, task in TASKS.items():
        result = evaluate_target(
            train, validation, features, target, task
        )
        results[target] = result

        interval = result["validation_bootstrap"]

        print(f"\nTARGET: {target}")
        print(
            "Baseline CV:",
            round(result["baseline_cv_mean"], 4),
        )
        print(
            "Boosting CV:",
            round(result["advanced_cv_mean"], 4),
        )
        print(
            "Validation difference:",
            round(interval["difference"], 4),
        )
        print(
            "95% bootstrap CI:",
            (
                round(interval["ci_lower"], 4),
                round(interval["ci_upper"], 4),
            ),
        )

    report = {
        "stage": "8.6",
        "created_at_utc": datetime.now(UTC).isoformat(),
        "source_file": str(DATA_PATH),
        "source_sha256": sha256_file(DATA_PATH),
        "split_config": str(CONFIG_PATH),
        "split_config_sha256": sha256_file(CONFIG_PATH),
        "git_commit": git_commit(),
        "python_version": platform.python_version(),
        "pandas_version": pd.__version__,
        "numpy_version": np.__version__,
        "sklearn_version": sklearn.__version__,
        "training_games": len(train),
        "validation_games": len(validation),
        "feature_columns": features,
        "cv_validation_seasons": [
            "2021-22", "2022-23", "2023-24"
        ],
        "held_out_test_evaluated": False,
        "results": results,
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, indent=2, allow_nan=False),
        encoding="utf-8",
    )

    print("\nExperiment report:", REPORT_PATH)
    print("Held-out test season not evaluated.")


if __name__ == "__main__":
    main()


"""Build and optionally publish historical pregame features."""

import argparse
import json
from pathlib import Path

from nba_pipeline.features.feature_dataset import (
    build_feature_dataset,
    save_feature_dataset,
)

SOURCE = Path(
    "data/processed/nba/games/"
    "games_2015-16_to_2025-26.parquet"
)

OUTPUT = Path("data/processed/nba/features")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--write",
        action="store_true",
        help="Persist the validated dataset",
    )
    args = parser.parse_args()

    features = build_feature_dataset(SOURCE)

    print("FEATURE DATASET")
    print("Rows:", len(features))
    print("Columns:", len(features.columns))
    print("Seasons:", features["season"].nunique())

    if not args.write:
        print("Dry run successful. No files written.")
        return

    parquet_path, manifest_path = save_feature_dataset(
        features, SOURCE, OUTPUT
    )

    manifest = json.loads(
        manifest_path.read_text(encoding="utf-8")
    )

    print("Parquet:", parquet_path)
    print("Manifest:", manifest_path)
    print("SHA-256:", manifest["parquet_sha256"])
    print("Publication successful")


if __name__ == "__main__":
    main()

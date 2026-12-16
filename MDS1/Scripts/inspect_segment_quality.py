
from pathlib import Path

import pandas as pd
import numpy as np

# ==================================================
# PROJECT PATHS
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "Results" / "trial_segments_s101.csv"
RESULTS_DIR = ROOT / "Results"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# ==================================================
# LOAD SEGMENT INFORMATION
# ==================================================

def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    df = pd.read_csv(INPUT_FILE)

    df["duration_seconds"] = pd.to_numeric(
        df["duration_seconds"]
    )

    df["gesture_id"] = pd.to_numeric(
        df["gesture_id"]
    )

    # Select active gesture segments
    active = df[
        df["gesture_id"].between(1, 10)
    ].copy()

    # Exclusion recommendation already computed
    # by the recording audit script
    excluded = active[
        active["recommended_exclusion"].astype(bool)
    ].copy()

    valid = active[
        ~active["recommended_exclusion"].astype(bool)
    ].copy()

    print("=" * 70)
    print("SEGMENT QUALITY ANALYSIS - S101")
    print("=" * 70)

    print("\nSEGMENT COUNTS")

    print("All metadata segments:", len(df))
    print("All active segments:", len(active))
    print("Flagged active segments:", len(excluded))
    print("Candidate-valid active segments:", len(valid))

    print("\n" + "=" * 70)
    print("DURATION DISTRIBUTION")
    print("=" * 70)

    for name, subset in [
        ("All active segments", active),
        ("Candidate-valid segments", valid),
        ("Excluded segments", excluded)
    ]:

        print(f"\n{name}")

        if subset.empty:
            print("No segments.")
            continue

        print(
            subset["duration_seconds"]
            .describe(
                percentiles=[
                    0.01,
                    0.05,
                    0.25,
                    0.50,
                    0.75,
                    0.95,
                    0.99
                ]
            )
            .round(4)
        )

        for threshold in [0.05, 0.1, 0.5, 1.0]:

            count = (
                subset["duration_seconds"] < threshold
            ).sum()

            print(
                f"Segments shorter than {threshold}s: "
                f"{count}"
            )

    # --------------------------------------------------
    # Gesture-wise segment quality
    # --------------------------------------------------

    print("\n" + "=" * 70)
    print("GESTURE-WISE VALID SEGMENT ANALYSIS")
    print("=" * 70)

    summary = (
        valid.groupby("gesture_id")
        ["duration_seconds"]
        .agg(
            segment_count="count",
            mean_duration="mean",
            median_duration="median",
            min_duration="min",
            max_duration="max"
        )
        .round(4)
    )

    print(summary.to_string())

    summary.to_csv(
        RESULTS_DIR / "valid_segment_summary_s101.csv"
    )

    # --------------------------------------------------
    # Short segments for investigation
    # --------------------------------------------------

    short = valid[
        valid["duration_seconds"] < 1.0
    ].copy()

    short = short.sort_values(
        "duration_seconds"
    )

    short.to_csv(
        RESULTS_DIR / "short_segments_review_s101.csv",
        index=False
    )

    print("\nSHORT SEGMENTS TO INVESTIGATE:", len(short))

    if not short.empty:

        columns = [
            "gesture_id",
            "duration_seconds",
            "grasp_repetition",
            "object_repetition",
            "position",
            "movement_condition",
            "start_index",
            "end_index_exclusive"
        ]

        print(
            short[columns].to_string(index=False)
        )

    # --------------------------------------------------
    # Save excluded segment information
    # --------------------------------------------------

    excluded.to_csv(
        RESULTS_DIR / "excluded_segments_s101.csv",
        index=False
    )

    print("\n" + "=" * 70)
    print("REPORTS SAVED")
    print("=" * 70)

    print(
        "Valid summary:",
        RESULTS_DIR / "valid_segment_summary_s101.csv"
    )

    print(
        "Short segments:",
        RESULTS_DIR / "short_segments_review_s101.csv"
    )

    print(
        "Excluded segments:",
        RESULTS_DIR / "excluded_segments_s101.csv"
    )


if __name__ == "__main__":
    main()

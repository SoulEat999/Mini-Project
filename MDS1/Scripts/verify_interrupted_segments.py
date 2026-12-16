
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import loadmat

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "Raw_Data" / "MDS1" / "S101_ex1.mat"
SEGMENT_FILE = ROOT / "Results" / "trial_segments_s101.csv"
SHORT_FILE = ROOT / "Results" / "short_segments_review_s101.csv"

RESULTS_DIR = ROOT / "Results"

KEY_COLUMNS = [
    "gesture_id",
    "grasp_repetition",
    "object_id",
    "object_part_id",
    "object_repetition",
    "position",
    "movement_condition"
]


def main():

    print("Loading segment information...")

    segments = pd.read_csv(SEGMENT_FILE)
    short = pd.read_csv(SHORT_FILE)

    segments = segments.sort_values(
        "start_index"
    ).reset_index(drop=True)

    # Load timestamps only
    timestamps = loadmat(
        str(DATA_FILE),
        variable_names=["ts"],
        squeeze_me=True
    )["ts"].ravel()

    dt = np.diff(timestamps)
    normal_interval = np.median(dt[dt > 0])

    records = []

    print("\n" + "=" * 75)
    print("INTERRUPTED SEGMENT CONTINUATION ANALYSIS")
    print("=" * 75)

    for _, row in short.iterrows():

        end = int(row["end_index_exclusive"])

        # Look for a segment beginning immediately after
        # the short fragment in sample-index order.
        following = segments[
            segments["start_index"].astype(int) == end
        ]

        if following.empty:

            records.append({
                "short_start": int(row["start_index"]),
                "short_end": end,
                "continuation_found": False
            })

            continue

        next_row = following.iloc[0]

        gap = (
            timestamps[end] -
            timestamps[end - 1]
        )

        same_metadata = all(
            int(row[column]) == int(next_row[column])
            for column in KEY_COLUMNS
        )

        gap_detected = gap > 2.5 * normal_interval

        confirmed = same_metadata and gap_detected

        print("\nShort segment:", int(row["start_index"]))

        print("Gesture:", int(row["gesture_id"]))
        print("Duration:", round(row["duration_seconds"], 6), "sec")

        print("Time gap:", round(gap, 4), "sec")
        print("Same aligned metadata:", same_metadata)
        print("Timestamp gap detected:", gap_detected)

        print(
            "Next segment duration:",
            round(next_row["duration_seconds"], 4),
            "sec"
        )

        print(
            "Same logical recording condition:",
            confirmed
        )

        record = {
            "short_start": int(row["start_index"]),
            "short_end": end,
            "next_start": end,
            "gap_seconds": float(gap),
            "same_metadata": same_metadata,
            "gap_detected": gap_detected,
            "continuation_found": confirmed,
            "next_duration_seconds": float(
                next_row["duration_seconds"]
            )
        }

        records.append(record)

    report = pd.DataFrame(records)

    output = RESULTS_DIR / "interrupted_segment_verification.csv"

    report.to_csv(output, index=False)

    print("\n" + "=" * 75)
    print("FINAL SUMMARY")
    print("=" * 75)

    print("Short fragments checked:", len(report))

    if not report.empty:

        print(
            "Confirmed same-condition continuations:",
            int(report["continuation_found"].sum())
        )

        print(
            "Unconfirmed cases:",
            int((~report["continuation_found"]).sum())
        )

    print("\nSaved:", output)


if __name__ == "__main__":
    main()

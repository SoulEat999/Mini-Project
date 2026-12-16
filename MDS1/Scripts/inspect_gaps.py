
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import loadmat

# ==================================================
# PROJECT PATHS
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "Raw_Data" / "MDS1" / "S101_ex1.mat"
RESULTS_DIR = ROOT / "Results"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_RATE = 1926
GAP_THRESHOLD = 2.5

VARIABLES = [
    "ts",
    "regrasp",
    "regrasprepetition",
    "reobject",
    "reobjectrepetition",
    "reposition",
    "redynamic"
]


# ==================================================
# LOAD METADATA
# ==================================================

def load_data():

    print("Loading timestamp and trial metadata...")

    data = loadmat(
        str(DATA_FILE),
        variable_names=VARIABLES,
        squeeze_me=True
    )

    return {
        key: np.asarray(data[key]).ravel()
        for key in VARIABLES
    }


# ==================================================
# INSPECT TIMESTAMP GAPS
# ==================================================

def main():

    data = load_data()

    ts = data["ts"].astype(np.float64)

    dt = np.diff(ts)

    positive = dt[dt > 0]

    median_dt = np.median(positive)

    threshold = median_dt * GAP_THRESHOLD

    gap_indices = np.flatnonzero(dt > threshold)

    print("\n" + "=" * 80)
    print("TIMESTAMP GAP ANALYSIS")
    print("=" * 80)

    print(f"Normal interval       : {median_dt:.9f} sec")
    print(f"Gap threshold         : {threshold:.9f} sec")
    print(f"Detected gaps         : {len(gap_indices)}")

    print("\nDetailed gap information:\n")

    records = []

    for index in gap_indices:

        gap = dt[index]

        estimated_intervals = round(gap / median_dt)

        estimated_missing = max(
            0,
            estimated_intervals - 1
        )

        left = index
        right = index + 1

        record = {
            "left_sample_index": int(left),
            "right_sample_index": int(right),
            "timestamp_before": float(ts[left]),
            "timestamp_after": float(ts[right]),
            "interval_seconds": float(gap),
            "interval_multiple": float(gap / median_dt),
            "estimated_missing_intervals": int(estimated_missing),

            "gesture_before": int(data["regrasp"][left]),
            "gesture_after": int(data["regrasp"][right]),

            "repetition_before": int(
                data["regrasprepetition"][left]
            ),
            "repetition_after": int(
                data["regrasprepetition"][right]
            ),

            "object_before": int(data["reobject"][left]),
            "object_after": int(data["reobject"][right]),

            "object_rep_before": int(
                data["reobjectrepetition"][left]
            ),
            "object_rep_after": int(
                data["reobjectrepetition"][right]
            ),

            "position_before": int(data["reposition"][left]),
            "position_after": int(data["reposition"][right]),

            "dynamic_before": int(data["redynamic"][left]),
            "dynamic_after": int(data["redynamic"][right])
        }

        records.append(record)

    report = pd.DataFrame(records)

    if not report.empty:

        for _, row in report.iterrows():

            print(
                f"Samples {row['left_sample_index']:,} -> "
                f"{row['right_sample_index']:,}"
            )

            print(
                f"  Gap: {row['interval_seconds']:.4f} sec "
                f"({row['interval_multiple']:.1f}x normal)"
            )

            print(
                f"  Gesture: {row['gesture_before']} "
                f"-> {row['gesture_after']}"
            )

            print(
                f"  Object repetition: "
                f"{row['object_rep_before']} "
                f"-> {row['object_rep_after']}"
            )

            print(
                f"  Position: {row['position_before']} "
                f"-> {row['position_after']}"
            )

        output_file = RESULTS_DIR / "timestamp_gaps_s101.csv"

        report.to_csv(output_file, index=False)

        # Calculate excess time beyond normal sample intervals
        excess = np.sum(
            dt[gap_indices] - median_dt
        )

        print("\n" + "=" * 80)
        print("GAP SUMMARY")
        print("=" * 80)

        print(f"Total gap intervals: {len(gap_indices)}")

        print(
            f"Total excess timestamp time: "
            f"{excess:.3f} seconds"
        )

        print(
            f"Equivalent minutes: {excess / 60:.2f}"
        )

        print("\nCSV saved:", output_file)

    else:

        print("No unusually large gaps found.")

    print("\nGap inspection completed.")


if __name__ == "__main__":
    main()

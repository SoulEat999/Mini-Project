
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import loadmat

# ==================================================
# PROJECT PATHS
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "Raw_Data" / "MDS1" / "S101_ex1.mat"

SEGMENT_FILE = ROOT / "Results" / "short_segments_review_s101.csv"

RESULTS_DIR = ROOT / "Results"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# ==================================================
# METADATA VARIABLES
# ==================================================

VARIABLES = [
    "ts",
    "grasp",
    "regrasp",
    "grasprepetition",
    "regrasprepetition",
    "object",
    "reobject",
    "objectpart",
    "reobjectpart",
    "objectrepetition",
    "reobjectrepetition",
    "position",
    "reposition",
    "dynamic",
    "redynamic"
]


# ==================================================
# LOAD DATA
# ==================================================

def load_metadata():

    print("Loading metadata...")

    data = loadmat(
        str(DATA_FILE),
        variable_names=VARIABLES,
        squeeze_me=True
    )

    return {
        name: np.asarray(data[name]).ravel()
        for name in VARIABLES
    }


# ==================================================
# INSPECT BOUNDARIES
# ==================================================

def main():

    if not SEGMENT_FILE.exists():
        raise FileNotFoundError(SEGMENT_FILE)

    segments = pd.read_csv(SEGMENT_FILE)

    data = load_metadata()

    ts = data["ts"].astype(np.float64)

    normal_interval = np.median(np.diff(ts))

    fields = [
        name for name in VARIABLES
        if name != "ts"
    ]

    records = []

    print("\n" + "=" * 75)
    print("SHORT SEGMENT BOUNDARY INVESTIGATION")
    print("=" * 75)

    for number, row in segments.iterrows():

        start = int(row["start_index"])
        end = int(row["end_index_exclusive"])

        if start <= 0 or end >= len(ts):
            print(f"Skipping segment {number + 1}: boundary out of range")
            continue

        before = start - 1
        first = start
        last = end - 1
        after = end

        start_changes = []
        end_changes = []

        for field in fields:

            values = data[field]

            if values[before] != values[first]:

                start_changes.append(
                    f"{field}: {values[before]} -> {values[first]}"
                )

            if values[last] != values[after]:

                end_changes.append(
                    f"{field}: {values[last]} -> {values[after]}"
                )

        start_gap = ts[first] - ts[before]
        end_gap = ts[after] - ts[last]

        start_gap_flag = (
            start_gap > 2.5 * normal_interval
        )

        end_gap_flag = (
            end_gap > 2.5 * normal_interval
        )

        print("\n" + "-" * 75)

        print(
            f"Segment {number + 1} | "
            f"Gesture {int(row['gesture_id'])} | "
            f"Duration {row['duration_seconds']:.6f} sec"
        )

        print(
            f"Sample range: {start:,} to {end - 1:,}"
        )

        print(
            f"Samples inside: {end - start}"
        )

        print("\nChanges at START:")

        print(
            "\n".join(start_changes)
            if start_changes
            else "No metadata changes"
        )

        print("\nChanges at END:")

        print(
            "\n".join(end_changes)
            if end_changes
            else "No metadata changes"
        )

        print("\nTimestamp boundaries:")

        print(
            f"Start interval: {start_gap:.6f} sec "
            f"| Gap: {start_gap_flag}"
        )

        print(
            f"End interval: {end_gap:.6f} sec "
            f"| Gap: {end_gap_flag}"
        )

        record = {
            "segment_number": number + 1,
            "gesture_id": int(row["gesture_id"]),
            "duration_seconds": float(row["duration_seconds"]),
            "sample_count": end - start,
            "start_metadata_changes": "; ".join(start_changes),
            "end_metadata_changes": "; ".join(end_changes),
            "start_timestamp_gap": float(start_gap),
            "end_timestamp_gap": float(end_gap),
            "start_gap_detected": start_gap_flag,
            "end_gap_detected": end_gap_flag
        }

        records.append(record)

    # Save investigation report

    output = RESULTS_DIR / "short_segment_causes_s101.csv"

    pd.DataFrame(records).to_csv(
        output,
        index=False
    )

    print("\n" + "=" * 75)
    print("INVESTIGATION COMPLETE")
    print("=" * 75)

    print("Segments inspected:", len(records))
    print("Report saved:", output)


if __name__ == "__main__":
    main()


from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import loadmat

# ==================================================
# PROJECT CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "Raw_Data" / "MDS1" / "S101_ex1.mat"
RESULTS_DIR = ROOT / "Results"

EXPECTED_FS = 1926

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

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

GRASP_NAMES = {
    0: "Rest / Background",
    1: "Medium wrap",
    2: "Lateral",
    3: "Parallel extension",
    4: "Tripod grasp",
    5: "Power sphere",
    6: "Precision disk",
    7: "Prismatic pinch",
    8: "Index finger extension",
    9: "Adducted thumb",
    10: "Prismatic four finger"
}


# ==================================================
# LOAD METADATA
# ==================================================

def load_metadata():

    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    print("Loading recording metadata...")

    data = loadmat(
        str(DATA_FILE),
        variable_names=VARIABLES,
        squeeze_me=True
    )

    arrays = {
        key: np.asarray(data[key]).ravel()
        for key in VARIABLES
    }

    lengths = {
        len(value)
        for value in arrays.values()
    }

    if len(lengths) != 1:
        raise ValueError("Metadata arrays have inconsistent lengths.")

    print("Metadata loaded successfully.")

    return arrays


# ==================================================
# 1. TIMESTAMP ANALYSIS
# ==================================================

def analyse_timestamps(data):

    ts = data["ts"].astype(np.float64)

    dt = np.diff(ts)

    finite_dt = dt[np.isfinite(dt)]

    positive_dt = finite_dt[finite_dt > 0]

    if len(positive_dt) == 0:
        raise ValueError("No valid positive timestamp intervals.")

    median_dt = np.median(positive_dt)

    estimated_fs = 1 / median_dt

    duration = ts[-1] - ts[0]

    print("\n" + "=" * 70)
    print("TIMESTAMP ANALYSIS")
    print("=" * 70)

    print(f"First timestamp       : {ts[0]:.6f} s")
    print(f"Last timestamp        : {ts[-1]:.6f} s")
    print(f"Elapsed duration      : {duration:.3f} s")
    print(f"Duration in minutes   : {duration / 60:.3f}")
    print(f"Median interval       : {median_dt:.9f} s")
    print(f"Estimated sampling Hz : {estimated_fs:.3f}")
    print(f"Expected sampling Hz  : {EXPECTED_FS}")

    print("\nTimestamp quality:")

    print("Non-finite timestamps :", np.count_nonzero(~np.isfinite(ts)))
    print("Non-increasing times  :", np.count_nonzero(dt <= 0))

    print(
        "Large intervals (>2.5x median):",
        np.count_nonzero(positive_dt > 2.5 * median_dt)
    )

    print("\nInterval percentiles:")

    for percentile in [1, 25, 50, 75, 99]:

        value = np.percentile(positive_dt, percentile)

        print(f"{percentile:2d}% : {value:.9f} seconds")

    report = pd.DataFrame({
        "timestamp_seconds": [
            duration,
            median_dt,
            estimated_fs,
            np.count_nonzero(dt <= 0),
            np.count_nonzero(
                positive_dt > 2.5 * median_dt
            )
        ]
    }, index=[
        "total_duration",
        "median_interval",
        "estimated_sampling_rate",
        "non_increasing_intervals",
        "large_intervals"
    ])

    report.to_csv(
        RESULTS_DIR / "timestamp_audit_s101.csv"
    )

    return median_dt


# ==================================================
# 2. EXPERIMENTAL CONDITION ANALYSIS
# ==================================================

def analyse_conditions(data):

    print("\n" + "=" * 70)
    print("EXPERIMENTAL CONDITIONS")
    print("=" * 70)

    fields = [
        "position",
        "reposition",
        "dynamic",
        "redynamic"
    ]

    records = []

    for field in fields:

        values = data[field]

        print(f"\n{field.upper()}")

        unique, counts = np.unique(
            values,
            return_counts=True
        )

        for value, count in zip(unique, counts):

            label = (
                "Seated" if value == 0
                else "Standing" if field in ["position", "reposition"]
                else "Static" if value == 0
                else "Dynamic"
            )

            if field in ["position", "reposition"]:
                label = {0: "Seated", 1: "Standing"}.get(
                    value, "Unknown"
                )
            else:
                label = {0: "Static", 1: "Dynamic"}.get(
                    value, "Unknown"
                )

            print(
                f"Value {value}: {count:,} samples "
                f"({count / len(values) * 100:.2f}%) - {label}"
            )

            records.append({
                "field": field,
                "value": int(value),
                "description": label,
                "samples": int(count),
                "percentage": count / len(values) * 100
            })

    pd.DataFrame(records).to_csv(
        RESULTS_DIR / "condition_summary_s101.csv",
        index=False
    )

    # Compare original and realigned conditions

    print("\nOriginal vs realigned condition differences:")

    for original, aligned in [
        ("position", "reposition"),
        ("dynamic", "redynamic")
    ]:

        mismatch = (
            data[original] != data[aligned]
        )

        print(
            f"{original} vs {aligned}: "
            f"{mismatch.sum():,} differing samples"
        )


# ==================================================
# 3. GESTURE DISTRIBUTION BY CONDITION
# ==================================================

def analyse_gesture_conditions(data):

    print("\n" + "=" * 70)
    print("GESTURE DISTRIBUTION BY CONDITION")
    print("=" * 70)

    # Gesture vs static/dynamic
    dynamic_table = pd.crosstab(
        data["regrasp"],
        data["redynamic"]
    )

    dynamic_table.index.name = "Gesture"
    dynamic_table.columns = ["Static", "Dynamic"] if (
        set(dynamic_table.columns) == {0, 1}
    ) else dynamic_table.columns

    print("\nGesture vs movement condition:")
    print(dynamic_table)

    dynamic_table.to_csv(
        RESULTS_DIR / "gesture_vs_dynamic_s101.csv"
    )

    # Gesture vs seated/standing
    position_table = pd.crosstab(
        data["regrasp"],
        data["reposition"]
    )

    position_table.index.name = "Gesture"

    print("\nGesture vs body position:")
    print(position_table)

    position_table.to_csv(
        RESULTS_DIR / "gesture_vs_position_s101.csv"
    )

    # Gesture vs object
    object_table = pd.crosstab(
        data["regrasp"],
        data["reobject"]
    )

    print("\nGesture vs object:")
    print(object_table)

    object_table.to_csv(
        RESULTS_DIR / "gesture_vs_object_s101.csv"
    )


# ==================================================
# 4. CONTIGUOUS TRIAL SEGMENTATION
# ==================================================

def identify_segments(data, median_dt):

    print("\n" + "=" * 70)
    print("TRIAL SEGMENTATION")
    print("=" * 70)

    n = len(data["regrasp"])

    fields = [
        "regrasp",
        "regrasprepetition",
        "reobject",
        "reobjectpart",
        "reobjectrepetition",
        "reposition",
        "redynamic"
    ]

    boundaries = np.zeros(n, dtype=bool)

    boundaries[0] = True

    # Mark every change in experimental metadata
    for field in fields:

        values = data[field]

        boundaries[1:] |= (
            values[1:] != values[:-1]
        )

    # Also mark large timestamp gaps
    ts = data["ts"]

    gaps = np.diff(ts) > 2.5 * median_dt

    boundaries[1:] |= gaps

    starts = np.flatnonzero(boundaries)

    ends = np.r_[starts[1:], n]

    segments = []

    for start, end in zip(starts, ends):

        samples = end - start

        gesture = int(data["regrasp"][start])

        repetition = int(
            data["reobjectrepetition"][start]
        )

        record = {
            "start_index": int(start),
            "end_index_exclusive": int(end),
            "samples": int(samples),
            "duration_seconds": samples / EXPECTED_FS,
            "gesture_id": gesture,
            "gesture_name": GRASP_NAMES.get(
                gesture, "Unknown"
            ),
            "grasp_repetition": int(
                data["regrasprepetition"][start]
            ),
            "object_id": int(data["reobject"][start]),
            "object_part_id": int(
                data["reobjectpart"][start]
            ),
            "object_repetition": repetition,
            "position": int(data["reposition"][start]),
            "movement_condition": int(
                data["redynamic"][start]
            ),
            "recommended_exclusion": repetition in [-3, -2]
        }

        segments.append(record)

    report = pd.DataFrame(segments)

    output = RESULTS_DIR / "trial_segments_s101.csv"

    report.to_csv(output, index=False)

    print("Total contiguous segments:", len(report))

    print("\nSegments by movement type:")

    print(
        report.groupby("movement_condition")
        .size()
        .rename({0: "Static", 1: "Dynamic"})
    )

    print("\nSegments by position:")

    print(
        report.groupby("position")
        .size()
        .rename({0: "Seated", 1: "Standing"})
    )

    print("\nSegments by gesture:")

    print(
        report.groupby(
            ["gesture_id", "gesture_name"]
        ).size()
    )

    print("\nSaved segment report:", output)


# ==================================================
# MAIN
# ==================================================

def main():

    print("=" * 70)
    print("S101 TEMPORAL AND EXPERIMENTAL AUDIT")
    print("=" * 70)

    data = load_metadata()

    median_dt = analyse_timestamps(data)

    analyse_conditions(data)

    analyse_gesture_conditions(data)

    identify_segments(data, median_dt)

    print("\n" + "=" * 70)
    print("RECORDING AUDIT COMPLETE")
    print("Reports saved in:", RESULTS_DIR)
    print("=" * 70)


if __name__ == "__main__":
    main()

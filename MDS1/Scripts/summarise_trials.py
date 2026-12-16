
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "Results" / "trial_segments_s101.csv"
RESULTS_DIR = ROOT / "Results"

data = pd.read_csv(INPUT_FILE)

print("=" * 70)
print("TRIAL / SEGMENT STRUCTURE ANALYSIS")
print("=" * 70)

# Separate active grasps from background
active = data[
    data["gesture_id"].between(1, 10)
].copy()

print("\nACTIVE GESTURE SEGMENTS")
print("Total:", len(active))

# Duration statistics
summary = (
    active.groupby("gesture_id")
    ["duration_seconds"]
    .agg(["count", "mean", "median", "min", "max"])
    .round(3)
)

print("\nDuration by gesture:")
print(summary)

summary.to_csv(
    RESULTS_DIR / "segment_duration_by_gesture.csv"
)

# Compare static and dynamic segments
print("\nGESTURE VS MOVEMENT CONDITION")

dynamic_summary = pd.crosstab(
    active["gesture_name"],
    active["movement_condition"]
)

print(dynamic_summary)

dynamic_summary.to_csv(
    RESULTS_DIR / "segment_gesture_vs_dynamic.csv"
)

# Compare position
print("\nGESTURE VS BODY POSITION")

position_summary = pd.crosstab(
    active["gesture_name"],
    active["position"]
)

print(position_summary)

position_summary.to_csv(
    RESULTS_DIR / "segment_gesture_vs_position.csv"
)

# Examine repetitions
print("\nREPETITION DISTRIBUTION")

repetitions = (
    active.groupby(
        ["gesture_id", "grasp_repetition"]
    )
    .size()
    .unstack(fill_value=0)
)

print(repetitions)

repetitions.to_csv(
    RESULTS_DIR / "segment_repetition_distribution.csv"
)

print("\nReports saved in:", RESULTS_DIR)

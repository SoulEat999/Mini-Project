
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "Results" / "candidate_trial_features_s101.csv"

RESULTS = ROOT / "Results"

# --------------------------------------------------
# Load candidate trial features
# --------------------------------------------------

df = pd.read_csv(INPUT)

print("Candidate trial groups:", len(df))

# Identify all spectral feature columns
feature_columns = [
    column for column in df.columns
    if " Hz_CH" in column
]

group_columns = [
    "gesture_id",
    "position",
    "movement_condition"
]

# --------------------------------------------------
# Calculate condition-specific variability
# --------------------------------------------------

records = []

for keys, subset in df.groupby(group_columns):

    gesture, position, movement = keys

    for feature in feature_columns:

        values = subset[feature].dropna()

        if len(values) < 3:
            continue

        q25 = values.quantile(0.25)
        median = values.median()
        q75 = values.quantile(0.75)

        ratio = (
            (q75 - q25) / abs(median)
            if abs(median) > 1e-12
            else np.nan
        )

        records.append({
            "gesture": gesture,
            "position": position,
            "movement_condition": movement,
            "feature": feature,
            "candidate_groups": len(values),
            "median_power": median,
            "q25_power": q25,
            "q75_power": q75,
            "iqr_to_median": ratio
        })

report = pd.DataFrame(records)

report.to_csv(
    RESULTS / "condition_consistency_details_s101.csv",
    index=False
)

# --------------------------------------------------
# Aggregate channel-frequency variability
# --------------------------------------------------

summary = (
    report.groupby(
        ["gesture", "position", "movement_condition"]
    )
    .agg(
        feature_count=("iqr_to_median", "count"),
        median_relative_variability=("iqr_to_median", "median"),
        mean_relative_variability=("iqr_to_median", "mean")
    )
    .reset_index()
)

summary.to_csv(
    RESULTS / "condition_consistency_summary_s101.csv",
    index=False
)

print("\nCONDITION-WISE VARIABILITY")
print(summary.round(4).to_string(index=False))

# --------------------------------------------------
# Plot summaries
# --------------------------------------------------

summary["condition"] = (
    summary["position"].map({
        0: "Seated",
        1: "Standing"
    }) + " / " +
    summary["movement_condition"].map({
        0: "Static",
        1: "Dynamic"
    })
)

pivot = summary.pivot(
    index="gesture",
    columns="condition",
    values="median_relative_variability"
)

ax = pivot.plot(
    kind="bar",
    figsize=(14, 7)
)

ax.set_title(
    "S101 - Gesture Variability Under Different Conditions"
)

ax.set_xlabel("Grasp")
ax.set_ylabel("Median IQR / Median Power")

ax.grid(axis="y", alpha=0.3)

plt.xticks(rotation=0)
plt.tight_layout()

output = RESULTS / "condition_consistency_s101.png"

plt.savefig(output, dpi=150)
plt.close()

print("\nSaved:")
print(RESULTS / "condition_consistency_details_s101.csv")
print(RESULTS / "condition_consistency_summary_s101.csv")
print(output)

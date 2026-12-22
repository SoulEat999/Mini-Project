
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TABLE_DIR = PROJECT_ROOT / "audit" / "tables"
FIGURE_DIR = PROJECT_ROOT / "audit" / "figures"

FIGURE_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = TABLE_DIR / "channel_quality.csv"

df = pd.read_csv(INPUT_FILE)

print("\nEMG AMPLITUDE DISTRIBUTION ANALYSIS")
print("=" * 65)

# Exclude completely zero-valued channels from amplitude comparisons.
# Keep the original CSV unchanged.
valid = df[
    (df["rms"] > 0) &
    (df["std"] > 0)
].copy()

print(f"Total channel records: {len(df)}")
print(f"Non-zero channel records: {len(valid)}")
print(f"Zero-valued channel records: {len(df) - len(valid)}")

# Summary statistics by exercise
exercise_summary = (
    valid.groupby("exercise")
    .agg(
        mean_rms=("rms", "mean"),
        median_rms=("rms", "median"),
        min_rms=("rms", "min"),
        max_rms=("rms", "max"),
        mean_std=("std", "mean"),
        mean_p99_abs=("p99_abs", "mean")
    )
    .reset_index()
)

exercise_summary.to_csv(
    TABLE_DIR / "amplitude_summary_by_exercise.csv",
    index=False
)

print("\nAMPLITUDE SUMMARY BY EXERCISE")
print(exercise_summary.to_string(index=False))

# Summary statistics by subject
subject_summary = (
    valid.groupby("subject")
    .agg(
        mean_rms=("rms", "mean"),
        median_rms=("rms", "median"),
        mean_std=("std", "mean"),
        mean_p99_abs=("p99_abs", "mean")
    )
    .reset_index()
)

subject_summary.to_csv(
    TABLE_DIR / "amplitude_summary_by_subject.csv",
    index=False
)

print("\nAMPLITUDE SUMMARY BY SUBJECT")
print(subject_summary.to_string(index=False))

# Summary statistics by channel
channel_summary = (
    valid.groupby("channel")
    .agg(
        mean_rms=("rms", "mean"),
        median_rms=("rms", "median"),
        mean_p99_abs=("p99_abs", "mean")
    )
    .reset_index()
)

channel_summary.to_csv(
    TABLE_DIR / "amplitude_summary_by_channel.csv",
    index=False
)

print("\nAMPLITUDE SUMMARY BY CHANNEL")
print(channel_summary.to_string(index=False))

# Heatmap: mean RMS by subject and channel
for exercise in ["E1", "E2", "E3"]:

    subset = valid[valid["exercise"] == exercise]

    pivot = subset.pivot(
        index="subject",
        columns="channel",
        values="rms"
    )

    plt.figure(figsize=(13, 7))

    sns.heatmap(
        pivot,
        annot=True,
        fmt=".2f",
        cmap="viridis",
        linewidths=0.5
    )

    plt.title(
        f"{exercise}: Mean RMS Amplitude by Subject and Channel"
    )
    plt.xlabel("EMG Channel")
    plt.ylabel("Subject")
    plt.tight_layout()

    output_path = (
        FIGURE_DIR / f"{exercise}_rms_heatmap.png"
    )

    plt.savefig(output_path, dpi=300)
    plt.close()

    print(f"Saved heatmap: {output_path}")

# Boxplot: RMS distribution by exercise
plt.figure(figsize=(9, 6))

sns.boxplot(
    data=valid,
    x="exercise",
    y="rms"
)

plt.title("RMS Amplitude Distribution Across Exercises")
plt.xlabel("Exercise")
plt.ylabel("RMS Amplitude")
plt.tight_layout()

boxplot_path = FIGURE_DIR / "rms_distribution_by_exercise.png"
plt.savefig(boxplot_path, dpi=300)
plt.close()

print(f"Saved boxplot: {boxplot_path}")

print("\nANALYSIS COMPLETE")
print("=" * 65)
print("CSV summaries saved in audit/tables/")
print("Figures saved in audit/figures/")

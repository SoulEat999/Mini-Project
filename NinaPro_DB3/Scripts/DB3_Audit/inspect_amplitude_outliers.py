
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_FILE = PROJECT_ROOT / "audit" / "tables" / "channel_quality.csv"

df = pd.read_csv(INPUT_FILE)

print("\nAMPLITUDE OUTLIER INVESTIGATION")
print("=" * 70)

# Highest RMS records
print("\nTOP 20 HIGHEST RMS RECORDS")
print("-" * 70)

highest = df.sort_values("rms", ascending=False).head(20)

print(
    highest[
        ["subject", "exercise", "channel", "rms", "std",
         "p99_abs", "max_abs"]
    ].to_string(index=False)
)

# Lowest non-zero RMS records
print("\nBOTTOM 20 NON-ZERO RMS RECORDS")
print("-" * 70)

nonzero = df[df["rms"] > 0]

lowest = nonzero.sort_values("rms").head(20)

print(
    lowest[
        ["subject", "exercise", "channel", "rms", "std",
         "p99_abs", "max_abs"]
    ].to_string(index=False)
)

# S3 detailed investigation
print("\nS3 CHANNEL-WISE RMS")
print("-" * 70)

s3 = df[df["subject"] == "S3"]

print(
    s3.pivot(
        index="channel",
        columns="exercise",
        values="rms"
    ).to_string()
)

# S7 detailed investigation
print("\nS7 CHANNEL-WISE RMS")
print("-" * 70)

s7 = df[df["subject"] == "S7"]

print(
    s7.pivot(
        index="channel",
        columns="exercise",
        values="rms"
    ).to_string()
)

print("\nINVESTIGATION COMPLETE")


from pathlib import Path
import numpy as np
import pandas as pd
from scipy.io import loadmat

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]
EXTRACTED_DIR = PROJECT_ROOT / "extracted"
OUTPUT_DIR = PROJECT_ROOT / "audit" / "tables"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

rows = []

print("\nEMG CHANNEL QUALITY AUDIT")
print("=" * 65)

# Process all 11 subjects
for subject_num in range(1, 12):

    subject_dir = EXTRACTED_DIR / f"s{subject_num}"

    # Find all valid MATLAB recordings
    mat_files = [
        p for p in subject_dir.rglob("*.mat")
        if "__MACOSX" not in p.parts
        and not p.name.startswith("._")
    ]

    for mat_path in sorted(mat_files):

        try:
            data = loadmat(mat_path)

            if "emg" not in data:
                print(f"Skipping {mat_path.name}: EMG not found")
                continue

            emg = np.asarray(data["emg"], dtype=np.float64)

            if emg.ndim != 2:
                print(f"Skipping {mat_path.name}: unexpected shape")
                continue

            subject = f"S{subject_num}"
            exercise = mat_path.stem.split("_")[1]

            print(
                f"Processing {subject} {exercise}: "
                f"{emg.shape}"
            )

            # Analyze each EMG channel
            for channel_index in range(emg.shape[1]):

                signal = emg[:, channel_index]

                finite_mask = np.isfinite(signal)
                finite_signal = signal[finite_mask]

                if finite_signal.size == 0:
                    print(
                        f"Warning: {subject} {exercise} "
                        f"Channel {channel_index + 1} has no finite values"
                    )
                    continue

                abs_signal = np.abs(finite_signal)

                unique_count = np.unique(finite_signal).size

                rows.append({
                    "subject": subject,
                    "exercise": exercise,
                    "channel": channel_index + 1,
                    "samples": len(signal),

                    "mean": np.mean(finite_signal),
                    "std": np.std(finite_signal),
                    "rms": np.sqrt(np.mean(finite_signal ** 2)),

                    "median_abs": np.median(abs_signal),
                    "p95_abs": np.percentile(abs_signal, 95),
                    "p99_abs": np.percentile(abs_signal, 99),
                    "max_abs": np.max(abs_signal),

                    "zero_percentage": (
                        np.mean(finite_signal == 0) * 100
                    ),

                    "nan_count": np.isnan(signal).sum(),
                    "inf_count": np.isinf(signal).sum(),

                    "finite_percentage": (
                        np.mean(finite_mask) * 100
                    ),

                    "unique_values": unique_count,
                    "constant_channel": unique_count <= 1
                })

        except Exception as error:
            print(f"\nERROR processing: {mat_path}")
            print(error)

# Stop if no data was processed
if not rows:
    raise RuntimeError(
        "No channel statistics were generated. "
        "Check the extracted dataset folders."
    )

# Convert results into a DataFrame
df = pd.DataFrame(rows)

# Save CSV
output_file = OUTPUT_DIR / "channel_quality.csv"
df.to_csv(output_file, index=False)

# Final summary
print("\nAUDIT SUMMARY")
print("=" * 65)

print(f"Total channel records: {len(df)}")
print(f"Subjects: {df['subject'].nunique()}")
print(f"Exercises: {df['exercise'].nunique()}")
print(f"Channels: {df['channel'].nunique()}")

print(f"\nTotal NaN values: {df['nan_count'].sum()}")
print(f"Total Inf values: {df['inf_count'].sum()}")

print(
    f"Constant channel records: "
    f"{df['constant_channel'].sum()}"
)

print("\nConstant channels:")
constant_channels = df[df["constant_channel"]]

if constant_channels.empty:
    print("No constant channels detected.")
else:
    print(
        constant_channels[
            ["subject", "exercise", "channel"]
        ].to_string(index=False)
    )

print("\nChannel records per exercise:")
print(df.groupby("exercise").size())

print("\nResults saved to:")
print(output_file)


from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import loadmat


# Project folders
PROJECT_ROOT = Path(__file__).resolve().parents[2]
EXTRACTED_DIR = PROJECT_ROOT / "extracted"
OUTPUT_DIR = PROJECT_ROOT / "audit" / "tables"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def find_mat_files():
    """Find MATLAB recordings while ignoring macOS metadata files."""
    files = []

    for path in EXTRACTED_DIR.rglob("*.mat"):
        if "__MACOSX" in path.parts:
            continue

        if path.name.startswith("._"):
            continue

        files.append(path)

    return sorted(files)


def calculate_rms(signal):
    """Calculate RMS for one channel."""
    if signal.size == 0:
        return np.nan

    return float(np.sqrt(np.mean(np.square(signal))))


def main():
    records = []
    files = find_mat_files()

    print(f"Found {len(files)} MATLAB recordings.")

    for file_path in files:
        try:
            data = loadmat(file_path)

            if "emg" not in data or "restimulus" not in data:
                print(f"Skipping missing data: {file_path.name}")
                continue

            emg = np.asarray(data["emg"], dtype=float)
            labels = np.asarray(data["restimulus"]).reshape(-1)

            if emg.ndim != 2:
                print(f"Skipping unexpected EMG shape: {file_path.name}")
                continue

            if emg.shape[0] != len(labels):
                print(f"Skipping length mismatch: {file_path.name}")
                continue

            subject = file_path.stem.split("_")[0]
            exercise = file_path.stem.split("_")[1]

            rest_mask = labels == 0
            active_mask = labels > 0

            for channel_index in range(emg.shape[1]):
                channel = emg[:, channel_index]

                rest_signal = channel[rest_mask]
                active_signal = channel[active_mask]

                records.append({
                    "subject": subject,
                    "exercise": exercise,
                    "channel": channel_index + 1,
                    "rest_samples": len(rest_signal),
                    "active_samples": len(active_signal),
                    "rest_rms": calculate_rms(rest_signal),
                    "active_rms": calculate_rms(active_signal),
                    "rest_std": (
                        float(np.std(rest_signal))
                        if rest_signal.size else np.nan
                    ),
                    "active_std": (
                        float(np.std(active_signal))
                        if active_signal.size else np.nan
                    ),
                    "rest_p99_abs": (
                        float(np.percentile(np.abs(rest_signal), 99))
                        if rest_signal.size else np.nan
                    ),
                    "active_p99_abs": (
                        float(np.percentile(np.abs(active_signal), 99))
                        if active_signal.size else np.nan
                    )
                })

            print(f"Processed: {file_path.name}")

        except Exception as error:
            print(f"Error processing {file_path.name}: {error}")

    if not records:
        print("No valid recordings were processed.")
        return

    df = pd.DataFrame(records)

    output_file = OUTPUT_DIR / "active_rest_amplitude.csv"
    df.to_csv(output_file, index=False)

    print("\n========== AUDIT SUMMARY ==========")
    print(f"Total channel records: {len(df)}")
    print(f"Subjects: {df['subject'].nunique()}")
    print(f"Exercises: {df['exercise'].nunique()}")
    print(f"Channels: {df['channel'].nunique()}")
    print(f"Missing rest RMS: {df['rest_rms'].isna().sum()}")
    print(f"Missing active RMS: {df['active_rms'].isna().sum()}")

    print("\nAverage RMS by exercise:")
    print(
        df.groupby("exercise")[["rest_rms", "active_rms"]]
        .mean()
        .to_string()
    )

    print("\nSaved results to:")
    print(output_file)


if __name__ == "__main__":
    main()

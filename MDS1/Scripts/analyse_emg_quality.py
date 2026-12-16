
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

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

CHANNELS = 12

# ==================================================
# LOAD DATA
# ==================================================

def load_data():

    print("Loading EMG and metadata...")

    data = loadmat(
        str(DATA_FILE),
        variable_names=[
            "emg",
            "regrasp",
            "reobjectrepetition"
        ],
        squeeze_me=True
    )

    return (
        data["emg"],
        np.asarray(data["regrasp"]).ravel(),
        np.asarray(data["reobjectrepetition"]).ravel()
    )


# ==================================================
# CHANNEL STATISTICS
# ==================================================

def calculate_statistics(signal):

    signal = np.asarray(signal, dtype=np.float64) * 1e6

    finite = np.isfinite(signal)

    signal = signal[finite]

    if len(signal) == 0:
        return None

    abs_signal = np.abs(signal)

    return {
        "sample_count": len(signal),
        "mean_uV": np.mean(signal),
        "std_uV": np.std(signal),
        "rms_uV": np.sqrt(np.mean(signal ** 2)),
        "median_abs_uV": np.median(abs_signal),
        "p95_abs_uV": np.percentile(abs_signal, 95),
        "p99_abs_uV": np.percentile(abs_signal, 99),
        "max_abs_uV": np.max(abs_signal),
        "peak_to_peak_uV": np.ptp(signal),
        "zero_percentage": np.mean(signal == 0) * 100,
        "nonfinite_samples": int(
            len(signal) != len(finite)
        )
    }


# ==================================================
# MAIN ANALYSIS
# ==================================================

def main():

    emg, labels, repetitions = load_data()

    print("\nEMG shape:", emg.shape)

    # Recommended exclusion
    valid_repetitions = ~np.isin(
        repetitions,
        [-3, -2]
    )

    # Only actual grasp classes
    active_mask = (
        (labels >= 1) &
        (labels <= 10) &
        valid_repetitions
    )

    print(
        "Valid active EMG samples:",
        f"{active_mask.sum():,}"
    )

    # --------------------------------------------------
    # Overall channel analysis
    # --------------------------------------------------

    overall_results = []

    print("\n" + "=" * 70)
    print("OVERALL CHANNEL QUALITY")
    print("=" * 70)

    for ch in range(CHANNELS):

        values = emg[active_mask, ch]

        stats = calculate_statistics(values)

        stats["channel"] = ch + 1

        overall_results.append(stats)

        print(
            f"CH {ch + 1:02d} | "
            f"RMS: {stats['rms_uV']:.3f} µV | "
            f"STD: {stats['std_uV']:.3f} µV | "
            f"P99: {stats['p99_abs_uV']:.3f} µV | "
            f"Zero: {stats['zero_percentage']:.3f}%"
        )

    overall_df = pd.DataFrame(overall_results)

    overall_df.to_csv(
        RESULTS_DIR / "emg_channel_quality_s101.csv",
        index=False
    )

    # --------------------------------------------------
    # Gesture-wise channel statistics
    # --------------------------------------------------

    gesture_results = []

    print("\n" + "=" * 70)
    print("CHANNEL QUALITY BY GESTURE")
    print("=" * 70)

    for gesture in range(1, 11):

        gesture_mask = (
            active_mask &
            (labels == gesture)
        )

        for ch in range(CHANNELS):

            values = emg[gesture_mask, ch]

            stats = calculate_statistics(values)

            stats["gesture"] = gesture
            stats["channel"] = ch + 1

            gesture_results.append(stats)

    gesture_df = pd.DataFrame(gesture_results)

    gesture_df.to_csv(
        RESULTS_DIR / "emg_quality_by_gesture_s101.csv",
        index=False
    )

    # --------------------------------------------------
    # Channel ranking
    # --------------------------------------------------

    print("\nCHANNEL RMS RANKING")

    ranking = overall_df.sort_values(
        "rms_uV",
        ascending=False
    )

    for _, row in ranking.iterrows():

        print(
            f"CH {int(row['channel']):02d}: "
            f"{row['rms_uV']:.3f} µV"
        )

    print("\nReports saved in:", RESULTS_DIR)

    print("\nEMG quality analysis completed.")


if __name__ == "__main__":
    main()

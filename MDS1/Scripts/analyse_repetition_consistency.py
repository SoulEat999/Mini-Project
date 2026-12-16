
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy.io import loadmat
from scipy.signal import welch

# ==================================================
# PROJECT CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "Raw_Data" / "MDS1" / "S101_ex1.mat"

SEGMENT_FILE = ROOT / "Results" / "trial_segments_s101.csv"

RESULTS_DIR = ROOT / "Results"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

FS = 1926
CHANNELS = 12

WINDOW = 2 * FS
HOP = FS

NPERSEG = 1024
NOVERLAP = 512

BANDS = {
    "5-20 Hz": (5, 20),
    "20-50 Hz": (20, 50),
    "50-100 Hz": (50, 100),
    "100-200 Hz": (100, 200),
    "200-400 Hz": (200, 400),
    "400-900 Hz": (400, 900)
}

# Fields jointly used to identify a candidate trial group.
GROUP_FIELDS = [
    "gesture_id",
    "grasp_repetition",
    "object_id",
    "object_part_id",
    "object_repetition",
    "position",
    "movement_condition"
]


# ==================================================
# LOAD DATA
# ==================================================

def load_data():

    print("Loading EMG recording...")

    data = loadmat(
        str(DATA_FILE),
        variable_names=["emg"],
        squeeze_me=True
    )

    emg = data["emg"]

    if emg.ndim != 2 or emg.shape[1] != CHANNELS:
        raise ValueError(f"Unexpected EMG shape: {emg.shape}")

    print("EMG shape:", emg.shape)

    segments = pd.read_csv(SEGMENT_FILE)

    # Normalise boolean column
    segments["recommended_exclusion"] = (
        segments["recommended_exclusion"]
        .astype(str)
        .str.lower()
        .map({"true": True, "false": False})
    )

    if segments["recommended_exclusion"].isna().any():
        raise ValueError("Invalid exclusion flags in segment CSV.")

    return emg, segments


# ==================================================
# CALCULATE WELCH BAND POWER
# ==================================================

def calculate_band_power(signal):

    signal = signal.astype(np.float64) * 1e6

    if not np.isfinite(signal).all():
        return None

    frequencies, psd = welch(
        signal,
        fs=FS,
        window="hann",
        nperseg=NPERSEG,
        noverlap=NOVERLAP,
        detrend="constant",
        scaling="density",
        axis=0
    )

    features = {}

    for band, (low, high) in BANDS.items():

        mask = (
            (frequencies >= low) &
            (frequencies <= high)
        )

        power = np.trapezoid(
            psd[mask],
            frequencies[mask],
            axis=0
        )

        features[band] = power

    return features


# ==================================================
# AGGREGATE WINDOWS INTO CANDIDATE TRIAL GROUPS
# ==================================================

def extract_trial_features(emg, segments):

    trial_data = {}

    skipped_short = 0
    processed_windows = 0

    active = segments[
        segments["gesture_id"].between(1, 10) &
        (~segments["recommended_exclusion"])
    ].copy()

    active = active.sort_values(
        "start_index"
    )

    print("\nCandidate-valid active segments:", len(active))

    for _, row in active.iterrows():

        start = int(row["start_index"])
        end = int(row["end_index_exclusive"])

        if end - start < WINDOW:
            skipped_short += 1
            continue

        # Form a provisional logical trial key
        key = tuple(
            int(row[field])
            for field in GROUP_FIELDS
        )

        if key not in trial_data:

            trial_data[key] = {
                "gesture": int(row["gesture_id"]),
                "features": {
                    band: np.zeros(CHANNELS)
                    for band in BANDS
                },
                "window_count": 0,
                "chunk_count": 0,
                "duration_samples": 0
            }

        group = trial_data[key]

        windows_in_chunk = 0

        # Never cross segment boundaries
        for window_start in range(
            start,
            end - WINDOW + 1,
            HOP
        ):

            signal = emg[
                window_start:window_start + WINDOW
            ]

            features = calculate_band_power(signal)

            if features is None:
                continue

            for band in BANDS:

                group["features"][band] += features[band]

            group["window_count"] += 1
            processed_windows += 1
            windows_in_chunk += 1

        if windows_in_chunk > 0:

            group["chunk_count"] += 1

            group["duration_samples"] += end - start

    print("\nWindows processed:", processed_windows)
    print("Short segments skipped:", skipped_short)

    # Convert accumulators to average per candidate trial group
    records = []

    for key, group in trial_data.items():

        count = group["window_count"]

        if count == 0:
            continue

        base = dict(
            zip(GROUP_FIELDS, key)
        )

        base.update({
            "candidate_trial_windows": count,
            "continuous_chunks": group["chunk_count"],
            "recorded_chunk_duration_seconds":
                group["duration_samples"] / FS
        })

        for band in BANDS:

            averages = (
                group["features"][band] / count
            )

            for ch in range(CHANNELS):

                base[
                    f"{band}_CH{ch + 1}"
                ] = averages[ch]

        records.append(base)

    return pd.DataFrame(records)


# ==================================================
# CALCULATE VARIABILITY ACROSS CANDIDATE TRIALS
# ==================================================

def calculate_consistency(trial_features):

    records = []

    for gesture in range(1, 11):

        subset = trial_features[
            trial_features["gesture_id"] == gesture
        ]

        for band in BANDS:

            for ch in range(1, CHANNELS + 1):

                column = f"{band}_CH{ch}"

                values = subset[column].dropna()

                if len(values) == 0:
                    continue

                median = values.median()

                q25 = values.quantile(0.25)
                q75 = values.quantile(0.75)

                iqr = q75 - q25

                records.append({
                    "gesture": gesture,
                    "frequency_band": band,
                    "channel": ch,
                    "candidate_trial_count": len(values),
                    "median_power": median,
                    "q25_power": q25,
                    "q75_power": q75,
                    "iqr_power": iqr,
                    "iqr_to_median": (
                        iqr / abs(median)
                        if abs(median) > 1e-12
                        else np.nan
                    )
                })

    return pd.DataFrame(records)


# ==================================================
# PLOT VARIABILITY
# ==================================================

def plot_consistency(report):

    fig, axes = plt.subplots(
        2, 3,
        figsize=(17, 10)
    )

    fig.suptitle(
        "S101 - Between-Trial Spectral Variability",
        fontsize=16
    )

    for ax, band in zip(
        axes.flat,
        BANDS.keys()
    ):

        subset = report[
            report["frequency_band"] == band
        ]

        matrix = subset.pivot(
            index="gesture",
            columns="channel",
            values="iqr_to_median"
        ).sort_index()

        image = ax.imshow(
            matrix.values,
            aspect="auto",
            interpolation="nearest"
        )

        ax.set_title(band)
        ax.set_xlabel("EMG Channel")
        ax.set_ylabel("Grasp")

        ax.set_xticks(range(CHANNELS))
        ax.set_xticklabels(
            [f"CH{i}" for i in range(1, 13)]
        )

        ax.set_yticks(range(10))
        ax.set_yticklabels(
            [f"Grasp {i}" for i in range(1, 11)]
        )

        fig.colorbar(
            image,
            ax=ax,
            label="IQR / Median Power"
        )

    plt.tight_layout()

    output = (
        RESULTS_DIR /
        "repetition_consistency_s101.png"
    )

    plt.savefig(output, dpi=150)
    plt.close()

    print("Saved:", output)


# ==================================================
# MAIN
# ==================================================

def main():

    emg, segments = load_data()

    trial_features = extract_trial_features(
        emg,
        segments
    )

    trial_file = (
        RESULTS_DIR /
        "candidate_trial_features_s101.csv"
    )

    trial_features.to_csv(
        trial_file,
        index=False
    )

    report = calculate_consistency(
        trial_features
    )

    consistency_file = (
        RESULTS_DIR /
        "repetition_consistency_s101.csv"
    )

    report.to_csv(
        consistency_file,
        index=False
    )

    print("\n" + "=" * 70)
    print("REPETITION CONSISTENCY SUMMARY")
    print("=" * 70)

    print(
        "Candidate trial groups:",
        len(trial_features)
    )

    print("\nGroups per gesture:")

    print(
        trial_features.groupby("gesture_id").size()
    )

    print("\nMean IQR/median by grasp:")

    print(
        report.groupby("gesture")["iqr_to_median"]
        .median()
        .round(4)
    )

    plot_consistency(report)

    print("\nSaved:", trial_file)
    print("Saved:", consistency_file)

    print("\nAnalysis complete.")


if __name__ == "__main__":
    main()

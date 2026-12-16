
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy.io import loadmat
from scipy.signal import welch

# ==================================================
# CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "Raw_Data" / "MDS1" / "S101_ex1.mat"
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

FIELDS = [
    "regrasp",
    "regrasprepetition",
    "reobject",
    "reobjectpart",
    "reobjectrepetition",
    "reposition",
    "redynamic"
]

# ==================================================
# LOAD DATA
# ==================================================

def load_data():

    print("Loading EMG and metadata...")

    data = loadmat(
        str(DATA_FILE),
        variable_names=["emg", "ts"] + FIELDS,
        squeeze_me=True
    )

    emg = data["emg"]

    metadata = {
        name: np.asarray(data[name]).ravel()
        for name in FIELDS
    }

    ts = np.asarray(data["ts"]).ravel()

    return emg, ts, metadata


# ==================================================
# IDENTIFY CONTINUOUS SEGMENTS
# ==================================================

def get_segments(ts, metadata):

    dt = np.diff(ts)

    median_dt = np.median(dt[dt > 0])

    boundaries = {0, len(ts)}

    # Break at every relevant metadata change
    for field in FIELDS:

        changes = (
            np.flatnonzero(
                metadata[field][1:] != metadata[field][:-1]
            ) + 1
        )

        boundaries.update(changes.tolist())

    # Break at acquisition gaps
    gaps = np.flatnonzero(
        dt > 2.5 * median_dt
    ) + 1

    boundaries.update(gaps.tolist())

    boundaries = sorted(boundaries)

    return list(zip(boundaries[:-1], boundaries[1:]))


# ==================================================
# COMPUTE GESTURE-WISE PSD
# ==================================================

def calculate_psd(emg, segments, metadata):

    frequencies = None

    sums = {
        gesture: None
        for gesture in range(0, 11)
    }

    counts = {
        gesture: 0
        for gesture in range(0, 11)
    }

    print("\nCalculating gesture-wise PSD...")

    processed = 0

    for start, end in segments:

        gesture = int(metadata["regrasp"][start])

        repetition = int(
            metadata["reobjectrepetition"][start]
        )

        # Exclude unreliable demonstration/practice data
        if repetition in [-3, -2]:
            continue

        if gesture not in range(0, 11):
            continue

        if end - start < WINDOW:
            continue

        for position in range(
            start,
            end - WINDOW + 1,
            HOP
        ):

            signal = emg[
                position:position + WINDOW
            ].astype(np.float64) * 1e6

            if not np.isfinite(signal).all():
                continue

            f, psd = welch(
                signal,
                fs=FS,
                window="hann",
                nperseg=NPERSEG,
                noverlap=NOVERLAP,
                detrend="constant",
                scaling="density",
                axis=0
            )

            if frequencies is None:
                frequencies = f

            if sums[gesture] is None:
                sums[gesture] = np.zeros_like(psd)

            sums[gesture] += psd
            counts[gesture] += 1

            processed += 1

        if processed and processed % 500 == 0:
            print("Windows processed:", processed)

    averages = {}

    for gesture in range(0, 11):

        if counts[gesture] > 0:
            averages[gesture] = (
                sums[gesture] / counts[gesture]
            )

    print("\nWINDOW COUNTS")

    for gesture, count in counts.items():
        print(f"Gesture {gesture}: {count} windows")

    return frequencies, averages, counts


# ==================================================
# SAVE COMPLETE PSD REPORT
# ==================================================

def save_psd(frequencies, averages):

    result = {
        "frequency_hz": frequencies
    }

    for gesture, matrix in averages.items():

        for ch in range(CHANNELS):

            result[
                f"gesture_{gesture}_ch_{ch + 1}"
            ] = matrix[:, ch]

    output = RESULTS_DIR / "gesture_psd_s101.csv"

    pd.DataFrame(result).to_csv(
        output,
        index=False
    )

    print("\nSaved:", output)


# ==================================================
# FREQUENCY BAND POWER
# ==================================================

def save_band_power(frequencies, averages):

    records = []

    for gesture, matrix in averages.items():

        for ch in range(CHANNELS):

            for band, (low, high) in BANDS.items():

                mask = (
                    (frequencies >= low) &
                    (frequencies <= high)
                )

                power = np.trapezoid(
                    matrix[mask, ch],
                    frequencies[mask]
                )

                records.append({
                    "gesture": gesture,
                    "channel": ch + 1,
                    "frequency_band": band,
                    "power_uV2": power
                })

    report = pd.DataFrame(records)

    output = RESULTS_DIR / "gesture_band_power_s101.csv"

    report.to_csv(output, index=False)

    print("Saved:", output)


# ==================================================
# PLOT RMS-LIKE FREQUENCY BAND HEATMAPS
# ==================================================

def plot_heatmaps(frequencies, averages):

    active_gestures = [
        g for g in range(1, 11)
        if g in averages
    ]

    if not active_gestures:
        print("No active gesture PSD data available.")
        return

    fig, axes = plt.subplots(
        2, 3,
        figsize=(17, 10)
    )

    fig.suptitle(
        "S101 - Frequency Band Power by Grasp",
        fontsize=16
    )

    for ax, (band, (low, high)) in zip(
        axes.flat, BANDS.items()
    ):

        matrix = []

        for gesture in active_gestures:

            channels = []

            for ch in range(CHANNELS):

                mask = (
                    (frequencies >= low) &
                    (frequencies <= high)
                )

                power = np.trapezoid(
                    averages[gesture][mask, ch],
                    frequencies[mask]
                )

                channels.append(power)

            matrix.append(channels)

        matrix = np.asarray(matrix)

        image = ax.imshow(
            matrix,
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

        ax.set_yticks(range(len(active_gestures)))
        ax.set_yticklabels(active_gestures)

        fig.colorbar(image, ax=ax)

    plt.tight_layout()

    output = RESULTS_DIR / "gesture_frequency_heatmaps_s101.png"

    plt.savefig(output, dpi=150)
    plt.close()

    print("Saved:", output)


# ==================================================
# MAIN
# ==================================================

def main():

    emg, ts, metadata = load_data()

    segments = get_segments(ts, metadata)

    print("Contiguous segments:", len(segments))

    frequencies, averages, counts = calculate_psd(
        emg,
        segments,
        metadata
    )

    save_psd(frequencies, averages)

    save_band_power(frequencies, averages)

    plot_heatmaps(frequencies, averages)

    pd.DataFrame([
        {
            "gesture": gesture,
            "window_count": count
        }
        for gesture, count in counts.items()
    ]).to_csv(
        RESULTS_DIR / "gesture_psd_window_counts_s101.csv",
        index=False
    )

    print("\n" + "=" * 70)
    print("GESTURE-WISE FREQUENCY ANALYSIS COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    main()

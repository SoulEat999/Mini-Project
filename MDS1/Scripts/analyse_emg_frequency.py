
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
RESULTS_DIR = ROOT / "Results"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

FS = 1926
CHANNELS = 12

WINDOW_SECONDS = 2.0
HOP_SECONDS = 1.0

NPERSEG = 1024
NOVERLAP = 512

GAP_MULTIPLIER = 2.5

# Exploratory frequency bands
FREQUENCY_BANDS = {
    "5_20_Hz": (5, 20),
    "20_50_Hz": (20, 50),
    "50_100_Hz": (50, 100),
    "100_200_Hz": (100, 200),
    "200_400_Hz": (200, 400),
    "400_900_Hz": (400, 900)
}

METADATA_FIELDS = [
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
        variable_names=[
            "emg",
            "ts"
        ] + METADATA_FIELDS,
        squeeze_me=True
    )

    emg = data["emg"]

    metadata = {
        name: np.asarray(data[name]).ravel()
        for name in METADATA_FIELDS
    }

    ts = np.asarray(data["ts"]).ravel()

    if emg.shape[1] != CHANNELS:
        raise ValueError("Unexpected EMG channel count.")

    if len(emg) != len(ts):
        raise ValueError("Timestamp and EMG lengths differ.")

    for name, values in metadata.items():

        if len(values) != len(emg):
            raise ValueError(f"Length mismatch: {name}")

    print("EMG shape:", emg.shape)

    return emg, ts, metadata


# ==================================================
# FIND CONTIGUOUS EXPERIMENTAL SEGMENTS
# ==================================================

def find_segments(ts, metadata):

    dt = np.diff(ts)

    positive = dt[dt > 0]

    median_dt = np.median(positive)

    gap_threshold = median_dt * GAP_MULTIPLIER

    # Detect changes in metadata
    boundaries = [0, len(ts)]

    for field in METADATA_FIELDS:

        values = metadata[field]

        changes = (
            np.flatnonzero(values[1:] != values[:-1]) + 1
        )

        boundaries.extend(changes.tolist())

    # Detect timestamp discontinuities
    gaps = np.flatnonzero(
        dt > gap_threshold
    ) + 1

    boundaries.extend(gaps.tolist())

    boundaries = np.unique(boundaries)

    starts = boundaries[:-1]
    ends = boundaries[1:]

    print("\nDetected timestamp gaps:", len(gaps))
    print("Contiguous metadata segments:", len(starts))

    return list(zip(starts, ends))


# ==================================================
# CALCULATE WELCH PSD
# ==================================================

def calculate_psd(emg, segments, metadata):

    window_length = int(WINDOW_SECONDS * FS)
    hop_length = int(HOP_SECONDS * FS)

    sums = {
        "Rest": None,
        "Active": None
    }

    counts = {
        "Rest": 0,
        "Active": 0
    }

    print("\nCalculating Welch PSD...")

    total_windows = 0

    for start, end in segments:

        gesture = int(metadata["regrasp"][start])

        object_rep = int(
            metadata["reobjectrepetition"][start]
        )

        # Exclude demonstration and practice portions
        if object_rep in [-3, -2]:
            continue

        if gesture == 0:
            group = "Rest"

        elif 1 <= gesture <= 10:
            group = "Active"

        else:
            continue

        length = end - start

        if length < window_length:
            continue

        # Windows remain inside one continuous
        # metadata segment and never cross gaps.
        for window_start in range(
            start,
            end - window_length + 1,
            hop_length
        ):

            window_end = window_start + window_length

            # Convert original volts to microvolts
            signal = emg[
                window_start:window_end
            ].astype(np.float64) * 1e6

            if not np.isfinite(signal).all():
                continue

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

            if sums[group] is None:
                sums[group] = np.zeros_like(psd)

            sums[group] += psd

            counts[group] += 1
            total_windows += 1

        if total_windows and total_windows % 500 == 0:
            print("Windows processed:", total_windows)

    if any(counts[group] == 0 for group in counts):
        raise ValueError(
            f"Insufficient PSD windows: {counts}"
        )

    average_psd = {
        group: sums[group] / counts[group]
        for group in sums
    }

    print("\nPSD windows processed:", total_windows)

    print("Rest windows:", counts["Rest"])
    print("Active windows:", counts["Active"])

    return frequencies, average_psd, counts


# ==================================================
# SAVE PSD DATA
# ==================================================

def save_psd(frequencies, average_psd):

    output = pd.DataFrame({
        "frequency_hz": frequencies
    })

    for group in ["Rest", "Active"]:

        for ch in range(CHANNELS):

            output[
                f"{group.lower()}_ch{ch + 1:02d}"
            ] = average_psd[group][:, ch]

    filename = RESULTS_DIR / "mean_psd_s101.csv"

    output.to_csv(filename, index=False)

    print("\nSaved PSD data:", filename)


# ==================================================
# FREQUENCY BAND POWER
# ==================================================

def calculate_band_power(frequencies, average_psd):

    records = []

    for group in ["Rest", "Active"]:

        for ch in range(CHANNELS):

            for band, (low, high) in FREQUENCY_BANDS.items():

                mask = (
                    (frequencies >= low) &
                    (frequencies <= high)
                )

                power = np.trapezoid(
                    average_psd[group][mask, ch],
                    frequencies[mask]
                )

                records.append({
                    "condition": group,
                    "channel": ch + 1,
                    "frequency_band": band,
                    "band_power_uV2": power
                })

    report = pd.DataFrame(records)

    filename = RESULTS_DIR / "frequency_band_power_s101.csv"

    report.to_csv(filename, index=False)

    print("Saved frequency band report:", filename)


# ==================================================
# PLOT PSD
# ==================================================

def plot_psd(frequencies, average_psd):

    fig, axes = plt.subplots(
        4, 3,
        figsize=(17, 15)
    )

    fig.suptitle(
        "S101 - EMG Power Spectral Density",
        fontsize=16
    )

    for ch in range(CHANNELS):

        ax = axes.flat[ch]

        ax.semilogy(
            frequencies,
            average_psd["Rest"][:, ch],
            label="Rest"
        )

        ax.semilogy(
            frequencies,
            average_psd["Active"][:, ch],
            label="Active grasp"
        )

        ax.set_title(f"EMG Channel {ch + 1}")

        ax.set_xlabel("Frequency (Hz)")
        ax.set_ylabel("PSD (µV²/Hz)")

        ax.set_xlim(0, 900)

        ax.grid(alpha=0.3)

        if ch == 0:
            ax.legend()

    plt.tight_layout()

    filename = RESULTS_DIR / "emg_psd_12_channels_s101.png"

    plt.savefig(filename, dpi=150)

    plt.close()

    print("Saved PSD plot:", filename)


# ==================================================
# MAIN
# ==================================================

def main():

    emg, ts, metadata = load_data()

    segments = find_segments(ts, metadata)

    frequencies, average_psd, counts = calculate_psd(
        emg,
        segments,
        metadata
    )

    save_psd(frequencies, average_psd)

    calculate_band_power(
        frequencies,
        average_psd
    )

    plot_psd(
        frequencies,
        average_psd
    )

    print("\n" + "=" * 70)
    print("FREQUENCY ANALYSIS COMPLETE")
    print("=" * 70)

    print("Rest windows:", counts["Rest"])
    print("Active windows:", counts["Active"])

    print("Results directory:", RESULTS_DIR)


if __name__ == "__main__":
    main()

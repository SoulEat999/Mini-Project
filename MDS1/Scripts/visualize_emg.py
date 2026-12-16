
from pathlib import Path

import numpy as np
import scipy.io
import matplotlib.pyplot as plt

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "Raw_Data" / "MDS1" / "S101_ex1.mat"
RESULTS_DIR = ROOT / "Results"

FS = 1926
NUM_CHANNELS = 12
WINDOW_SECONDS = 1.5

RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD REQUIRED VARIABLES
# --------------------------------------------------

def load_data():

    print("Loading EMG data...")
    print("This may require considerable RAM.")

    data = scipy.io.loadmat(
        str(DATA_FILE),
        variable_names=[
            "emg",
            "regrasp",
            "reobjectrepetition"
        ],
        squeeze_me=True
    )

    emg = data["emg"]
    labels = np.asarray(data["regrasp"]).ravel()
    repetition = np.asarray(
        data["reobjectrepetition"]
    ).ravel()

    if emg.ndim != 2 or emg.shape[1] != NUM_CHANNELS:
        raise ValueError(f"Unexpected EMG shape: {emg.shape}")

    if not (len(emg) == len(labels) == len(repetition)):
        raise ValueError("Signal and label lengths do not match.")

    print("EMG shape:", emg.shape)
    print("EMG channels:", emg.shape[1])
    print("Sampling rate:", FS, "Hz")

    return emg, labels, repetition


# --------------------------------------------------
# FIND VALID CONTIGUOUS GESTURE SEGMENTS
# --------------------------------------------------

def find_longest_segment(labels, repetition, gesture):

    valid = (
        (labels == gesture) &
        (repetition > 0)
    )

    indices = np.flatnonzero(valid)

    if len(indices) == 0:
        return None

    # Split at recording gaps
    splits = np.where(np.diff(indices) != 1)[0] + 1

    segments = np.split(indices, splits)

    # Select longest continuous segment
    longest = max(segments, key=len)

    if len(longest) < int(FS * WINDOW_SECONDS):
        return None

    return int(longest[0]), int(longest[-1]) + 1


# --------------------------------------------------
# PLOT 12 EMG CHANNELS FOR ONE GRASP
# --------------------------------------------------

def plot_single_gesture(emg, labels, repetition, gesture=1):

    segment = find_longest_segment(
        labels,
        repetition,
        gesture
    )

    if segment is None:
        print(f"No suitable segment found for gesture {gesture}")
        return

    start, end = segment

    window_size = int(FS * WINDOW_SECONDS)

    # Extract a window from the middle of the segment
    center = (start + end) // 2

    window_start = max(
        start,
        center - window_size // 2
    )

    window_end = window_start + window_size

    signals = emg[window_start:window_end].astype(
        np.float32,
        copy=False
    ) * 1e6  # Convert volts to microvolts

    time = np.arange(len(signals)) / FS

    fig, axes = plt.subplots(
        6, 2,
        figsize=(15, 16),
        sharex=True
    )

    fig.suptitle(
        f"S101 - EMG Signals | Grasp {gesture}",
        fontsize=16
    )

    for channel in range(NUM_CHANNELS):

        ax = axes.flat[channel]

        ax.plot(
            time,
            signals[:, channel],
            linewidth=0.6
        )

        ax.set_title(f"EMG Channel {channel + 1}")
        ax.set_ylabel("Amplitude (µV)")
        ax.grid(alpha=0.3)

        if channel == 7:
            ax.set_title("EMG Channel 8 - Check quality")

    axes[-1, 0].set_xlabel("Time (seconds)")
    axes[-1, 1].set_xlabel("Time (seconds)")

    plt.tight_layout()

    output = RESULTS_DIR / "emg_12_channel_example.png"

    plt.savefig(output, dpi=150)
    plt.close()

    print("\nSaved:", output)


# --------------------------------------------------
# COMPARE RMS OF ALL GESTURES
# --------------------------------------------------

def compare_gesture_rms(emg, labels, repetition):

    rms_results = []

    for gesture in range(1, 11):

        segment = find_longest_segment(
            labels,
            repetition,
            gesture
        )

        if segment is None:
            print(f"Skipping gesture {gesture}: no suitable segment")
            continue

        start, end = segment

        window_size = int(FS * WINDOW_SECONDS)

        center = (start + end) // 2

        window_start = max(
            start,
            center - window_size // 2
        )

        signals = emg[
            window_start:window_start + window_size
        ].astype(np.float32, copy=False)

        rms = np.sqrt(
            np.mean(signals ** 2, axis=0)
        ) * 1e6

        rms_results.append(rms)

    if len(rms_results) != 10:
        print("Could not obtain all ten gesture examples.")
        return

    rms_matrix = np.array(rms_results)

    fig, ax = plt.subplots(figsize=(13, 7))

    image = ax.imshow(
        rms_matrix,
        aspect="auto",
        interpolation="nearest"
    )

    ax.set_title("EMG RMS Comparison Across Ten Grasp Types")
    ax.set_xlabel("EMG Channel")
    ax.set_ylabel("Grasp Label")

    ax.set_xticks(range(NUM_CHANNELS))
    ax.set_xticklabels(
        [f"CH {i}" for i in range(1, NUM_CHANNELS + 1)]
    )

    ax.set_yticks(range(10))
    ax.set_yticklabels(
        [f"Grasp {i}" for i in range(1, 11)]
    )

    fig.colorbar(
        image,
        ax=ax,
        label="RMS Amplitude (µV)"
    )

    plt.tight_layout()

    output = RESULTS_DIR / "emg_rms_by_grasp.png"

    plt.savefig(output, dpi=150)
    plt.close()

    print("Saved:", output)


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    emg, labels, repetition = load_data()

    print("\nGenerating visualisations...")

    plot_single_gesture(
        emg,
        labels,
        repetition,
        gesture=1
    )

    compare_gesture_rms(
        emg,
        labels,
        repetition
    )

    print("\nVisualisation complete.")


if __name__ == "__main__":
    main()

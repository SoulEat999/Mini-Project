
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.io import loadmat


# --------------------------------------------------
# PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

EXTRACTED_DIR = PROJECT_ROOT / "extracted"
TABLE_DIR = PROJECT_ROOT / "audit" / "tables"
FIGURE_DIR = PROJECT_ROOT / "audit" / "figures"

TABLE_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

SUBJECTS = ["S3", "S6", "S7"]

EXERCISE = "E1"

SAMPLING_RATE = 2000
SEGMENT_SECONDS = 1
SEGMENT_SAMPLES = SAMPLING_RATE * SEGMENT_SECONDS


# --------------------------------------------------
# FIND RECORDING
# --------------------------------------------------

def find_recording(subject):

    subject_dir = EXTRACTED_DIR / subject.lower()

    for path in subject_dir.rglob(f"{subject}_{EXERCISE}_*.mat"):

        if "__MACOSX" in path.parts:
            continue

        if path.name.startswith("._"):
            continue

        return path

    raise FileNotFoundError(
        f"Recording not found for {subject}"
    )


# --------------------------------------------------
# FIND CONTINUOUS SEGMENT
# --------------------------------------------------

def find_first_segment(labels, target_label):

    mask = labels == target_label

    changes = np.diff(
        np.concatenate(
            ([False], mask, [False])
        ).astype(int)
    )

    starts = np.where(changes == 1)[0]
    ends = np.where(changes == -1)[0]

    for start, end in zip(starts, ends):

        if end - start >= SEGMENT_SAMPLES:

            return start, start + SEGMENT_SAMPLES

    raise ValueError(
        f"No continuous segment found for label {target_label}"
    )


# --------------------------------------------------
# CALCULATE RMS
# --------------------------------------------------

def calculate_rms(signal):

    return float(
        np.sqrt(np.mean(signal ** 2))
    )


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    records = []

    for subject in SUBJECTS:

        file_path = find_recording(subject)

        data = loadmat(file_path)

        emg = np.asarray(
            data["emg"],
            dtype=float
        )

        labels = np.asarray(
            data["restimulus"]
        ).reshape(-1)

        if emg.shape[0] != len(labels):
            raise ValueError(
                f"EMG and labels do not match for {subject}"
            )

        # Find common rest and movement segments
        rest_start, rest_end = find_first_segment(
            labels, 0
        )

        active_start, active_end = find_first_segment(
            labels, 1
        )

        rest_data = emg[rest_start:rest_end, :]

        active_data = emg[active_start:active_end, :]

        print(f"\nProcessing {subject}...")

        for channel in range(emg.shape[1]):

            rest_signal = rest_data[:, channel]

            active_signal = active_data[:, channel]

            rest_rms = calculate_rms(rest_signal)

            active_rms = calculate_rms(active_signal)

            ratio = (
                active_rms / rest_rms
                if rest_rms > 0
                else np.nan
            )

            records.append({
                "subject": subject,
                "exercise": EXERCISE,
                "channel": channel + 1,
                "rest_rms": rest_rms,
                "active_rms": active_rms,
                "active_rest_ratio": ratio
            })

    # --------------------------------------------------
    # SAVE CSV
    # --------------------------------------------------

    df = pd.DataFrame(records)

    output_csv = (
        TABLE_DIR / "all_channel_activation_comparison.csv"
    )

    df.to_csv(output_csv, index=False)

    print("\n========== CHANNEL COMPARISON ==========")

    print(
        df.to_string(
            index=False,
            float_format=lambda x: f"{x:.8f}"
        )
    )

    # --------------------------------------------------
    # PLOT ACTIVE/REST RATIOS
    # --------------------------------------------------

    pivot = df.pivot(
        index="channel",
        columns="subject",
        values="active_rest_ratio"
    )

    ax = pivot.plot(
        kind="bar",
        figsize=(13, 6)
    )

    ax.set_title(
        "Active/Rest RMS Ratio Across All 12 Channels"
    )

    ax.set_xlabel("EMG Channel")

    ax.set_ylabel("Active/Rest RMS Ratio")

    ax.axhline(
        y=1,
        linestyle="--",
        linewidth=1
    )

    ax.grid(
        axis="y",
        alpha=0.3
    )

    plt.xticks(rotation=0)

    plt.tight_layout()

    output_figure = (
        FIGURE_DIR / "all_channel_activation_comparison.png"
    )

    plt.savefig(
        output_figure,
        dpi=300,
        bbox_inches="tight"
    )

    print("\nSaved CSV:")
    print(output_csv)

    print("\nSaved figure:")
    print(output_figure)

    plt.show()


if __name__ == "__main__":
    main()

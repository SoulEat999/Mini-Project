
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from scipy.io import loadmat


# --------------------------------------------------
# PATH CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

EXTRACTED_DIR = PROJECT_ROOT / "extracted"
FIGURE_DIR = PROJECT_ROOT / "audit" / "figures"

FIGURE_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# EXPERIMENT CONFIGURATION
# --------------------------------------------------

SUBJECTS = ["S3", "S6", "S7"]

EXERCISE = "E1"
CHANNEL = 1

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
# FIND CONTINUOUS LABEL SEGMENT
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
        f"No continuous {SEGMENT_SECONDS}-second "
        f"segment found for label {target_label}"
    )


# --------------------------------------------------
# MAIN FUNCTION
# --------------------------------------------------

def main():

    fig, axes = plt.subplots(
        len(SUBJECTS),
        2,
        figsize=(15, 9),
        sharex=True,
        sharey=True
    )

    for row, subject in enumerate(SUBJECTS):

        file_path = find_recording(subject)

        data = loadmat(file_path)

        emg = np.asarray(data["emg"], dtype=float)

        labels = np.asarray(
            data["restimulus"]
        ).reshape(-1)

        # Check data dimensions
        if emg.shape[0] != len(labels):
            raise ValueError(
                f"EMG and label lengths do not match for {subject}"
            )

        if CHANNEL > emg.shape[1]:
            raise ValueError(
                f"Channel {CHANNEL} not found for {subject}"
            )

        # Find one-second rest and movement segments
        rest_start, rest_end = find_first_segment(
            labels, 0
        )

        active_start, active_end = find_first_segment(
            labels, 1
        )

        # Extract selected channel
        rest_signal = emg[
            rest_start:rest_end,
            CHANNEL - 1
        ]

        active_signal = emg[
            active_start:active_end,
            CHANNEL - 1
        ]

        # Calculate RMS
        rest_rms = np.sqrt(
            np.mean(rest_signal ** 2)
        )

        active_rms = np.sqrt(
            np.mean(active_signal ** 2)
        )

        # Calculate active/rest ratio
        ratio = (
            active_rms / rest_rms
            if rest_rms > 0
            else np.nan
        )

        # Print numerical results
        print("\n" + "=" * 45)
        print(f"SUBJECT: {subject}")
        print(f"EXERCISE: {EXERCISE}")
        print(f"CHANNEL: {CHANNEL}")
        print("=" * 45)

        print(f"Rest RMS: {rest_rms:.10f}")
        print(f"Movement RMS: {active_rms:.10f}")
        print(f"Active/Rest Ratio: {ratio:.4f}")

        print(
            f"Rest samples: {rest_start} - {rest_end}"
        )

        print(
            f"Movement samples: {active_start} - {active_end}"
        )

        # Time axis
        time = (
            np.arange(SEGMENT_SAMPLES)
            / SAMPLING_RATE
        )

        # Plot rest signal
        axes[row, 0].plot(
            time,
            rest_signal,
            linewidth=0.6
        )

        axes[row, 0].set_title(
            f"{subject} - Rest (label 0)"
        )

        axes[row, 0].set_ylabel("Amplitude")

        axes[row, 0].grid(
            True,
            alpha=0.3
        )

        # Plot movement signal
        axes[row, 1].plot(
            time,
            active_signal,
            linewidth=0.6
        )

        axes[row, 1].set_title(
            f"{subject} - Movement (label 1)"
        )

        axes[row, 1].grid(
            True,
            alpha=0.3
        )

    # Axis labels
    axes[-1, 0].set_xlabel("Time (seconds)")
    axes[-1, 1].set_xlabel("Time (seconds)")

    fig.suptitle(
        f"Rest vs Movement EMG Comparison - "
        f"Exercise {EXERCISE}, Channel {CHANNEL}",
        fontsize=14
    )

    plt.tight_layout()

    # Save figure
    output_file = (
        FIGURE_DIR
        / "rest_vs_active_comparison.png"
    )

    plt.savefig(
        output_file,
        dpi=300,
        bbox_inches="tight"
    )

    print("\nFigure saved successfully:")
    print(output_file)

    plt.show()


# --------------------------------------------------
# PROGRAM ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    main()

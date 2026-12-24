
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import loadmat


# --------------------------------------------------
# PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

EXTRACTED_DIR = PROJECT_ROOT / "extracted"
TABLE_DIR = PROJECT_ROOT / "audit" / "tables"

TABLE_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

SUBJECTS = ["S3", "S6", "S7"]
EXERCISE = "E1"


# --------------------------------------------------
# RMS FUNCTION
# --------------------------------------------------

def calculate_rms(signal):

    if signal.size == 0:
        return np.nan

    return float(
        np.sqrt(np.mean(signal ** 2))
    )


# --------------------------------------------------
# FIND RECORDING
# --------------------------------------------------

def find_recording(subject):

    subject_dir = EXTRACTED_DIR / subject.lower()

    for path in subject_dir.rglob(
        f"{subject}_{EXERCISE}_*.mat"
    ):

        if "__MACOSX" in path.parts:
            continue

        if path.name.startswith("._"):
            continue

        return path

    raise FileNotFoundError(
        f"Recording not found for {subject}"
    )


# --------------------------------------------------
# MAIN ANALYSIS
# --------------------------------------------------

def main():

    records = []

    for subject in SUBJECTS:

        print(f"\nProcessing {subject}...")

        file_path = find_recording(subject)

        data = loadmat(file_path)

        emg = np.asarray(
            data["emg"],
            dtype=float
        )

        labels = np.asarray(
            data["restimulus"]
        ).reshape(-1)

        repetitions = np.asarray(
            data["rerepetition"]
        ).reshape(-1)

        if not (
            len(emg) == len(labels) == len(repetitions)
        ):

            raise ValueError(
                f"Array length mismatch for {subject}"
            )

        # Select movement samples
        active_mask = labels > 0

        # Get valid repetition IDs
        repetition_ids = np.unique(
            repetitions[active_mask]
        )

        repetition_ids = repetition_ids[
            repetition_ids > 0
        ]

        # Analyse every repetition and gesture
        for repetition_id in repetition_ids:

            repetition_mask = (
                active_mask &
                (repetitions == repetition_id)
            )

            repetition_labels = labels[
                repetition_mask
            ]

            gesture_ids = np.unique(
                repetition_labels
            )

            for gesture_id in gesture_ids:

                gesture_mask = (
                    repetition_mask &
                    (labels == gesture_id)
                )

                gesture_data = emg[
                    gesture_mask,
                    :
                ]

                sample_count = len(gesture_data)

                # Calculate RMS for each channel
                for channel in range(emg.shape[1]):

                    signal = gesture_data[:, channel]

                    rms = calculate_rms(signal)

                    records.append({

                        "subject": subject,

                        "exercise": EXERCISE,

                        "gesture": int(gesture_id),

                        "repetition": int(repetition_id),

                        "channel": channel + 1,

                        "sample_count": sample_count,

                        "duration_seconds": (
                            sample_count / 2000
                        ),

                        "active_rms": rms

                    })

        print(
            f"Processed {len(repetition_ids)} repetitions."
        )

    # --------------------------------------------------
    # SAVE RESULTS
    # --------------------------------------------------

    df = pd.DataFrame(records)

    output_file = (
        TABLE_DIR /
        "gesture_repetition_amplitude.csv"
    )

    df.to_csv(
        output_file,
        index=False
    )

    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    print("\n========== AUDIT SUMMARY ==========")

    print(f"Total records: {len(df)}")

    print(f"Subjects: {df['subject'].nunique()}")

    print(f"Gestures: {df['gesture'].nunique()}")

    print(f"Repetitions: {df['repetition'].nunique()}")

    print(f"Channels: {df['channel'].nunique()}")

    print("\nAverage RMS by subject:")

    print(
        df.groupby("subject")["active_rms"]
        .mean()
        .to_string()
    )

    print("\nAverage RMS by subject and gesture:")

    print(
        df.groupby(
            ["subject", "gesture"]
        )["active_rms"]
        .mean()
        .unstack()
        .to_string()
    )

    print("\nSaved results to:")
    print(output_file)


if __name__ == "__main__":
    main()

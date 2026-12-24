
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import loadmat


# --------------------------------------------------
# PATH CONFIGURATION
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

# We use refined repetition labels.
REPETITION_KEY = "rerepetition"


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
            data[REPETITION_KEY]
        ).reshape(-1)

        # Check array alignment
        if not (
            len(emg) == len(labels) == len(repetitions)
        ):

            raise ValueError(
                f"Array length mismatch in {subject}"
            )

        # Rest baseline for the complete recording
        rest_mask = labels == 0

        rest_data = emg[rest_mask, :]

        rest_sample_count = int(
            np.sum(rest_mask)
        )

        rest_rms_values = np.array([
            calculate_rms(rest_data[:, channel])
            for channel in range(emg.shape[1])
        ])

        # Identify valid movement repetitions
        active_mask = labels > 0

        repetition_ids = np.unique(
            repetitions[active_mask]
        )

        # Ignore repetition ID 0
        repetition_ids = repetition_ids[
            repetition_ids > 0
        ]

        print(
            f"Rest samples: {rest_sample_count}"
        )

        print(
            f"Movement repetitions: {repetition_ids.tolist()}"
        )

        # Analyse each repetition
        for repetition_id in repetition_ids:

            repetition_mask = (
                active_mask &
                (repetitions == repetition_id)
            )

            active_data = emg[repetition_mask, :]

            active_labels = labels[repetition_mask]

            active_sample_count = int(
                np.sum(repetition_mask)
            )

            gesture_labels = np.unique(
                active_labels
            )

            # Calculate channel-wise RMS
            for channel in range(emg.shape[1]):

                active_rms = calculate_rms(
                    active_data[:, channel]
                )

                rest_rms = rest_rms_values[channel]

                ratio = (
                    active_rms / rest_rms
                    if rest_rms > 0
                    else np.nan
                )

                records.append({

                    "subject": subject,

                    "exercise": EXERCISE,

                    "repetition": int(repetition_id),

                    "channel": channel + 1,

                    "active_samples": active_sample_count,

                    "rest_samples": rest_sample_count,

                    "gesture_labels": ",".join(
                        map(str, gesture_labels)
                    ),

                    "active_rms": active_rms,

                    "rest_rms_recording_baseline": rest_rms,

                    "active_rest_ratio": ratio

                })

            print(
                f"Repetition {repetition_id}: "
                f"{active_sample_count} active samples, "
                f"{len(gesture_labels)} gesture labels"
            )

    # --------------------------------------------------
    # SAVE RESULTS
    # --------------------------------------------------

    df = pd.DataFrame(records)

    output_file = (
        TABLE_DIR /
        "repetition_level_amplitude.csv"
    )

    df.to_csv(
        output_file,
        index=False
    )

    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    print("\n========== AUDIT SUMMARY ==========")

    print(
        f"Total records: {len(df)}"
    )

    print(
        f"Subjects: {df['subject'].nunique()}"
    )

    print(
        f"Repetitions: {df['repetition'].nunique()}"
    )

    print(
        f"Channels: {df['channel'].nunique()}"
    )

    print("\nAverage active RMS by subject:")

    summary = (
        df.groupby("subject")["active_rms"]
        .mean()
    )

    print(summary.to_string())

    print("\nAverage active RMS by subject and channel:")

    channel_summary = (
        df.groupby(
            ["subject", "channel"]
        )["active_rms"]
        .mean()
        .unstack()
    )

    print(channel_summary.to_string())

    print("\nSaved results to:")

    print(output_file)


if __name__ == "__main__":
    main()

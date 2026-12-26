
"""
03_synergy_and_feasibility.py

Descriptive raw signal-structure audit.

This replaces the previous model-based synergy and feasibility analysis.

Computes:
- Raw channel correlation matrices
- Class-wise RMS and MAV
- Participant-level class amplitude profiles
- Between-participant variability
- Channel contribution to total raw signal energy

Does NOT perform:
- PCA
- NMF
- Synergy decomposition
- Surrogate modelling
- Rotation analysis
- Classification
- Training or prediction
"""

import json

import numpy as np
import pandas as pd

from config import (
    DATA_DIR, OUT_DIR, CHANNELS,
    LABEL_COL, PARTICIPANTS, CLASSES,
    REST_CLASS, ensure_dirs
)


def calculate_rms(x):
    return float(np.sqrt(np.mean(x ** 2)))


def calculate_mav(x):
    return float(np.mean(np.abs(x)))


def main():
    ensure_dirs()

    print("\n" + "=" * 68)
    print("03 - DESCRIPTIVE SIGNAL STRUCTURE AUDIT")
    print("=" * 68)

    correlation_rows = []
    class_rows = []
    participant_rows = []
    energy_rows = []

    for pid in PARTICIPANTS:
        path = DATA_DIR / f"{pid}.csv"

        if not path.exists():
            continue

        print(f"\nExamining raw signal structure: {pid}.csv ...")

        df = pd.read_csv(path)

        X = df[CHANNELS].to_numpy(dtype=float)
        y = df[LABEL_COL].to_numpy(dtype=int)

        # ---------------------------------------------------------
        # 1. Raw channel correlation
        # ---------------------------------------------------------

        corr = np.corrcoef(X, rowvar=False)

        for i, channel_a in enumerate(CHANNELS):
            for j, channel_b in enumerate(CHANNELS):

                correlation_rows.append({
                    "participant": pid,
                    "channel_a": channel_a,
                    "channel_b": channel_b,
                    "correlation": float(corr[i, j])
                })

        # ---------------------------------------------------------
        # 2. Class-wise descriptive statistics
        # ---------------------------------------------------------

        for cls in sorted(np.unique(y)):
            mask = y == cls
            segment = X[mask]

            class_rms = calculate_rms(segment)
            class_mav = calculate_mav(segment)

            class_rows.append({
                "participant": pid,
                "class_id": int(cls),
                "sample_count": int(mask.sum()),
                "rms": class_rms,
                "mav": class_mav,
                "standard_deviation": float(np.std(segment)),
                "mean_absolute_amplitude": class_mav,
                "provisional_rest_class": bool(cls == REST_CLASS)
            })

            for channel_index, channel in enumerate(CHANNELS):
                sig = segment[:, channel_index]

                participant_rows.append({
                    "participant": pid,
                    "class_id": int(cls),
                    "channel": channel,
                    "rms": calculate_rms(sig),
                    "mav": calculate_mav(sig),
                    "standard_deviation": float(np.std(sig)),
                    "mean": float(np.mean(sig)),
                    "minimum": float(np.min(sig)),
                    "maximum": float(np.max(sig))
                })

        # ---------------------------------------------------------
        # 3. Raw channel energy contribution
        # ---------------------------------------------------------

        channel_energy = np.mean(X ** 2, axis=0)
        total_energy = np.sum(channel_energy)

        for channel_index, channel in enumerate(CHANNELS):

            fraction = (
                channel_energy[channel_index] /
                (total_energy + 1e-12)
            )

            energy_rows.append({
                "participant": pid,
                "channel": channel,
                "mean_squared_amplitude": float(
                    channel_energy[channel_index]
                ),
                "energy_fraction": float(fraction),
                "energy_percent": float(fraction * 100)
            })

        print(
            f"  Overall raw RMS: {calculate_rms(X):.5f}"
        )
        print(
            f"  Overall raw MAV: {calculate_mav(X):.5f}"
        )

    # -------------------------------------------------------------
    # Save descriptive outputs
    # -------------------------------------------------------------

    corr_df = pd.DataFrame(correlation_rows)
    class_df = pd.DataFrame(class_rows)
    participant_df = pd.DataFrame(participant_rows)
    energy_df = pd.DataFrame(energy_rows)

    corr_df.to_csv(
        OUT_DIR / "raw_channel_correlations.csv",
        index=False
    )

    class_df.to_csv(
        OUT_DIR / "raw_class_descriptives.csv",
        index=False
    )

    participant_df.to_csv(
        OUT_DIR / "raw_participant_channel_descriptives.csv",
        index=False
    )

    energy_df.to_csv(
        OUT_DIR / "raw_channel_energy_contribution.csv",
        index=False
    )

    # -------------------------------------------------------------
    # Cohort summaries
    # -------------------------------------------------------------

    cohort_class = (
        class_df.groupby("class_id")
        .agg(
            participant_count=("participant", "nunique"),
            mean_rms=("rms", "mean"),
            median_rms=("rms", "median"),
            std_rms=("rms", "std"),
            mean_mav=("mav", "mean"),
            median_mav=("mav", "median")
        )
        .reset_index()
    )

    cohort_class.to_csv(
        OUT_DIR / "cohort_class_descriptives.csv",
        index=False
    )

    cohort_channel = (
        participant_df.groupby(["class_id", "channel"])
        .agg(
            mean_rms=("rms", "mean"),
            median_rms=("rms", "median"),
            std_rms=("rms", "std"),
            mean_mav=("mav", "mean"),
            median_mav=("mav", "median")
        )
        .reset_index()
    )

    cohort_channel.to_csv(
        OUT_DIR / "cohort_channel_class_descriptives.csv",
        index=False
    )

    # -------------------------------------------------------------
    # Add summary information to audit_summary.json
    # -------------------------------------------------------------

    summary_path = OUT_DIR / "audit_summary.json"

    summary = {}

    if summary_path.exists():
        summary = json.loads(
            summary_path.read_text(encoding="utf-8")
        )

    summary["descriptive_signal_structure"] = {
        "participants_included": int(
            class_df["participant"].nunique()
        ),
        "channel_count": len(CHANNELS),
        "class_count": int(class_df["class_id"].nunique()),
        "analysis_type": "Raw descriptive statistics only",
        "pca_performed": False,
        "nmf_performed": False,
        "synergy_decomposition_performed": False,
        "classification_performed": False,
        "training_performed": False,
        "outputs": [
            "raw_channel_correlations.csv",
            "raw_class_descriptives.csv",
            "raw_participant_channel_descriptives.csv",
            "raw_channel_energy_contribution.csv",
            "cohort_class_descriptives.csv",
            "cohort_channel_class_descriptives.csv"
        ]
    }

    summary_path.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    print("\n" + "=" * 68)
    print("DESCRIPTIVE SIGNAL STRUCTURE ANALYSIS COMPLETE")
    print("=" * 68)

    print(
        "Participants analysed:",
        class_df["participant"].nunique()
    )

    print(
        "Classes described:",
        class_df["class_id"].nunique()
    )

    print(
        "Channel correlations calculated:",
        len(corr_df)
    )

    print("No PCA, NMF or model fitting was performed.")
    print("Results saved to:", OUT_DIR)


if __name__ == "__main__":
    main()

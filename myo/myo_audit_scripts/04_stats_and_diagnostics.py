
"""
04_stats_and_diagnostics.py

Descriptive cohort statistics and diagnostics.
No hypothesis testing, model fitting or training.
"""

import json
import numpy as np
import pandas as pd

from config import (
    OUT_DIR, PARTICIPANTS, CHANNELS, ensure_dirs
)


def safe_cv(series):
    mean = series.mean()
    if abs(mean) < 1e-12:
        return np.nan
    return series.std(ddof=1) / abs(mean)


def main():
    ensure_dirs()

    required = [
        "file_integrity.csv",
        "channel_decisions.csv",
        "class_block_audit.csv",
        "raw_class_descriptives.csv",
        "raw_spectral_channel_summary.csv",
        "active_rest_contrast.csv"
    ]

    missing = [f for f in required if not (OUT_DIR / f).exists()]
    if missing:
        raise FileNotFoundError(
            "Run scripts 01, 02 and 03 first. Missing: "
            + ", ".join(missing)
        )

    integrity = pd.read_csv(OUT_DIR / "file_integrity.csv")
    channels = pd.read_csv(OUT_DIR / "channel_decisions.csv")
    blocks = pd.read_csv(OUT_DIR / "class_block_audit.csv")
    classes = pd.read_csv(OUT_DIR / "raw_class_descriptives.csv")
    spectra = pd.read_csv(OUT_DIR / "raw_spectral_channel_summary.csv")
    contrast = pd.read_csv(OUT_DIR / "active_rest_contrast.csv")

    # Participant-level integrity summary
    participant_summary = integrity.copy()

    # Add participant-level active/rest contrast
    participant_summary = participant_summary.merge(
        contrast[
            [
                "participant",
                "active_rms_raw",
                "rest_rms_raw",
                "active_rest_rms_ratio",
                "active_rest_db"
            ]
        ],
        on="participant",
        how="left"
    )

    participant_summary.to_csv(
        OUT_DIR / "participant_summary.csv",
        index=False
    )

    # Channel-level triage summary
    channel_summary = (
        channels.groupby("channel")
        .agg(
            participants=("participant", "nunique"),
            keep_count=("decision", lambda x: int((x == "KEEP").sum())),
            review_count=("decision", lambda x: int((x == "REVIEW").sum())),
            median_rms=("rms", "median"),
            median_std=("std", "median"),
            median_clip_percent=("clip_percent", "median"),
            maximum_clip_percent=("clip_percent", "max")
        )
        .reset_index()
    )

    channel_summary.to_csv(
        OUT_DIR / "channel_cohort_summary.csv",
        index=False
    )

    # Class-level cohort summary
    class_summary = (
        classes.groupby("class_id")
        .agg(
            participant_count=("participant", "nunique"),
            mean_rms=("rms", "mean"),
            median_rms=("rms", "median"),
            std_rms=("rms", "std"),
            mean_mav=("mav", "mean"),
            median_mav=("mav", "median"),
            mean_signal_std=("standard_deviation", "mean")
        )
        .reset_index()
    )

    class_summary.to_csv(
        OUT_DIR / "class_cohort_summary.csv",
        index=False
    )

    # Spectral cohort summary
    spectral_summary = (
        spectra.groupby("channel")
        .agg(
            median_frequency_hz=("median_frequency_hz", "median"),
            mean_frequency_hz=("mean_frequency_hz", "mean"),
            median_50hz_fraction=("power_45_55_fraction", "median"),
            median_60hz_fraction=("power_55_65_fraction", "median"),
            median_active_rest_ratio=("active_rest_ratio_raw", "median"),
            median_active_rest_db=("active_rest_db_raw", "median")
        )
        .reset_index()
    )

    spectral_summary.to_csv(
        OUT_DIR / "spectral_cohort_summary.csv",
        index=False
    )

    # Participant-level variability across class blocks
    block_summary = (
        blocks.groupby("participant")
        .agg(
            number_of_blocks=("block_order", "count"),
            mean_block_rms=("rms", "mean"),
            median_block_rms=("rms", "median"),
            block_rms_sd=("rms", "std"),
            mean_block_mav=("mav", "mean"),
            median_block_duration_seconds=("duration_seconds", "median")
        )
        .reset_index()
    )

    block_summary.to_csv(
        OUT_DIR / "participant_block_summary.csv",
        index=False
    )

    # Participant-level spread in active/rest contrast
    contrast_stats = {
        "participant_count": int(contrast["participant"].nunique()),
        "active_rest_ratio_mean": float(
            contrast["active_rest_rms_ratio"].mean()
        ),
        "active_rest_ratio_median": float(
            contrast["active_rest_rms_ratio"].median()
        ),
        "active_rest_ratio_sd": float(
            contrast["active_rest_rms_ratio"].std()
        ),
        "active_rest_db_mean": float(
            contrast["active_rest_db"].mean()
        ),
        "active_rest_db_median": float(
            contrast["active_rest_db"].median()
        ),
        "active_rest_db_sd": float(
            contrast["active_rest_db"].std()
        )
    }

    # Update central summary
    summary_path = OUT_DIR / "audit_summary.json"
    summary = {}

    if summary_path.exists():
        summary = json.loads(
            summary_path.read_text(encoding="utf-8")
        )

    summary["cohort_statistics"] = {
        "participants_found": int(integrity["participant"].nunique()),
        "total_csv_rows": int(integrity["rows"].sum()),
        "total_class_blocks": int(len(blocks)),
        "channels_assessed": int(channels["channel"].nunique()),
        "channel_keep_count": int(
            (channels["decision"] == "KEEP").sum()
        ),
        "channel_review_count": int(
            (channels["decision"] == "REVIEW").sum()
        ),
        "active_rest_contrast": contrast_stats,
        "statistical_scope": (
            "Descriptive summaries only. No inferential hypothesis "
            "tests or predictive modelling."
        )
    }

    summary_path.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    print("\n04 - DESCRIPTIVE STATISTICS COMPLETE")
    print("Participants:", integrity["participant"].nunique())
    print("Class blocks:", len(blocks))
    print("Channel KEEP:", int((channels["decision"] == "KEEP").sum()))
    print("Channel REVIEW:", int((channels["decision"] == "REVIEW").sum()))
    print("Saved to:", OUT_DIR)


if __name__ == "__main__":
    main()

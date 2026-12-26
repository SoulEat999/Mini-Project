
"""
02_spectral_and_signal_quality.py

Raw-only spectral and signal-quality audit.

Computes:
- Welch power spectral density
- 50 Hz and 60 Hz band power
- Low-frequency and high-frequency power fractions
- Median frequency and mean frequency
- Raw active/rest RMS contrast
- Raw within-block variability

No filtering, cleaning, resampling or signal modification.
"""

import json

import numpy as np
import pandas as pd
from scipy.signal import welch

from config import (
    DATA_DIR, OUT_DIR, FS, CHANNELS,
    LABEL_COL, PARTICIPANTS, REST_CLASS,
    ensure_dirs
)


def integrate_band(freqs, psd, low, high):
    mask = (freqs >= low) & (freqs <= high)

    if np.sum(mask) < 2:
        return 0.0

    f = freqs[mask]
    p = psd[mask]

    if hasattr(np, "trapezoid"):
        return float(np.trapezoid(p, f))

    return float(np.trapz(p, f))


def band_fraction(freqs, psd, low, high):
    total = integrate_band(freqs, psd, freqs[0], freqs[-1])

    if total <= 0:
        return 0.0

    return integrate_band(freqs, psd, low, high) / total


def spectral_moments(freqs, psd):
    total = np.sum(psd)

    if total <= 0:
        return np.nan, np.nan

    mean_frequency = float(
        np.sum(freqs * psd) / total
    )

    cumulative = np.cumsum(psd) / total

    median_frequency = float(
        freqs[np.searchsorted(cumulative, 0.5)]
    )

    return median_frequency, mean_frequency


def get_blocks(y):
    changes = np.flatnonzero(y[1:] != y[:-1]) + 1
    starts = np.r_[0, changes]
    ends = np.r_[changes, len(y)]

    return list(zip(starts, ends))


def main():
    ensure_dirs()

    print("\n" + "=" * 68)
    print("02 - RAW SPECTRAL AND SIGNAL QUALITY AUDIT")
    print("=" * 68)

    spectral_rows = []
    spectrum_rows = []
    participant_rows = []
    block_variability_rows = []

    nperseg = min(1024, int(FS * 4))

    for pid in PARTICIPANTS:
        path = DATA_DIR / f"{pid}.csv"

        if not path.exists():
            continue

        print(f"\nAnalysing raw spectrum: {pid}.csv ...")

        df = pd.read_csv(path)

        X = df[CHANNELS].to_numpy(dtype=float)
        y = df[LABEL_COL].to_numpy(dtype=int)

        active_mask = y != REST_CLASS
        rest_mask = y == REST_CLASS

        participant_active_rms = np.sqrt(
            np.mean(X[active_mask] ** 2)
        )

        participant_rest_rms = np.sqrt(
            np.mean(X[rest_mask] ** 2)
        )

        participant_ratio = (
            participant_active_rms /
            (participant_rest_rms + 1e-12)
        )

        participant_rows.append({
            "participant": pid,
            "active_rms_raw": float(participant_active_rms),
            "rest_rms_raw": float(participant_rest_rms),
            "active_rest_rms_ratio": float(participant_ratio),
            "active_rest_db": float(
                20 * np.log10(max(participant_ratio, 1e-12))
            ),
            "active_samples": int(active_mask.sum()),
            "rest_samples": int(rest_mask.sum()),
            "rest_class_assumption": REST_CLASS
        })

        for j, channel in enumerate(CHANNELS):
            signal = X[:, j]

            freqs, psd = welch(
                signal,
                fs=FS,
                nperseg=nperseg,
                detrend="constant"
            )

            median_frequency, mean_frequency = spectral_moments(
                freqs, psd
            )

            frac_0_20 = band_fraction(freqs, psd, 0, 20)
            frac_20_45 = band_fraction(freqs, psd, 20, 45)
            frac_45_55 = band_fraction(freqs, psd, 45, 55)
            frac_55_65 = band_fraction(freqs, psd, 55, 65)
            frac_65_95 = band_fraction(freqs, psd, 65, min(95, FS / 2))

            active_signal = signal[active_mask]
            rest_signal = signal[rest_mask]

            active_rms = np.sqrt(np.mean(active_signal ** 2))
            rest_rms = np.sqrt(np.mean(rest_signal ** 2))

            ratio = active_rms / (rest_rms + 1e-12)

            spectral_rows.append({
                "participant": pid,
                "channel": channel,
                "median_frequency_hz": median_frequency,
                "mean_frequency_hz": mean_frequency,
                "power_0_20_fraction": frac_0_20,
                "power_20_45_fraction": frac_20_45,
                "power_45_55_fraction": frac_45_55,
                "power_55_65_fraction": frac_55_65,
                "power_65_95_fraction": frac_65_95,
                "active_rms_raw": float(active_rms),
                "rest_rms_raw": float(rest_rms),
                "active_rest_ratio_raw": float(ratio),
                "active_rest_db_raw": float(
                    20 * np.log10(max(ratio, 1e-12))
                )
            })

            # Save the actual raw PSD curve for later figures.
            for f, power in zip(freqs, psd):
                spectrum_rows.append({
                    "participant": pid,
                    "channel": channel,
                    "frequency_hz": float(f),
                    "psd": float(power)
                })

        # Descriptive variability within each class block.
        blocks = get_blocks(y)

        for block_order, (start, end) in enumerate(blocks, 1):
            segment = X[start:end]
            cls = int(y[start])

            chunk_edges = np.linspace(
                0, len(segment), 7, dtype=int
            )

            chunk_rms_values = []

            for chunk_index in range(6):
                chunk = segment[
                    chunk_edges[chunk_index]:
                    chunk_edges[chunk_index + 1]
                ]

                chunk_rms = float(
                    np.sqrt(np.mean(chunk ** 2))
                )

                chunk_rms_values.append(chunk_rms)

                block_variability_rows.append({
                    "participant": pid,
                    "block_order": block_order,
                    "class_id": cls,
                    "chunk": chunk_index + 1,
                    "start_sample": (
                        start + chunk_edges[chunk_index]
                    ),
                    "end_sample": (
                        start + chunk_edges[chunk_index + 1] - 1
                    ),
                    "raw_rms": chunk_rms
                })

            chunk_cv = (
                np.std(chunk_rms_values) /
                (np.mean(chunk_rms_values) + 1e-12)
            )

            # Add one block-level variability record.
            block_variability_rows.append({
                "participant": pid,
                "block_order": block_order,
                "class_id": cls,
                "chunk": "BLOCK_SUMMARY",
                "start_sample": start,
                "end_sample": end - 1,
                "raw_rms": float(
                    np.sqrt(np.mean(segment ** 2))
                ),
                "chunk_rms_cv": float(chunk_cv)
            })

        print(
            f"  Active/rest RMS ratio: {participant_ratio:.3f} "
            f"({20 * np.log10(max(participant_ratio, 1e-12)):.2f} dB)"
        )

    spectral_df = pd.DataFrame(spectral_rows)
    participant_df = pd.DataFrame(participant_rows)

    spectral_df.to_csv(
        OUT_DIR / "raw_spectral_channel_summary.csv",
        index=False
    )

    participant_df.to_csv(
        OUT_DIR / "active_rest_contrast.csv",
        index=False
    )

    pd.DataFrame(spectrum_rows).to_csv(
        OUT_DIR / "raw_psd_curves.csv",
        index=False
    )

    variability_df = pd.DataFrame(block_variability_rows)

    variability_df.to_csv(
        OUT_DIR / "raw_block_variability.csv",
        index=False
    )

    # Cohort-level summary
    summary_path = OUT_DIR / "audit_summary.json"

    summary = {}

    if summary_path.exists():
        summary = json.loads(
            summary_path.read_text(encoding="utf-8")
        )

    summary["raw_spectral_analysis"] = {
        "sampling_frequency_assumed_hz": FS,
        "nyquist_frequency_hz": FS / 2,
        "filter_applied": False,
        "notch_filter_applied": False,
        "rest_class_assumption": REST_CLASS,
        "median_active_rest_rms_ratio": float(
            participant_df["active_rest_rms_ratio"].median()
        ),
        "median_active_rest_db": float(
            participant_df["active_rest_db"].median()
        ),
        "median_channel_frequency_hz": float(
            spectral_df["median_frequency_hz"].median()
        ),
        "median_channel_mean_frequency_hz": float(
            spectral_df["mean_frequency_hz"].median()
        ),
        "median_50hz_band_fraction": float(
            spectral_df["power_45_55_fraction"].median()
        ),
        "median_60hz_band_fraction": float(
            spectral_df["power_55_65_fraction"].median()
        )
    }

    summary_path.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    print("\n" + "=" * 68)
    print("RAW SPECTRAL ANALYSIS COMPLETE")
    print("=" * 68)

    print(
        "Median active/rest RMS ratio:",
        round(
            participant_df["active_rest_rms_ratio"].median(), 3
        )
    )

    print(
        "Median active/rest contrast:",
        round(participant_df["active_rest_db"].median(), 2),
        "dB"
    )

    print("No filters were applied.")
    print("Raw spectral results saved to:", OUT_DIR)


if __name__ == "__main__":
    main()

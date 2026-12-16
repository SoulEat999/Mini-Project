
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.io import loadmat

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "Raw_Data" / "MDS1" / "S101_ex1.mat"
RESULTS_DIR = ROOT / "Results"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

CHANNELS = 12


def calculate_metrics(signal):

    signal = np.asarray(signal, dtype=np.float64) * 1e6

    finite_mask = np.isfinite(signal)

    invalid_count = int((~finite_mask).sum())

    signal = signal[finite_mask]

    if len(signal) == 0:
        return None

    return {
        "sample_count": len(signal),
        "invalid_count": invalid_count,
        "rms_uV": np.sqrt(np.mean(signal ** 2)),
        "median_abs_uV": np.median(np.abs(signal)),
        "p95_abs_uV": np.percentile(np.abs(signal), 95),
        "p99_abs_uV": np.percentile(np.abs(signal), 99),
        "peak_to_peak_uV": np.ptp(signal)
    }


def main():

    print("Loading EMG and metadata...")

    data = loadmat(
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
    repetitions = np.asarray(
        data["reobjectrepetition"]
    ).ravel()

    # Remove samples in the recommended excluded
    # object-repetition periods for this analysis.
    valid_rep = ~np.isin(repetitions, [-3, -2])

    active_mask = (
        (labels >= 1) &
        (labels <= 10) &
        valid_rep
    )

    rest_mask = (
        (labels == 0) &
        valid_rep
    )

    print("\nACTIVE samples:", f"{active_mask.sum():,}")
    print("REST samples:", f"{rest_mask.sum():,}")

    results = []

    for ch in range(CHANNELS):

        active = calculate_metrics(
            emg[active_mask, ch]
        )

        rest = calculate_metrics(
            emg[rest_mask, ch]
        )

        if active is None or rest is None:
            continue

        ratio = active["rms_uV"] / (
            rest["rms_uV"] + 1e-12
        )

        result = {
            "channel": ch + 1,
            "active_rms_uV": active["rms_uV"],
            "rest_rms_uV": rest["rms_uV"],
            "active_to_rest_ratio": ratio,
            "active_to_rest_db": 20 * np.log10(ratio),
            "active_p99_uV": active["p99_abs_uV"],
            "rest_p99_uV": rest["p99_abs_uV"],
            "active_samples": active["sample_count"],
            "rest_samples": rest["sample_count"],
            "active_invalid": active["invalid_count"],
            "rest_invalid": rest["invalid_count"]
        }

        results.append(result)

    df = pd.DataFrame(results)

    output = RESULTS_DIR / "active_rest_comparison_s101.csv"

    df.to_csv(output, index=False)

    print("\n" + "=" * 75)
    print("ACTIVE VS REST CHANNEL ANALYSIS")
    print("=" * 75)

    print(df.round(4).to_string(index=False))

    # Plot comparison
    x = np.arange(CHANNELS)
    width = 0.36

    fig, ax = plt.subplots(figsize=(12, 6))

    ax.bar(
        x - width / 2,
        df["active_rms_uV"],
        width,
        label="Active grasp"
    )

    ax.bar(
        x + width / 2,
        df["rest_rms_uV"],
        width,
        label="Rest"
    )

    ax.set_xlabel("EMG Channel")
    ax.set_ylabel("RMS Amplitude (µV)")
    ax.set_title("Active Grasp vs Rest: EMG Channel Activity")

    ax.set_xticks(x)
    ax.set_xticklabels(
        [f"CH{i}" for i in range(1, CHANNELS + 1)]
    )

    ax.legend()
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()

    plt.savefig(
        RESULTS_DIR / "active_vs_rest_rms_s101.png",
        dpi=150
    )

    plt.close()

    print("\nSaved:", output)
    print("Saved:", RESULTS_DIR / "active_vs_rest_rms_s101.png")


if __name__ == "__main__":
    main()

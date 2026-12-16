
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import loadmat

# Project paths
ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "Raw_Data" / "MDS1" / "S101_ex1.mat"
RESULTS_DIR = ROOT / "Results"

SAMPLE_RATE = 1926

RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def analyse_labels(values, variable_name):

    values = np.asarray(values).ravel()

    unique, counts = np.unique(
        values,
        return_counts=True
    )

    total = len(values)

    records = []

    print(f"\n{variable_name.upper()} DISTRIBUTION")
    print("-" * 70)

    for label, count in zip(unique, counts):

        duration = count / SAMPLE_RATE
        percentage = count / total * 100

        print(
            f"Label: {label:3d} | "
            f"Samples: {count:10,d} | "
            f"Duration: {duration:9.2f} sec | "
            f"Percentage: {percentage:6.2f}%"
        )

        records.append({
            "variable": variable_name,
            "label": int(label),
            "samples": int(count),
            "duration_seconds": duration,
            "percentage": percentage
        })

    return records


def main():

    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    print("Loading gesture labels...")

    data = loadmat(
        str(DATA_FILE),
        variable_names=["grasp", "regrasp"],
        squeeze_me=True
    )

    original = np.asarray(data["grasp"]).ravel()
    realigned = np.asarray(data["regrasp"]).ravel()

    if len(original) != len(realigned):
        raise ValueError("Gesture label lengths do not match.")

    print("\nTotal samples:", f"{len(original):,}")
    print("Sampling frequency:", SAMPLE_RATE, "Hz")

    records = []

    records += analyse_labels(
        original,
        "grasp"
    )

    records += analyse_labels(
        realigned,
        "regrasp"
    )

    report = pd.DataFrame(records)

    output_file = RESULTS_DIR / "label_distribution.csv"

    report.to_csv(output_file, index=False)

    print("\nOriginal vs realigned labels")
    print(
        "Different label samples:",
        f"{np.count_nonzero(original != realigned):,}"
    )

    print("\nReport saved to:", output_file)


if __name__ == "__main__":
    main()

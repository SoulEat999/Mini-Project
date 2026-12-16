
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


def get_distribution(values, name):

    values = np.asarray(values).ravel()

    unique, counts = np.unique(
        values,
        return_counts=True
    )

    total = len(values)

    records = []

    print(f"\n{name}")
    print("-" * 65)

    for label, count in zip(unique, counts):

        percentage = count / total * 100

        duration = count / SAMPLE_RATE

        print(
            f"Label: {label:3d} | "
            f"Samples: {count:10,d} | "
            f"Duration: {duration:9.2f} sec | "
            f"Percentage: {percentage:6.2f}%"
        )

        records.append({
            "analysis": name,
            "label": int(label),
            "samples": int(count),
            "duration_seconds": duration,
            "percentage": percentage
        })

    return records


def main():

    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    print("=" * 70)
    print("VALID DATA ANALYSIS")
    print("=" * 70)

    variables = [
        "grasp",
        "regrasp",
        "reobjectrepetition"
    ]

    print("\nLoading required variables...")

    data = loadmat(
        str(DATA_FILE),
        variable_names=variables,
        squeeze_me=True
    )

    grasp = np.asarray(data["grasp"]).ravel()
    regrasp = np.asarray(data["regrasp"]).ravel()

    reobject_rep = np.asarray(
        data["reobjectrepetition"]
    ).ravel()

    # Check data consistency
    if not (
        len(grasp) == len(regrasp) == len(reobject_rep)
    ):
        raise ValueError("Variable lengths do not match.")

    total = len(regrasp)

    # Flag repetition codes recommended for exclusion
    exclude_mask = np.isin(
        reobject_rep,
        [-3, -2]
    )

    valid_mask = ~exclude_mask

    excluded_count = int(exclude_mask.sum())
    valid_count = int(valid_mask.sum())

    print("\n" + "=" * 70)
    print("SAMPLE SUMMARY")
    print("=" * 70)

    print(f"Total samples       : {total:,}")
    print(f"Flagged samples     : {excluded_count:,}")
    print(f"Retained samples    : {valid_count:,}")

    print(
        f"Flagged percentage  : "
        f"{excluded_count / total * 100:.2f}%"
    )

    print(
        f"Retained percentage : "
        f"{valid_count / total * 100:.2f}%"
    )

    # Label distribution before filtering
    before_records = get_distribution(
        regrasp,
        "BEFORE EXCLUSION"
    )

    # Label distribution after candidate filtering
    after_records = get_distribution(
        regrasp[valid_mask],
        "AFTER RECOMMENDED EXCLUSION"
    )

    combined = pd.DataFrame(
        before_records + after_records
    )

    combined.to_csv(
        RESULTS_DIR / "valid_data_label_distribution.csv",
        index=False
    )

    # Gesture labels inside the excluded portions
    excluded_labels = regrasp[exclude_mask]

    excluded_records = get_distribution(
        excluded_labels,
        "LABELS INSIDE EXCLUDED REPETITION PORTIONS"
    )

    pd.DataFrame(excluded_records).to_csv(
        RESULTS_DIR / "excluded_label_counts.csv",
        index=False
    )

    # Compare original and realigned labels
    changed = grasp != regrasp

    changed_count = int(changed.sum())

    alignment_summary = pd.DataFrame([
        {
            "metric": "Total samples",
            "value": total
        },
        {
            "metric": "Identical original and realigned labels",
            "value": int(total - changed_count)
        },
        {
            "metric": "Different original and realigned labels",
            "value": changed_count
        },
        {
            "metric": "Label difference percentage",
            "value": changed_count / total * 100
        }
    ])

    alignment_summary.to_csv(
        RESULTS_DIR / "label_alignment_summary.csv",
        index=False
    )

    print("\n" + "=" * 70)
    print("LABEL ALIGNMENT")
    print("=" * 70)

    print("Different label samples:", f"{changed_count:,}")
    print(
        "Difference percentage:",
        f"{changed_count / total * 100:.2f}%"
    )

    print("\n" + "=" * 70)
    print("ANALYSIS COMPLETE")
    print("=" * 70)

    print("\nReports saved in:", RESULTS_DIR)

    print(
        "\nIMPORTANT: No EMG signals or original data "
        "have been deleted or modified."
    )

    print(
        "The exclusion mask is an analytical recommendation "
        "to be reviewed before model preparation."
    )


if __name__ == "__main__":
    main()

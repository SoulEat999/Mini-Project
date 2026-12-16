
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import loadmat

# Project paths
ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = ROOT / "Raw_Data" / "MDS1" / "S101_ex1.mat"
RESULTS_DIR = ROOT / "Results"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)

VARIABLES = [
    "objectrepetition",
    "reobjectrepetition",
    "grasprepetition",
    "regrasprepetition"
]


def inspect_repetition(values, name):

    values = np.asarray(values).ravel()

    unique, counts = np.unique(
        values,
        return_counts=True
    )

    total = len(values)

    records = []

    print("\n" + "=" * 70)
    print(name.upper())
    print("=" * 70)

    for value, count in zip(unique, counts):

        percentage = count / total * 100

        print(
            f"Value: {value:4d} | "
            f"Samples: {count:10,d} | "
            f"Percentage: {percentage:6.2f}%"
        )

        records.append({
            "variable": name,
            "value": int(value),
            "samples": int(count),
            "percentage": percentage
        })

    return records


def main():

    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    print("Loading repetition information...")

    data = loadmat(
        str(DATA_FILE),
        variable_names=VARIABLES,
        squeeze_me=True
    )

    all_records = []

    for name in VARIABLES:

        if name not in data:
            print(f"WARNING: {name} not found.")
            continue

        values = np.asarray(data[name]).ravel()

        all_records.extend(
            inspect_repetition(values, name)
        )

    # Specifically examine recommended exclusion codes
    reobject = np.asarray(
        data["reobjectrepetition"]
    ).ravel()

    flagged = np.isin(reobject, [-3, -2])

    print("\n" + "=" * 70)
    print("RECOMMENDED EXCLUSION CHECK")
    print("=" * 70)

    print("Total samples:", f"{len(reobject):,}")
    print("Flagged samples:", f"{flagged.sum():,}")
    print(
        "Flagged percentage:",
        f"{flagged.mean() * 100:.2f}%"
    )

    report = pd.DataFrame(all_records)

    output_file = RESULTS_DIR / "repetition_distribution.csv"

    report.to_csv(output_file, index=False)

    print("\nReport saved to:", output_file)


if __name__ == "__main__":
    main()

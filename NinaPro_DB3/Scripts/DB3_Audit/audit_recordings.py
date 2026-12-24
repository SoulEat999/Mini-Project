
import os
import numpy as np
import pandas as pd
from scipy.io import loadmat

# Project paths
PROJECT_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../")
)

DATASET_PATH = os.path.join(PROJECT_PATH, "extracted")
OUTPUT_PATH = os.path.join(
    PROJECT_PATH, "audit", "tables"
)

os.makedirs(OUTPUT_PATH, exist_ok=True)

records = []

print("\nNINAPRO DB3 RECORDING AUDIT")
print("=" * 50)

# Inspect all 11 subjects and 3 exercises
for subject_number in range(1, 12):

    subject = f"s{subject_number}"
    subject_folder = os.path.join(
        DATASET_PATH, subject
    )

    for exercise in range(1, 4):

        recording_path = None

        if os.path.exists(subject_folder):

            for root, dirs, files in os.walk(subject_folder):

                dirs[:] = [
                    d for d in dirs
                    if d != "__MACOSX"
                ]

                for file in files:

                    if file.startswith("._"):
                        continue

                    if (
                        file.endswith(".mat")
                        and f"_E{exercise}_" in file
                    ):
                        recording_path = os.path.join(
                            root, file
                        )
                        break

                if recording_path:
                    break

        row = {
            "subject": subject,
            "exercise": exercise,
            "file": recording_path,
            "status": "NOT FOUND"
        }

        if recording_path:

            try:
                data = loadmat(recording_path)

                emg = data["emg"]
                labels = data["restimulus"].flatten()
                repetitions = data["rerepetition"].flatten()

                row.update({
                    "status": "SUCCESS",
                    "samples": len(emg),
                    "channels": emg.shape[1],
                    "duration_seconds": len(emg) / 2000,
                    "label_samples": len(labels),
                    "repetition_samples": len(repetitions),
                    "missing_values": int(np.isnan(emg).sum()),
                    "infinite_values": int(np.isinf(emg).sum()),
                    "unique_labels": len(np.unique(labels)),
                    "unique_repetitions": len(
                        np.unique(repetitions)
                    )
                })

                if not (
                    len(emg) == len(labels)
                    == len(repetitions)
                ):
                    row["status"] = "ALIGNMENT ERROR"

                print(
                    f"{subject} E{exercise}: "
                    f"{row['status']} | "
                    f"{len(emg):,} samples"
                )

            except Exception as error:

                row["status"] = "ERROR"
                row["error"] = str(error)

                print(
                    f"{subject} E{exercise}: ERROR - {error}"
                )

        else:

            print(f"{subject} E{exercise}: NOT FOUND")

        records.append(row)


# Save inventory as CSV
df = pd.DataFrame(records)

output_file = os.path.join(
    OUTPUT_PATH, "recording_inventory.csv"
)

df.to_csv(output_file, index=False)

print("\nAUDIT SUMMARY")
print("=" * 50)

print("Total recordings:", len(df))
print(
    "Successfully loaded:",
    (df["status"] == "SUCCESS").sum()
)
print(
    "Failed recordings:",
    (df["status"] != "SUCCESS").sum()
)

print("\nInventory saved to:", output_file)

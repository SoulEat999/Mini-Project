
import os
import numpy as np
import pandas as pd
from scipy.io import loadmat

PROJECT_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../")
)

DATASET_PATH = os.path.join(PROJECT_PATH, "extracted")
OUTPUT_PATH = os.path.join(PROJECT_PATH, "audit", "tables")

os.makedirs(OUTPUT_PATH, exist_ok=True)

results = []

print("\nEXERCISE 3 GESTURE-REPETITION AUDIT")
print("=" * 55)

for subject_number in range(1, 12):

    subject = f"s{subject_number}"
    subject_folder = os.path.join(DATASET_PATH, subject)

    recording_path = None

    for root, dirs, files in os.walk(subject_folder):

        dirs[:] = [d for d in dirs if d != "__MACOSX"]

        for file in files:
            if file.startswith("._"):
                continue

            if file.endswith(".mat") and "_E3_" in file:
                recording_path = os.path.join(root, file)
                break

        if recording_path:
            break

    if recording_path is None:
        continue

    data = loadmat(recording_path)

    labels = data["restimulus"].flatten()
    repetitions = data["rerepetition"].flatten()

    for gesture in range(41, 50):

        gesture_mask = labels == gesture

        gesture_samples = int(np.sum(gesture_mask))

        gesture_repetitions = np.unique(
            repetitions[gesture_mask]
        )

        # Exclude repetition 0 from the repetition count.
        valid_repetitions = gesture_repetitions[
            gesture_repetitions > 0
        ]

        results.append({
            "subject": subject,
            "gesture": gesture,
            "samples": gesture_samples,
            "duration_seconds": gesture_samples / 2000,
            "repetitions_present": ",".join(
                map(str, valid_repetitions.tolist())
            ),
            "number_of_repetitions": len(valid_repetitions),
            "gesture_present": gesture_samples > 0
        })

        print(
            f"{subject.upper()} | Gesture {gesture} | "
            f"Samples: {gesture_samples} | "
            f"Repetitions: {valid_repetitions.tolist()}"
        )

df = pd.DataFrame(results)

output_file = os.path.join(
    OUTPUT_PATH,
    "e3_gesture_repetition_coverage.csv"
)

df.to_csv(output_file, index=False)

print("\nSUMMARY")
print("=" * 55)

print("Total subject-gesture combinations:", len(df))
print("Missing gesture combinations:", (~df["gesture_present"]).sum())

print("\nRepetition coverage saved to:")
print(output_file)

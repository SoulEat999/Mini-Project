
import os
import numpy as np
from scipy.io import loadmat

PROJECT_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../")
)

DATASET_PATH = os.path.join(PROJECT_PATH, "extracted")

print("\nEXERCISE 3 PARTICIPANT COMPARISON")
print("=" * 55)

for subject_number in range(1, 12):

    subject = f"s{subject_number}"

    subject_folder = os.path.join(
        DATASET_PATH, subject
    )

    recording_path = None

    for root, dirs, files in os.walk(subject_folder):

        dirs[:] = [
            d for d in dirs if d != "__MACOSX"
        ]

        for file in files:

            if file.startswith("._"):
                continue

            if file.endswith(".mat") and "_E3_" in file:
                recording_path = os.path.join(root, file)
                break

        if recording_path:
            break

    if recording_path is None:
        print(f"{subject}: Recording not found")
        continue

    data = loadmat(recording_path)

    labels = data["restimulus"].flatten()
    repetitions = data["rerepetition"].flatten()

    unique_labels, counts = np.unique(
        labels, return_counts=True
    )

    print(f"\n{subject.upper()}")
    print("Total samples:", len(labels))
    print("Duration:", round(len(labels) / 2000, 2), "seconds")
    print("Labels:", dict(zip(unique_labels.tolist(), counts.tolist())))
    print("Repetitions:", np.unique(repetitions))

print("\nComparison completed!")

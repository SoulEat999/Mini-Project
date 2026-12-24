
import os
import numpy as np
from scipy.io import loadmat

DATASET_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../extracted")
)

recording_path = os.path.join(
    DATASET_PATH, "s10", "DB3_s10", "S10_E3_A1.mat"
)

data = loadmat(recording_path)

emg = data["emg"]
labels = data["restimulus"].flatten()
repetitions = data["rerepetition"].flatten()

print("\nS10 EXERCISE 3 INVESTIGATION")
print("=" * 45)

print("EMG shape:", emg.shape)
print("Duration (seconds):", len(emg) / 2000)
print("Number of channels:", emg.shape[1])

print("\nLabel distribution:")

unique, counts = np.unique(labels, return_counts=True)

for label, count in zip(unique, counts):
    print(f"Label {label}: {count} samples")

print("\nRepetition distribution:")

unique, counts = np.unique(
    repetitions, return_counts=True
)

for repetition, count in zip(unique, counts):
    print(f"Repetition {repetition}: {count} samples")

print("\nArray alignment:")
print("EMG:", len(emg))
print("Labels:", len(labels))
print("Repetitions:", len(repetitions))

print("\nMissing values:", np.isnan(emg).sum())
print("Infinite values:", np.isinf(emg).sum())

print("\nInvestigation completed!")


from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "audit"
    / "tables"
    / "active_rest_amplitude.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "audit"
    / "tables"
    / "selected_subject_channel_amplitude.csv"
)

df = pd.read_csv(INPUT_FILE)

selected_subjects = ["S3", "S6", "S7"]

selected = df[df["subject"].isin(selected_subjects)].copy()

selected = selected.sort_values(
    ["subject", "exercise", "channel"]
)

selected["active_rest_ratio"] = (
    selected["active_rms"] / selected["rest_rms"]
)

selected.to_csv(OUTPUT_FILE, index=False)

for subject in selected_subjects:
    print(f"\n{'=' * 55}")
    print(f"SUBJECT: {subject}")
    print("=" * 55)

    subject_data = selected[
        selected["subject"] == subject
    ]

    for exercise in ["E1", "E2", "E3"]:
        exercise_data = subject_data[
            subject_data["exercise"] == exercise
        ]

        print(f"\n{exercise}")
        print(
            exercise_data[
                [
                    "channel",
                    "rest_rms",
                    "active_rms",
                    "active_rest_ratio"
                ]
            ].to_string(index=False)
        )

print("\nSaved detailed results to:")
print(OUTPUT_FILE)

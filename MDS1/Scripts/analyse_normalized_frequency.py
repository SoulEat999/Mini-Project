
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]

RESULTS = ROOT / "Results"

INPUT = RESULTS / "gesture_band_power_s101.csv"

OUTPUT = RESULTS / "normalized_gesture_frequency_s101.png"

data = pd.read_csv(INPUT)

bands = data["frequency_band"].unique()

fig, axes = plt.subplots(
    2, 3,
    figsize=(19, 11)
)

fig.suptitle(
    "S101 - Channel-Normalised Frequency Patterns",
    fontsize=16
)

for ax, band in zip(axes.flat, bands):

    subset = data[
        (data["frequency_band"] == band) &
        (data["gesture"].between(1, 10))
    ]

    matrix = subset.pivot(
        index="gesture",
        columns="channel",
        values="power_uV2"
    ).sort_index()

    # Log2 ratio relative to each channel's
    # median power across the ten grasp classes.
    channel_median = matrix.median(axis=0)

    normalized = np.log2(
        matrix / channel_median
    )

    image = ax.imshow(
        normalized.values,
        aspect="auto",
        cmap="coolwarm",
        vmin=-2,
        vmax=2
    )

    ax.set_title(band)
    ax.set_xlabel("EMG Channel")
    ax.set_ylabel("Grasp")

    ax.set_xticks(range(12))
    ax.set_xticklabels(
        [f"CH{i}" for i in range(1, 13)]
    )

    ax.set_yticks(range(10))
    ax.set_yticklabels(
        [f"Grasp {i}" for i in range(1, 11)]
    )

    fig.colorbar(
        image,
        ax=ax,
        label="Log2 power / channel median"
    )

plt.tight_layout()

plt.savefig(
    OUTPUT,
    dpi=160
)

plt.close()

print("Normalised frequency analysis complete.")
print("Saved:", OUTPUT)

print("\nInterpretation:")
print("  0  = Channel's median power across grasps")
print(" +1  = Twice the median power")
print(" -1  = Half the median power")
print(" +2  = Four times the median power")

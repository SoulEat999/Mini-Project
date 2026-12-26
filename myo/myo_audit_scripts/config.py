
"""
Shared configuration for the Myo raw-data audit.
"""

import os
import re
from pathlib import Path

# --------------------------------------------------
# Dataset and output folders
# --------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent

DATA_DIR = Path(
    os.environ.get(
        "MYO_DATA_DIR",
        str(SCRIPT_DIR.parent / "Myo")
    )
)

OUT_DIR = Path(
    os.environ.get(
        "MYO_OUT_DIR",
        str(SCRIPT_DIR.parent / "Myo_EMG_Data_Audit")
    )
)

FIG_DIR = OUT_DIR / "figures"

# --------------------------------------------------
# Dataset configuration
# --------------------------------------------------

FS = float(os.environ.get("MYO_FS", "200"))

CHANNELS = [
    "Canal_1", "Canal_2", "Canal_3", "Canal_4",
    "Canal_5", "Canal_6", "Canal_7", "Canal_8"
]

LABEL_COL = "Clase"

PARTICIPANTS = [
    "p1", "p2", "p3", "p4", "p5",
    "p6", "p7", "p9", "p10"
]

CLASSES = [0, 1, 2, 3, 4, 5]

# Provisional assumption: confirm from dataset documentation.
REST_CLASS = 5

# Quantisation and clipping assumptions.
QUANT_SCALE = 128.0
CLIP_LOW = -1.0
CLIP_HIGH = 127.0 / 128.0

CLIP_REVIEW_PERCENT = 0.5


def ensure_dirs():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)


def participant_sort_key(path_or_name):
    name = Path(path_or_name).stem.lower()
    match = re.fullmatch(r"p(\d+)", name)

    if match:
        return int(match.group(1))

    return 999


def list_csv_files():
    if not DATA_DIR.exists():
        raise FileNotFoundError(
            f"Dataset folder not found: {DATA_DIR}"
        )

    return sorted(
        DATA_DIR.glob("p*.csv"),
        key=participant_sort_key
    )

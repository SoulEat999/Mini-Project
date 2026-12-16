
from pathlib import Path
import shutil

# Main project directory
ROOT = Path(r"D:\Mini Project")

# Define project folders
folders = [
    ROOT / "Raw_Data" / "MDS1",
    ROOT / "Scripts",
    ROOT / "Processed_Data",
    ROOT / "Results"
]

print("=" * 60)
print("CREATING MINI PROJECT DIRECTORY STRUCTURE")
print("=" * 60)

# Create folders
for folder in folders:
    folder.mkdir(parents=True, exist_ok=True)
    print(f"[CREATED/EXISTS] {folder.relative_to(ROOT)}")

# Organise existing MATLAB participant files
raw_folder = ROOT / "Raw_Data" / "MDS1"

print("\nORGANISING PARTICIPANT DATA")

for participant in range(101, 116):

    filename = f"S{participant}_ex1.mat"
    source = ROOT / filename
    destination = raw_folder / filename

    if source.exists():
        if destination.exists():
            print(f"[SKIPPED] {filename} already exists in MDS1")
        else:
            shutil.move(str(source), str(destination))
            print(f"[MOVED] {filename}")

# Move dataset manifest if it is already in the project root
manifest = ROOT / "DatasetContentCRC.sfv"
manifest_destination = ROOT / "Raw_Data" / "DatasetContentCRC.sfv"

if manifest.exists():
    if not manifest_destination.exists():
        shutil.move(str(manifest), str(manifest_destination))
        print("[MOVED] DatasetContentCRC.sfv")
    else:
        print("[SKIPPED] Dataset manifest already exists")
else:
    print("[NOT FOUND] DatasetContentCRC.sfv")
    print("Place your downloaded manifest in Raw_Data manually.")

# Organise existing analysis scripts
script_names = [
    "inspect_mat.py",
    "inspect_labels.py",
    "inspect_repetitions.py",
    "analyse_valid_data.py"
]

scripts_folder = ROOT / "Scripts"

print("\nORGANISING PYTHON SCRIPTS")

for filename in script_names:

    source = ROOT / filename
    destination = scripts_folder / filename

    if source.exists():
        if destination.exists():
            print(f"[SKIPPED] {filename} already exists in Scripts")
        else:
            shutil.move(str(source), str(destination))
            print(f"[MOVED] {filename}")

print("\n" + "=" * 60)
print("PROJECT STRUCTURE READY")
print("=" * 60)

print(f"\nProject location: {ROOT}")

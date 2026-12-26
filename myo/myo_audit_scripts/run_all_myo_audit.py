"""Run the Myo raw-data audit and retain only the agreed final outputs.

Run from the myo_audit_scripts folder:
    python run_all_myo_audit.py

The runner executes scripts 01-06, verifies the reports, then removes
only unneeded intermediate CSV outputs. It does not create an Excel
workbook or source-code ZIP, and never modifies the original Myo CSVs.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS = [
    "01_integrity_and_format_audit.py",
    "02_spectral_and_signal_quality.py",
    "03_synergy_and_feasibility.py",
    "04_stats_and_diagnostics.py",
    "05_generate_figures.py",
    "06_build_report.py",
]

REQUIRED_FILES = [
    "p1.csv", "p2.csv", "p3.csv", "p4.csv", "p5.csv",
    "p6.csv", "p7.csv", "p9.csv", "p10.csv",
]

# The six concise CSV evidence files agreed for the final output folder.
KEEP_CSV_FILES = {
    "participant_summary.csv",
    "channel_decisions.csv",
    "class_block_audit.csv",
    "raw_spectral_channel_summary.csv",
    "active_rest_contrast.csv",
    "raw_class_descriptives.csv",
}

EXPECTED_FINAL_FILES = {
    "Myo_EMG_Raw_Data_Audit_Report.pdf",
    "Myo_EMG_Raw_Data_Audit_Report.md",
    "audit_summary.json",
    *KEEP_CSV_FILES,
}


def find_data_folder(script_dir):
    candidates = [
        script_dir.parent / "Myo",
        Path.cwd().parent / "Myo",
        Path.cwd(),
        script_dir,
        script_dir.parent,
    ]
    seen = set()
    for folder in candidates:
        folder = folder.resolve()
        if folder in seen:
            continue
        seen.add(folder)
        if all((folder / name).is_file() for name in REQUIRED_FILES):
            return folder

    raise FileNotFoundError(
        "Could not find all nine participant CSV files. Expected them in "
        f"'{script_dir.parent / 'Myo'}'."
    )


def main():
    script_dir = Path(__file__).resolve().parent
    data_dir = find_data_folder(script_dir)
    out_dir = script_dir.parent / "Myo_EMG_Data_Audit"

    print("=" * 72)
    print("MYO 8-CHANNEL EMG DATA AUDIT")
    print("=" * 72)
    print(f"Dataset : {data_dir}")
    print(f"Output  : {out_dir}")
    print("Files   : 9 participant recordings")
    print("Mode    : Raw descriptive audit only")
    print("=" * 72, flush=True)

    # Recreate generated output folder only. The source Myo folder is separate.
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["MYO_DATA_DIR"] = str(data_dir)
    env["MYO_OUT_DIR"] = str(out_dir)
    env["MYO_FS"] = "200"

    for filename in SCRIPTS:
        script_path = script_dir / filename
        if not script_path.is_file():
            raise FileNotFoundError(f"Required script missing: {script_path}")

        print(f"\n{'=' * 72}\nRUNNING: {filename}\n{'=' * 72}", flush=True)
        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(script_dir),
            env=env,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"Pipeline failed at {filename} (exit code {result.returncode})."
            )

    # Verify reports and summary before removing any intermediate files.
    required_non_csv = [
        "Myo_EMG_Raw_Data_Audit_Report.pdf",
        "Myo_EMG_Raw_Data_Audit_Report.md",
        "audit_summary.json",
    ]
    for filename in required_non_csv:
        path = out_dir / filename
        if not path.is_file() or path.stat().st_size == 0:
            raise RuntimeError(f"Required output missing or empty: {path}")

    pdf_path = out_dir / "Myo_EMG_Raw_Data_Audit_Report.pdf"
    if pdf_path.stat().st_size < 1000:
        raise RuntimeError(f"PDF report appears invalid or too small: {pdf_path}")

    missing_csv = sorted(name for name in KEEP_CSV_FILES if not (out_dir / name).is_file())
    if missing_csv:
        raise RuntimeError(
            "Cannot tidy output folder because expected evidence CSVs are missing: "
            + ", ".join(missing_csv)
        )

    # Remove only intermediate CSVs not on the agreed keep-list.
    removed = []
    for csv_path in out_dir.glob("*.csv"):
        if csv_path.name not in KEEP_CSV_FILES:
            csv_path.unlink()
            removed.append(csv_path.name)

    # Remove an old workbook if one remains from an earlier runner version.
    # This is a generated output, not source data.
    old_workbook = out_dir / "Supporting_Audit_Tables.xlsx"
    if old_workbook.exists():
        old_workbook.unlink()

    # Remove any old source archive if one remains from an earlier version.
    old_archive = out_dir / "Myo_Audit_Source_Code.zip"
    if old_archive.exists():
        old_archive.unlink()

    remaining = {p.name for p in out_dir.iterdir() if p.is_file()}
    missing_final = sorted(EXPECTED_FINAL_FILES - remaining)
    if missing_final:
        raise RuntimeError(
            "Final output verification failed; missing: " + ", ".join(missing_final)
        )

    print("\n" + "=" * 72)
    print("PIPELINE COMPLETE")
    print("=" * 72)
    print("Final output folder:", out_dir)
    print("\nRetained files:")
    for filename in sorted(EXPECTED_FINAL_FILES):
        print(" -", filename)
    print(" - figures/")
    print(f"\nRemoved {len(removed)} intermediate CSV file(s).")
    print("No Excel workbook or source-code ZIP was created.")
    print("Original participant CSV files were not modified.")


if __name__ == "__main__":
    main()

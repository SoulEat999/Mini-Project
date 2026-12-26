
# Myo-Amputee Raw sEMG Data Audit

## Purpose

This pipeline performs a descriptive integrity and signal-quality audit
of the supplied Myo-Amputee eight-channel sEMG CSV files.

The audit covers:

- CSV structure and format
- Missing and non-finite values
- Quantisation and clipping
- Duplicate rows and exact copied segments
- Class-block structure
- Raw channel-level statistics
- Raw Welch spectral analysis
- Raw active/rest amplitude contrast
- Participant and cohort descriptive summaries
- Figures, PDF report and Excel evidence workbook

## Scope restrictions

The pipeline does not:

- Filter or notch-filter signals
- Clean or interpolate signal values
- Delete or trim samples
- Resample recordings
- Perform PCA or NMF
- Perform synergy decomposition
- Train or evaluate classifiers
- Perform predictive modelling

All source CSV files remain unchanged.

## Folder structure

Keep the files arranged like this:

mini project 2/
|
|-- Myo/
|   |-- p1.csv
|   |-- p2.csv
|   |-- p3.csv
|   |-- p4.csv
|   |-- p5.csv
|   |-- p6.csv
|   |-- p7.csv
|   |-- p9.csv
|   |-- p10.csv
|
|-- myo_audit_scripts/
|   |-- config.py
|   |-- 01_integrity_and_format_audit.py
|   |-- 02_spectral_and_signal_quality.py
|   |-- 03_synergy_and_feasibility.py
|   |-- 04_stats_and_diagnostics.py
|   |-- 05_generate_figures.py
|   |-- 06_build_report.py
|   |-- run_all_myo_audit.py
|   |-- README_RUN.md

The output folder is created beside the scripts folder:

mini project 2/Myo_EMG_Data_Audit/

## Requirements

Install the required packages:

```bash
python -m pip install numpy pandas scipy matplotlib openpyxl reportlab
```

## Run the pipeline

Open PowerShell and move to the scripts folder:

```powershell
cd "C:\Users\KIIT\Downloads\mini project 2\myo_audit_scripts"
```

Run:

```powershell
python run_all_myo_audit.py
```

The runner automatically looks for the `Myo` folder beside
`myo_audit_scripts`.

## Main outputs

### Reports

- `Myo_EMG_Raw_Data_Audit_Report.pdf`
- `Myo_EMG_Raw_Data_Audit_Report.md`

### Supporting evidence

- `Supporting_Audit_Tables.xlsx`
- `audit_summary.json`
- `figures/`

### Detailed CSV outputs

- `file_integrity.csv`
- `channel_decisions.csv`
- `class_block_audit.csv`
- `block_tail_duplicate_audit.csv`
- `duplicate_rows_crossfile.csv`
- `raw_spectral_channel_summary.csv`
- `raw_psd_curves.csv`
- `active_rest_contrast.csv`
- `raw_block_variability.csv`
- `raw_channel_correlations.csv`
- `raw_class_descriptives.csv`
- `raw_participant_channel_descriptives.csv`
- `raw_channel_energy_contribution.csv`
- `participant_summary.csv`
- `channel_cohort_summary.csv`
- `class_cohort_summary.csv`
- `spectral_cohort_summary.csv`
- `participant_block_summary.csv`

### Reproducibility

- `Myo_Audit_Source_Code.zip`

## Important assumptions

- Sampling frequency is set to 200 Hz.
- Class 5 is provisionally treated as the rest class for active/rest
  comparisons.
- The channel clipping review threshold is 0.5%.
- The numeric class-to-gesture mapping remains to be confirmed.
- Duplicate observations are reported, not automatically treated as
  recording errors.
- The audit describes the CSV files supplied for analysis; it does not
  independently validate the acquisition protocol.

## Interpretation

A KEEP label means the channel did not reach the configured clipping
review threshold. It does not establish clinical or physiological
validity.

A REVIEW label indicates that the clipping threshold was reached or
exceeded. It is not an automatic exclusion decision.

Duplicate rows and repeated signal segments should be investigated
against the dataset's provenance before downstream analysis.

## Reproducibility note

The pipeline reads the original CSVs and writes derived audit outputs
to a separate output folder. It does not overwrite the original data.

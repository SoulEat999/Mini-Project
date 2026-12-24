# NinaPro DB3 Dataset Audit

## Overview
This folder contains the dataset audit and exploratory analysis
performed on the NinaPro DB3 dataset for the minor project.

## Dataset Summary
- Dataset: NinaPro DB3
- Participants: 11
- Exercises: 3
- Primary recordings: 33
- EMG channels per recording: 12
- Sampling frequency: 2000 Hz

## Folder Structure
- `tables/` - CSV files containing audit results and analysis summaries.
- `figures/` - Visualizations generated during the audit.
- `audit_observations.md` - Consolidated findings and limitations.

## Scripts
The corresponding Python scripts are maintained separately in:
`NinaPro_DB3/Scripts/DB3_Audit/`

## Analysis Covered
- Recording inventory and label coverage
- EMG channel quality
- Amplitude distribution
- Active versus resting signal comparison
- Outlier investigation
- Repetition-level and gesture-wise amplitude analysis
- Initial feature extraction observations

## Important Notes
- Raw dataset files are not included in this repository.
- No participants or channels are automatically excluded based solely on this audit.
- Preprocessing and evaluation decisions remain subject to further team analysis.

## Dataset Reference
Official NinaPro DB3 documentation:
https://ninapro.hevs.ch/instructions/DB3.html

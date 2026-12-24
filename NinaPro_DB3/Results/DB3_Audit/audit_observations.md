
# NinaPro DB3 Dataset Audit Observations

## 1. Dataset Recording Inventory

- Dataset: NinaPro DB3.
- Participants: 11.
- Exercises: 3.
- Total primary recordings: 33.
- EMG channels per recording: 12.
- All 33 recordings were successfully loaded.
- No missing or infinite EMG values were detected in the verified inventory.

## 2. S10 - Exercise 3

- EMG samples: 194,317.
- EMG channels: 12.
- Duration: approximately 97.16 seconds.
- Missing values: 0.
- Infinite values: 0.
- EMG, label and repetition arrays are aligned.

### Label observations

- Rest (0): 67,595 samples.
- Gesture 41: 66,131 samples.
- Gesture 42: 60,591 samples.
- Other expected Exercise 3 labels were not observed.

### Repetition observations

- Repetition IDs 1–6 are present.
- Repetition ID 0 occurs for 26 samples.

### Interpretation

S10 Exercise 3 is substantially shorter than the corresponding recordings from other participants. Its gesture coverage is reduced.

The recording is readable and is retained pending further investigation. The reason for the reduced coverage has not been established.

## 3. Exercise 3 Gesture-Repetition Coverage

- Audited 99 subject-gesture combinations across 11 participants and 9 gestures.
- Seven combinations were missing, all belonging to S10.
- S10 contained only gestures 41 and 42; gestures 43–49 were absent.
- S3 Gesture 49 contained 3,976 samples and appeared only in repetitions 1–3.
- All other observed subject-gesture combinations contained repetition IDs 1–6.

Neither S10 nor S3 is automatically excluded based on these observations.

## 4. EMG Channel Quality

- All 33 recordings were processed.
- Total channel records: 396.
- No NaN or Inf values were detected.
- Twelve channel records were identified as constant.
- S6 and S7 have completely zero-valued channels 9 and 10 across Exercises 1, 2 and 3.
- These channels contain 100% zero-valued samples and have zero RMS.

S6 and S7 are retained. The affected channels are flagged for consistent handling during preprocessing.

## 5. Amplitude Distribution Analysis

Whole-recording RMS summaries:

| Exercise | Mean RMS | Median RMS |
|---|---:|---:|
| E1 | 0.000024 | 0.000010 |
| E2 | 0.000021 | 0.000009 |
| E3 | 0.000031 | 0.000008 |

- Amplitude distributions vary across participants and channels.
- S3 shows substantially higher average RMS than most other participants.
- S7 shows particularly low RMS values.
- These summaries include both rest and active samples.

The observed differences do not independently establish signal quality or justify participant exclusion.

## 6. Active and Resting Signal Comparison

Average RMS across participants:

| Exercise | Rest RMS | Active RMS |
|---|---:|---:|
| E1 | 0.000010 | 0.000032 |
| E2 | 0.000008 | 0.000028 |
| E3 | 0.000025 | 0.000034 |

Active RMS was higher than resting RMS on average in all three exercises.

The difference was smaller in Exercise 3. These are aggregate measurements and do not imply that every channel or gesture exhibits the same pattern.

## 7. Amplitude Outlier Investigation

- S3 showed unusually high amplitude values compared with other participants.
- High values in Exercises 1 and 2 were particularly concentrated in channel 7.
- Exercise 3 showed elevated values across several channels.
- S6 and S7 showed much lower overall amplitudes.
- Channels 9 and 10 of S6 and S7 were confirmed as completely zero-valued.

The cause of these amplitude differences has not been established.

## 8. Selected Waveform and Channel Comparisons

Selected one-second rest and gesture segments were compared for S3, S6 and S7 in Exercise 1.

- S3 showed a substantially higher movement-to-rest RMS ratio in several channels.
- S6 and S7 showed smaller differences in the selected segments.
- Channel-level comparisons confirmed the zero-valued channels in S6 and S7.

These are selected segments, not representative measurements of every repetition or gesture.

## 9. Repetition-Level Amplitude Analysis

Exercise 1 was analysed for S3, S6 and S7 across six repetitions.

- All three participants contained repetition IDs 1–6.
- Active RMS was calculated separately for each repetition and channel.
- S3 showed substantially higher average active RMS than S6 and S7.
- The high amplitude pattern in S3 persisted in the repetition-level aggregate, particularly in channel 7.

This analysis aggregates active gestures within each repetition.

## 10. Gesture-Wise Repetition Amplitude Analysis

Exercise 1 was further analysed for S3, S6 and S7.

- Participants analysed: 3.
- Gesture labels analysed: 17.
- Repetitions: 6.
- Channels: 12.
- Total records generated: 3,672.

Average RMS by participant:

| Participant | Average RMS |
|---|---:|
| S3 | 0.000152 |
| S6 | 0.000004 |
| S7 | 0.000002 |

- S3 showed higher RMS values across the analysed gestures.
- S6 showed lower RMS values.
- S7 showed the lowest RMS values.
- Gesture-wise values were relatively similar within S6 and S7 compared with the larger amplitude differences observed in S3.

These results describe amplitude variation, not gesture recognition accuracy.

## 11. Feature Extraction

Exercise 1 feature extraction uses:

- Sampling frequency: 2000 Hz.
- Window size: 400 samples (200 ms).
- Window step: 200 samples (100 ms).
- Overlap: 50%.
- Features: Mean Absolute Value (MAV), Root Mean Square (RMS), and Waveform Length (WL).
- Feature count: 36 per window.

Windows crossing gesture-label or repetition boundaries are discarded.

## 12. Important Limitations and Pending Decisions

- S10 Exercise 3 has incomplete gesture coverage.
- S3 Gesture 49 has reduced repetition coverage.
- S6 and S7 contain zero-valued channels 9 and 10.
- Large inter-participant amplitude differences require careful preprocessing consideration.
- The cause of amplitude variation is not established.
- Channel handling and normalization strategies must be finalized before combined model development.
- Subject-wise and repetition-wise evaluation strategies must be considered to prevent data leakage.

No participants or channels are automatically excluded based solely on the observations in this audit.

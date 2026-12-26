# Myo-Amputee 8-Channel sEMG Dataset
## Raw Data Integrity and Signal Audit

**Report date:** 27 December 2026  
**Status: DRAFT**  
**Dataset version audited:** Mendeley Data Version 2; supplied Myo CSV export only.  
**DOI:** [10.17632/tgtdthtxf5.2](https://data.mendeley.com/datasets/tgtdthtxf5/2)

## 1. Executive summary

The audit covers 9 supplied participant files, p1–p7 and p9–p10, containing 324,000 rows in total. At the assumed 200 Hz sampling rate, this is 27.0000 minutes of aggregate samples across the nine files; this duration includes copied data and must not be interpreted as independent acquisition time.

**Verdict: resolve the duplication before any downstream analysis.** All 54 of 54 class blocks are affected: at least 95% of each final 1,500-row tail matches earlier rows in the same block. In 32 blocks, the tail is one continuous copied segment. There are 82,018 duplicate complete rows within files (about 9,000 per file).

The cause of the duplication is unknown; duplicated rows must not be treated as independent recordings.
The 40-sample tail-matching test was independently rerun on the supplied CSV files; the minimum block-level tail coverage was 95.1333%.

**Class-label caution:** the authoritative mapping from numeric `Clase` values to gestures/rest has not been verified. Raw measurements are therefore reported by numeric class, and gesture-level or active/rest interpretations remain provisional.

## 2. Dataset profile and source

- Source: Mendeley Data, Version 2, published 9 February 2026, CC BY 4.0; DOI 10.17632/tgtdthtxf5.2.
- Scope: Myo data only; eight EMG channels (`Canal_1`–`Canal_8`) and numeric class label `Clase`.
- Supplied files: p1–p7, p9 and p10. p8 is not among the supplied files; no inference is made about why it is absent.
- File version audited: the nine supplied CSV files in the user-provided `Myo` folder. The archive subfolder (raw versus processed) was not independently verified; the folder name within the Mendeley archive is therefore **not verified**.
- Assumed sampling frequency: 200 Hz; no timestamps are present in the CSVs.

## 3. Method

- Clipping: values at or beyond the configured lower rail (−1.0) or upper rail (0.9922) are counted; a channel is marked REVIEW at **≥0.5%** clipped samples. This is a screening threshold, not an automatic exclusion rule.
- Repeated-tail test: for each 6,000-row class block, exact 40-sample windows from the first 4,500 rows (window starts 0–4,460) are stored as byte strings. Each 40-sample window beginning in the final 1,500 rows (starts 4,500–5,960) is checked against that set. A tail row is marked matched if it belongs to at least one matching 40-sample window; overlapping matches are combined, and the percentage of the 1,500 tail rows covered is reported. This is an exact contiguous 40-sample match, not a fuzzy similarity test.
- Duplicate complete rows: exact full rows (eight channel values plus class label) are counted within files and across files. Cross-participant occurrences count later rows matching an already-seen complete row in another participant file.
- Class labels: raw measurements are retained by numeric `Clase` ID. The authoritative mapping of `Clase=0..5` to gestures/rest has not been verified; therefore, active/rest comparisons and any gesture-level interpretation are provisional. No numeric class is treated as a confirmed gesture label in this report.
- Spectrum: Welch PSD on raw values, sampling frequency 200 Hz, `nperseg=min(1024, 4×FS)`, constant detrending, default Hann window and 50% overlap; no filter or notch filter is applied.
- No cleaning, interpolation, resampling, PCA, NMF, decomposition, classifier training or prediction.

## 4. Integrity and duplication

The last 1,500 rows of all 54 class blocks largely or wholly repeat earlier rows of the same block (at least 95% matched per block). In 32 blocks the tail is one continuous copied segment. The first 4,500 rows of p2 Class 0 exactly match rows 30,000–34,499 of p1 Class 5. The remaining 1,500 rows are the block’s tail, which largely or wholly repeats earlier rows, so almost the whole block is not independent p2 data. Each file also has about 9,000 duplicate complete rows (82,018 in total). The cause is unknown, so these rows should not be treated as independent recordings.
Cross-participant duplicate complete-row occurrences: 3,232. These are exact full-row matches (all eight channel values plus the class label) found in a later participant file after the same complete row had already appeared in an earlier file. This count excludes the p2 Class 0 copy because the labels differ. This count alone does not establish whether matches are chance coincidences or copied sequence material. A consecutive-match analysis, separately testing the eight signal channels and class labels against an appropriate chance baseline, has not yet been run; the count is therefore retained as a descriptive exact-match statistic only. File pairs and occurrence counts: p1→p10: 529; p1→p7: 488; p7→p10: 372; p1→p3: 322; p3→p7: 296; p3→p10: 281; p6→p10: 97; p1→p6: 87; p6→p7: 79; p7→p9: 58; p1→p9: 57; p3→p6: 57; p1→p5: 54; p3→p9: 49; p5→p7: 46; p9→p10: 44; p2→p3: 43; p5→p10: 40; p2→p7: 37; p2→p10: 31; p3→p5: 28; p6→p9: 27; p4→p10: 20; p5→p6: 16; p4→p7: 12; p1→p2: 9; p2→p6: 9; p2→p5: 9; p2→p9: 9; p4→p6: 7; p1→p4: 6; p3→p4: 5; p5→p9: 4; p2→p4: 2; p4→p9: 1; p4→p5: 1.
At 200 Hz, the nine files contain about 27.0 minutes of aggregate samples, including copied data. Excluding the 82,018 duplicate complete rows leaves at most about 20.2 minutes of distinct rows.

### Proposed trimmed subset (not yet validated)
A candidate subset would retain rows 0–4,499 from each 6,000-row class block, remove p2 Class 0 because its first 4,500 signal rows exactly match p1 Class 5, and then check the retained block heads for internal repeated sequences. The resulting sample count would be `(54 × 4,500 − 4,500) = 238,500` rows per channel. At the assumed 200 Hz rate, this is **19.875 minutes of retained samples**. This is not 19.875 minutes of proven independent recording: the retained heads have not yet been checked for internal repeated sequences, and the subset has not been built or validated. No downstream quality metrics have been recalculated on it.

### File-level integrity profile

All nine files have the expected eight-channel-plus-label header, no missing or non-finite values, integer class labels, valid 8-bit signal steps, and six ordered 6,000-row class blocks (0–5). The table below retains the per-file row, missing-value, duplicate-row and clipping counts.

| Participant | Rows | Missing values | Duplicate complete rows | Clipping (%) |
| --- | --- | --- | --- | --- |
| p1 | 36000 | 0 | 9198 | 0.0958 |
| p2 | 36000 | 0 | 9201 | 0.0972 |
| p3 | 36000 | 0 | 9087 | 0.0052 |
| p4 | 36000 | 0 | 9001 | 0.1392 |
| p5 | 36000 | 0 | 9003 | 0.0955 |
| p6 | 36000 | 0 | 9020 | 0.0660 |
| p7 | 36000 | 0 | 9218 | 0.0854 |
| p9 | 36000 | 0 | 9005 | 0.0920 |
| p10 | 36000 | 0 | 9285 | 0.0226 |


## 5. Channel screening

The 0.5% clipping threshold is a review flag only. No flatline-based automatic rejection rule is used. The following decisions do not resolve the cohort-wide duplication issue.

| participant | channel | mean | std | rms | clip_count | clip_percent | decision | reason_code |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| p1 | Canal_1 | -0.0082 | 0.1127 | 0.1130 | 7 | 0.0194 | KEEP | PASS |
| p1 | Canal_2 | -0.0076 | 0.1670 | 0.1672 | 65 | 0.1806 | KEEP | PASS |
| p1 | Canal_3 | -0.0091 | 0.1195 | 0.1199 | 20 | 0.0556 | KEEP | PASS |
| p1 | Canal_4 | -0.0089 | 0.0728 | 0.0733 | 0 | 0.0000 | KEEP | PASS |
| p1 | Canal_5 | -0.0117 | 0.1860 | 0.1863 | 86 | 0.2389 | KEEP | PASS |
| p1 | Canal_6 | -0.0096 | 0.1962 | 0.1964 | 83 | 0.2306 | KEEP | PASS |
| p1 | Canal_7 | -0.0087 | 0.1348 | 0.1351 | 11 | 0.0306 | KEEP | PASS |
| p1 | Canal_8 | -0.0090 | 0.0931 | 0.0936 | 4 | 0.0111 | KEEP | PASS |
| p2 | Canal_1 | -0.0087 | 0.0790 | 0.0795 | 0 | 0.0000 | KEEP | PASS |
| p2 | Canal_2 | -0.0100 | 0.1957 | 0.1960 | 235 | 0.6528 | REVIEW | CLIP |
| p2 | Canal_3 | -0.0092 | 0.0523 | 0.0531 | 0 | 0.0000 | KEEP | PASS |
| p2 | Canal_4 | -0.0090 | 0.0343 | 0.0354 | 0 | 0.0000 | KEEP | PASS |
| p2 | Canal_5 | -0.0090 | 0.0268 | 0.0283 | 0 | 0.0000 | KEEP | PASS |
| p2 | Canal_6 | -0.0088 | 0.0510 | 0.0518 | 0 | 0.0000 | KEEP | PASS |
| p2 | Canal_7 | -0.0091 | 0.0619 | 0.0626 | 0 | 0.0000 | KEEP | PASS |
| p2 | Canal_8 | -0.0095 | 0.1469 | 0.1472 | 45 | 0.1250 | KEEP | PASS |
| p3 | Canal_1 | -0.0085 | 0.1123 | 0.1126 | 1 | 0.0028 | KEEP | PASS |
| p3 | Canal_2 | -0.0093 | 0.1325 | 0.1328 | 4 | 0.0111 | KEEP | PASS |
| p3 | Canal_3 | -0.0090 | 0.0684 | 0.0690 | 0 | 0.0000 | KEEP | PASS |
| p3 | Canal_4 | -0.0089 | 0.0393 | 0.0404 | 0 | 0.0000 | KEEP | PASS |
| p3 | Canal_5 | -0.0090 | 0.0765 | 0.0770 | 0 | 0.0000 | KEEP | PASS |
| p3 | Canal_6 | -0.0095 | 0.1216 | 0.1220 | 10 | 0.0278 | KEEP | PASS |
| p3 | Canal_7 | -0.0103 | 0.1007 | 0.1012 | 0 | 0.0000 | KEEP | PASS |
| p3 | Canal_8 | -0.0104 | 0.0758 | 0.0765 | 0 | 0.0000 | KEEP | PASS |
| p4 | Canal_1 | -0.0122 | 0.1954 | 0.1957 | 68 | 0.1889 | KEEP | PASS |
| p4 | Canal_2 | -0.0109 | 0.1233 | 0.1238 | 4 | 0.0111 | KEEP | PASS |
| p4 | Canal_3 | -0.0089 | 0.0515 | 0.0523 | 0 | 0.0000 | KEEP | PASS |
| p4 | Canal_4 | -0.0088 | 0.0767 | 0.0772 | 0 | 0.0000 | KEEP | PASS |
| p4 | Canal_5 | -0.0091 | 0.2050 | 0.2052 | 81 | 0.2250 | KEEP | PASS |
| p4 | Canal_6 | -0.0090 | 0.1307 | 0.1310 | 9 | 0.0250 | KEEP | PASS |
| p4 | Canal_7 | -0.0125 | 0.1773 | 0.1778 | 99 | 0.2750 | KEEP | PASS |
| p4 | Canal_8 | -0.0138 | 0.1777 | 0.1782 | 140 | 0.3889 | KEEP | PASS |
| p5 | Canal_1 | -0.0078 | 0.1336 | 0.1338 | 0 | 0.0000 | KEEP | PASS |
| p5 | Canal_2 | -0.0118 | 0.2465 | 0.2468 | 88 | 0.2444 | KEEP | PASS |
| p5 | Canal_3 | -0.0152 | 0.2141 | 0.2147 | 149 | 0.4139 | KEEP | PASS |
| p5 | Canal_4 | -0.0095 | 0.1362 | 0.1365 | 32 | 0.0889 | KEEP | PASS |
| p5 | Canal_5 | -0.0089 | 0.0663 | 0.0669 | 0 | 0.0000 | KEEP | PASS |
| p5 | Canal_6 | -0.0093 | 0.0934 | 0.0939 | 2 | 0.0056 | KEEP | PASS |
| p5 | Canal_7 | -0.0094 | 0.1189 | 0.1192 | 4 | 0.0111 | KEEP | PASS |
| p5 | Canal_8 | -0.0100 | 0.1178 | 0.1182 | 0 | 0.0000 | KEEP | PASS |
| p6 | Canal_1 | -0.0083 | 0.1749 | 0.1751 | 36 | 0.1000 | KEEP | PASS |
| p6 | Canal_2 | -0.0077 | 0.1801 | 0.1802 | 96 | 0.2667 | KEEP | PASS |
| p6 | Canal_3 | -0.0109 | 0.1712 | 0.1715 | 30 | 0.0833 | KEEP | PASS |
| p6 | Canal_4 | -0.0091 | 0.1065 | 0.1068 | 7 | 0.0194 | KEEP | PASS |
| p6 | Canal_5 | -0.0089 | 0.0459 | 0.0468 | 0 | 0.0000 | KEEP | PASS |
| p6 | Canal_6 | -0.0089 | 0.0570 | 0.0576 | 0 | 0.0000 | KEEP | PASS |
| p6 | Canal_7 | -0.0088 | 0.1190 | 0.1193 | 12 | 0.0333 | KEEP | PASS |
| p6 | Canal_8 | -0.0089 | 0.1626 | 0.1629 | 9 | 0.0250 | KEEP | PASS |
| p7 | Canal_1 | -0.0084 | 0.1153 | 0.1156 | 1 | 0.0028 | KEEP | PASS |
| p7 | Canal_2 | -0.0080 | 0.1443 | 0.1445 | 13 | 0.0361 | KEEP | PASS |
| p7 | Canal_3 | -0.0086 | 0.1197 | 0.1200 | 17 | 0.0472 | KEEP | PASS |
| p7 | Canal_4 | -0.0088 | 0.0713 | 0.0719 | 2 | 0.0056 | KEEP | PASS |
| p7 | Canal_5 | -0.0089 | 0.0843 | 0.0847 | 0 | 0.0000 | KEEP | PASS |
| p7 | Canal_6 | -0.0110 | 0.1870 | 0.1873 | 108 | 0.3000 | KEEP | PASS |
| p7 | Canal_7 | -0.0095 | 0.2139 | 0.2141 | 53 | 0.1472 | KEEP | PASS |
| p7 | Canal_8 | -0.0089 | 0.1543 | 0.1545 | 52 | 0.1444 | KEEP | PASS |
| p9 | Canal_1 | -0.0154 | 0.2175 | 0.2181 | 150 | 0.4167 | KEEP | PASS |
| p9 | Canal_2 | -0.0094 | 0.0675 | 0.0682 | 0 | 0.0000 | KEEP | PASS |
| p9 | Canal_3 | -0.0091 | 0.0527 | 0.0535 | 0 | 0.0000 | KEEP | PASS |
| p9 | Canal_4 | -0.0093 | 0.1124 | 0.1128 | 1 | 0.0028 | KEEP | PASS |
| p9 | Canal_5 | -0.0109 | 0.1955 | 0.1958 | 41 | 0.1139 | KEEP | PASS |
| p9 | Canal_6 | -0.0093 | 0.1167 | 0.1170 | 3 | 0.0083 | KEEP | PASS |
| p9 | Canal_7 | -0.0103 | 0.0881 | 0.0887 | 0 | 0.0000 | KEEP | PASS |
| p9 | Canal_8 | -0.0122 | 0.1997 | 0.2000 | 70 | 0.1944 | KEEP | PASS |
| p10 | Canal_1 | -0.0097 | 0.1502 | 0.1505 | 36 | 0.1000 | KEEP | PASS |
| p10 | Canal_2 | -0.0080 | 0.1349 | 0.1351 | 24 | 0.0667 | KEEP | PASS |
| p10 | Canal_3 | -0.0093 | 0.0807 | 0.0812 | 0 | 0.0000 | KEEP | PASS |
| p10 | Canal_4 | -0.0089 | 0.0466 | 0.0474 | 0 | 0.0000 | KEEP | PASS |
| p10 | Canal_5 | -0.0094 | 0.0917 | 0.0922 | 0 | 0.0000 | KEEP | PASS |
| p10 | Canal_6 | -0.0101 | 0.1388 | 0.1392 | 5 | 0.0139 | KEEP | PASS |
| p10 | Canal_7 | -0.0092 | 0.0725 | 0.0730 | 0 | 0.0000 | KEEP | PASS |
| p10 | Canal_8 | -0.0094 | 0.0770 | 0.0775 | 0 | 0.0000 | KEEP | PASS |


**Reason-code key:** PASS = below the 0.5% clipping review threshold; CLIP = clipping at or above 0.5% (REVIEW).

## 6. Raw spectrum

The raw spectrum shows a clear dip around 50 Hz and a smaller dip around 60 Hz. Their cause is unknown; possible filtering before export cannot be ruled out. No notch filtering was applied during this audit.

Spectral flag rule: median frequency below 30 Hz was flagged; this exploratory threshold was chosen after inspecting the data. p2 Canal_2 and Canal_8 require raw-trace review. Their median frequencies are approximately 14.0000 Hz and 17.5000 Hz, respectively, and their 0–20 Hz power fractions are 0.5912 and 0.5585. Canal_8 may remain KEEP under the clipping-only rule, but it is still flagged for spectral review.

The channel means are generally close to −0.009, approximately one 8-bit quantisation step below zero; this small negative DC offset is reported descriptively and was not removed.

| participant | channel | median_frequency_hz | spectrum_flag |
| --- | --- | --- | --- |
| p2 | Canal_2 | 14.0000 | REVIEW RAW TRACE — unusually low median frequency |
| p2 | Canal_8 | 17.5000 | REVIEW RAW TRACE — unusually low median frequency |


| participant | channel | median_frequency_hz | mean_frequency_hz | power_0_20_fraction | power_20_45_fraction | power_45_55_fraction | power_55_65_fraction | power_65_95_fraction | active_rms_raw | rest_rms_raw | active_rest_ratio_raw | active_rest_db_raw | spectrum_review |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| p1 | Canal_1 | 63.0000 | 58.3060 | 0.0645 | 0.3015 | 0.0777 | 0.0776 | 0.4403 | 0.1237 | 0.0112 | 11.0720 | 20.8845 |  |
| p1 | Canal_2 | 67.5000 | 61.7575 | 0.0580 | 0.2450 | 0.0709 | 0.0893 | 0.4969 | 0.1831 | 0.0122 | 14.9654 | 23.5018 |  |
| p1 | Canal_3 | 66.0000 | 60.7768 | 0.0568 | 0.2649 | 0.0722 | 0.0895 | 0.4713 | 0.1312 | 0.0121 | 10.8412 | 20.7016 |  |
| p1 | Canal_4 | 63.5000 | 59.2501 | 0.0590 | 0.2998 | 0.0767 | 0.0814 | 0.4408 | 0.0801 | 0.0124 | 6.4493 | 16.1902 |  |
| p1 | Canal_5 | 65.2500 | 60.5977 | 0.0685 | 0.2568 | 0.0823 | 0.0883 | 0.4564 | 0.2041 | 0.0122 | 16.7259 | 24.4678 |  |
| p1 | Canal_6 | 65.0000 | 59.9627 | 0.0646 | 0.2733 | 0.0797 | 0.0830 | 0.4573 | 0.2151 | 0.0117 | 18.3491 | 25.2723 |  |
| p1 | Canal_7 | 49.7500 | 53.0462 | 0.1044 | 0.3577 | 0.0729 | 0.0859 | 0.3470 | 0.1479 | 0.0144 | 10.2801 | 20.2399 |  |
| p1 | Canal_8 | 45.0000 | 50.9294 | 0.0942 | 0.4050 | 0.0907 | 0.0787 | 0.3062 | 0.1023 | 0.0131 | 7.8194 | 17.8634 |  |
| p2 | Canal_1 | 40.2500 | 45.8100 | 0.2515 | 0.2916 | 0.0529 | 0.0825 | 0.2918 | 0.0840 | 0.0516 | 1.6259 | 4.2221 |  |
| p2 | Canal_2 | 14.0000 | 26.6952 | 0.5912 | 0.2014 | 0.0296 | 0.0310 | 0.1309 | 0.2137 | 0.0472 | 4.5255 | 13.1133 | REVIEW RAW TRACE |
| p2 | Canal_3 | 60.5000 | 56.6810 | 0.1156 | 0.2543 | 0.0683 | 0.1163 | 0.4032 | 0.0569 | 0.0273 | 2.0808 | 6.3647 |  |
| p2 | Canal_4 | 61.5000 | 56.1478 | 0.1285 | 0.2582 | 0.0591 | 0.0894 | 0.4307 | 0.0380 | 0.0182 | 2.0900 | 6.4030 |  |
| p2 | Canal_5 | 69.0000 | 62.6004 | 0.0706 | 0.1891 | 0.0799 | 0.0901 | 0.5218 | 0.0303 | 0.0140 | 2.1671 | 6.7177 |  |
| p2 | Canal_6 | 68.0000 | 62.7100 | 0.0624 | 0.2119 | 0.0628 | 0.0992 | 0.5207 | 0.0564 | 0.0134 | 4.2133 | 12.4924 |  |
| p2 | Canal_7 | 61.7500 | 57.6277 | 0.1114 | 0.2431 | 0.0684 | 0.1177 | 0.4208 | 0.0681 | 0.0179 | 3.7964 | 11.5874 |  |
| p2 | Canal_8 | 17.5000 | 25.4943 | 0.5585 | 0.2909 | 0.0240 | 0.0280 | 0.0900 | 0.1611 | 0.0195 | 8.2395 | 18.3180 | REVIEW RAW TRACE |
| p3 | Canal_1 | 70.2500 | 64.7805 | 0.0598 | 0.1809 | 0.0618 | 0.1055 | 0.5346 | 0.1232 | 0.0135 | 9.1153 | 19.1954 |  |
| p3 | Canal_2 | 70.0000 | 64.7515 | 0.0604 | 0.1837 | 0.0638 | 0.1055 | 0.5280 | 0.1453 | 0.0164 | 8.8809 | 18.9692 |  |
| p3 | Canal_3 | 70.2500 | 65.0550 | 0.0438 | 0.1987 | 0.0674 | 0.0911 | 0.5407 | 0.0754 | 0.0123 | 6.1403 | 15.7638 |  |
| p3 | Canal_4 | 67.2500 | 61.8443 | 0.0725 | 0.2159 | 0.0674 | 0.1119 | 0.4849 | 0.0438 | 0.0130 | 3.3719 | 10.5575 |  |
| p3 | Canal_5 | 69.5000 | 64.2763 | 0.0542 | 0.1965 | 0.0634 | 0.1085 | 0.5289 | 0.0842 | 0.0125 | 6.7176 | 16.5443 |  |
| p3 | Canal_6 | 68.2500 | 61.7992 | 0.0898 | 0.1958 | 0.0637 | 0.1036 | 0.4997 | 0.1335 | 0.0119 | 11.2004 | 20.9847 |  |
| p3 | Canal_7 | 62.2500 | 57.0025 | 0.1279 | 0.2307 | 0.0612 | 0.1152 | 0.4200 | 0.1107 | 0.0146 | 7.5675 | 17.5791 |  |
| p3 | Canal_8 | 67.5000 | 61.5818 | 0.0849 | 0.2001 | 0.0613 | 0.1094 | 0.4997 | 0.0835 | 0.0146 | 5.7206 | 15.1488 |  |
| p4 | Canal_1 | 64.7500 | 59.3837 | 0.1010 | 0.2069 | 0.0802 | 0.1191 | 0.4539 | 0.2141 | 0.0256 | 8.3719 | 18.4565 |  |
| p4 | Canal_2 | 54.7500 | 51.5602 | 0.1981 | 0.2312 | 0.0730 | 0.0903 | 0.3776 | 0.1351 | 0.0274 | 4.9318 | 13.8601 |  |
| p4 | Canal_3 | 66.7500 | 61.7003 | 0.0740 | 0.1999 | 0.0838 | 0.1165 | 0.4849 | 0.0569 | 0.0139 | 4.0812 | 12.2159 |  |
| p4 | Canal_4 | 63.2500 | 58.5186 | 0.0979 | 0.2323 | 0.0772 | 0.1141 | 0.4350 | 0.0843 | 0.0156 | 5.4074 | 14.6598 |  |
| p4 | Canal_5 | 65.7500 | 59.8092 | 0.1019 | 0.2149 | 0.0630 | 0.1108 | 0.4653 | 0.2246 | 0.0198 | 11.3498 | 21.0997 |  |
| p4 | Canal_6 | 47.5000 | 47.7997 | 0.2776 | 0.2049 | 0.0513 | 0.0953 | 0.3392 | 0.1427 | 0.0331 | 4.3056 | 12.6806 |  |
| p4 | Canal_7 | 68.7500 | 63.5995 | 0.0661 | 0.1815 | 0.0721 | 0.1230 | 0.5066 | 0.1926 | 0.0636 | 3.0300 | 9.6289 |  |
| p4 | Canal_8 | 67.2500 | 61.7667 | 0.0882 | 0.1826 | 0.0691 | 0.1235 | 0.4887 | 0.1950 | 0.0204 | 9.5535 | 19.6032 |  |
| p5 | Canal_1 | 55.5000 | 53.6776 | 0.1473 | 0.2677 | 0.0802 | 0.0958 | 0.3754 | 0.1453 | 0.0442 | 3.2850 | 10.3307 |  |
| p5 | Canal_2 | 60.2500 | 56.6817 | 0.1152 | 0.2505 | 0.0787 | 0.1067 | 0.4149 | 0.2688 | 0.0650 | 4.1381 | 12.3361 |  |
| p5 | Canal_3 | 66.2500 | 61.0118 | 0.0723 | 0.2334 | 0.0954 | 0.0821 | 0.4704 | 0.2350 | 0.0198 | 11.8900 | 21.5037 |  |
| p5 | Canal_4 | 59.2500 | 59.4925 | 0.0409 | 0.3001 | 0.1224 | 0.0796 | 0.4194 | 0.1494 | 0.0142 | 10.4872 | 20.4132 |  |
| p5 | Canal_5 | 56.0000 | 57.2786 | 0.0557 | 0.3254 | 0.1091 | 0.0875 | 0.3839 | 0.0730 | 0.0142 | 5.1437 | 14.2255 |  |
| p5 | Canal_6 | 68.5000 | 63.4083 | 0.0570 | 0.2085 | 0.0735 | 0.1047 | 0.5028 | 0.1027 | 0.0129 | 7.9796 | 18.0396 |  |
| p5 | Canal_7 | 68.7500 | 64.0861 | 0.0543 | 0.2059 | 0.0670 | 0.1140 | 0.5011 | 0.1305 | 0.0128 | 10.1988 | 20.1710 |  |
| p5 | Canal_8 | 62.5000 | 58.1460 | 0.1035 | 0.2433 | 0.0826 | 0.0972 | 0.4322 | 0.1292 | 0.0200 | 6.4452 | 16.1847 |  |
| p6 | Canal_1 | 63.7500 | 59.1369 | 0.0892 | 0.2353 | 0.0746 | 0.1202 | 0.4393 | 0.1916 | 0.0197 | 9.7155 | 19.7493 |  |
| p6 | Canal_2 | 38.0000 | 42.6789 | 0.3733 | 0.1812 | 0.0520 | 0.0732 | 0.2910 | 0.1973 | 0.0162 | 12.1865 | 21.7176 |  |
| p6 | Canal_3 | 46.2500 | 48.0768 | 0.2583 | 0.2324 | 0.0558 | 0.0867 | 0.3330 | 0.1877 | 0.0173 | 10.8395 | 20.7002 |  |
| p6 | Canal_4 | 62.7500 | 58.8673 | 0.0837 | 0.2585 | 0.0828 | 0.1041 | 0.4268 | 0.1169 | 0.0132 | 8.8310 | 18.9202 |  |
| p6 | Canal_5 | 62.0000 | 59.3742 | 0.0687 | 0.2576 | 0.0828 | 0.1288 | 0.4245 | 0.0505 | 0.0195 | 2.5899 | 8.2655 |  |
| p6 | Canal_6 | 64.2500 | 60.4422 | 0.0552 | 0.2585 | 0.0929 | 0.1035 | 0.4500 | 0.0629 | 0.0125 | 5.0451 | 14.0574 |  |
| p6 | Canal_7 | 67.7500 | 63.0639 | 0.0632 | 0.2129 | 0.0596 | 0.1224 | 0.4867 | 0.1298 | 0.0338 | 3.8446 | 11.6971 |  |
| p6 | Canal_8 | 59.0000 | 55.3634 | 0.1277 | 0.2668 | 0.0674 | 0.1019 | 0.3974 | 0.1783 | 0.0170 | 10.4917 | 20.4170 |  |
| p7 | Canal_1 | 63.2500 | 58.3517 | 0.1047 | 0.2369 | 0.0710 | 0.1123 | 0.4327 | 0.1265 | 0.0116 | 10.9222 | 20.7662 |  |
| p7 | Canal_2 | 61.2500 | 55.9744 | 0.1374 | 0.2364 | 0.0642 | 0.1066 | 0.4203 | 0.1582 | 0.0132 | 11.9452 | 21.5439 |  |
| p7 | Canal_3 | 62.2500 | 56.7585 | 0.1224 | 0.2327 | 0.0651 | 0.1252 | 0.4191 | 0.1313 | 0.0131 | 10.0016 | 20.0014 |  |
| p7 | Canal_4 | 69.2500 | 62.6423 | 0.0761 | 0.2189 | 0.0599 | 0.0956 | 0.4817 | 0.0785 | 0.0138 | 5.7025 | 15.1213 |  |
| p7 | Canal_5 | 59.7500 | 56.7269 | 0.1092 | 0.2638 | 0.0746 | 0.1086 | 0.4064 | 0.0927 | 0.0124 | 7.4725 | 17.4694 |  |
| p7 | Canal_6 | 54.5000 | 50.7675 | 0.2423 | 0.2083 | 0.0543 | 0.0803 | 0.3807 | 0.2051 | 0.0122 | 16.8017 | 24.5071 |  |
| p7 | Canal_7 | 58.0000 | 54.0833 | 0.1656 | 0.2326 | 0.0717 | 0.1002 | 0.3958 | 0.2344 | 0.0121 | 19.3148 | 25.7178 |  |
| p7 | Canal_8 | 62.0000 | 55.0776 | 0.1829 | 0.2046 | 0.0574 | 0.0867 | 0.4241 | 0.1692 | 0.0127 | 13.2706 | 22.4578 |  |
| p9 | Canal_1 | 68.5000 | 62.7579 | 0.0818 | 0.1902 | 0.0578 | 0.1141 | 0.5069 | 0.2388 | 0.0139 | 17.1480 | 24.6843 |  |
| p9 | Canal_2 | 68.0000 | 62.1296 | 0.0712 | 0.2163 | 0.0646 | 0.0994 | 0.4997 | 0.0743 | 0.0162 | 4.5815 | 13.2202 |  |
| p9 | Canal_3 | 65.2500 | 59.9648 | 0.0742 | 0.2431 | 0.0713 | 0.1092 | 0.4633 | 0.0583 | 0.0136 | 4.2914 | 12.6520 |  |
| p9 | Canal_4 | 68.2500 | 62.1580 | 0.0714 | 0.2180 | 0.0579 | 0.0999 | 0.5021 | 0.1232 | 0.0219 | 5.6242 | 15.0011 |  |
| p9 | Canal_5 | 66.0000 | 59.5910 | 0.1129 | 0.2095 | 0.0582 | 0.1073 | 0.4670 | 0.2144 | 0.0193 | 11.1311 | 20.9307 |  |
| p9 | Canal_6 | 59.7500 | 54.5764 | 0.1757 | 0.2178 | 0.0617 | 0.0982 | 0.4059 | 0.1280 | 0.0173 | 7.4011 | 17.3859 |  |
| p9 | Canal_7 | 66.0000 | 59.7246 | 0.0976 | 0.2239 | 0.0579 | 0.1072 | 0.4738 | 0.0967 | 0.0202 | 4.7904 | 13.6074 |  |
| p9 | Canal_8 | 69.0000 | 63.1662 | 0.0728 | 0.1951 | 0.0632 | 0.1026 | 0.5225 | 0.2189 | 0.0204 | 10.7540 | 20.6314 |  |
| p10 | Canal_1 | 54.2500 | 53.9965 | 0.0950 | 0.3339 | 0.0801 | 0.0975 | 0.3627 | 0.1648 | 0.0116 | 14.2608 | 23.0829 |  |
| p10 | Canal_2 | 65.2500 | 60.0279 | 0.0675 | 0.2543 | 0.0723 | 0.1029 | 0.4612 | 0.1479 | 0.0116 | 12.7405 | 22.1037 |  |
| p10 | Canal_3 | 60.0000 | 58.1175 | 0.0578 | 0.3065 | 0.0847 | 0.0990 | 0.4140 | 0.0888 | 0.0123 | 7.2292 | 17.1819 |  |
| p10 | Canal_4 | 61.5000 | 58.2864 | 0.0588 | 0.3001 | 0.0864 | 0.0948 | 0.4264 | 0.0516 | 0.0123 | 4.1838 | 12.4314 |  |
| p10 | Canal_5 | 65.7500 | 60.8608 | 0.0537 | 0.2743 | 0.0782 | 0.0837 | 0.4639 | 0.1008 | 0.0125 | 8.0917 | 18.1608 |  |
| p10 | Canal_6 | 66.7500 | 61.9280 | 0.0492 | 0.2550 | 0.0707 | 0.0966 | 0.4857 | 0.1524 | 0.0119 | 12.8350 | 22.1679 |  |
| p10 | Canal_7 | 52.0000 | 54.7867 | 0.0560 | 0.3813 | 0.0969 | 0.0833 | 0.3509 | 0.0798 | 0.0145 | 5.5123 | 14.8267 |  |
| p10 | Canal_8 | 56.7500 | 56.1880 | 0.0980 | 0.3030 | 0.0783 | 0.0884 | 0.3912 | 0.0846 | 0.0159 | 5.3364 | 14.5450 |  |


## 7. Active/rest contrast (provisional)

The following active/rest values are retained only as provisional numeric-class comparisons. The mapping of `Clase=0..5` to gesture/rest has not been verified from the authoritative dataset code or metadata, so these values must not be presented as confirmed active-versus-rest or gesture-level findings. Class 5 is treated as a provisional rest candidate for this exploratory calculation only. p2 ratio: **3.61 as supplied; 4.03 excluding Class 0**. Class 0 is included in the as-supplied non-Class-5 side even though its first 4,500 signal rows are copied from p1 Class 5; excluding it changes the numerical comparison. The raw RMS values by numeric class remain descriptive; interpretation as rest RMS is provisional.

| participant | active_rms_raw | rest_rms_raw | active_rest_rms_ratio | active_rest_db | active_samples | rest_samples | rest_class_assumption |
| --- | --- | --- | --- | --- | --- | --- | --- |
| p1 | 0.1552 | 0.0124 | 12.4669 | 21.9152 | 30000 | 6000 | 5 |
| p2 | 0.1073 | 0.0297 | 3.6130 | 11.1575 | 30000 | 6000 | 5 |
| p3 | 0.1049 | 0.0137 | 7.6699 | 17.6958 | 30000 | 6000 | 5 |
| p4 | 0.1660 | 0.0312 | 5.3189 | 14.5165 | 30000 | 6000 | 5 |
| p5 | 0.1660 | 0.0310 | 5.3507 | 14.5682 | 30000 | 6000 | 5 |
| p6 | 0.1499 | 0.0197 | 7.6244 | 17.6441 | 30000 | 6000 | 5 |
| p7 | 0.1576 | 0.0127 | 12.4391 | 21.8958 | 30000 | 6000 | 5 |
| p9 | 0.1584 | 0.0181 | 8.7645 | 18.8545 | 30000 | 6000 | 5 |
| p10 | 0.1154 | 0.0129 | 8.9532 | 19.0395 | 30000 | 6000 | 5 |


## 8. Class and block descriptions

All measurements and block descriptions are indexed by numeric `Clase` ID. The authoritative mapping of `Clase=0..5` to gesture/rest labels remains unverified; gesture names and active/rest interpretations are therefore provisional and are not inferred from the numeric ordering. p2 Class 0 is explicitly marked as copied material in the block table and figure.

| participant | block_order | class_id | start_sample | end_sample | samples | duration_seconds | rms | mav | half1_rms | half2_rms | half2_over_half1_rms | data_note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| p1 | 1 | 0 | 0 | 5999 | 6000 | 30.0000 | 0.1861 | 0.1088 | 0.1836 | 0.1885 | 1.0266 |  |
| p1 | 2 | 1 | 6000 | 11999 | 6000 | 30.0000 | 0.1423 | 0.0644 | 0.1398 | 0.1448 | 1.0356 |  |
| p1 | 3 | 2 | 12000 | 17999 | 6000 | 30.0000 | 0.1388 | 0.0696 | 0.1451 | 0.1321 | 0.9107 |  |
| p1 | 4 | 3 | 18000 | 23999 | 6000 | 30.0000 | 0.1603 | 0.0972 | 0.1566 | 0.1639 | 1.0470 |  |
| p1 | 5 | 4 | 24000 | 29999 | 6000 | 30.0000 | 0.1435 | 0.0813 | 0.1363 | 0.1505 | 1.1043 |  |
| p1 | 6 | 5 | 30000 | 35999 | 6000 | 30.0000 | 0.0124 | 0.0100 | 0.0124 | 0.0125 | 1.0069 |  |
| p2 | 1 | 0 | 0 | 5999 | 6000 | 30.0000 | 0.0124 | 0.0100 | 0.0124 | 0.0124 | 1.0005 | COPIED: exact match to p1 Class 5 rows 30000–34499 |
| p2 | 2 | 1 | 6000 | 11999 | 6000 | 30.0000 | 0.1076 | 0.0523 | 0.1108 | 0.1042 | 0.9411 |  |
| p2 | 3 | 2 | 12000 | 17999 | 6000 | 30.0000 | 0.1125 | 0.0509 | 0.1107 | 0.1143 | 1.0318 |  |
| p2 | 4 | 3 | 18000 | 23999 | 6000 | 30.0000 | 0.0842 | 0.0431 | 0.0842 | 0.0842 | 0.9998 |  |
| p2 | 5 | 4 | 24000 | 29999 | 6000 | 30.0000 | 0.1614 | 0.0729 | 0.1609 | 0.1619 | 1.0062 |  |
| p2 | 6 | 5 | 30000 | 35999 | 6000 | 30.0000 | 0.0297 | 0.0186 | 0.0293 | 0.0301 | 1.0287 |  |
| p3 | 1 | 0 | 0 | 5999 | 6000 | 30.0000 | 0.0756 | 0.0391 | 0.0688 | 0.0818 | 1.1884 |  |
| p3 | 2 | 1 | 6000 | 11999 | 6000 | 30.0000 | 0.0766 | 0.0415 | 0.0729 | 0.0801 | 1.0998 |  |
| p3 | 3 | 2 | 12000 | 17999 | 6000 | 30.0000 | 0.0806 | 0.0456 | 0.0840 | 0.0769 | 0.9156 |  |
| p3 | 4 | 3 | 18000 | 23999 | 6000 | 30.0000 | 0.1123 | 0.0685 | 0.1102 | 0.1144 | 1.0388 |  |
| p3 | 5 | 4 | 24000 | 29999 | 6000 | 30.0000 | 0.1560 | 0.0974 | 0.1557 | 0.1563 | 1.0041 |  |
| p3 | 6 | 5 | 30000 | 35999 | 6000 | 30.0000 | 0.0137 | 0.0108 | 0.0133 | 0.0140 | 1.0506 |  |
| p4 | 1 | 0 | 0 | 5999 | 6000 | 30.0000 | 0.1938 | 0.1271 | 0.1899 | 0.1977 | 1.0414 |  |
| p4 | 2 | 1 | 6000 | 11999 | 6000 | 30.0000 | 0.1277 | 0.0662 | 0.1282 | 0.1272 | 0.9918 |  |
| p4 | 3 | 2 | 12000 | 17999 | 6000 | 30.0000 | 0.1472 | 0.0778 | 0.1481 | 0.1464 | 0.9882 |  |
| p4 | 4 | 3 | 18000 | 23999 | 6000 | 30.0000 | 0.1039 | 0.0533 | 0.1085 | 0.0991 | 0.9135 |  |
| p4 | 5 | 4 | 24000 | 29999 | 6000 | 30.0000 | 0.2267 | 0.1277 | 0.2412 | 0.2113 | 0.8758 |  |
| p4 | 6 | 5 | 30000 | 35999 | 6000 | 30.0000 | 0.0312 | 0.0209 | 0.0310 | 0.0314 | 1.0131 |  |
| p5 | 1 | 0 | 0 | 5999 | 6000 | 30.0000 | 0.1520 | 0.0872 | 0.1438 | 0.1597 | 1.1105 |  |
| p5 | 2 | 1 | 6000 | 11999 | 6000 | 30.0000 | 0.1700 | 0.1090 | 0.1733 | 0.1667 | 0.9616 |  |
| p5 | 3 | 2 | 12000 | 17999 | 6000 | 30.0000 | 0.1914 | 0.1131 | 0.1958 | 0.1869 | 0.9547 |  |
| p5 | 4 | 3 | 18000 | 23999 | 6000 | 30.0000 | 0.0849 | 0.0517 | 0.0871 | 0.0825 | 0.9470 |  |
| p5 | 5 | 4 | 24000 | 29999 | 6000 | 30.0000 | 0.2049 | 0.1291 | 0.2024 | 0.2073 | 1.0240 |  |
| p5 | 6 | 5 | 30000 | 35999 | 6000 | 30.0000 | 0.0310 | 0.0184 | 0.0308 | 0.0313 | 1.0146 |  |
| p6 | 1 | 0 | 0 | 5999 | 6000 | 30.0000 | 0.1213 | 0.0688 | 0.1268 | 0.1155 | 0.9108 |  |
| p6 | 2 | 1 | 6000 | 11999 | 6000 | 30.0000 | 0.1488 | 0.0807 | 0.1531 | 0.1443 | 0.9422 |  |
| p6 | 3 | 2 | 12000 | 17999 | 6000 | 30.0000 | 0.1281 | 0.0688 | 0.1324 | 0.1236 | 0.9333 |  |
| p6 | 4 | 3 | 18000 | 23999 | 6000 | 30.0000 | 0.1530 | 0.0838 | 0.1654 | 0.1395 | 0.8432 |  |
| p6 | 5 | 4 | 24000 | 29999 | 6000 | 30.0000 | 0.1888 | 0.1088 | 0.1877 | 0.1900 | 1.0121 |  |
| p6 | 6 | 5 | 30000 | 35999 | 6000 | 30.0000 | 0.0197 | 0.0146 | 0.0200 | 0.0193 | 0.9649 |  |
| p7 | 1 | 0 | 0 | 5999 | 6000 | 30.0000 | 0.1042 | 0.0552 | 0.0949 | 0.1127 | 1.1871 |  |
| p7 | 2 | 1 | 6000 | 11999 | 6000 | 30.0000 | 0.1759 | 0.1110 | 0.1698 | 0.1819 | 1.0711 |  |
| p7 | 3 | 2 | 12000 | 17999 | 6000 | 30.0000 | 0.1467 | 0.0673 | 0.1426 | 0.1507 | 1.0569 |  |
| p7 | 4 | 3 | 18000 | 23999 | 6000 | 30.0000 | 0.0766 | 0.0442 | 0.0843 | 0.0681 | 0.8079 |  |
| p7 | 5 | 4 | 24000 | 29999 | 6000 | 30.0000 | 0.2345 | 0.1465 | 0.2375 | 0.2314 | 0.9741 |  |
| p7 | 6 | 5 | 30000 | 35999 | 6000 | 30.0000 | 0.0127 | 0.0102 | 0.0125 | 0.0128 | 1.0197 |  |
| p9 | 1 | 0 | 0 | 5999 | 6000 | 30.0000 | 0.1704 | 0.0969 | 0.1724 | 0.1683 | 0.9762 |  |
| p9 | 2 | 1 | 6000 | 11999 | 6000 | 30.0000 | 0.1555 | 0.0821 | 0.1613 | 0.1495 | 0.9270 |  |
| p9 | 3 | 2 | 12000 | 17999 | 6000 | 30.0000 | 0.1565 | 0.0839 | 0.1438 | 0.1682 | 1.1694 |  |
| p9 | 4 | 3 | 18000 | 23999 | 6000 | 30.0000 | 0.1154 | 0.0539 | 0.1282 | 0.1009 | 0.7871 |  |
| p9 | 5 | 4 | 24000 | 29999 | 6000 | 30.0000 | 0.1856 | 0.1064 | 0.1877 | 0.1835 | 0.9775 |  |
| p9 | 6 | 5 | 30000 | 35999 | 6000 | 30.0000 | 0.0181 | 0.0135 | 0.0189 | 0.0172 | 0.9062 |  |
| p10 | 1 | 0 | 0 | 5999 | 6000 | 30.0000 | 0.1167 | 0.0643 | 0.1117 | 0.1215 | 1.0875 |  |
| p10 | 2 | 1 | 6000 | 11999 | 6000 | 30.0000 | 0.1271 | 0.0627 | 0.1269 | 0.1274 | 1.0039 |  |
| p10 | 3 | 2 | 12000 | 17999 | 6000 | 30.0000 | 0.1085 | 0.0533 | 0.1054 | 0.1115 | 1.0575 |  |
| p10 | 4 | 3 | 18000 | 23999 | 6000 | 30.0000 | 0.1216 | 0.0671 | 0.1267 | 0.1162 | 0.9174 |  |
| p10 | 5 | 4 | 24000 | 29999 | 6000 | 30.0000 | 0.1011 | 0.0526 | 0.0984 | 0.1038 | 1.0554 |  |
| p10 | 6 | 5 | 30000 | 35999 | 6000 | 30.0000 | 0.0129 | 0.0099 | 0.0129 | 0.0129 | 1.0004 |  |


| participant | class_id | sample_count | rms | mav | standard_deviation | mean_absolute_amplitude | provisional_rest_class |
| --- | --- | --- | --- | --- | --- | --- | --- |
| p1 | 0 | 6000 | 0.1861 | 0.1088 | 0.1859 | 0.1088 | 0 |
| p1 | 1 | 6000 | 0.1423 | 0.0644 | 0.1419 | 0.0644 | 0 |
| p1 | 2 | 6000 | 0.1388 | 0.0696 | 0.1384 | 0.0696 | 0 |
| p1 | 3 | 6000 | 0.1603 | 0.0972 | 0.1600 | 0.0972 | 0 |
| p1 | 4 | 6000 | 0.1435 | 0.0813 | 0.1433 | 0.0813 | 0 |
| p1 | 5 | 6000 | 0.0124 | 0.0100 | 0.0087 | 0.0100 | 1 |
| p2 | 0 | 6000 | 0.0124 | 0.0100 | 0.0087 | 0.0100 | 0 |
| p2 | 1 | 6000 | 0.1076 | 0.0523 | 0.1071 | 0.0523 | 0 |
| p2 | 2 | 6000 | 0.1125 | 0.0509 | 0.1122 | 0.0509 | 0 |
| p2 | 3 | 6000 | 0.0842 | 0.0431 | 0.0838 | 0.0431 | 0 |
| p2 | 4 | 6000 | 0.1614 | 0.0729 | 0.1611 | 0.0729 | 0 |
| p2 | 5 | 6000 | 0.0297 | 0.0186 | 0.0283 | 0.0186 | 1 |
| p3 | 0 | 6000 | 0.0756 | 0.0391 | 0.0750 | 0.0391 | 0 |
| p3 | 1 | 6000 | 0.0766 | 0.0415 | 0.0760 | 0.0415 | 0 |
| p3 | 2 | 6000 | 0.0806 | 0.0456 | 0.0800 | 0.0456 | 0 |
| p3 | 3 | 6000 | 0.1123 | 0.0685 | 0.1119 | 0.0685 | 0 |
| p3 | 4 | 6000 | 0.1560 | 0.0974 | 0.1557 | 0.0974 | 0 |
| p3 | 5 | 6000 | 0.0137 | 0.0108 | 0.0102 | 0.0108 | 1 |
| p4 | 0 | 6000 | 0.1938 | 0.1271 | 0.1936 | 0.1271 | 0 |
| p4 | 1 | 6000 | 0.1277 | 0.0662 | 0.1273 | 0.0662 | 0 |
| p4 | 2 | 6000 | 0.1472 | 0.0778 | 0.1469 | 0.0778 | 0 |
| p4 | 3 | 6000 | 0.1039 | 0.0533 | 0.1034 | 0.0533 | 0 |
| p4 | 4 | 6000 | 0.2267 | 0.1277 | 0.2262 | 0.1277 | 0 |
| p4 | 5 | 6000 | 0.0312 | 0.0209 | 0.0298 | 0.0209 | 1 |
| p5 | 0 | 6000 | 0.1520 | 0.0872 | 0.1516 | 0.0872 | 0 |
| p5 | 1 | 6000 | 0.1700 | 0.1090 | 0.1698 | 0.1090 | 0 |
| p5 | 2 | 6000 | 0.1914 | 0.1131 | 0.1910 | 0.1131 | 0 |
| p5 | 3 | 6000 | 0.0849 | 0.0517 | 0.0844 | 0.0517 | 0 |
| p5 | 4 | 6000 | 0.2049 | 0.1291 | 0.2045 | 0.1291 | 0 |
| p5 | 5 | 6000 | 0.0310 | 0.0184 | 0.0297 | 0.0184 | 1 |
| p6 | 0 | 6000 | 0.1213 | 0.0688 | 0.1210 | 0.0688 | 0 |
| p6 | 1 | 6000 | 0.1488 | 0.0807 | 0.1485 | 0.0807 | 0 |
| p6 | 2 | 6000 | 0.1281 | 0.0688 | 0.1277 | 0.0688 | 0 |
| p6 | 3 | 6000 | 0.1530 | 0.0838 | 0.1528 | 0.0838 | 0 |
| p6 | 4 | 6000 | 0.1888 | 0.1088 | 0.1887 | 0.1088 | 0 |
| p6 | 5 | 6000 | 0.0197 | 0.0146 | 0.0175 | 0.0146 | 1 |
| p7 | 0 | 6000 | 0.1042 | 0.0552 | 0.1037 | 0.0552 | 0 |
| p7 | 1 | 6000 | 0.1759 | 0.1110 | 0.1758 | 0.1110 | 0 |
| p7 | 2 | 6000 | 0.1467 | 0.0673 | 0.1463 | 0.0673 | 0 |
| p7 | 3 | 6000 | 0.0766 | 0.0442 | 0.0761 | 0.0442 | 0 |
| p7 | 4 | 6000 | 0.2345 | 0.1465 | 0.2343 | 0.1465 | 0 |
| p7 | 5 | 6000 | 0.0127 | 0.0102 | 0.0090 | 0.0102 | 1 |
| p9 | 0 | 6000 | 0.1704 | 0.0969 | 0.1700 | 0.0969 | 0 |
| p9 | 1 | 6000 | 0.1555 | 0.0821 | 0.1552 | 0.0821 | 0 |
| p9 | 2 | 6000 | 0.1565 | 0.0839 | 0.1561 | 0.0839 | 0 |
| p9 | 3 | 6000 | 0.1154 | 0.0539 | 0.1149 | 0.0539 | 0 |
| p9 | 4 | 6000 | 0.1856 | 0.1064 | 0.1852 | 0.1064 | 0 |
| p9 | 5 | 6000 | 0.0181 | 0.0135 | 0.0156 | 0.0135 | 1 |
| p10 | 0 | 6000 | 0.1167 | 0.0643 | 0.1163 | 0.0643 | 0 |
| p10 | 1 | 6000 | 0.1271 | 0.0627 | 0.1268 | 0.0627 | 0 |
| p10 | 2 | 6000 | 0.1085 | 0.0533 | 0.1081 | 0.0533 | 0 |
| p10 | 3 | 6000 | 0.1216 | 0.0671 | 0.1212 | 0.0671 | 0 |
| p10 | 4 | 6000 | 0.1011 | 0.0526 | 0.1007 | 0.0526 | 0 |
| p10 | 5 | 6000 | 0.0129 | 0.0099 | 0.0093 | 0.0099 | 1 |


## 9. Participant screen

| participant | screen | reason |
| --- | --- | --- |
| p1 | REVIEW | Cohort-wide duplicated tails: all 54 class blocks affected |
| p2 | REVIEW | Cohort-wide duplicated tails: all 54 class blocks affected; Class 0 is an exact 4,500-row copy from p1 Class 5; Canal_2 and Canal_8: median frequency below 30 Hz; review raw traces; Clipping threshold reached: Canal_2 |
| p3 | REVIEW | Cohort-wide duplicated tails: all 54 class blocks affected |
| p4 | REVIEW | Cohort-wide duplicated tails: all 54 class blocks affected |
| p5 | REVIEW | Cohort-wide duplicated tails: all 54 class blocks affected |
| p6 | REVIEW | Cohort-wide duplicated tails: all 54 class blocks affected |
| p7 | REVIEW | Cohort-wide duplicated tails: all 54 class blocks affected |
| p9 | REVIEW | Cohort-wide duplicated tails: all 54 class blocks affected |
| p10 | REVIEW | Cohort-wide duplicated tails: all 54 class blocks affected |


All nine participants are marked REVIEW because the duplicated block tails affect the cohort. p2 has the additional exact cross-participant copy in Class 0. Channel-specific clipping and spectral flags should be interpreted separately.

## 10. Limitations and open questions

- Why do the 54 class blocks contain repeated tail material, and why are there 82,018 duplicate complete rows?
- Why is p8 absent from the supplied CSV files?
- What is the authoritative numeric class-to-gesture/rest mapping, and can it be verified against the original dataset code?
- Do the retained first 4,500 rows of each proposed block contain internal repeated sequences? This must be checked before the trimmed subset can be treated as independent data.
- Do cross-participant exact row matches form consecutive sequences beyond an appropriate chance baseline, when signal channels and class labels are tested separately?
- Are the supplied files raw or processed exports within Mendeley Version 2?
- How do the supplied blocks map to the multiple sessions/days described in the source paper?
- How should the documented “200 samples per 30 s” statement be reconciled with 6,000 rows per 30 s at 200 Hz?

## 11. Conclusion

**The dataset should not be used for downstream modelling or statistical inference until the within-block duplication and its provenance are resolved.** The current aggregate duration includes copied samples and therefore overstates independent recorded content. The proposed 19.875-minute trimmed subset is a sample-count estimate only; it is not yet validated as independent recording. Cross-participant exact-match counts remain descriptive until consecutive-match testing against a chance baseline is completed. Active/rest and gesture interpretations remain provisional pending verification of the numeric class mapping. This is a raw-data audit, not a clinical interpretation or validation of the acquisition protocol.

## 12. Figures

![Figure 1. Raw channel clipping percentage across participant files.](figures/fig1_raw_channel_clipping.png)

![Figure 2. Raw block RMS by participant and numeric class; p2 Class 0 is marked as copied.](figures/fig2_raw_block_rms.png)

![Figure 3. Median raw Welch power spectral density; shaded bands indicate nominal 50 Hz and 60 Hz regions.](figures/fig3_raw_spectral_density.png)

![Figure 4. Raw active/rest RMS ratio, with p2 highlighted because Class 0 contains copied data.](figures/fig4_raw_active_rest_contrast.png)


## References

1. Mendeley Data. *Myo–Amputee & NinaPro DB3 for sEMG Hand Gesture Recognition: Dataset and Code for CNN–ViT (CViT) Comparison*, Version 2, published 9 February 2026, DOI: 10.17632/tgtdthtxf5.2, CC BY 4.0.
2. Rodriguez Serrezuela, R.; Zamora, R.S.; Hermosilla, D.M.; Gomez, A.E.R.; Reyes, E.M. Hybrid Convolutional Vision Transformer for Robust Low-Channel sEMG Hand Gesture Recognition: A Comparative Study with CNNs. *Biomimetics* 2025, 10(12), 806. https://doi.org/10.3390/biomimetics10120806. Myo-specific details only are used here.
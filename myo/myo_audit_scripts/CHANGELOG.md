# Updated audit scripts — change log

## Scientific and statistical corrections

1. Separate cumulative centered-VAF tests from marginal centered-VAF increment tests; run both test families for ranks k=1..7.
2. Keep cross-subject pairwise comparisons descriptive. Add the circular-minus-fixed paired dyadic difference as a descriptive quantity only; do not report a dyad-level p-value because pairs overlap in participants.
3. Make the paired-test unit explicit (participant), handle missing p-values correctly in Holm correction, and report Cohen's dz as undefined when the paired-difference SD is zero.
4. Add NMF iteration-cap diagnostics and disclose that one deterministic NMF initialization is used per fit.
5. Disclose that the phase-randomized surrogate is clipped to nonnegative values for NMF, which means exact marginal mean/variance preservation is not guaranteed.

## Signal and data-quality corrections

6. Export raw participant × class × channel diagnostics for all participants, including p2/C0.
7. Define repeated-row counts and flat-run sample counts explicitly.
8. Calculate cohort duration and sample totals from valid numeric rows, not merely nonblank physical rows.
9. Report the sampling rate as publication-documented but not independently timestamp-verified in the CSVs.
10. Reconcile signal-quality summary aggregation by explicitly reporting the channel-level and participant-first medians.

## Classification and report corrections

11. Add a 200 ms embargo on each side of every within-subject fold boundary, beyond simply dropping windows that straddle boundaries.
12. Keep random-window CV labelled as a leakage diagnostic, LOSO subject-z as transductive subject-adaptive normalization, and the circular-shift oracle as a held-out-label upper bound.
13. Tighten channel-screening sensitivity to include modulation, flat-run, clipping and gross-RMS criteria; record the fallback when fewer than four channels remain.
14. Add leave-p2-out descriptive sensitivity results.
15. Improve figure 6 category-label readability and clarify that figure 4 shows cumulative VAF while marginal inference is in the report table.
16. Add the raw class/channel diagnostic sheet to the supporting workbook and retain its standalone CSV.

## Validation performed here

- All updated Python files pass `py_compile`.
- Updated statistics script was smoke-tested against the supplied audit summary and CSV outputs.
- Updated figure generation was smoke-tested against the supplied audit bundle and result tables.
- Updated Markdown report generation was smoke-tested. PDF conversion depends on a local Edge/Chrome installation and may need to be run on the user's Windows machine.
- The complete pipeline has not been run here because the original participant CSV dataset was not supplied with this script upload. Run the master runner locally against the original CSV folder.


## Output-refresh fix

- Relative output paths now resolve beside the scripts folder, avoiding accidental
  creation of a second output folder based on the terminal's working directory.
- The runner preserves all generated standalone CSV files after writing the Excel workbook.
- The runner validates the input folder and confirms the absolute output destination.
- To refresh an existing output folder at another location, pass its exact path using `--out-dir`.

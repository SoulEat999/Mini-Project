"""
Cross-participant comparison for the MDS1 audit.

Run AFTER mds1_audit.py has produced Results/MDS1_audit/<SID>/summary.json files:

    python Scripts\\compare_participants.py

Outputs (Results/MDS1_audit/cross_participant/):
    participant_summary.csv     one row per participant, all audit metrics
    inclusion_screen.csv        OK / REVIEW per participant, with reasons
    channel_decisions.csv       per participant and channel: keep / review / exclude + reason
    channel_quality_all.csv     channel table for every participant (with array + electrode position)
    coverage_all.csv            grasp x position x movement coverage for every participant
    channel_rms_heatmap.png     active RMS and active/rest ratio, participants x electrode position
    participant_overview.png    retained data, gaps, min trial groups and baseline scores

HOW TO READ THE SCREEN
    The screen is a signal-quality triage, NOT an exclusion rule. Participants are never removed
    automatically. Decisions about individual channels are in channel_decisions.csv.
    The thresholds below were set after looking at signal-quality summaries (never classifier
    accuracy). Classifier scores are shown for information only and are not used by the screen.
    Report the thresholds and this fact in your methods section.

Electrode positions: columns are mapped to the paper's layout (proximal ring 1-8, distal array 9-12).
S115's distal electrodes (columns 8-11) are placed at positions 9-12. Its 7 proximal columns are
placed at 1-7, which is an assumption (the paper does not say which proximal electrode is missing);
such participants are marked with * in the figures.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DEFAULT_ROOT = Path(__file__).resolve().parents[1]

CRITERIA = {
    "min_groups_per_gesture_2s": 16,    # candidate trial groups with >=1 two-second window, per grasp
    "min_retained_fraction_pct": 50.0,  # % of samples kept after the author-recommended exclusion
    "min_coverage_cells": 20,           # of 40 grasp x position x movement cells
    "max_bad_channels": 3,              # channels flagged bad (excl. the known electrode-8 issue)
    "min_band_ratio_100_200": 10.0,     # median active/rest power ratio, 100-200 Hz (task contrast)
    "min_onset_detect_rate": 0.75,      # share of rest->grasp transitions with a detectable EMG onset
    "max_abs_onset_lag_ms": 250.0,      # median |EMG onset - realigned label| (label timing)
}


def screen(row):
    reasons = []
    if row.get("crc_ok") is False:
        reasons.append("CRC32 mismatch")
    if row.get("classes_missing"):
        reasons.append(f"missing grasp classes {row['classes_missing']}")
    if (row.get("min_groups_per_gesture_2s") or 0) < CRITERIA["min_groups_per_gesture_2s"]:
        reasons.append(f"few trial groups (min {row.get('min_groups_per_gesture_2s')}/grasp)")
    if row.get("retained_pct", 100) < CRITERIA["min_retained_fraction_pct"]:
        reasons.append(f"only {row.get('retained_pct', 0):.0f}% retained")
    if row.get("coverage_cells_present", 40) < CRITERIA["min_coverage_cells"]:
        reasons.append(f"low condition coverage ({row.get('coverage_cells_present')}/40)")
    bad = row.get("flagged_channels") or []
    if len(bad) > CRITERIA["max_bad_channels"]:
        reasons.append(f"{len(bad)} bad channels {bad}")
    ratio = row.get("ratio_2s_100-200 Hz")
    if ratio is not None and ratio < CRITERIA["min_band_ratio_100_200"]:
        reasons.append(f"weak task contrast (100-200 Hz active/rest {ratio:.1f})")
    n_tr, n_det = row.get("onset_transitions"), row.get("onset_detected")
    if n_tr:
        rate = (n_det or 0) / n_tr
        lag = row.get("onset_lag_median_ms")
        if rate < CRITERIA["min_onset_detect_rate"]:
            reasons.append(f"EMG onset detected in only {rate:.0%} of transitions")
        elif lag is not None and abs(lag) > CRITERIA["max_abs_onset_lag_ms"]:
            reasons.append(f"label/EMG onset offset {lag:.0f} ms")
    return reasons


def channel_action(r):
    """keep / review / exclude for one channel row, with a reason."""
    if r["flag_high_amplitude"]:
        return "exclude", "implausibly high amplitude (probable artefact) - inspect raw traces"
    if r["known_electrode8_issue"]:
        return "keep (note)", "electrode 8: documented low-amplitude hardware issue; standardise per channel"
    reasons = []
    if r["flag_low_amplitude"]:
        reasons.append("very low amplitude")
    if r["flag_low_contrast"]:
        reasons.append(f"active/rest ratio {r['active_to_rest_ratio']:.1f} (little task modulation)")
    if reasons:
        return "review", "; ".join(reasons)
    return "keep", ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = ap.parse_args()

    base = args.root.resolve() / "Results" / "MDS1_audit"
    out = base / "cross_participant"
    out.mkdir(parents=True, exist_ok=True)

    subjects = sorted(p.name for p in base.iterdir()
                      if p.is_dir() and (p / "summary.json").exists())
    if not subjects:
        raise SystemExit(f"No summary.json files found under {base}. Run mds1_audit.py first.")
    print("Participants found:", ", ".join(subjects))

    summaries = [json.loads((base / s / "summary.json").read_text()) for s in subjects]
    pd.json_normalize(summaries, sep="_").to_csv(out / "participant_summary.csv", index=False)

    screen_rows = []
    for s in summaries:
        reasons = screen(s)
        n_tr = s.get("onset_transitions") or 0
        screen_rows.append({
            "subject": s["subject"],
            "status": "REVIEW" if reasons else "OK",
            "reasons": "; ".join(reasons),
            "n_channels": s.get("n_channels"),
            "layout": f"{s.get('n_proximal')} proximal + {s.get('n_distal')} distal",
            "retained_pct": round(s.get("retained_pct", np.nan), 2),
            "bad_channels": s.get("flagged_channels"),
            "excluded_channels_high_amplitude": s.get("high_amplitude_channels"),
            "known_issue_channels": s.get("known_issue_channels"),
            "ratio_100_200Hz": s.get("ratio_2s_100-200 Hz"),
            "onset_detect_rate": round((s.get("onset_detected") or 0) / n_tr, 2) if n_tr else None,
            "onset_lag_median_ms": s.get("onset_lag_median_ms"),
            # information only, not used by the screen:
            "baseline_lda_accuracy": s.get("baseline_lda_accuracy"),
            "baseline_rest_fraction": s.get("baseline_rest_fraction"),
            "baseline_lda_balanced_accuracy": s.get("baseline_lda_balanced_accuracy"),
        })
    pd.DataFrame(screen_rows).to_csv(out / "inclusion_screen.csv", index=False)

    chq = pd.concat([pd.read_csv(base / s / "channel_quality.csv").assign(subject=s)
                     for s in subjects], ignore_index=True)
    chq.to_csv(out / "channel_quality_all.csv", index=False)
    acts = chq.apply(channel_action, axis=1, result_type="expand")
    chq["action"], chq["reason"] = acts[0], acts[1]
    chq[["subject", "channel", "array", "standard_electrode", "mapping_certain", "active_rms_uV",
         "active_to_rest_ratio", "action", "reason"]].to_csv(out / "channel_decisions.csv", index=False)

    cov = pd.concat([pd.read_csv(base / s / "condition_coverage.csv").assign(subject=s)
                     for s in subjects], ignore_index=True)
    cov.to_csv(out / "coverage_all.csv", index=False)

    # ---- channel heatmaps, aligned by electrode position (proximal 1-8, distal 9-12)
    uncertain = sorted(chq.loc[~chq["mapping_certain"], "subject"].unique())
    rms = chq.pivot(index="subject", columns="standard_electrode", values="active_rms_uV") \
        .reindex(columns=range(1, 13))
    ratio = chq.pivot(index="subject", columns="standard_electrode", values="active_to_rest_ratio") \
        .reindex(columns=range(1, 13))
    ylabels = [f"{s}*" if s in uncertain else s for s in rms.index]

    fig, axes = plt.subplots(1, 2, figsize=(16, 0.45 * len(subjects) + 3.2))
    for ax, mat, title, cmap, use_log in (
        (axes[0], rms, "Active RMS (uV, log10 colour)", "viridis", True),
        (axes[1], ratio, "Active / rest RMS ratio", "magma", False),
    ):
        vals = np.log10(mat.values.astype(float)) if use_log else mat.values.astype(float)
        im = ax.imshow(vals, aspect="auto", cmap=cmap)
        ax.set_title(title)
        ax.set_xticks(range(12))
        ax.set_xticklabels([f"E{i}" + ("p" if i <= 8 else "d") for i in range(1, 13)], fontsize=8)
        ax.set_yticks(range(len(mat)))
        ax.set_yticklabels(ylabels)
        mid = (np.nanmin(vals) + np.nanmax(vals)) / 2
        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                if np.isfinite(vals[i, j]):
                    ax.text(j, i, f"{mat.values[i, j]:.1f}", ha="center", va="center",
                            color="white" if vals[i, j] < mid else "black", fontsize=6)
        ax.axvline(7.5, color="white", lw=2)      # proximal | distal
        fig.colorbar(im, ax=ax)
    note = "p = proximal ring, d = distal array.  * proximal electrode mapping assumed (see script header)." \
        if uncertain else "p = proximal ring, d = distal array."
    fig.text(0.01, 0.005, note, fontsize=8)
    plt.tight_layout(rect=(0, 0.02, 1, 1))
    plt.savefig(out / "channel_rms_heatmap.png", dpi=150)
    plt.close()

    # ---- overview bars
    flat = pd.json_normalize(summaries, sep="_")
    fig, axes = plt.subplots(1, 5, figsize=(21, 0.4 * len(subjects) + 3), sharey=True)
    y = np.arange(len(subjects))
    panels = [
        ("retained_pct", "Retained after exclusion (%)"),
        ("n_gaps", "Timestamp gaps"),
        ("min_groups_per_gesture_2s", "Min trial groups per grasp"),
        ("baseline_lda_accuracy", "LDA accuracy (plain)"),
        ("baseline_lda_balanced_accuracy", "LDA balanced accuracy"),
    ]
    for ax, (col, title) in zip(axes, panels):
        vals = flat[col].astype(float).to_numpy() if col in flat else np.full(len(subjects), np.nan)
        ax.barh(y, np.nan_to_num(vals))
        ax.set_title(title, fontsize=10)
        ax.grid(axis="x", alpha=0.3)
    if "baseline_rest_fraction" in flat:
        axes[3].axvline(float(flat["baseline_rest_fraction"].mean()), color="red", ls="--", lw=1)
        axes[3].text(0.01, -0.12, "dashed = always predict rest", transform=axes[3].transAxes,
                     fontsize=8, color="red")
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(subjects)
    axes[0].invert_yaxis()
    plt.tight_layout()
    plt.savefig(out / "participant_overview.png", dpi=150)
    plt.close()

    print("\nINCLUSION SCREEN (triage only, nobody is excluded automatically)")
    print(pd.DataFrame(screen_rows)[["subject", "status", "reasons"]].to_string(index=False))
    n_excl = int((chq["action"] == "exclude").sum())
    print(f"\nChannels recommended for exclusion: {n_excl}")
    print(chq.loc[chq["action"] == "exclude", ["subject", "channel", "standard_electrode",
                                                "active_rms_uV"]].to_string(index=False))
    print("\nSaved to:", out)


if __name__ == "__main__":
    main()

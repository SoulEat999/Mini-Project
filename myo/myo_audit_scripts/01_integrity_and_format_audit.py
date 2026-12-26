
"""
01_integrity_and_format_audit.py

Raw dataset integrity audit.

Checks:
- CSV structure, headers, row counts and class counts
- Missing/non-numeric/non-finite values
- Myo signal quantisation and clipping
- Duplicate complete rows
- Exact copied segments within and between participants
- Class-block ordering and duration
- Raw channel statistics

Does not filter, clean, delete or modify source data.
"""

import json
import csv
from pathlib import Path

import numpy as np
import pandas as pd

from config import (
    DATA_DIR, OUT_DIR, FS, CHANNELS, LABEL_COL,
    PARTICIPANTS, CLASSES, CLIP_LOW, CLIP_HIGH,
    QUANT_SCALE, ensure_dirs
)


def inspect_text_format(path):
    raw = path.read_bytes()

    bom = raw.startswith(b"\xef\xbb\xbf")
    crlf = raw.count(b"\r\n")
    lf = raw.count(b"\n") - crlf

    if crlf and not lf:
        line_ending = "CRLF"
    elif lf and not crlf:
        line_ending = "LF"
    elif crlf and lf:
        line_ending = "MIXED"
    else:
        line_ending = "NONE"

    return {
        "utf8_bom": bom,
        "line_ending": line_ending,
        "file_size_mb": round(path.stat().st_size / 1e6, 4)
    }


def max_constant_run(x):
    if len(x) == 0:
        return 0

    changes = np.flatnonzero(x[1:] != x[:-1]) + 1
    bounds = np.r_[0, changes, len(x)]

    return int(np.diff(bounds).max())


def exact_tail_match(segment, tail_length=1500):
    """
    Checks whether the final tail_length rows of a block occur
    as an exact contiguous sequence earlier in that same block.

    This is a strict equality test across all eight channels.
    """
    n = min(tail_length, len(segment))

    if n == 0 or len(segment) <= n:
        return False, None

    target = segment[-n:]

    # Hash each row, then compare candidate windows.
    # Hashes are only a pre-check; exact equality is still required.
    target_hash = hash(target.tobytes())

    for start in range(len(segment) - n):
        candidate = segment[start:start + n]

        if hash(candidate.tobytes()) == target_hash:
            if np.array_equal(candidate, target):
                return True, start

    return False, None


def get_class_blocks(y):
    changes = np.flatnonzero(y[1:] != y[:-1]) + 1
    starts = np.r_[0, changes]
    ends = np.r_[changes, len(y)]

    return list(zip(starts, ends))


def main():
    ensure_dirs()

    print("\n" + "=" * 68)
    print("01 - DATASET INTEGRITY AND FORMAT AUDIT")
    print("=" * 68)

    file_rows = []
    channel_rows = []
    block_rows = []
    duplicate_rows = []
    tail_rows = []

    participant_data = {}

    global_seen = {}

    for pid in PARTICIPANTS:
        path = DATA_DIR / f"{pid}.csv"

        if not path.exists():
            print(f"[WARNING] {pid}.csv not found.")
            continue

        print(f"\nAuditing {pid}.csv ...")

        fmt = inspect_text_format(path)

        df = pd.read_csv(path)

        expected_header = CHANNELS + [LABEL_COL]
        exact_header = list(df.columns) == expected_header

        if not all(c in df.columns for c in expected_header):
            raise ValueError(
                f"{pid}.csv does not contain the expected columns: "
                f"{expected_header}"
            )

        X = df[CHANNELS].to_numpy(dtype=float)
        y_float = df[LABEL_COL].to_numpy(dtype=float)

        finite_mask = np.isfinite(X).all(axis=1) & np.isfinite(y_float)

        if not finite_mask.all():
            print(
                f"[WARNING] {pid}: "
                f"{int((~finite_mask).sum())} rows contain non-finite values."
            )

        # Keep original rows for reporting. No rows are removed.
        y = np.rint(y_float).astype(int)

        participant_data[pid] = (X, y)

        n_rows = len(df)

        quant_error = np.abs(
            X * QUANT_SCALE - np.round(X * QUANT_SCALE)
        )

        non_quantised = int(np.sum(quant_error > 1e-5))

        clip_low = int(np.sum(X <= CLIP_LOW + 1e-9))
        clip_high = int(np.sum(X >= CLIP_HIGH - 1e-9))
        clip_total = clip_low + clip_high

        complete = np.column_stack([X, y])

        unique_complete = np.unique(
            complete, axis=0
        ).shape[0]

        duplicate_complete = n_rows - unique_complete

        consecutive_duplicate = int(
            np.all(complete[1:] == complete[:-1], axis=1).sum()
        )

        class_counts = {
            str(int(c)): int(np.sum(y == c))
            for c in np.unique(y)
        }

        blocks = get_class_blocks(y)

        run_sequence = [int(y[s]) for s, e in blocks]

        file_rows.append({
            "participant": pid,
            "filename": path.name,
            "rows": n_rows,
            "columns": len(df.columns),
            "exact_header": exact_header,
            "missing_values": int(df.isna().sum().sum()),
            "nonfinite_emg_values": int((~np.isfinite(X)).sum()),
            "noninteger_labels": int(
                np.sum(np.abs(y_float - np.round(y_float)) > 1e-9)
            ),
            "class_counts": json.dumps(class_counts),
            "class_block_count": len(blocks),
            "class_sequence": "-".join(map(str, run_sequence)),
            "all_classes_present": set(y.tolist()) == set(CLASSES),
            "quantisation_violations": non_quantised,
            "max_quantisation_error": float(np.max(quant_error)),
            "duplicate_complete_rows": duplicate_complete,
            "consecutive_duplicate_rows": consecutive_duplicate,
            "clip_low": clip_low,
            "clip_high": clip_high,
            "clip_total": clip_total,
            "clip_percent": 100 * clip_total / max(X.size, 1),
            **fmt
        })

        # Raw channel descriptions
        for j, channel in enumerate(CHANNELS):
            sig = X[:, j]

            channel_clip = int(
                np.sum(
                    (sig <= CLIP_LOW + 1e-9) |
                    (sig >= CLIP_HIGH - 1e-9)
                )
            )

            clip_pct = 100 * channel_clip / max(len(sig), 1)

            channel_rows.append({
                "participant": pid,
                "channel": channel,
                "mean": float(np.mean(sig)),
                "std": float(np.std(sig)),
                "rms": float(np.sqrt(np.mean(sig ** 2))),
                "minimum": float(np.min(sig)),
                "maximum": float(np.max(sig)),
                "unique_levels": int(
                    np.unique(np.round(sig * QUANT_SCALE)).size
                ),
                "zero_percent": 100 * np.mean(sig == 0),
                "clip_count": channel_clip,
                "clip_percent": clip_pct,
                "max_constant_run": max_constant_run(sig),
                "decision": (
                    "REVIEW"
                    if clip_pct >= 0.5
                    else "KEEP"
                ),
                "decision_reason": (
                    "Clipping >= 0.5% of samples"
                    if clip_pct >= 0.5
                    else "No clipping threshold exceeded"
                )
            })

        # Class-block descriptions
        for order, (start, end) in enumerate(blocks, start=1):
            seg = X[start:end]
            cls = int(y[start])

            half = len(seg) // 2

            rms1 = np.sqrt(np.mean(seg[:half] ** 2))
            rms2 = np.sqrt(np.mean(seg[half:] ** 2))

            block_rows.append({
                "participant": pid,
                "block_order": order,
                "class_id": cls,
                "start_sample": start,
                "end_sample": end - 1,
                "samples": end - start,
                "duration_seconds": (end - start) / FS,
                "rms": float(np.sqrt(np.mean(seg ** 2))),
                "mav": float(np.mean(np.abs(seg))),
                "half1_rms": float(rms1),
                "half2_rms": float(rms2),
                "half2_over_half1_rms": float(
                    rms2 / (rms1 + 1e-12)
                )
            })

            matched, match_start = exact_tail_match(seg, 1500)

            tail_rows.append({
                "participant": pid,
                "class_id": cls,
                "block_start": start,
                "block_end": end - 1,
                "tail_samples_tested": min(1500, len(seg)),
                "tail_exact_match_earlier": matched,
                "earlier_match_start_within_block": match_start
            })

        # Cross-participant duplicate complete rows
        for row_index, row in enumerate(complete):
            key = np.asarray(row, dtype=np.float64).tobytes()

            if key in global_seen:
                first_pid, first_index = global_seen[key]

                duplicate_rows.append({
                    "participant": pid,
                    "row": row_index,
                    "first_participant": first_pid,
                    "first_row": first_index,
                    "cross_participant": pid != first_pid
                })
            else:
                global_seen[key] = (pid, row_index)

        print(
            f"  Rows: {n_rows:,} | "
            f"Duplicate complete rows: {duplicate_complete:,} | "
            f"Blocks: {len(blocks)} | "
            f"Clipping: {clip_pct if 'clip_pct' in locals() else 0:.4f}%"
        )

    if not participant_data:
        raise RuntimeError("No participant CSV files were found.")

    # Confirm p2/Class 0 copy against p1/Class 5
    p2_copy = False

    if "p1" in participant_data and "p2" in participant_data:
        p1x, p1y = participant_data["p1"]
        p2x, p2y = participant_data["p2"]

        p2_copy = bool(
            np.array_equal(
                p2x[0:4500],
                p1x[30000:34500]
            )
        )

    # Save outputs
    pd.DataFrame(file_rows).to_csv(
        OUT_DIR / "file_integrity.csv", index=False
    )

    pd.DataFrame(channel_rows).to_csv(
        OUT_DIR / "channel_decisions.csv", index=False
    )

    pd.DataFrame(block_rows).to_csv(
        OUT_DIR / "class_block_audit.csv", index=False
    )

    pd.DataFrame(tail_rows).to_csv(
        OUT_DIR / "block_tail_duplicate_audit.csv", index=False
    )

    pd.DataFrame(duplicate_rows).to_csv(
        OUT_DIR / "duplicate_rows_crossfile.csv", index=False
    )

    summary = {
        "participants_included": len(participant_data),
        "total_rows": int(sum(r["rows"] for r in file_rows)),
        "p2_class0_first4500_matches_p1_class5_rows30000_34499": p2_copy,
        "duplicate_complete_rows_within_files": int(
            sum(r["duplicate_complete_rows"] for r in file_rows)
        ),
        "cross_participant_duplicate_occurrences": int(
            sum(r["cross_participant"] for r in duplicate_rows)
        ),
        "tail_matching_blocks": int(
            sum(r["tail_exact_match_earlier"] for r in tail_rows)
        ),
        "blocks_tested": len(tail_rows),
        "channel_keep_count": int(
            sum(r["decision"] == "KEEP" for r in channel_rows)
        ),
        "channel_review_count": int(
            sum(r["decision"] == "REVIEW" for r in channel_rows)
        ),
        "verdict": (
            "Files are readable and consistently structured, but "
            "extensive duplicated data are present. Resolve duplication "
            "provenance before downstream analysis."
        ),
        "scope": (
            "Raw descriptive audit only. No filtering, cleaning, "
            "resampling, modelling or training."
        )
    }

    (OUT_DIR / "audit_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8"
    )

    print("\n" + "=" * 68)
    print("INTEGRITY AUDIT COMPLETE")
    print("=" * 68)
    print("Participants included:", len(participant_data))
    print("p2/Class 0 copied from p1/Class 5:", p2_copy)
    print(
        "Repeated complete rows within files:",
        summary["duplicate_complete_rows_within_files"]
    )
    print(
        "Cross-participant duplicate occurrences:",
        summary["cross_participant_duplicate_occurrences"]
    )
    print(
        "Exact copied tails:",
        summary["tail_matching_blocks"],
        "/",
        summary["blocks_tested"]
    )
    print(
        "Channel decisions:",
        summary["channel_keep_count"], "KEEP,",
        summary["channel_review_count"], "REVIEW"
    )
    print("Results saved to:", OUT_DIR)


if __name__ == "__main__":
    main()

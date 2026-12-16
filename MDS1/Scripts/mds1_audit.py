"""
MDS1 (NinaPro DB10 / MeganePro) multi-participant audit
=======================================================

Generalises the S101 scripts (audit_recording, inspect_gaps, inspect_segment_quality,
inspect_short_segment_causes, verify_interrupted_segments, analyse_valid_data,
analyse_emg_quality, analyse_active_rest, analyse_gesture_frequency,
analyse_normalized_frequency, analyse_repetition_consistency,
analyse_condition_consistency) into ONE pass per participant.

Usage (from D:\\Mini Project\\Scripts):

    python mds1_audit.py --subjects S101 --check-s101     # reproduce the S101 report first
    python mds1_audit.py                                  # all of S101..S115
    python mds1_audit.py --subjects S102 S103             # selected participants
    python mds1_audit.py --no-figures --no-baseline       # fastest run

Outputs go to  <root>\\Results\\MDS1_audit\\<SID>\\  (existing Results files are untouched).

Nothing here modifies the raw .mat files.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
import warnings
import zlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view
from scipy.io import loadmat
from scipy.ndimage import uniform_filter1d
from scipy.signal import get_window, welch

trapz = getattr(np, "trapezoid", None) or np.trapz

# ==================================================
# CONFIGURATION (kept identical to the S101 scripts)
# ==================================================
DEFAULT_ROOT = Path(__file__).resolve().parents[1]
ALL_SUBJECTS = [f"S{i}" for i in range(101, 116)]

FS = 1926
CHANNELS = 12                    # default; overwritten per participant (S108 has 8, S115 has 11)
GAP_MULT = 2.5
EXCLUDE_REPS = (-3, -2)          # reobjectrepetition values the dataset authors advise removing
SHORT_FRAGMENT_S = 1.0

LONG_WIN, LONG_HOP = 2 * FS, FS  # 2 s Welch windows (as in the S101 report)
NPERSEG, NOVERLAP = 1024, 512
SHORT_WIN, SHORT_HOP = 400, 200  # ~208 ms windows, 50 % overlap (the planned classifier window)

BANDS = {
    "5-20 Hz": (5, 20),
    "20-50 Hz": (20, 50),
    "50-100 Hz": (50, 100),
    "100-200 Hz": (100, 200),
    "200-400 Hz": (200, 400),
    "400-900 Hz": (400, 900),
}
BAND_NAMES = list(BANDS)

META_FIELDS = [
    "regrasp", "regrasprepetition", "reobject", "reobjectpart",
    "reobjectrepetition", "reposition", "redynamic",
]
EXTRA_FIELDS = ["grasp"]          # original (stimulus) label, used for the alignment check
GROUP_FIELDS = [
    "gesture_id", "grasp_repetition", "object_id", "object_part_id",
    "object_repetition", "position", "movement_condition",
]
GRASP_NAMES = {
    0: "Rest / Background", 1: "Medium wrap", 2: "Lateral", 3: "Parallel extension",
    4: "Tripod grasp", 5: "Power sphere", 6: "Precision disk", 7: "Prismatic pinch",
    8: "Index finger extension", 9: "Adducted thumb", 10: "Prismatic four finger",
}

# Channel flag thresholds (adjust here if you want stricter/looser screening)
FLAG_LOW_AMPLITUDE = 0.10   # active RMS < 10 % of the median of the other channels
FLAG_LOW_CONTRAST = 1.5     # active/rest RMS ratio below this
FLAG_HIGH_RATIO = 6.0       # active RMS > 6x the median of the other channels ...
FLAG_HIGH_FLOOR_UV = 150.0  # ... AND above this absolute level (uV); avoids flagging ordinary strong muscles

# Reference values from the S101 report, used by --check-s101
S101_REFERENCE = {
    "n_samples": 8670522, "n_gaps": 49, "n_segments": 890,
    "n_active_segments": 457, "n_flagged_active": 112, "n_candidate_valid": 345,
    "n_short_fragments": 25, "n_groups_2s": 320,
    "excluded_samples": 2165486, "retained_samples": 6505036,
    "retained_active": 3134406, "retained_rest": 3370630,
    "label_diff_samples": 1079790,
    "psd_windows_rest_2s": 1261, "psd_windows_active_2s": 1145,
}
S101_REFERENCE_APPROX = {      # (value, tolerance)
    "est_fs": (1925.981, 0.01), "excess_gap_s": (885.421, 0.01),
    "ch8_active_rms_uV": (0.453, 0.001), "ch9_active_rms_uV": (42.147, 0.001),
    "ratio_2s_5-20 Hz": (2.51, 0.01), "ratio_2s_20-50 Hz": (11.70, 0.01),
    "ratio_2s_50-100 Hz": (16.66, 0.01), "ratio_2s_100-200 Hz": (18.91, 0.01),
    "ratio_2s_200-400 Hz": (16.06, 0.01), "ratio_2s_400-900 Hz": (5.51, 0.01),
}


# ==================================================
# SMALL HELPERS
# ==================================================
def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def crc32_of(path: Path, chunk: int = 1 << 24) -> str:
    crc = 0
    with open(path, "rb") as fh:
        while True:
            block = fh.read(chunk)
            if not block:
                break
            crc = zlib.crc32(block, crc)
    return f"{crc & 0xFFFFFFFF:08X}"


def read_sfv(path: Path) -> dict:
    table = {}
    if not path.exists():
        return table
    for line in path.read_text(errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith(";"):
            continue
        try:
            name, crc = line.rsplit(None, 1)
        except ValueError:
            continue
        table[name.strip().lower()] = crc.strip().upper()
    return table


def trap_weights(freqs: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """Weights w such that  w @ psd == np.trapz(psd[mask], freqs[mask])."""
    idx = np.flatnonzero((freqs >= lo) & (freqs <= hi))
    w = np.zeros(len(freqs))
    for a, b in zip(idx[:-1], idx[1:]):
        d = freqs[b] - freqs[a]
        w[a] += d / 2
        w[b] += d / 2
    return w


def band_matrix(freqs: np.ndarray) -> np.ndarray:
    return np.vstack([trap_weights(freqs, lo, hi) for lo, hi in BANDS.values()])


def jsonable(obj):
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return None if not np.isfinite(obj) else float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, float) and not np.isfinite(obj):
        return None
    raise TypeError(f"Not serialisable: {type(obj)}")


# ==================================================
# LOADING
# ==================================================
def load_subject(path: Path):
    need = ["emg", "ts"] + META_FIELDS + EXTRA_FIELDS
    data = loadmat(str(path), variable_names=need, squeeze_me=True)
    missing = [k for k in need if k not in data]
    if missing:
        raise KeyError(f"{path.name}: missing variables {missing}")

    emg = np.asarray(data["emg"])
    if emg.ndim != 2 or not (1 <= emg.shape[1] <= 12):
        raise ValueError(f"{path.name}: unexpected EMG shape {emg.shape}")
    ts = np.asarray(data["ts"], dtype=np.float64).ravel()
    meta = {k: np.asarray(data[k]).ravel().astype(np.int32) for k in META_FIELDS + EXTRA_FIELDS}

    lengths = {len(ts), len(emg)} | {len(v) for v in meta.values()}
    if len(lengths) != 1:
        raise ValueError(f"{path.name}: inconsistent lengths {lengths}")
    del data
    return emg, ts, meta


# ==================================================
# 1. TIMESTAMPS AND GAPS
# ==================================================
def timestamp_audit(ts, meta):
    dt = np.diff(ts)
    positive = dt[np.isfinite(dt) & (dt > 0)]
    median_dt = float(np.median(positive))
    gap_mask = dt > GAP_MULT * median_dt
    idx = np.flatnonzero(gap_mask)

    info = {
        "first_timestamp": float(ts[0]),
        "last_timestamp": float(ts[-1]),
        "elapsed_s": float(ts[-1] - ts[0]),
        "median_dt": median_dt,
        "est_fs": 1.0 / median_dt,
        "nonfinite_timestamps": int((~np.isfinite(ts)).sum()),
        "nonincreasing_intervals": int((dt <= 0).sum()),
        "n_gaps": int(len(idx)),
        "excess_gap_s": float(np.sum(dt[idx] - median_dt)),
        "longest_gap_s": float(dt[idx].max()) if len(idx) else 0.0,
    }

    left, right = idx, idx + 1
    gaps = pd.DataFrame({
        "left_sample_index": left, "right_sample_index": right,
        "timestamp_before": ts[left], "timestamp_after": ts[right],
        "interval_seconds": dt[idx], "interval_multiple": dt[idx] / median_dt,
        "estimated_missing_intervals": np.maximum(0, np.round(dt[idx] / median_dt).astype(int) - 1),
        "gesture_before": meta["regrasp"][left], "gesture_after": meta["regrasp"][right],
        "object_rep_before": meta["reobjectrepetition"][left],
        "object_rep_after": meta["reobjectrepetition"][right],
        "position_before": meta["reposition"][left], "position_after": meta["reposition"][right],
        "dynamic_before": meta["redynamic"][left], "dynamic_after": meta["redynamic"][right],
    })
    return median_dt, gap_mask, info, gaps


# ==================================================
# 2. SEGMENTS, GROUPS, SHORT FRAGMENTS, COVERAGE
# ==================================================
def build_segments(ts, meta, gap_mask):
    n = len(ts)
    boundary = np.zeros(n, dtype=bool)
    boundary[0] = True
    for field in META_FIELDS:
        v = meta[field]
        boundary[1:] |= v[1:] != v[:-1]
    boundary[1:] |= gap_mask

    starts = np.flatnonzero(boundary)
    ends = np.r_[starts[1:], n]
    gap_at = np.r_[False, gap_mask, False]       # gap_at[i] = gap between sample i-1 and i

    seg = pd.DataFrame({
        "segment_id": np.arange(len(starts)),
        "start_index": starts,
        "end_index_exclusive": ends,
        "samples": ends - starts,
        "duration_seconds": (ends - starts) / FS,
        "gesture_id": meta["regrasp"][starts],
        "grasp_repetition": meta["regrasprepetition"][starts],
        "object_id": meta["reobject"][starts],
        "object_part_id": meta["reobjectpart"][starts],
        "object_repetition": meta["reobjectrepetition"][starts],
        "position": meta["reposition"][starts],
        "movement_condition": meta["redynamic"][starts],
    })
    seg["gesture_name"] = seg["gesture_id"].map(GRASP_NAMES).fillna("Unknown")
    seg["recommended_exclusion"] = seg["object_repetition"].isin(EXCLUDE_REPS)
    seg["gap_before_start"] = gap_at[starts]
    seg["gap_after_end"] = gap_at[ends]

    active = seg["gesture_id"].between(1, 10)
    cand = seg[active & ~seg["recommended_exclusion"]]
    seg["group_id"] = -1
    if len(cand):
        seg.loc[cand.index, "group_id"] = cand.groupby(GROUP_FIELDS, sort=True).ngroup().to_numpy()
    return seg


def short_fragment_table(seg, ts, median_dt):
    cand = seg[
        seg["gesture_id"].between(1, 10) & ~seg["recommended_exclusion"]
        & (seg["duration_seconds"] < SHORT_FRAGMENT_S)
    ]
    rows = []
    for r in cand.itertuples(index=False):
        s, e = int(r.start_index), int(r.end_index_exclusive)
        start_gap = float(ts[s] - ts[s - 1]) if s > 0 else np.nan
        end_gap = float(ts[e] - ts[e - 1]) if e < len(ts) else np.nan
        nxt = seg.iloc[r.segment_id + 1] if r.segment_id + 1 < len(seg) else None
        same_key = bool(nxt is not None and all(int(getattr(r, f)) == int(nxt[f]) for f in GROUP_FIELDS))
        end_gap_flag = bool(np.isfinite(end_gap) and end_gap > GAP_MULT * median_dt)
        rows.append({
            "segment_id": r.segment_id, "gesture_id": r.gesture_id, "samples": r.samples,
            "duration_seconds": r.duration_seconds, "start_index": s, "end_index_exclusive": e,
            "start_gap_seconds": start_gap, "end_gap_seconds": end_gap,
            "end_gap_detected": end_gap_flag,
            "next_segment_duration_s": float(nxt["duration_seconds"]) if nxt is not None else np.nan,
            "next_segment_same_group_key": same_key,
            "confirmed_pre_gap_fragment": bool(same_key and end_gap_flag),
        })
    return pd.DataFrame(rows)


def coverage_table(seg):
    cand = seg[seg["gesture_id"].between(1, 10) & ~seg["recommended_exclusion"]]
    grid = pd.MultiIndex.from_product(
        [range(1, 11), [0, 1], [0, 1]], names=["gesture_id", "position", "movement_condition"]
    )
    cov = (
        cand.groupby(["gesture_id", "position", "movement_condition"])
        .agg(segments=("samples", "size"), samples=("samples", "sum"), groups=("group_id", "nunique"))
        .reindex(grid, fill_value=0)
        .reset_index()
    )
    cov["position_name"] = cov["position"].map({0: "Seated", 1: "Standing"})
    cov["movement_name"] = cov["movement_condition"].map({0: "Static", 1: "Dynamic"})
    cov["present"] = cov["groups"] > 0
    return cov


def label_tables(meta, valid):
    rows = []
    for name, field in (("regrasp", "regrasp"), ("grasp", "grasp")):
        labels = meta[field]
        for stage, arr in (("before_exclusion", labels), ("after_exclusion", labels[valid])):
            u, c = np.unique(arr, return_counts=True)
            for lab, cnt in zip(u, c):
                rows.append({
                    "variable": name, "stage": stage, "label": int(lab), "samples": int(cnt),
                    "duration_seconds": cnt / FS, "percentage": cnt / len(arr) * 100,
                })
    return pd.DataFrame(rows)


# ==================================================
# 3. CHANNEL LAYOUT, CHANNEL QUALITY AND ACTIVE/REST CONTRAST
# ==================================================
def channel_layout(n):
    """Electrode layout from the MDS1 paper (Usage Notes).

    Columns 1..8 = proximal ring, 9..12 = distal array of four. Amputees with a different count:
      S108 (8 columns)  : proximal ring only            -> columns 1..8 proximal
      S115 (11 columns) : 7 proximal + 4 distal         -> columns 1..7 proximal, 8..11 distal
    Distal electrodes always map to standard positions 9..12. For S115 the proximal columns
    cannot be tied to standard positions 1..8 (the paper does not say which one is missing),
    so mapping_certain is False for them.
    Rule is count-based and valid for the amputee group only (an able-bodied S024 has 11
    columns for a different reason).
    """
    n_prox = n if n <= 8 else n - 4
    rows = []
    for col in range(1, n + 1):
        if col <= n_prox:
            rows.append((col, "proximal", col, n_prox == 8))
        else:
            rows.append((col, "distal", 8 + (col - n_prox), True))
    return rows, n_prox
def channel_quality(emg, labels, valid):
    active_mask = (labels >= 1) & (labels <= 10) & valid
    rest_mask = (labels == 0) & valid
    if active_mask.sum() == 0 or rest_mask.sum() == 0:
        raise ValueError("No retained active or rest samples.")
    act, rest = emg[active_mask], emg[rest_mask]

    rows = []
    for ch in range(CHANNELS):
        a = act[:, ch].astype(np.float64) * 1e6
        r = rest[:, ch].astype(np.float64) * 1e6
        nf_a, nf_r = int((~np.isfinite(a)).sum()), int((~np.isfinite(r)).sum())
        a, r = a[np.isfinite(a)], r[np.isfinite(r)]
        abs_a = np.abs(a)
        rms_a, rms_r = float(np.sqrt(np.mean(a ** 2))), float(np.sqrt(np.mean(r ** 2)))
        ratio = rms_a / (rms_r + 1e-12)
        p99, mx = float(np.percentile(abs_a, 99)), float(abs_a.max())
        rows.append({
            "channel": ch + 1,
            "active_rms_uV": rms_a, "rest_rms_uV": rms_r,
            "active_to_rest_ratio": ratio, "active_to_rest_db": 20 * np.log10(ratio),
            "active_p99_uV": p99, "active_max_uV": mx, "max_to_p99": mx / (p99 + 1e-12),
            "zero_pct": float(np.mean(a == 0) * 100),
            "pct_at_max": float(np.mean(abs_a >= 0.999 * mx) * 100),
            "repeated_consecutive_pct": float(np.mean(np.diff(a) == 0) * 100),
            "nonfinite_active": nf_a, "nonfinite_rest": nf_r,
            "active_samples": len(a), "rest_samples": len(r),
        })
    df = pd.DataFrame(rows)

    layout, _ = channel_layout(CHANNELS)
    df["array"] = [r[1] for r in layout]
    df["standard_electrode"] = [r[2] for r in layout]
    df["mapping_certain"] = [r[3] for r in layout]

    rms = df["active_rms_uV"].to_numpy()
    others_median = np.array([np.median(np.delete(rms, i)) for i in range(CHANNELS)]) \
        if CHANNELS > 1 else rms.copy()
    df["flag_low_amplitude"] = rms < FLAG_LOW_AMPLITUDE * others_median
    df["flag_high_amplitude"] = (rms > FLAG_HIGH_RATIO * others_median) & (rms > FLAG_HIGH_FLOOR_UV)
    df["flag_low_contrast"] = df["active_to_rest_ratio"] < FLAG_LOW_CONTRAST
    # Electrode 8 is a documented hardware issue (low amplitude) -> reported, not counted as "bad"
    df["known_electrode8_issue"] = (
        (df["standard_electrode"] == 8) & df["mapping_certain"] & df["flag_low_amplitude"]
    )
    df["flag_bad"] = (
        df["flag_high_amplitude"] | df["flag_low_contrast"] | df["flag_low_amplitude"]
    ) & ~df["known_electrode8_issue"]

    n_a, n_r = df["active_samples"].to_numpy(), df["rest_samples"].to_numpy()
    scale = np.sqrt((df["active_rms_uV"] ** 2 * n_a + df["rest_rms_uV"] ** 2 * n_r) / (n_a + n_r))
    return df, scale.to_numpy(), int(active_mask.sum()), int(rest_mask.sum())


# ==================================================
# 4. SPECTRAL PASS (2 s Welch windows AND ~208 ms windows) + feature windows
# ==================================================
class Acc:
    """Accumulates band power per gesture and per candidate trial group."""

    def __init__(self, n_groups):
        nb = len(BANDS)
        self.g_sum = np.zeros((11, nb, CHANNELS))
        self.g_cnt = np.zeros(11, dtype=np.int64)
        self.grp_sum = np.zeros((n_groups, nb, CHANNELS))
        self.grp_cnt = np.zeros(n_groups, dtype=np.int64)

    def add(self, gesture, gid, bp):
        if len(bp) == 0:
            return
        s = bp.sum(axis=0)
        self.g_sum[gesture] += s
        self.g_cnt[gesture] += len(bp)
        if gid >= 0:
            self.grp_sum[gid] += s
            self.grp_cnt[gid] += len(bp)


def short_window_features(W, BS, win, wnorm, thr):
    """W: (nw, 12, SHORT_WIN) in uV. Returns band power (nw,6,12) and features (nw,48)."""
    Wd = W - W.mean(axis=-1, keepdims=True)
    X = np.fft.rfft(Wd * win, axis=-1)
    psd = (np.abs(X) ** 2) / wnorm
    psd[..., 1:-1] *= 2.0
    bp = np.einsum("bf,wcf->wbc", BS, psd)

    mav = np.abs(W).mean(axis=-1)
    d = np.diff(W, axis=-1)
    wl = np.abs(d).sum(axis=-1)
    t = thr[None, :, None]
    a, b = W[..., :-1], W[..., 1:]
    zc = ((a * b < 0) & (np.abs(a - b) >= t)).sum(axis=-1)
    d1, d2 = d[..., :-1], d[..., 1:]
    ssc = ((d1 * d2 < 0) & ((np.abs(d1) >= t) | (np.abs(d2) >= t))).sum(axis=-1)
    feats = np.concatenate([np.log(mav + 1e-6), np.log(wl + 1e-6), zc, ssc], axis=1)
    return bp, feats


def spectral_pass(emg, seg, n_groups, thr, want_windows):
    freqs_long = np.fft.rfftfreq(NPERSEG, 1 / FS)
    BL = band_matrix(freqs_long)
    freqs_short = np.fft.rfftfreq(SHORT_WIN, 1 / FS)
    BS = band_matrix(freqs_short)
    win = get_window("hann", SHORT_WIN)
    wnorm = FS * np.sum(win ** 2)

    accL, accS = Acc(n_groups), Acc(n_groups)
    feats, ys, gs = [], [], []

    for r in seg.itertuples(index=False):
        if r.recommended_exclusion or not (0 <= r.gesture_id <= 10) or r.samples < SHORT_WIN:
            continue
        x = emg[r.start_index:r.end_index_exclusive].astype(np.float64) * 1e6
        finite_all = bool(np.isfinite(x).all())
        n, gid = r.samples, int(r.group_id)

        if n >= LONG_WIN:
            bps = []
            for w0 in range(0, n - LONG_WIN + 1, LONG_HOP):
                xw = x[w0:w0 + LONG_WIN]
                if not finite_all and not np.isfinite(xw).all():
                    continue
                _, psd = welch(xw, fs=FS, window="hann", nperseg=NPERSEG, noverlap=NOVERLAP,
                               detrend="constant", scaling="density", axis=0)
                bps.append(BL @ psd)
            accL.add(r.gesture_id, gid, np.array(bps))

        views = sliding_window_view(x, SHORT_WIN, axis=0)[::SHORT_HOP]
        for b0 in range(0, views.shape[0], 512):
            W = np.array(views[b0:b0 + 512])
            if not finite_all:
                W = W[np.isfinite(W).all(axis=(1, 2))]
                if len(W) == 0:
                    continue
            bp, f = short_window_features(W, BS, win, wnorm, thr)
            accS.add(r.gesture_id, gid, bp)
            if want_windows:
                feats.append(f)
                ys.append(np.full(len(W), r.gesture_id))
                gs.append(np.full(len(W), gid if gid >= 0 else 1_000_000 + r.segment_id))

    windows = None
    if want_windows and feats:
        windows = (np.vstack(feats), np.concatenate(ys), np.concatenate(gs))
    return accL, accS, windows


def gesture_band_table(acc):
    rows = []
    for g in range(11):
        if acc.g_cnt[g] == 0:
            continue
        mean = acc.g_sum[g] / acc.g_cnt[g]
        for b, band in enumerate(BAND_NAMES):
            for ch in range(CHANNELS):
                rows.append({"gesture": g, "channel": ch + 1, "frequency_band": band,
                             "power_uV2": mean[b, ch], "window_count": int(acc.g_cnt[g])})
    return pd.DataFrame(rows)


def ratio_active_rest(acc):
    n_act = acc.g_cnt[1:].sum()
    if acc.g_cnt[0] == 0 or n_act == 0:
        return None
    active = acc.g_sum[1:].sum(axis=0) / n_act
    rest = acc.g_sum[0] / acc.g_cnt[0]
    ratio = active / np.maximum(rest, 1e-18)
    return {band: float(np.median(ratio[b])) for b, band in enumerate(BAND_NAMES)}


def _iqr_ratio(v):
    q25, med, q75 = np.percentile(v, [25, 50, 75], axis=0)
    iqr = q75 - q25
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(np.abs(med) > 1e-12, iqr / np.abs(med), np.nan)
    return q25, med, q75, iqr, ratio


def consistency_tables(acc, groups_df):
    keep = acc.grp_cnt > 0
    if keep.sum() == 0:
        return pd.DataFrame(), pd.DataFrame()
    ids = np.flatnonzero(keep)
    mean = acc.grp_sum[ids] / acc.grp_cnt[ids][:, None, None]
    meta = groups_df.set_index("group_id").loc[ids]

    rows = []
    for g in range(1, 11):
        sel = (meta["gesture_id"] == g).to_numpy()
        if sel.sum() == 0:
            continue
        q25, med, q75, iqr, ratio = _iqr_ratio(mean[sel])
        for b, band in enumerate(BAND_NAMES):
            for ch in range(CHANNELS):
                rows.append({"gesture": g, "frequency_band": band, "channel": ch + 1,
                             "candidate_trial_count": int(sel.sum()), "median_power": med[b, ch],
                             "q25_power": q25[b, ch], "q75_power": q75[b, ch],
                             "iqr_power": iqr[b, ch], "iqr_to_median": ratio[b, ch]})
    consistency = pd.DataFrame(rows)

    cond_rows = []
    keys = meta[["gesture_id", "position", "movement_condition"]].to_numpy()
    for key in {tuple(k) for k in keys}:
        sel = np.all(keys == np.array(key), axis=1)
        if sel.sum() < 3:
            continue
        ratio = _iqr_ratio(mean[sel])[4]
        cond_rows.append({"gesture": key[0], "position": key[1], "movement_condition": key[2],
                          "candidate_groups": int(sel.sum()),
                          "median_relative_variability": float(np.nanmedian(ratio))})
    cond = pd.DataFrame(cond_rows).sort_values(["gesture", "position", "movement_condition"]) \
        if cond_rows else pd.DataFrame()
    return consistency, cond


# ==================================================
# 5. LABEL TIMING: EMG onset vs realigned label vs original label
# ==================================================
def onset_analysis(emg, meta, seg):
    pre, post = int(0.8 * FS), int(1.5 * FS)
    sm, guard = max(1, int(0.05 * FS)), 4 * FS
    g = seg["gesture_id"].to_numpy()
    ex = seg["recommended_exclusion"].to_numpy()
    sa = seg["samples"].to_numpy()
    st = seg["start_index"].to_numpy()
    gb = seg["gap_before_start"].to_numpy()
    original, n = meta["grasp"], len(emg)

    rows = []
    for i in range(1, len(seg)):
        if not (1 <= g[i] <= 10 and not ex[i] and g[i - 1] == 0 and not ex[i - 1]
                and not gb[i] and sa[i - 1] >= pre and sa[i] >= post):
            continue
        t0 = int(st[i])
        x = np.abs(emg[t0 - pre:t0 + post].astype(np.float64)) * 1e6
        if not np.isfinite(x).all():
            continue
        env = uniform_filter1d(x, size=sm, axis=0, mode="nearest")
        t = (np.arange(len(env)) - pre) / FS
        base = (t >= -0.8) & (t < -0.4)
        mu, sd = env[base].mean(axis=0), env[base].std(axis=0) + 1e-9
        z = np.median((env - mu) / sd, axis=1)
        search = np.flatnonzero(t >= -0.4)
        above = (z[search] > 3.0).astype(np.int32)
        run = np.convolve(above, np.ones(sm, dtype=np.int32), mode="valid") >= sm
        hit = np.flatnonzero(run)
        onset_ms = float(1000 * t[search[hit[0]]]) if hit.size else np.nan

        lo, hi = max(0, t0 - guard), min(n, t0 + guard)
        go = original[lo:hi]
        trans = np.flatnonzero((go[1:] != 0) & (go[:-1] == 0)) + 1 + lo
        shift_ms = float((trans[np.argmin(np.abs(trans - t0))] - t0) / FS * 1000) if trans.size else np.nan

        rows.append({"segment_id": int(seg["segment_id"].iloc[i]), "gesture_id": int(g[i]),
                     "label_start_index": t0, "emg_onset_lag_ms": onset_ms,
                     "original_label_shift_ms": shift_ms})
    return pd.DataFrame(rows)


# ==================================================
# 6. QUICK FEASIBILITY BASELINE (exploratory)
# ==================================================
def run_baseline(X, y, groups):
    try:
        from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
        from sklearn.metrics import (accuracy_score, balanced_accuracy_score, confusion_matrix,
                                     f1_score, recall_score)
        from sklearn.model_selection import GroupKFold
        from sklearn.preprocessing import StandardScaler
    except ImportError:
        log("scikit-learn not installed - baseline skipped (pip install scikit-learn).")
        return None

    ok = np.isfinite(X).all(axis=1)
    X, y, groups = X[ok], y[ok], groups[ok]
    n_groups = len(np.unique(groups))
    if n_groups < 5 or len(np.unique(y)) < 2:
        return None

    pred = np.full(len(y), -1)
    folds = []
    for k, (tr, te) in enumerate(GroupKFold(n_splits=5).split(X, y, groups)):
        scaler = StandardScaler().fit(X[tr])
        classes = np.unique(y[tr])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            lda = LinearDiscriminantAnalysis(priors=np.full(len(classes), 1 / len(classes)))
            lda.fit(scaler.transform(X[tr]), y[tr])
            pred[te] = lda.predict(scaler.transform(X[te]))
        folds.append({"fold": k + 1, "test_windows": int(len(te)),
                      "accuracy": accuracy_score(y[te], pred[te]),
                      "balanced_accuracy": balanced_accuracy_score(y[te], pred[te]),
                      "macro_f1": f1_score(y[te], pred[te], average="macro")})

    labels = list(range(11))
    cm = confusion_matrix(y, pred, labels=labels)
    recall = recall_score(y, pred, labels=labels, average=None, zero_division=0)
    return {
        "folds": pd.DataFrame(folds),
        "confusion": pd.DataFrame(cm, index=[f"true_{l}" for l in labels],
                                  columns=[f"pred_{l}" for l in labels]),
        "per_class_recall": pd.DataFrame({"label": labels, "recall": recall}),
        "accuracy": float(accuracy_score(y, pred)),
        "rest_fraction": float(np.mean(y == 0)),     # accuracy of always predicting "rest"
        "balanced_accuracy": float(balanced_accuracy_score(y, pred)),
        "macro_f1": float(f1_score(y, pred, average="macro")),
        "n_windows": int(len(y)),
    }


# ==================================================
# FIGURES
# ==================================================
def fig_normalised(gb, title, out):
    fig, axes = plt.subplots(2, 3, figsize=(19, 11))
    fig.suptitle(title, fontsize=16)
    for ax, band in zip(axes.flat, BAND_NAMES):
        sub = gb[(gb["frequency_band"] == band) & gb["gesture"].between(1, 10)]
        m = sub.pivot(index="gesture", columns="channel", values="power_uV2").sort_index()
        norm = np.log2(np.maximum(m, 1e-12) / np.maximum(m.median(axis=0), 1e-12))
        im = ax.imshow(norm.values, aspect="auto", cmap="coolwarm", vmin=-2, vmax=2)
        ax.set_title(band)
        ax.set_xlabel("EMG Channel")
        ax.set_ylabel("Grasp")
        ax.set_xticks(range(CHANNELS))
        ax.set_xticklabels([f"CH{i}" for i in range(1, CHANNELS + 1)], fontsize=8)
        ax.set_yticks(range(len(m)))
        ax.set_yticklabels([f"Grasp {i}" for i in m.index])
        fig.colorbar(im, ax=ax, label="Log2 power / channel median")
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()


def fig_variability(cons, title, out):
    fig, axes = plt.subplots(2, 3, figsize=(17, 10))
    fig.suptitle(title, fontsize=16)
    for ax, band in zip(axes.flat, BAND_NAMES):
        m = cons[cons["frequency_band"] == band].pivot(
            index="gesture", columns="channel", values="iqr_to_median").sort_index()
        im = ax.imshow(m.values, aspect="auto", interpolation="nearest")
        ax.set_title(band)
        ax.set_xlabel("EMG Channel")
        ax.set_ylabel("Grasp")
        ax.set_xticks(range(CHANNELS))
        ax.set_xticklabels([f"CH{i}" for i in range(1, CHANNELS + 1)], fontsize=8)
        ax.set_yticks(range(len(m)))
        ax.set_yticklabels([f"Grasp {i}" for i in m.index])
        fig.colorbar(im, ax=ax, label="IQR / Median Power")
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()


# ==================================================
# ONE PARTICIPANT
# ==================================================
def audit_subject(sid, root, args):
    global CHANNELS
    t_start = time.time()
    path = root / "Raw_Data" / "MDS1" / f"{sid}_ex1.mat"
    if not path.exists():
        raise FileNotFoundError(path)
    out = root / "Results" / "MDS1_audit" / sid
    out.mkdir(parents=True, exist_ok=True)
    S = {"subject": sid, "file": path.name, "file_size_gb": path.stat().st_size / 1024 ** 3}

    # ---- checksum
    expected = read_sfv(root / "Raw_Data" / "DatasetContentCRC.sfv").get(path.name.lower())
    S["crc_expected"] = expected
    if args.skip_crc:
        S["crc_actual"], S["crc_ok"] = None, None
    else:
        log(f"{sid}: computing CRC32 ...")
        S["crc_actual"] = crc32_of(path)
        S["crc_ok"] = (S["crc_actual"] == expected) if expected else None
        log(f"{sid}: CRC {S['crc_actual']} (expected {expected}) -> {S['crc_ok']}")

    # ---- load
    log(f"{sid}: loading ...")
    emg, ts, meta = load_subject(path)
    CHANNELS = int(emg.shape[1])      # participants do not all have 12 electrodes
    S["n_samples"], S["n_channels"] = int(emg.shape[0]), CHANNELS
    if CHANNELS != 12:
        log(f"{sid}: NOTE - {CHANNELS} EMG channels (not 12); channel numbers are positional")

    # ---- timing
    median_dt, gap_mask, tinfo, gaps = timestamp_audit(ts, meta)
    S.update(tinfo)
    gaps.to_csv(out / "timestamp_gaps.csv", index=False)

    # ---- labels / exclusion
    valid = ~np.isin(meta["reobjectrepetition"], EXCLUDE_REPS)
    labels = meta["regrasp"]
    S["excluded_samples"] = int((~valid).sum())
    S["excluded_pct"] = S["excluded_samples"] / S["n_samples"] * 100
    S["retained_samples"] = int(valid.sum())
    S["retained_pct"] = 100 - S["excluded_pct"]
    S["retained_active"] = int(((labels >= 1) & (labels <= 10) & valid).sum())
    S["retained_rest"] = int(((labels == 0) & valid).sum())
    active_total = int(((labels >= 1) & (labels <= 10)).sum())
    S["active_samples_in_excluded"] = int(((labels >= 1) & (labels <= 10) & ~valid).sum())
    S["active_excluded_pct_of_active"] = S["active_samples_in_excluded"] / max(active_total, 1) * 100
    S["label_diff_samples"] = int((meta["grasp"] != labels).sum())
    S["label_diff_pct"] = S["label_diff_samples"] / S["n_samples"] * 100
    counts = {int(k): int(((labels == k) & valid).sum()) for k in range(11)}
    S["retained_class_samples"] = counts
    act_counts = [counts[k] for k in range(1, 11)]
    S["classes_missing"] = [k for k in range(1, 11) if counts[k] == 0]
    S["active_class_min_max_ratio"] = (min(act_counts) / max(act_counts)) if max(act_counts) else None
    label_tables(meta, valid).to_csv(out / "label_distribution.csv", index=False)

    # ---- segments / groups / fragments / coverage
    seg = build_segments(ts, meta, gap_mask)
    seg.to_csv(out / "segments.csv", index=False)
    active_seg = seg["gesture_id"].between(1, 10)
    cand = seg[active_seg & ~seg["recommended_exclusion"]]
    S["n_segments"] = int(len(seg))
    S["n_active_segments"] = int(active_seg.sum())
    S["n_flagged_active"] = int((active_seg & seg["recommended_exclusion"]).sum())
    S["n_candidate_valid"] = int(len(cand))
    S["n_rest_segments"] = int((seg["gesture_id"] == 0).sum())
    S["segment_duration_median_s"] = float(cand["duration_seconds"].median()) if len(cand) else None

    frag = short_fragment_table(seg, ts, median_dt)
    frag.to_csv(out / "short_fragments.csv", index=False)
    S["n_short_fragments"] = int(len(frag))
    S["n_short_confirmed"] = int(frag["confirmed_pre_gap_fragment"].sum()) if len(frag) else 0

    cov = coverage_table(seg)
    cov.to_csv(out / "condition_coverage.csv", index=False)
    S["coverage_cells_present"] = int(cov["present"].sum())

    n_groups = int(cand["group_id"].nunique()) if len(cand) else 0
    groups_df = (cand.groupby("group_id")
                 .agg(gesture_id=("gesture_id", "first"), grasp_repetition=("grasp_repetition", "first"),
                      object_id=("object_id", "first"), object_part_id=("object_part_id", "first"),
                      object_repetition=("object_repetition", "first"), position=("position", "first"),
                      movement_condition=("movement_condition", "first"),
                      chunks=("samples", "size"), samples=("samples", "sum"))
                 .reset_index()) if n_groups else pd.DataFrame(columns=["group_id", "gesture_id"])
    S["n_groups_total"] = n_groups

    # ---- channel quality
    log(f"{sid}: channel quality ...")
    chq, thr_scale, n_act, n_rest = channel_quality(emg, labels, valid)
    chq.to_csv(out / "channel_quality.csv", index=False)
    _, n_prox = channel_layout(CHANNELS)
    S["n_proximal"], S["n_distal"] = int(n_prox), int(CHANNELS - n_prox)
    S["layout_mapping_certain"] = bool(chq["mapping_certain"].all())
    S["flagged_channels"] = [int(c) for c in chq.loc[chq["flag_bad"], "channel"]]
    S["known_issue_channels"] = [int(c) for c in chq.loc[chq["known_electrode8_issue"], "channel"]]
    S["high_amplitude_channels"] = [int(c) for c in chq.loc[chq["flag_high_amplitude"], "channel"]]
    S["low_amplitude_channels"] = [int(c) for c in chq.loc[chq["flag_low_amplitude"], "channel"]]
    S["low_contrast_channels"] = [int(c) for c in chq.loc[chq["flag_low_contrast"], "channel"]]
    for ch_no in (8, 9):
        hit = chq.loc[chq["channel"] == ch_no, "active_rms_uV"]
        S[f"ch{ch_no}_active_rms_uV"] = float(hit.iloc[0]) if len(hit) else None

    # ---- spectral pass
    log(f"{sid}: spectral windows (2 s Welch + 208 ms) ...")
    accL, accS, windows = spectral_pass(emg, seg, n_groups, 0.05 * thr_scale, not args.no_baseline)
    S["psd_windows_rest_2s"] = int(accL.g_cnt[0])
    S["psd_windows_active_2s"] = int(accL.g_cnt[1:].sum())
    S["windows_rest_208ms"] = int(accS.g_cnt[0])
    S["windows_active_208ms"] = int(accS.g_cnt[1:].sum())
    S["n_groups_2s"] = int((accL.grp_cnt > 0).sum())
    S["n_groups_208ms"] = int((accS.grp_cnt > 0).sum())

    gpg = {}
    if n_groups:
        for g in range(1, 11):
            ids = groups_df.loc[groups_df["gesture_id"] == g, "group_id"].to_numpy()
            gpg[str(g)] = int((accL.grp_cnt[ids] > 0).sum())
    S["groups_per_gesture_2s"] = gpg
    S["min_groups_per_gesture_2s"] = min(gpg.values()) if gpg else 0

    for tag, acc in (("2s", accL), ("208ms", accS)):
        gb = gesture_band_table(acc)
        gb.to_csv(out / f"gesture_band_power_{tag}.csv", index=False)
        cons, cond = consistency_tables(acc, groups_df) if n_groups else (pd.DataFrame(), pd.DataFrame())
        cons.to_csv(out / f"repetition_consistency_{tag}.csv", index=False)
        cond.to_csv(out / f"condition_variability_{tag}.csv", index=False)
        ratios = ratio_active_rest(acc)
        if ratios:
            for band, v in ratios.items():
                S[f"ratio_{tag}_{band}"] = v
        if len(cons):
            per_g = cons.groupby("gesture")["iqr_to_median"].median()
            per_g.rename("median_iqr_to_median").to_csv(out / f"variability_by_gesture_{tag}.csv")
            S[f"variability_median_{tag}"] = float(per_g.median())
        if not args.no_figures and len(gb) and len(cons):
            fig_normalised(gb, f"{sid} - Channel-Normalised Frequency Patterns ({tag} windows)",
                           out / f"normalised_frequency_{tag}.png")
            fig_variability(cons, f"{sid} - Between-Trial Spectral Variability ({tag} windows)",
                            out / f"repetition_consistency_{tag}.png")
    if n_groups:
        tg = groups_df.copy()
        tg["windows_2s"] = accL.grp_cnt[tg["group_id"].to_numpy()]
        tg["windows_208ms"] = accS.grp_cnt[tg["group_id"].to_numpy()]
        tg.to_csv(out / "trial_groups.csv", index=False)

    # ---- label timing
    log(f"{sid}: label/EMG onset timing ...")
    onset = onset_analysis(emg, meta, seg)
    onset.to_csv(out / "onset_alignment.csv", index=False)
    S["onset_transitions"] = int(len(onset))
    if len(onset):
        lag = onset["emg_onset_lag_ms"].dropna()
        S["onset_detected"] = int(len(lag))
        if len(lag):
            S["onset_lag_median_ms"] = float(lag.median())
            S["onset_lag_iqr_ms"] = float(lag.quantile(0.75) - lag.quantile(0.25))
        shift = onset["original_label_shift_ms"].dropna()
        if len(shift):
            S["original_label_shift_median_ms"] = float(shift.median())

    # ---- baseline
    if windows is not None:
        log(f"{sid}: LDA feasibility baseline (grouped 5-fold) ...")
        base = run_baseline(*windows)
        if base:
            base["folds"].to_csv(out / "baseline_lda_folds.csv", index=False)
            base["confusion"].to_csv(out / "baseline_lda_confusion.csv")
            base["per_class_recall"].to_csv(out / "baseline_lda_per_class_recall.csv", index=False)
            S["baseline_lda_accuracy"] = base["accuracy"]
            S["baseline_rest_fraction"] = base["rest_fraction"]
            S["baseline_lda_balanced_accuracy"] = base["balanced_accuracy"]
            S["baseline_lda_macro_f1"] = base["macro_f1"]
            S["baseline_lda_windows"] = base["n_windows"]

    S["runtime_s"] = time.time() - t_start
    with open(out / "summary.json", "w") as fh:
        json.dump(S, fh, indent=2, default=jsonable)
    log(f"{sid}: done in {S['runtime_s']:.0f} s -> {out}")
    return S


# ==================================================
# S101 REPRODUCTION CHECK
# ==================================================
def check_s101(S, root):
    rows = []
    for key, ref in S101_REFERENCE.items():
        rows.append({"metric": key, "reference": ref, "computed": S.get(key), "pass": S.get(key) == ref})
    for key, (ref, tol) in S101_REFERENCE_APPROX.items():
        val = S.get(key)
        rows.append({"metric": key, "reference": ref, "computed": val,
                     "pass": val is not None and abs(val - ref) <= tol})
    rows.append({"metric": "crc32", "reference": "05B497F7", "computed": S.get("crc_actual"),
                 "pass": S.get("crc_actual") == "05B497F7" if S.get("crc_actual") else None})
    df = pd.DataFrame(rows)
    out = root / "Results" / "MDS1_audit" / "S101" / "s101_reproduction_check.csv"
    df.to_csv(out, index=False)
    print("\n" + "=" * 70 + "\nS101 REPRODUCTION CHECK\n" + "=" * 70)
    print(df.to_string(index=False))
    failed = df["pass"] == False  # noqa: E712
    print(f"\n{int((~failed).sum())}/{len(df)} checks passed" + ("" if not failed.any() else
          "  <-- investigate the FALSE rows before running other participants"))


# ==================================================
# MAIN
# ==================================================
def main():
    ap = argparse.ArgumentParser(description="MDS1 per-participant audit")
    ap.add_argument("--subjects", nargs="*", default=ALL_SUBJECTS, help="e.g. S101 S102 (default: S101..S115)")
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="project root (contains Raw_Data and Results)")
    ap.add_argument("--skip-crc", action="store_true", help="skip CRC32 verification")
    ap.add_argument("--no-figures", action="store_true")
    ap.add_argument("--no-baseline", action="store_true", help="skip the LDA feasibility baseline")
    ap.add_argument("--skip-existing", action="store_true", help="skip participants that already have summary.json")
    ap.add_argument("--check-s101", action="store_true", help="compare S101 results with the audit report")
    args = ap.parse_args()

    root = args.root.resolve()
    log(f"Project root: {root}")
    done, failed = [], []
    s101_summary = None
    for sid in args.subjects:
        if args.skip_existing and (root / "Results" / "MDS1_audit" / sid / "summary.json").exists():
            log(f"{sid}: already audited, skipping")
            continue
        try:
            summary = audit_subject(sid, root, args)
            done.append(sid)
            if sid == "S101":
                s101_summary = summary
        except Exception as exc:  # keep going so one bad file doesn't stop the batch
            failed.append((sid, repr(exc)))
            log(f"{sid}: FAILED -> {exc!r}")
            traceback.print_exc()

    if args.check_s101 and s101_summary is not None:
        check_s101(s101_summary, root)

    print("\n" + "=" * 70)
    print("Completed:", ", ".join(done) or "none")
    if failed:
        print("Failed   :")
        for sid, err in failed:
            print(f"  {sid}: {err}")
    print("Next: python compare_participants.py")


if __name__ == "__main__":
    main()

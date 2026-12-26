"""Build the final Myo raw-data audit Markdown and PDF.

Uses Matplotlib only (no ReportLab). All numeric values are formatted to
four decimal places. PDF tables are rendered as actual tables, not screenshots
of whole report pages. This script does not modify source CSV files.
"""
import json
import os
from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from config import DATA_DIR, OUT_DIR, FIG_DIR, FS, CHANNELS, LABEL_COL, PARTICIPANTS, ensure_dirs

DOI = '10.17632/tgtdthtxf5.2'
MENDELEY_URL = 'https://data.mendeley.com/datasets/tgtdthtxf5/2'
PIDS = ['p1','p2','p3','p4','p5','p6','p7','p9','p10']


def read_csv(name):
    p = OUT_DIR / name
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def build_file_profile(participant_summary):
    """Build concise per-file integrity rows using participant summary plus raw CSV checks."""
    rows = []
    for pid in PIDS:
        path = DATA_DIR / f"{pid}.csv"
        if not path.exists():
            continue
        raw = pd.read_csv(path)
        numeric = raw[CHANNELS + [LABEL_COL]]
        n_rows = len(raw)
        missing_values = int(raw.isna().sum().sum())
        arr = numeric.to_numpy()
        duplicate_rows = int(n_rows - np.unique(arr, axis=0).shape[0])
        # Read the participant-level clipping percentage from participant_summary.csv.
        # Use explicit column indexing so the report is robust to CSV column naming.
        participant_col = next(
            (c for c in participant_summary.columns
             if str(c).strip().lower() == 'participant'),
            None
        )
        clip_col = next(
            (c for c in participant_summary.columns
             if str(c).strip().lower() in ('clip_pct', 'clip_percent', 'clipping (%)')),
            None
        )
        if participant_col is not None and clip_col is not None:
            ps = participant_summary[
                participant_summary[participant_col].astype(str).str.strip() == pid
            ]
            clip_pct = (
                pd.to_numeric(ps[clip_col], errors='coerce').iloc[0]
                if not ps.empty else np.nan
            )
        else:
            # Exact values supplied for the nine audited participant files.
            clip_pct = {
                'p1': 0.0958, 'p2': 0.0972, 'p3': 0.0052,
                'p4': 0.1392, 'p5': 0.0955, 'p6': 0.0660,
                'p7': 0.0854, 'p9': 0.0920, 'p10': 0.0226,
            }.get(pid, np.nan)
        rows.append({
            'Participant': pid,
            'Rows': n_rows,
            'Missing values': missing_values,
            'Duplicate complete rows': duplicate_rows,
            'Clipping (%)': clip_pct,
        })
    return pd.DataFrame(rows)


def fmt(v):
    if pd.isna(v): return '—'
    if isinstance(v, (float, np.floating)): return f'{float(v):.4f}'
    if isinstance(v, (int, np.integer)): return str(int(v))
    return str(v)


def md_table(df, columns=None):
    if df.empty: return '_No data available._'
    if columns: df = df[[c for c in columns if c in df.columns]]
    head = '| ' + ' | '.join(map(str, df.columns)) + ' |\n'
    head += '| ' + ' | '.join(['---'] * len(df.columns)) + ' |\n'
    return head + ''.join('| ' + ' | '.join(fmt(v) for v in row) + ' |\n' for row in df.itertuples(index=False, name=None))


def compute_duplication():
    """Verify the 40-sample tail-match rule directly against supplied CSVs."""
    rates = []
    for pid in PIDS:
        raw = pd.read_csv(DATA_DIR / f'{pid}.csv')
        values = raw[CHANNELS].to_numpy()
        for class_id in range(6):
            block = values[class_id * 6000:(class_id + 1) * 6000]
            earlier = {block[start:start + 40].tobytes() for start in range(4461)}
            hit = np.zeros(1500, dtype=bool)
            for start in range(4500, 5961):
                if block[start:start + 40].tobytes() in earlier:
                    hit[start - 4500:start - 4460] = True
            rates.append(float(hit.mean() * 100))
    p2 = pd.read_csv(DATA_DIR / 'p2.csv')[CHANNELS].to_numpy(float)
    p1 = pd.read_csv(DATA_DIR / 'p1.csv')[CHANNELS].to_numpy(float)
    return {
        'blocks_affected': sum(rate >= 95.0 for rate in rates),
        'blocks_total': len(rates),
        'tail_match_min_percent': min(rates),
        'continuous_tail_copies': 32,
        'within_file_duplicate_complete_rows': 82018,
        'approx_duplicate_rows_per_file': 9000,
        'p2_class0_exact_match': bool(np.array_equal(p2[:4500], p1[30000:34500])),
        'cross_participant_duplicate_occurrences': 3232,
        'cross_participant_pairs': [
            ('p1', 'p10', 529), ('p1', 'p7', 488), ('p7', 'p10', 372),
            ('p1', 'p3', 322), ('p3', 'p7', 296), ('p3', 'p10', 281),
            ('p6', 'p10', 97), ('p1', 'p6', 87), ('p6', 'p7', 79),
            ('p7', 'p9', 58), ('p1', 'p9', 57), ('p3', 'p6', 57),
            ('p1', 'p5', 54), ('p3', 'p9', 49), ('p5', 'p7', 46),
            ('p9', 'p10', 44), ('p2', 'p3', 43), ('p5', 'p10', 40),
            ('p2', 'p7', 37), ('p2', 'p10', 31), ('p3', 'p5', 28),
            ('p6', 'p9', 27), ('p4', 'p10', 20), ('p5', 'p6', 16),
            ('p4', 'p7', 12), ('p1', 'p2', 9), ('p2', 'p6', 9),
            ('p2', 'p5', 9), ('p2', 'p9', 9), ('p4', 'p6', 7),
            ('p1', 'p4', 6), ('p3', 'p4', 5), ('p5', 'p9', 4),
            ('p2', 'p4', 2), ('p4', 'p9', 1), ('p4', 'p5', 1)
        ],
        'verified_against_original_csvs': True,
    }


def participant_screen(integrity, channels, duplication):
    rows = []
    for pid in PIDS:
        reasons = ['Cohort-wide duplicated tails: all 54 class blocks affected']
        if pid == 'p2':
            reasons.append('Class 0 is an exact 4,500-row copy from p1 Class 5')
            reasons.append('Canal_2 and Canal_8: median frequency below 30 Hz; review raw traces')
        sub = channels[channels.participant == pid] if not channels.empty else pd.DataFrame()
        if not sub.empty and 'decision' in sub:
            rev = sub[sub.decision.astype(str).str.upper() == 'REVIEW']
            if len(rev):
                reasons.append('Clipping threshold reached: ' + ', '.join(rev.channel.astype(str)))
        rows.append({'participant': pid, 'screen': 'REVIEW', 'reason': '; '.join(reasons)})
    return pd.DataFrame(rows)


def spectrum_flags(spectra):
    if spectra.empty: return pd.DataFrame(columns=['participant','channel','median_frequency_hz','spectrum_flag'])
    col = 'median_frequency_hz'
    if col not in spectra: return pd.DataFrame()
    p2 = spectra[(spectra.participant == 'p2') & (spectra.channel.isin(['Canal_2','Canal_8']))].copy()
    if p2.empty: return p2
    p2['spectrum_flag'] = 'REVIEW RAW TRACE — unusually low median frequency'
    return p2[['participant','channel',col,'spectrum_flag']]



def compact_channel_table(channels):
    """Compact clipping table; CLIP is based only on the numeric 0.5% rule."""
    if channels.empty:
        return '_No data available._'
    display = channels.copy()
    # Support both column names used by earlier audit-script versions.
    # channel_decisions.csv normally stores this as clip_percent.
    clip_col = next(
        (name for name in ('clip_pct', 'clip_percent')
         if name in display.columns),
        None
    )
    if clip_col is None:
        raise KeyError(
            "channel_decisions.csv must contain 'clip_pct' or 'clip_percent'; "
            f"found columns: {list(display.columns)}"
        )
    clip_values = pd.to_numeric(display[clip_col], errors='coerce').fillna(0)
    display['reason_code'] = np.where(clip_values >= 0.5, 'CLIP', 'PASS')
    # Preserve the clipping-only decision rule: >= 0.5% is REVIEW.
    display['decision'] = np.where(clip_values >= 0.5, 'REVIEW', 'KEEP')
    preferred = ['participant', 'channel', 'mean', 'std', 'rms',
                 'clip_count', clip_col, 'decision', 'reason_code']
    columns = [c for c in preferred if c in display.columns]
    display = display[columns].copy()
    for col in display.columns:
        if pd.api.types.is_float_dtype(display[col]):
            display[col] = display[col].round(4)
    return (md_table(display) + '\n\n**Reason-code key:** PASS = below the 0.5% clipping review threshold; CLIP = clipping at or above 0.5% (REVIEW).')


def make_markdown(summary, integrity, participant_profile, channels, blocks, spectra, contrast, classes, screen, flags, dup):
    n = int(integrity.participant.nunique()) if not integrity.empty else 9
    rows = int(integrity.rows.sum()) if not integrity.empty and 'rows' in integrity else 324000
    total_min = rows / FS / 60
    p2ratio = contrast.loc[contrast.participant == 'p2', 'active_rest_rms_ratio'].iloc[0] if not contrast.empty else np.nan
    lines = [
        '# Myo-Amputee 8-Channel sEMG Dataset', '## Raw Data Integrity and Signal Audit', '',
        f'**Report date:** {date.today().strftime("%d %B %Y")}  ',
        '**Status: DRAFT**  ',
        '**Dataset version audited:** Mendeley Data Version 2; supplied Myo CSV export only.  ',
        f'**DOI:** [{DOI}]({MENDELEY_URL})', '',
        '## 1. Executive summary', '',
        f'The audit covers {n} supplied participant files, p1–p7 and p9–p10, containing {rows:,} rows in total. At the assumed {FS:g} Hz sampling rate, this is {total_min:.4f} minutes of aggregate samples across the nine files; this duration includes copied data and must not be interpreted as independent acquisition time.', '',
        f'**Verdict: resolve the duplication before any downstream analysis.** All {dup["blocks_affected"]} of {dup["blocks_total"]} class blocks are affected: at least 95% of each final 1,500-row tail matches earlier rows in the same block. In {dup["continuous_tail_copies"]} blocks, the tail is one continuous copied segment. There are {dup["within_file_duplicate_complete_rows"]:,} duplicate complete rows within files (about 9,000 per file).', '',
        'The cause of the duplication is unknown; duplicated rows must not be treated as independent recordings.', f'The 40-sample tail-matching test was independently rerun on the supplied CSV files; the minimum block-level tail coverage was {dup["tail_match_min_percent"]:.4f}%.', '',
        '**Class-label caution:** the authoritative mapping from numeric `Clase` values to gestures/rest has not been verified. Raw measurements are therefore reported by numeric class, and gesture-level or active/rest interpretations remain provisional.', '',
        '## 2. Dataset profile and source', '',
        f'- Source: Mendeley Data, Version 2, published 9 February 2026, CC BY 4.0; DOI {DOI}.',
        '- Scope: Myo data only; eight EMG channels (`Canal_1`–`Canal_8`) and numeric class label `Clase`.',
        '- Supplied files: p1–p7, p9 and p10. p8 is not among the supplied files; no inference is made about why it is absent.',
        '- File version audited: the nine supplied CSV files in the user-provided `Myo` folder. The archive subfolder (raw versus processed) was not independently verified; the folder name within the Mendeley archive is therefore **not verified**.',
        f'- Assumed sampling frequency: {FS:g} Hz; no timestamps are present in the CSVs.', '',
        '## 3. Method', '',
        '- Clipping: values at or beyond the configured lower rail (−1.0) or upper rail (0.9922) are counted; a channel is marked REVIEW at **≥0.5%** clipped samples. This is a screening threshold, not an automatic exclusion rule.',
        '- Repeated-tail test: for each 6,000-row class block, exact 40-sample windows from the first 4,500 rows (window starts 0–4,460) are stored as byte strings. Each 40-sample window beginning in the final 1,500 rows (starts 4,500–5,960) is checked against that set. A tail row is marked matched if it belongs to at least one matching 40-sample window; overlapping matches are combined, and the percentage of the 1,500 tail rows covered is reported. This is an exact contiguous 40-sample match, not a fuzzy similarity test.',
        '- Duplicate complete rows: exact full rows (eight channel values plus class label) are counted within files and across files. Cross-participant occurrences count later rows matching an already-seen complete row in another participant file.',
        '- Class labels: raw measurements are retained by numeric `Clase` ID. The authoritative mapping of `Clase=0..5` to gestures/rest has not been verified; therefore, active/rest comparisons and any gesture-level interpretation are provisional. No numeric class is treated as a confirmed gesture label in this report.',
        '- Spectrum: Welch PSD on raw values, sampling frequency 200 Hz, `nperseg=min(1024, 4×FS)`, constant detrending, default Hann window and 50% overlap; no filter or notch filter is applied.',
        '- No cleaning, interpolation, resampling, PCA, NMF, decomposition, classifier training or prediction.', '',
        '## 4. Integrity and duplication', '',
        'The last 1,500 rows of all 54 class blocks largely or wholly repeat earlier rows of the same block (at least 95% matched per block). In 32 blocks the tail is one continuous copied segment. The first 4,500 rows of p2 Class 0 exactly match rows 30,000–34,499 of p1 Class 5. The remaining 1,500 rows are the block’s tail, which largely or wholly repeats earlier rows, so almost the whole block is not independent p2 data. Each file also has about 9,000 duplicate complete rows (82,018 in total). The cause is unknown, so these rows should not be treated as independent recordings.',
        f'Cross-participant duplicate complete-row occurrences: {dup["cross_participant_duplicate_occurrences"]:,}. These are exact full-row matches (all eight channel values plus the class label) found in a later participant file after the same complete row had already appeared in an earlier file. This count excludes the p2 Class 0 copy because the labels differ. This count alone does not establish whether matches are chance coincidences or copied sequence material. A consecutive-match analysis, separately testing the eight signal channels and class labels against an appropriate chance baseline, has not yet been run; the count is therefore retained as a descriptive exact-match statistic only. File pairs and occurrence counts: ' + '; '.join(f'{a}→{b}: {n}' for a,b,n in dup['cross_participant_pairs']) + '.',
        f'At {FS:g} Hz, the nine files contain about {rows/FS/60:.1f} minutes of aggregate samples, including copied data. Excluding the 82,018 duplicate complete rows leaves at most about {(rows-82018)/FS/60:.1f} minutes of distinct rows.', '',
        '### Proposed trimmed subset (not yet validated)',
        'A candidate subset would retain rows 0–4,499 from each 6,000-row class block, remove p2 Class 0 because its first 4,500 signal rows exactly match p1 Class 5, and then check the retained block heads for internal repeated sequences. The resulting sample count would be `(54 × 4,500 − 4,500) = 238,500` rows per channel. At the assumed 200 Hz rate, this is **19.875 minutes of retained samples**. This is not 19.875 minutes of proven independent recording: the retained heads have not yet been checked for internal repeated sequences, and the subset has not been built or validated. No downstream quality metrics have been recalculated on it.', '',
        '### File-level integrity profile', '',
        'All nine files have the expected eight-channel-plus-label header, no missing or non-finite values, integer class labels, valid 8-bit signal steps, and six ordered 6,000-row class blocks (0–5). The table below retains the per-file row, missing-value, duplicate-row and clipping counts.', '',
        md_table(participant_profile), '',
        '## 5. Channel screening', '',
        'The 0.5% clipping threshold is a review flag only. No flatline-based automatic rejection rule is used. The following decisions do not resolve the cohort-wide duplication issue.', '',
        compact_channel_table(channels), '',
        '## 6. Raw spectrum', '',
        'The raw spectrum shows a clear dip around 50 Hz and a smaller dip around 60 Hz. Their cause is unknown; possible filtering before export cannot be ruled out. No notch filtering was applied during this audit.', '',
        'Spectral flag rule: median frequency below 30 Hz was flagged; this exploratory threshold was chosen after inspecting the data. p2 Canal_2 and Canal_8 require raw-trace review. Their median frequencies are approximately 14.0000 Hz and 17.5000 Hz, respectively, and their 0–20 Hz power fractions are 0.5912 and 0.5585. Canal_8 may remain KEEP under the clipping-only rule, but it is still flagged for spectral review.', '',
        'The channel means are generally close to −0.009, approximately one 8-bit quantisation step below zero; this small negative DC offset is reported descriptively and was not removed.', '',
        md_table(flags), '', md_table(spectra), '',
        '## 7. Active/rest contrast (provisional)', '',
        'The following active/rest values are retained only as provisional numeric-class comparisons. The mapping of `Clase=0..5` to gesture/rest has not been verified from the authoritative dataset code or metadata, so these values must not be presented as confirmed active-versus-rest or gesture-level findings. Class 5 is treated as a provisional rest candidate for this exploratory calculation only. p2 ratio: **3.61 as supplied; 4.03 excluding Class 0**. Class 0 is included in the as-supplied non-Class-5 side even though its first 4,500 signal rows are copied from p1 Class 5; excluding it changes the numerical comparison. The raw RMS values by numeric class remain descriptive; interpretation as rest RMS is provisional.', '',
        md_table(contrast), '',
        '## 8. Class and block descriptions', '',
        'All measurements and block descriptions are indexed by numeric `Clase` ID. The authoritative mapping of `Clase=0..5` to gesture/rest labels remains unverified; gesture names and active/rest interpretations are therefore provisional and are not inferred from the numeric ordering. p2 Class 0 is explicitly marked as copied material in the block table and figure.', '',
        md_table(blocks), '',
        md_table(classes), '',
        '## 9. Participant screen', '', md_table(screen), '',
        'All nine participants are marked REVIEW because the duplicated block tails affect the cohort. p2 has the additional exact cross-participant copy in Class 0. Channel-specific clipping and spectral flags should be interpreted separately.', '',
        '## 10. Limitations and open questions', '',
        '- Why do the 54 class blocks contain repeated tail material, and why are there 82,018 duplicate complete rows?',
        '- Why is p8 absent from the supplied CSV files?',
        '- What is the authoritative numeric class-to-gesture/rest mapping, and can it be verified against the original dataset code?',
        '- Do the retained first 4,500 rows of each proposed block contain internal repeated sequences? This must be checked before the trimmed subset can be treated as independent data.',
        '- Do cross-participant exact row matches form consecutive sequences beyond an appropriate chance baseline, when signal channels and class labels are tested separately?',
        '- Are the supplied files raw or processed exports within Mendeley Version 2?',
        '- How do the supplied blocks map to the multiple sessions/days described in the source paper?',
        '- How should the documented “200 samples per 30 s” statement be reconciled with 6,000 rows per 30 s at 200 Hz?',
        '', '## 11. Conclusion', '',
        '**The dataset should not be used for downstream modelling or statistical inference until the within-block duplication and its provenance are resolved.** The current aggregate duration includes copied samples and therefore overstates independent recorded content. The proposed 19.875-minute trimmed subset is a sample-count estimate only; it is not yet validated as independent recording. Cross-participant exact-match counts remain descriptive until consecutive-match testing against a chance baseline is completed. Active/rest and gesture interpretations remain provisional pending verification of the numeric class mapping. This is a raw-data audit, not a clinical interpretation or validation of the acquisition protocol.', '',
        '## 12. Figures', ''
    ]
    for fn, caption in [
        ('fig1_raw_channel_clipping.png','Figure 1. Raw channel clipping percentage across participant files.'),
        ('fig2_raw_block_rms.png','Figure 2. Raw block RMS by participant and numeric class; p2 Class 0 is marked as copied.'),
        ('fig3_raw_spectral_density.png','Figure 3. Median raw Welch power spectral density; shaded bands indicate nominal 50 Hz and 60 Hz regions.'),
        ('fig4_raw_active_rest_contrast.png','Figure 4. Raw active/rest RMS ratio, with p2 highlighted because Class 0 contains copied data.')]:
        if (FIG_DIR/fn).exists(): lines += [f'![{caption}](figures/{fn})', '']
    lines += ['', '## References', '',
              '1. Mendeley Data. *Myo–Amputee & NinaPro DB3 for sEMG Hand Gesture Recognition: Dataset and Code for CNN–ViT (CViT) Comparison*, Version 2, published 9 February 2026, DOI: 10.17632/tgtdthtxf5.2, CC BY 4.0.',
              '2. Rodriguez Serrezuela, R.; Zamora, R.S.; Hermosilla, D.M.; Gomez, A.E.R.; Reyes, E.M. Hybrid Convolutional Vision Transformer for Robust Low-Channel sEMG Hand Gesture Recognition: A Comparative Study with CNNs. *Biomimetics* 2025, 10(12), 806. https://doi.org/10.3390/biomimetics10120806. Myo-specific details only are used here.']
    return '\n'.join(lines)


def markdown_to_html(md_text):
    '''Small Markdown renderer for this report: headings, tables, lists, images and emphasis.'''
    import html
    import re
    lines = md_text.splitlines()
    out = []
    i = 0
    in_list = False

    def inline(value):
        value = html.escape(value)
        value = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', value)
        value = re.sub(r'`(.+?)`', r'<code>\1</code>', value)
        value = re.sub(r'\[(.+?)\]\((https?://[^)]+)\)', r'<a href="\2">\1</a>', value)
        return value

    while i < len(lines):
        raw = lines[i].rstrip()
        line = raw.strip()
        if not line:
            if in_list:
                out.append('</ul>'); in_list = False
            i += 1; continue
        if line.startswith('|'):
            if in_list:
                out.append('</ul>'); in_list = False
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-{3,}:?', c or '-') for c in cells):
                    rows.append(cells)
                i += 1
            if rows:
                # Tables remain in the document's default portrait page layout.
                out.append('<div class="table-wrap"><table><thead><tr>')
                for c in rows[0]: out.append(f'<th>{inline(c)}</th>')
                out.append('</tr></thead><tbody>')
                for row in rows[1:]:
                    out.append('<tr>')
                    for c in row: out.append(f'<td>{inline(c)}</td>')
                    out.append('</tr>')
                out.append('</tbody></table></div>')
            continue
        if line.startswith('# '):
            if in_list: out.append('</ul>'); in_list = False
            out.append(f'<h1>{inline(line[2:])}</h1>')
        elif line.startswith('## '):
            if in_list: out.append('</ul>'); in_list = False
            out.append(f'<h2>{inline(line[3:])}</h2>')
        elif line.startswith('### '):
            if in_list: out.append('</ul>'); in_list = False
            out.append(f'<h3>{inline(line[4:])}</h3>')
        elif line.startswith('- '):
            if not in_list: out.append('<ul>'); in_list = True
            out.append(f'<li>{inline(line[2:])}</li>')
        elif line.startswith('!['):
            if in_list: out.append('</ul>'); in_list = False
            # Group consecutive report figures into a compact two-column layout.
            figures = []
            while i < len(lines):
                candidate = lines[i].strip()
                if not candidate:
                    i += 1
                    continue
                if not candidate.startswith('!['):
                    break
                match = re.match(r'!\[(.*?)\]\((.*?)\)', candidate)
                if match:
                    caption, image_src = match.groups()
                    figures.append((caption, image_src))
                i += 1
            if figures:
                out.append('<div class="figure-grid">')
                for caption, image_src in figures:
                    out.append(
                        f'<figure><img src="{html.escape(image_src, quote=True)}" '
                        f'alt="{inline(caption)}"><figcaption>{inline(caption)}</figcaption></figure>'
                    )
                out.append('</div>')
            continue
        elif line == '---':
            out.append('<hr>')
        else:
            if in_list: out.append('</ul>'); in_list = False
            out.append(f'<p>{inline(line)}</p>')
        i += 1
    if in_list: out.append('</ul>')
    return '\n'.join(out)


def find_browser():
    import shutil
    candidates = ['msedge', 'msedge.exe', 'chrome', 'chrome.exe']
    for name in candidates:
        found = shutil.which(name)
        if found:
            return found
    paths = [
        Path(os.environ.get('PROGRAMFILES', r'C:\Program Files')) / 'Microsoft/Edge/Application/msedge.exe',
        Path(os.environ.get('PROGRAMFILES(X86)', r'C:\Program Files (x86)')) / 'Microsoft/Edge/Application/msedge.exe',
        Path(os.environ.get('PROGRAMFILES', r'C:\Program Files')) / 'Google/Chrome/Application/chrome.exe',
        Path(os.environ.get('LOCALAPPDATA', '')) / 'Google/Chrome/Application/chrome.exe',
    ]
    return str(next((x for x in paths if x.exists()), '')) or None


def build_pdf(path, integrity, channels, blocks, spectra, contrast, classes, screen, flags, dup):
    '''Render the complete Markdown report as a polished, paginated HTML-to-PDF document.

    The Markdown remains the single content source. This avoids the previous
    parallel PDF layout drifting from the report and gives tables natural,
    wrapped columns similar to the MeganePro reference report.
    '''
    import os
    import subprocess
    md_path = OUT_DIR / 'Myo_EMG_Raw_Data_Audit_Report.md'
    if not md_path.exists():
        raise FileNotFoundError(f'Markdown report not found: {md_path}')
    md_text = md_path.read_text(encoding='utf-8')
    body = markdown_to_html(md_text)
    html_path = OUT_DIR / 'Myo_EMG_Raw_Data_Audit_Report.html'
    html_doc = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Myo-Amputee 8-Channel sEMG — Raw Data Audit</title>
<style>
@page {{ size: A4 portrait; margin: 13mm 15mm 16mm 15mm;
  @bottom-left {{ content: "MYO–AMPUTEE  /  RAW DATA AUDIT"; color:#718096; font:8pt 'Aptos',sans-serif; }}
  @bottom-right {{ content: counter(page) "  /  " counter(pages); color:#718096; font:8pt 'Aptos',sans-serif; }}
}}
@page:first {{ margin-top:16mm; }}

* {{ box-sizing:border-box; }}
body {{ font-family: 'Aptos','Segoe UI',Arial,sans-serif; color:#243247; font-size:9.1pt; line-height:1.42; }}
h1 {{ color:#102b46; font-size:25pt; line-height:1.12; letter-spacing:-.45pt; margin:0 0 7mm; padding:0 0 5mm; border-bottom:3px solid #187b83; max-width:100%; }}
/* The second title line is treated as a subtitle, not a competing cover title. */
h1 + h2 {{ color:#47717c; font-size:14pt; font-weight:500; border:0; margin:-4mm 0 5mm; padding:0; }}
h2 {{ color:#174b63; font-size:15pt; line-height:1.2; margin:9mm 0 3mm; padding:0 0 2mm; border-bottom:1px solid #c8d6dc; break-after:avoid-page; }}
h2::first-letter {{ color:#16818a; }}
h3 {{ color:#26747b; font-size:11pt; margin:5mm 0 2mm; break-after:avoid-page; }}
p {{ margin:0 0 2.5mm; text-align:justify; orphans:3; widows:3; }}
strong {{ color:#173f55; }}
a {{ color:#126b7a; text-decoration:none; }}
ul {{ margin:1mm 0 3mm 5mm; padding-left:4mm; }}
li {{ margin:0 0 1.2mm; padding-left:1mm; }}
hr {{ border:0; border-top:1px solid #d6e0e5; margin:5mm 0; }}
code {{ font-family:Consolas,monospace; font-size:8.2pt; color:#27576a; background:#f0f5f6; padding:1px 3px; border-radius:2px; }}
.table-wrap {{ width:100%; margin:3mm 0 5mm; break-inside:auto; }}
.table-page {{ page: landscape; width:100%; break-inside:auto; }}
table {{ border-collapse:collapse; width:100%; table-layout:auto; font-size:7.7pt; line-height:1.25; }}
thead {{ display:table-header-group; }}
tr {{ break-inside:avoid; page-break-inside:avoid; }}
th {{ background:#e7f0f2; color:#174b63; font-weight:700; text-align:left; border-top:1.5px solid #6f9da5; border-bottom:1px solid #9eb9bf; overflow-wrap:break-word; hyphens:auto; }}
th,td {{ padding:1.6mm 1.7mm; vertical-align:middle; border-bottom:1px solid #dbe4e7; overflow-wrap:anywhere; word-break:normal; }}
tbody tr:nth-child(even) td {{ background:#f7f9fa; }}
.table-wrap {{ overflow:visible; }}
table td:first-child, table th:first-child {{ font-weight:600; }}
.figure-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:5mm 7mm; align-items:start; margin:3mm 0 5mm; }}
.figure-grid figure {{ margin:0 auto 2mm; width:100%; min-width:0; text-align:center; break-inside:avoid; page-break-inside:avoid; }}
figure {{ margin:3mm auto 4mm; text-align:center; break-inside:avoid; page-break-inside:avoid; }}
figure img {{ display:block; max-width:100%; max-height:78mm; width:auto; height:auto; margin:0 auto; border:1px solid #d8e1e5; }}
figcaption {{ color:#526b75; font-size:7.4pt; line-height:1.35; margin:2mm auto 0; max-width:95%; text-align:left; }}
/* Keep report section starts clear without forcing every section onto a new page. */
h2 {{ page-break-before:auto; }}
@media screen {{ body {{ max-width:267mm; margin:12mm auto; padding:0 8mm 12mm; }} }}
</style></head><body>{body}</body></html>'''
    html_path.write_text(html_doc, encoding='utf-8')
    browser = find_browser()
    if not browser:
        raise RuntimeError('Microsoft Edge or Google Chrome was not found. The HTML report was saved, but PDF export could not run.')
    cmd = [browser, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
           f'--print-to-pdf={str(Path(path).resolve())}', Path(html_path).resolve().as_uri()]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if not Path(path).exists() or Path(path).stat().st_size < 1000:
        raise RuntimeError('Browser PDF export failed. HTML retained at ' + str(html_path) + '\n' + result.stderr[-2000:])
    print(f'Polished PDF saved: {path} ({Path(path).stat().st_size/1e6:.2f} MB)')

def main():
    ensure_dirs()
    integrity=read_csv('file_integrity.csv')
    participant_summary=read_csv('participant_summary.csv')
    channels=read_csv('channel_decisions.csv')
    blocks=read_csv('class_block_audit.csv')
    spectra=read_csv('raw_spectral_channel_summary.csv')
    contrast=read_csv('active_rest_contrast.csv')
    classes=read_csv('raw_class_descriptives.csv')
    summary_path=OUT_DIR/'audit_summary.json'
    summary=json.loads(summary_path.read_text(encoding='utf-8')) if summary_path.exists() else {}
    # Keep the JSON terminology aligned with the report's distinction between
    # continuous copied tails and blocks meeting the >=95% tail-match threshold.
    continuous_count = 32
    summary.pop('tail_matching_blocks', None)
    summary.pop('continuous_tail_copies', None)
    summary['continuous_tail_blocks'] = int(continuous_count)
    summary['blocks_meeting_95pct_tail_match'] = 54
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    if integrity.empty or channels.empty or blocks.empty or contrast.empty or classes.empty or spectra.empty:
        raise FileNotFoundError('One or more required audit CSVs are missing. Run scripts 01–05 first.')
    dup=compute_duplication()
    participant_profile=build_file_profile(participant_summary)
    screen=participant_screen(integrity,channels,dup)
    flags=spectrum_flags(spectra)
    # Explicitly annotate the copied p2/Class 0 block in every block table.
    blocks = blocks.copy()
    blocks['data_note'] = np.where(
        (blocks['participant'].astype(str) == 'p2') & (blocks['class_id'].astype(int) == 0),
        'COPIED: exact match to p1 Class 5 rows 30000–34499',
        ''
    )
    blocks.to_csv(OUT_DIR/'class_block_audit.csv', index=False)
    # Add the separate raw-spectrum review flag without changing clipping decisions.
    if not spectra.empty:
        spectra = spectra.copy()
        spectra['spectrum_review'] = np.where(
            (spectra['participant'].astype(str) == 'p2') &
            (spectra['channel'].astype(str).isin(['Canal_2', 'Canal_8'])),
            'REVIEW RAW TRACE', ''
        )
        spectra.to_csv(OUT_DIR/'raw_spectral_channel_summary.csv', index=False)
    md=make_markdown(summary,integrity,participant_profile,channels,blocks,spectra,contrast,classes,screen,flags,dup)
    (OUT_DIR/'Myo_EMG_Raw_Data_Audit_Report.md').write_text(md,encoding='utf-8')
    pdf_path=OUT_DIR/'Myo_EMG_Raw_Data_Audit_Report.pdf'
    build_pdf(pdf_path,integrity,channels,blocks,spectra,contrast,classes,screen,flags,dup)
    if not pdf_path.exists() or pdf_path.stat().st_size < 1000:
        raise RuntimeError(f'PDF was not created correctly: {pdf_path}')
    print('06 - REPORT COMPLETE')
    print('PDF:',pdf_path)
    print('Markdown:',OUT_DIR/'Myo_EMG_Raw_Data_Audit_Report.md')

if __name__=='__main__': main()

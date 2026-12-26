"""Generate the four final raw-audit figures requested for the Myo report.

Only raw descriptive plots are generated. No filtering or modelling occurs.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from config import DATA_DIR, OUT_DIR, FIG_DIR, FS, CHANNELS, LABEL_COL, PARTICIPANTS, ensure_dirs

ORDER = ['p1','p2','p3','p4','p5','p6','p7','p9','p10']  # p10 last


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG_DIR / name, dpi=220, bbox_inches='tight')
    plt.close(fig)


def main():
    ensure_dirs()
    ch = pd.read_csv(OUT_DIR / 'channel_decisions.csv')
    blocks = pd.read_csv(OUT_DIR / 'class_block_audit.csv')
    psd = pd.read_csv(OUT_DIR / 'raw_psd_curves.csv')
    contrast = pd.read_csv(OUT_DIR / 'active_rest_contrast.csv')

    # 1. Raw channel clipping heatmap (no redundant row-count chart).
    piv = ch.pivot(index='participant', columns='channel', values='clip_percent').reindex(ORDER)
    fig, ax = plt.subplots(figsize=(10, 5.8))
    im = ax.imshow(piv.values, aspect='auto', cmap='YlOrRd')
    ax.set_xticks(range(len(piv.columns)), piv.columns, rotation=35, ha='right')
    ax.set_yticks(range(len(piv.index)), piv.index)
    ax.set_title('Raw channel clipping by participant')
    ax.set_xlabel('Electrode channel')
    ax.set_ylabel('Participant file')
    cb = fig.colorbar(im, ax=ax)
    cb.set_label('Clipped samples (%)')
    save(fig, 'fig1_raw_channel_clipping.png')

    # 2. One cell per block. p2/Class 0 is explicitly marked copied.
    piv = blocks.pivot(index='participant', columns='class_id', values='rms').reindex(ORDER)
    fig, ax = plt.subplots(figsize=(9.5, 5.8))
    im = ax.imshow(piv.values, aspect='auto', cmap='viridis')
    ax.set_xticks(range(len(piv.columns)), [f'Class {c}' for c in piv.columns])
    ax.set_yticks(range(len(piv.index)), piv.index)
    ax.set_title('Raw block RMS')
    ax.set_xlabel('Numeric class ID')
    ax.set_ylabel('Participant file')
    cb = fig.colorbar(im, ax=ax)
    cb.set_label('Raw RMS amplitude')
    if 0 in list(piv.columns) and 'p2' in list(piv.index):
        xi = list(piv.columns).index(0); yi = list(piv.index).index('p2')
        ax.add_patch(plt.Rectangle((xi-.5, yi-.5), 1, 1, fill=False, edgecolor='#ff3030', linewidth=2.8))
        ax.text(xi, yi, 'COPIED', ha='center', va='center', fontsize=7, fontweight='bold', color='white', bbox=dict(facecolor='#9b1c1c', alpha=.85, pad=2))
    save(fig, 'fig2_raw_block_rms.png')

    # 3. Raw PSD; distinct bands and log scale. Cause of dips remains unknown.
    fig, ax = plt.subplots(figsize=(10, 5.6))
    for channel in sorted(psd['channel'].unique(), key=lambda s: int(str(s).split('_')[-1])):
        sub = psd[psd['channel'] == channel].groupby('frequency_hz', as_index=False)['psd'].median()
        ax.plot(sub.frequency_hz, np.maximum(sub.psd, 1e-12), linewidth=1.25, label=channel)
    ax.axvspan(45, 55, color='#e6a23c', alpha=.18, label='50 Hz region (45–55 Hz)')
    ax.axvspan(55, 65, color='#4c8eda', alpha=.16, label='60 Hz region (55–65 Hz)')
    ax.set_yscale('log')
    ax.set_xlim(0, min(100, FS/2))
    ax.set_xlabel('Frequency (Hz)')
    ax.set_ylabel('Median raw Welch PSD (log scale)')
    ax.set_title('Median raw power spectral density across participant files')
    ax.legend(ncol=2, fontsize=8)
    save(fig, 'fig3_raw_spectral_density.png')

    # 4. Raw active/rest ratio; p2 copied class 0 is counted as active.
    contrast = contrast.set_index('participant').reindex(ORDER).reset_index()
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    bars = ax.bar(contrast.participant, contrast.active_rest_rms_ratio, color='#3f789e')
    ax.set_xlabel('Participant file')
    ax.set_ylabel('Active/rest RMS ratio')
    ax.set_title('Raw active/rest RMS contrast (Class 5 provisionally treated as rest)')
    ax.grid(axis='y', alpha=.22)
    for bar, pid in zip(bars, contrast.participant):
        if pid == 'p2':
            bar.set_edgecolor('#c62828'); bar.set_linewidth(2.2)
    save(fig, 'fig4_raw_active_rest_contrast.png')

    print('05 - FIGURES COMPLETE')
    print('Generated: fig1_raw_channel_clipping.png, fig2_raw_block_rms.png,')
    print('           fig3_raw_spectral_density.png, fig4_raw_active_rest_contrast.png')

if __name__ == '__main__':
    main()

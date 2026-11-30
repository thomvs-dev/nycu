"""A5 figure: break-even energy per switching event vs gate error rate, per digital baseline, with protection.
Reads results/a5/crossover.json (from a5_crossover.py). Writes results/a5/fig_crossover.{png,pdf}.
usage (from s1_read_mapping/): python3 src/a5_plot.py
"""
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R = json.load(open('results/a5/crossover.json'))
TXT, TXT2, GRID = '#191919', '#666666', '#e6e6e6'
SERIES = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac']      # categorical slots 1-5, validated (light)
MARK = ['o', 's', 'D', '^', 'v']
SHORT = {'45 nm filter, data on-chip': '45 nm, on-chip data', '7 nm filter, data on-chip': '7 nm, on-chip data',
         'GenASM-DC 28 nm, data on-chip': 'GenASM-DC 28 nm, on-chip',
         '45 nm filter, random HBM2 fetch': '45 nm, random HBM2 fetch', '45 nm filter, random DDR fetch': '45 nm, random DDR fetch'}
DEVICES = [(2.8, '2.8 fJ  SOT-MRAM device sim.'), (6.4, '6.4 fJ  RACER aggressive'),
           (12.8, '12.8 fJ  RACER evaluation'), (90, '90 fJ  DART-PIM'),
           (1000, '~1 pJ  measured RRAM array')]
ERRS = [(1e-6, 'RRAM\nScouting'), (2e-6, 'CRAM-ER\nmodel'), (7.6e-6, 'CRAM model\n300% TMR'), (2.1e-4, 'CRAM model\n200% TMR')]

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5, 'axes.edgecolor': '#bdbdbd', 'axes.labelcolor': TXT,
                     'xtick.color': TXT2, 'ytick.color': TXT2, 'axes.linewidth': 0.8})
genomes = [g for g in ['bfragilis', 'chr21'] if g in R]
title = {'bfragilis': 'B. fragilis (1.66 candidates/read)', 'chr21': 'Human chr21 (~40 candidates/read)'}
n = len(genomes)
fig = plt.figure(figsize=(7.16, 3.9))
L, Rr, gap = 0.085, 0.70, 0.04
w = (Rr - L - gap * (n - 1)) / n
axes = [[fig.add_axes([L + k * (w + gap), 0.21, w, 0.68]) for k in range(n)]]
for a in axes[0][1:]:
    a.sharey(axes[0][0]); a.tick_params(labelleft=False)
for ax, g in zip(axes[0], genomes):
    be = R[g]['break_even_fJ']
    first_bad = None
    for i, (b, d) in enumerate(be.items()):
        ps = np.array(sorted(float(p) for p in d))
        lo = np.array([d[str(p) if str(p) in d else repr(p)][0] for p in ps])
        hi = np.array([d[str(p) if str(p) in d else repr(p)][1] for p in ps])
        ok = np.isfinite(hi) & (hi > 0)
        if (~ok).any():
            fb = ps[~ok].min(); first_bad = fb if first_bad is None else min(first_bad, fb)
        ax.fill_between(ps[ok], np.clip(lo[ok], 1e-3, None), hi[ok], color=SERIES[i], alpha=0.16, lw=0)
        ax.plot(ps[ok], hi[ok], color=SERIES[i], lw=2, marker=MARK[i], ms=4.5, mec='white', mew=0.8, label=SHORT[b], zorder=3)
    if first_bad is not None:
        ax.axvspan(first_bad / 1.6, 2e-3, color='#f0f0f0', zorder=0)
        ax.text(np.sqrt(first_bad / 1.6 * 1.5e-3), 0.13, 'in memory\ncannot win:\nonly host\nrecompute of\nevery candidate\nmeets the target',
                ha='center', va='bottom', fontsize=6.3, color=TXT2)
    for e, lab in DEVICES:
        ax.axhline(e, color='#9e9e9e', lw=0.8, ls=(0, (4, 3)), zorder=1)
        if ax is axes[0][-1]:
            ax.text(1.02, e, lab, transform=ax.get_yaxis_transform(), va='center', ha='left', fontsize=7, color=TXT2)
    for p, lab in ERRS:
        ax.axvline(p, color='#c8c8c8', lw=0.8, ls=':', zorder=1)
        ax.text(p * 1.08, 0.985, lab.replace('\n', ' '), transform=ax.get_xaxis_transform(), ha='left', va='top', fontsize=5.8,
                color=TXT2, rotation=90)
    ax.set_xscale('log'); ax.set_yscale('log')
    ax.set_xlim(7e-7, 1.5e-3); ax.set_ylim(0.1, 2000)
    ax.grid(True, which='major', color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ['top', 'right']:
        ax.spines[s].set_visible(False)
    ax.set_xlabel('Gate error rate (per NOR evaluation)')
    ax.set_title(title[g], fontsize=8.5, color=TXT, pad=6, loc='left')
axes[0][0].set_ylabel('Break-even energy per switching event (fJ)')
leg = axes[0][-1].legend(loc='lower left', bbox_to_anchor=(1.0, -0.02), fontsize=6.6, frameon=False, handlelength=2.2,
                         title='Digital baseline', title_fontsize=6.8, labelcolor=TXT)
leg._legend_box.align = 'left'
fig.text(0.085, 0.01, f"In-memory filtering uses less energy per read than the digital filter only below a line. "
         f"\nLoss target {R['target_ppm']:.0f} ppm lost reads, cheapest protection that meets it; band = on-chip data-cost range; "
         f"in-memory array core only.", fontsize=6.5, color=TXT2, ha='left', va='bottom')
fig.savefig('results/a5/fig_crossover.png', dpi=220); fig.savefig('results/a5/fig_crossover.pdf')
print('saved')

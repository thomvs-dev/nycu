"""A6: paper figures for sections 4-7 (Figs. 2-8). Fig. 9 (crossover map) is results/a5/fig_crossover.{png,pdf}.
Reads only existing result files (no new simulation). Writes results/a6/fig{2..8}_*.{pdf,png} and results/a6/fig_data.json
(the exact numbers plotted, for the internal review pass).
usage (from s1_read_mapping/): python3 src/a6_figures.py
Sources:
  Fig. 2, 3  results/original_2026-11-24/roles_minfirst.json, results/repro_A0/roles_minfirst_repro.txt (row blocks)
  Fig. 4     results/original_2026-11-24/date24_metrics.json (key = periodic|P_NW|P_EW)
  Fig. 5, 7  results/a5/crossover.json (mean of two fault seeds; both genomes, A1 + A5 fault runs)
  Fig. 6     results/original_2026-11-24/affine_e0.002_n100000.json (by faulty stage, off-target incl. ties),
             results/original_2026-11-24/rescore_e0.002_n100000.json and results/a1/human_chr21_*_s11/s12.json (tie-aware)
  Fig. 8     results/original_2026-11-24/rescore_e0.002_n100000.json (fixes at 1e-5)
All numbers [simulated].
"""
import json, os, re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = 'results/a6'
os.makedirs(OUT, exist_ok=True)
TXT, TXT2, GRID = '#191919', '#666666', '#e6e6e6'
S = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac']   # validated categorical order (same as A5); light mode
MK = ['o', 's', 'D', '^', 'v']
COL1, COL2 = 3.5, 7.16                                          # IEEE single / double column width (in)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7.5, 'axes.edgecolor': '#bdbdbd', 'axes.labelcolor': TXT,
                     'xtick.color': TXT2, 'ytick.color': TXT2, 'axes.linewidth': 0.8, 'legend.frameon': False,
                     'legend.fontsize': 6.8, 'axes.titlesize': 7.8, 'axes.titlelocation': 'left', 'pdf.fonttype': 42})
DATA = {}


def style(ax, grid='y'):
    for s in ['top', 'right']:
        ax.spines[s].set_visible(False)
    ax.grid(True, axis=grid, which='major', color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(f'{OUT}/{name}.pdf'); fig.savefig(f'{OUT}/{name}.png', dpi=220); plt.close(fig)
    print('saved', name)


def J(p):
    return json.load(open(p))


# ---------------------------------------------------------------- Fig. 2: decision flips per single fault, by gate role
roles = J('results/original_2026-11-24/roles_minfirst.json')
order = ['mismatch', 'diag_add', 'diag_add:sat', 'inc', 'inc:sat', 'min_up_left:cmp', 'min_up_left:mux', 'min_final:cmp',
         'min_final:mux']
nice = {'mismatch': 'mismatch detect', 'diag_add': 'diagonal add', 'diag_add:sat': 'diagonal add, saturate',
        'inc': 'gap increment', 'inc:sat': 'gap increment, saturate', 'min_up_left:cmp': 'min(up, left): compare',
        'min_up_left:mux': 'min(up, left): select', 'min_final:cmp': 'final min: compare', 'min_final:mux': 'final min: select'}
cls = [('true_5_6', 'True hit, 5-6 edits'), ('decoy_7_10', 'Near decoy, 7-10 edits'), ('random', 'Random decoy')]
gates_total = sum(roles['true_5_6'][r][1] for r in order)
fig, ax = plt.subplots(figsize=(COL1, 3.3))
fig.subplots_adjust(left=0.45, right=0.97, bottom=0.25, top=0.93)
y = np.arange(len(order))
h = 0.26
d2 = {}
for i, (c, lab) in enumerate(cls):
    v = [100 * roles[c][r][0] / roles[c][r][1] for r in order]
    d2[c] = dict(zip(order, v))
    ax.barh(y + (i - 1) * h, v, height=h - 0.03, color=S[i], label=lab, zorder=3)
ax.set_yticks(y)
ax.set_yticklabels([f"{nice[r]}  ({100 * roles['true_5_6'][r][1] / gates_total:.0f}%)" for r in order], fontsize=6.6)
ax.invert_yaxis()
ax.set_xlabel('Decision flips per injected fault (%)')
ax.set_title('By gate role (share of gates)', color=TXT)
style(ax, 'x')
fig.legend(loc='lower center', ncol=2, bbox_to_anchor=(0.55, 0.0), handlelength=1.2)
DATA['fig2_flips_pct_by_role'] = d2
save(fig, 'fig2_roles')

# ---------------------------------------------------------------- Fig. 3: share of flips by DP row block
txt = open('results/repro_A0/roles_minfirst_repro.txt').read()
blocks = re.findall(r'rows\s+(\d+)-\s*(\d+)\s+([\d.]+)%\s+([\d.]+)%\s+([\d.]+)%', txt)
labels = [f'{a}-{b}' for a, b, *_ in blocks]
vals = np.array([[float(x) for x in blk[2:]] for blk in blocks])
fig, ax = plt.subplots(figsize=(COL1, 2.2))
fig.subplots_adjust(left=0.14, right=0.98, bottom=0.2, top=0.9)
x = np.arange(len(labels))
w = 0.26
for i, (c, lab) in enumerate(cls):
    ax.bar(x + (i - 1) * w, vals[:, i], width=w - 0.03, color=S[i], label=lab, zorder=3)
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=6.4)
ax.set_xlabel('DP rows (read position, 150 bp)')
ax.set_ylabel('Share of all decision flips (%)')
ax.set_title('Where flips happen along the read', color=TXT)
style(ax)
ax.legend(loc='upper left', handlelength=1.2)
DATA['fig3_flip_share_by_rowblock'] = {lab: dict(zip([c for c, _ in cls], vals[k].tolist())) for k, lab in enumerate(labels)}
save(fig, 'fig3_rows')

# ---------------------------------------------------------------- Fig. 4: averaged metric vs decision metrics (DATE 2024 model)
dm = J('results/original_2026-11-24/date24_metrics.json')
rates = [1e-7, 1e-6, 1e-5, 1e-4, 1e-3]
series = [('nmae', 'Averaged score error, mean |d-d0|/15 (averaged metric)'),
          ('fr56', 'True hits (5-6 edits) rejected'),
          ('bm', 'Best-match failure per read'),
          ('fa_n', 'Near decoys accepted')]
fig, axs = plt.subplots(1, 2, figsize=(COL2, 2.5), sharey=True)
d4 = {}
for ax, (per, name) in zip(axs, [('1', 'Periodic injection (DATE 2024)'), ('0', 'Independent per gate')]):
    for i, (k, lab) in enumerate(series):
        v = np.array([dm[f'{per}|{p!r}|{p!r}'][k] for p in rates]) * 100
        d4[f'{per}|{k}'] = dict(zip(map(repr, rates), v.tolist()))
        ok = v > 0
        ax.plot(np.array(rates)[ok], v[ok], color=S[i], marker=MK[i], ms=4.5, mec='white', mew=0.7, lw=1.6,
                label=lab if per == '1' else None, zorder=3)
    ax.set_xscale('log'); ax.set_yscale('log')
    ax.set_xlabel('Fault rate, P_NW = P_EW (per gate)')
    ax.set_title(name, color=TXT)
    style(ax, 'both')
axs[0].set_ylabel('Percent')
fig.legend(loc='lower center', ncol=2, bbox_to_anchor=(0.5, -0.01), handlelength=2)
fig.subplots_adjust(bottom=0.36, top=0.9, wspace=0.08, left=0.08, right=0.98)
DATA['fig4_date24_diag_pct'] = d4
save(fig, 'fig4_date24')

# ---------------------------------------------------------------- Fig. 5: lost reads vs gate error, schemes x genomes
cx = J('results/a5/crossover.json')
schemes = ['unprotected', 'last-10-row TMR', 'full TMR', 'check + recompute d=7-10', 'check + recompute all flagged']
slab = {'unprotected': 'Unprotected (1.00x gates)', 'last-10-row TMR': 'Last-10-row TMR (1.14x)', 'full TMR': 'Full TMR (3.10x)',
        'check + recompute d=7-10': 'Invariant check, recompute d=7-10 (1.44x*)',
        'check + recompute all flagged': 'Invariant check, recompute all flagged (1.44x*)'}
gtitle = {'bfragilis': 'B. fragilis, 100k reads (resolution 10 ppm)', 'chr21': 'Human chr21, 20k reads (resolution 50 ppm)'}
ZERO = 4.0
fig, axs = plt.subplots(1, 2, figsize=(COL2, 3.1), sharey=True)
d5 = {}
for ax, g in zip(axs, ['bfragilis', 'chr21']):
    for i, s in enumerate(schemes):
        d = cx[g]['schemes'][s]
        ps = sorted(d, key=float)
        x = np.array([float(p) for p in ps]); v = np.array([d[p]['lost'] for p in ps])
        d5[f'{g}|{s}'] = dict(zip(ps, v.tolist()))
        ax.plot(x, np.where(v > 0, v, ZERO), color=S[i], marker=MK[i], ms=4.5, mec='white', mew=0.7, lw=1.6,
                label=slab[s] if g == 'bfragilis' else None, zorder=3)
    ax.axhline(50, color=TXT2, lw=0.9, ls=(0, (4, 3)), zorder=2)
    ax.text(1.1e-6, 56, '50 ppm target', color=TXT2, fontsize=6.3, va='bottom')
    ax.set_xscale('log'); ax.set_yscale('log')
    ax.set_ylim(3, 5e4)
    ax.set_yticks([ZERO, 10, 100, 1e3, 1e4]); ax.set_yticklabels(['0', '10', '100', '1,000', '10,000'])
    ax.minorticks_off()
    ax.set_xlabel('Gate error rate (per NOR evaluation)')
    ax.set_title(gtitle[g], color=TXT)
    style(ax, 'both')
axs[0].set_ylabel('Lost reads (ppm)')
fig.legend(loc='lower center', ncol=3, bbox_to_anchor=(0.5, 0.05), handlelength=2)
fig.text(0.08, 0.005, '*1.44x = check logic on the 4-bit filter; exact host verification follows the filter in every scheme',
         ha='left', va='bottom', fontsize=5.8, color=TXT2)
fig.subplots_adjust(bottom=0.36, top=0.91, wspace=0.08, left=0.09, right=0.98)
DATA['fig5_lost_ppm'] = d5
save(fig, 'fig5_lost_reads')

# ---------------------------------------------------------------- Fig. 6: both stages in memory
aff = J('results/original_2026-11-24/affine_e0.002_n100000.json')
n_b = 100000
fig, axs = plt.subplots(1, 2, figsize=(COL2, 2.6))
ax = axs[0]
d6 = {}
for i, where in enumerate(['filter', 'affine', 'both']):
    rr = [r for r in aff['runs'] if r['prot'] == 'none' and r['where'] == where]
    x = np.array([r['p'] for r in rr])
    lost = np.array([r['lost'] for r in rr]) * 1e6 / n_b
    wr = np.array([r['wrong'] for r in rr]) * 1e6 / n_b
    d6[f'stage|{where}'] = {'p': x.tolist(), 'lost_ppm': lost.tolist(), 'offtarget_incl_ties_ppm': wr.tolist()}
    lab = {'filter': 'faults in filter only', 'affine': 'faults in aligner only', 'both': 'faults in both'}[where]
    ok = wr > 0
    ax.plot(x[ok], wr[ok], color=S[i], marker=MK[i], ms=(6.5 if where == 'both' else 4.5), mec='white', mew=0.7,
            lw=(3 if where == 'both' else 1.4), alpha=(0.55 if where == 'both' else 1), label=lab, zorder=(2 if where == 'both' else 3))
ax.set_xscale('log'); ax.set_yscale('log')
ax.set_xlabel('Gate error rate'); ax.set_ylabel('Off-target mappings (ppm, incl. ties)')
ax.set_title('(a) B. fragilis: which stage causes them', color=TXT)
ax.text(1.1e-7, 3e3, 'filter-only faults give\noff-target mappings only at 1e-4', fontsize=6, color=TXT2, va='top')
style(ax, 'both'); ax.legend(loc='lower right', handlelength=1.8)
ax = axs[1]
resc = J('results/original_2026-11-24/rescore_e0.002_n100000.json')
rb = [r for r in resc['runs'] if r['scheme'] == 'none']
xb = np.array([r['p'] for r in rb]); wb = np.array([r['wrong'] for r in rb]) * 1e6 / resc['nreads']
hs = [J(f'results/a1/human_chr21_e0.002_k15w10_n20000_s{s}.json') for s in (11, 12)]
ph = sorted({r['p'] for r in hs[0]['s10'] if r['scheme'] == 'none'})
wh = np.array([np.mean([[r['worse_ppm'] for r in h['s10'] if r['scheme'] == 'none' and r['p'] == p][0] for h in hs]) for p in ph])
ax.plot(xb, wb, color=S[0], marker=MK[0], ms=4.5, mec='white', mew=0.7, lw=1.6, label='B. fragilis (1.7 cand./read)', zorder=3)
ax.plot(ph, wh, color=S[1], marker=MK[1], ms=4.5, mec='white', mew=0.7, lw=1.6, label='Human chr21 (~40 cand./read)', zorder=3)
d6['worse_bfragilis'] = dict(zip(map(repr, xb.tolist()), wb.tolist()))
d6['worse_chr21_mean_s11_s12'] = dict(zip(map(repr, ph), wh.tolist()))
ax.set_xscale('log'); ax.set_yscale('log')
ax.set_xlabel('Gate error rate')
ax.set_ylabel('Strictly worse mappings (ppm)')
ax.set_title('(b) Silent worse mappings, both stages in memory', color=TXT)
style(ax, 'both'); ax.legend(loc='upper left', handlelength=1.8)
fig.subplots_adjust(bottom=0.17, top=0.9, wspace=0.32, left=0.08, right=0.98)
DATA['fig6'] = d6
save(fig, 'fig6_wrong_mappings')

# ---------------------------------------------------------------- Fig. 7: protection cost vs lost reads
fig, axs = plt.subplots(1, 2, figsize=(COL2, 2.7), sharey=True)
d7 = {}
for ax, g in zip(axs, ['bfragilis', 'chr21']):
    for i, s in enumerate(schemes):
        d = cx[g]['schemes'][s]
        k = 1.44 if s.startswith('check') else d['1e-05']['k']
        for p, filled in [('1e-05', True), ('0.0001', False)]:
            v = d[p]['lost']; rec = d[p]['rec']
            d7[f'{g}|{s}|{p}'] = {'gates_x': k, 'lost_ppm': v, 'host_recompute_per_read': rec}
            ax.plot(k + (i - 3.5) * 0.08 * (s.startswith('check')), max(v, ZERO), marker=MK[i], ms=6.5, color=S[i],
                    mfc=S[i] if filled else 'white', mew=1.4, ls='none', zorder=3,
                    label=(slab[s].split(' (')[0] if (g == 'bfragilis' and filled) else None))
        a, b = d['1e-05']['lost'], d['0.0001']['lost']
        kk = k + (i - 3.5) * 0.08 * (s.startswith('check'))
        ax.plot([kk, kk], [max(a, ZERO), max(b, ZERO)], color=S[i], lw=0.9, zorder=2)
    ax.axhline(50, color=TXT2, lw=0.9, ls=(0, (4, 3)), zorder=1)
    r1 = cx[g]['schemes']['check + recompute d=7-10']; r2 = cx[g]['schemes']['check + recompute all flagged']
    ax.text(1.75, 2e4, 'Host recomputes per read (1e-5 / 1e-4)\n'
            f"check, d=7-10: {r1['1e-05']['rec']:.2g} / {r1['0.0001']['rec']:.2g}\n"
            f"check, all flagged: {r2['1e-05']['rec']:.2g} / {r2['0.0001']['rec']:.2g}", fontsize=6, color=TXT2, va='top')
    ax.set_yscale('log'); ax.set_ylim(3, 3e4)
    ax.set_yticks([ZERO, 10, 100, 1e3, 1e4]); ax.set_yticklabels(['0', '10', '100', '1,000', '10,000'])
    ax.minorticks_off()
    ax.set_xlim(0.8, 3.3)
    ax.set_xlabel('Gates relative to the unprotected filter')
    ax.set_title(gtitle[g].split(',')[0] + ': filled 1e-5, open 1e-4', color=TXT)
    style(ax, 'both')
axs[0].set_ylabel('Lost reads (ppm)')
fig.legend(loc='lower center', ncol=5, bbox_to_anchor=(0.5, -0.01), handlelength=1, fontsize=6.3)
fig.subplots_adjust(bottom=0.27, top=0.91, wspace=0.08, left=0.09, right=0.98)
DATA['fig7'] = d7
save(fig, 'fig7_protection_cost')

# ---------------------------------------------------------------- Fig. 8: fixes for silent wrong mappings at 1e-5
fx = ['none', 'T1-plain', 'T1-exact', 'T2-plain', 'T2-tmr', 'T2-exact', 'CONS-exact', 'ALL-exact', 'fullTMR-both']
fxl = {'none': 'No fix', 'T1-plain': 'Re-score winner, same logic', 'T1-exact': 'Re-score winner on host',
       'T2-plain': 'Re-score top 2, same logic', 'T2-tmr': 'Re-score top 2, TMR logic', 'T2-exact': 'Re-score top 2 on host',
       'CONS-exact': 'Consistency check + host', 'ALL-exact': 'Host aligns all survivors', 'fullTMR-both': 'Full TMR, both stages'}
rr = {r['scheme']: r for r in resc['runs'] if r['p'] == 1e-05}
fig, axs = plt.subplots(1, 2, figsize=(COL2, 2.6), sharey=True)
y = np.arange(len(fx))
d8 = {}
for ax, key, lab, c in [(axs[0], 'lost', 'Lost reads (ppm)', S[0]), (axs[1], 'wrong', 'Strictly worse mappings (ppm)', S[1])]:
    v = np.array([rr[f][key] for f in fx]) * 1e6 / resc['nreads']
    d8[key] = dict(zip(fx, v.tolist()))
    ax.barh(y, v, height=0.62, color=c, zorder=3)
    for yy, vv in zip(y, v):
        ax.text(vv + v.max() * 0.015, yy, f'{vv:,.0f}', va='center', fontsize=6.2, color=TXT)
    ax.set_xlabel(lab); ax.set_xlim(0, v.max() * 1.18)
    style(ax, 'x')
axs[0].set_yticks(y); axs[0].set_yticklabels([fxl[f] for f in fx]); axs[0].invert_yaxis()
axs[0].set_title('B. fragilis, 0.2% read error, gate error 1e-5, both stages in memory', color=TXT)
d8['rescores_per_read'] = {f: rr[f]['rescores_per_read'] for f in fx}
fig.subplots_adjust(bottom=0.17, top=0.9, wspace=0.06, left=0.22, right=0.98)
DATA['fig8_fixes_1e-5'] = d8
save(fig, 'fig8_fixes')

json.dump(DATA, open(f'{OUT}/fig_data.json', 'w'), indent=1)
print('wrote', f'{OUT}/fig_data.json')

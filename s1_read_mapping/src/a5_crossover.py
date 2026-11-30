"""A5: crossover between in-memory (stateful NOR) filtering and a digital filter, with protection.

For each gate error rate p (measured points), each protection scheme s and each digital baseline b:
  in-memory energy per read  = c * (N_s * (1 + alpha) * E_sw + E_im_data) + H_s(p)
  digital energy per read    = c * E_b
where N_s = DART-PIM's 254,585 NOR x (gates of scheme s / gates of our unprotected netlist), x 431,521/319,882 for the
check scheme (it needs 4-bit distances), H_s(p) = extra host work (verifications above the fault-free level x 13 filter
runs + flagged recomputes x 1 filter run), priced at E_b. A scheme is feasible at p if its measured lost reads are
<= TARGET ppm (mean of two fault seeds). Break-even E_sw(p) = max over feasible schemes.
Fault data: section 9 design (filter in memory, exact host verification), B. fragilis 100k reads and chr21 20k reads,
0.2% read error; points 1e-6/1e-5/1e-4 from A1, 3e-6/3e-5/3e-4/1e-3 from A5. In-memory core only (no control overhead).
usage (from s1_read_mapping/): python3 src/a5_crossover.py [TARGET_PPM]
"""
import sys, json, glob
import numpy as np

TARGET = float(sys.argv[1]) if len(sys.argv) > 1 else 50.0
ACT = json.load(open('results/a3/activity.json'))
ALPHA = ACT['3']['real_bfragilis']['alpha_mean']
N_DP, G4, G3 = 254585, ACT['4']['gates'], ACT['3']['gates']
IM_DATA = 76.5 / 389e6 / 1000                  # J per candidate (DART-PIM read transfers)
VER_EQ = 150 * 170 / (150 * 13)                # one exact verification ~ 13 filter runs
D2 = (0.098e-9, 0.465e-9)                      # on-chip data per candidate, low / high (A3)
BASE = {  # digital energy per filter run incl. data, (low, high) J
    '45 nm filter, data on-chip': (0.687e-9 + D2[0], 0.687e-9 + D2[1]),
    '7 nm filter, data on-chip': (0.223e-9 + D2[0], 0.342e-9 + D2[1]),
    'GenASM-DC 28 nm, data on-chip': (1.404e-9 + D2[0], 1.404e-9 + D2[1]),
    '45 nm filter, random HBM2 fetch': (0.687e-9 + 2.69e-9,) * 2,
    '45 nm filter, random DDR fetch': (0.687e-9 + 10.2e-9,) * 2,
}
DEVICES = [(2.8, '2.8 fJ SOT-MRAM device sim'), (6.4, '6.4 fJ RACER aggressive'), (12.8, '12.8 fJ RACER evaluation'),
           (90, '90 fJ DART-PIM / RACER conservative'), (1000, '~1 pJ measured RRAM array write')]
ERR_MARKS = [(1e-6, 'RRAM Scouting logic\n(not stateful)'), (2e-6, 'CRAM-ER model'), (7.6e-6, 'CRAM model\n300% TMR'),
             (2.1e-4, 'CRAM model\n200% TMR')]          # measured CRAM NAND ~6e-3 lies off the right edge


def load(genome):
    runs = []
    for f in glob.glob(f'results/a1/realcheck_{genome}_e0.002_*s11.json') + glob.glob(f'results/a5/realcheck_{genome}_e0.002_*_a5.json'):
        r = json.load(open(f)); runs += r['runs']; nc = r['nc']; gates = r['gates']; tag = r['tag']
    n = int(tag.split('_n')[1].split('_')[0])
    return runs, nc / n, gates


def summarise(runs, gates):
    schemes = {('none', 'none'): 'unprotected', ('last10', 'none'): 'last-10-row TMR', ('tmr_all', 'none'): 'full TMR',
               ('check', 'band10'): 'check + recompute d=7-10', ('check', 'all'): 'check + recompute all flagged'}
    v0 = min(r['verif'] for r in runs)
    tab = {}
    for (net, pol), name in schemes.items():
        k = (gates[net] / gates['none']) * (G4 / G3 if net == 'check' else 1.0)
        for p in sorted({r['p'] for r in runs}):
            rr = [r for r in runs if r['net'] == net and r['policy'] == pol and r['p'] == p]
            if not rr:
                continue
            tab.setdefault(name, {})[p] = dict(lost=np.mean([r['lost_ppm'] for r in rr]),
                                               verif=np.mean([r['verif'] for r in rr]),
                                               rec=np.mean([r['host_recompute'] for r in rr]), k=k)
    return tab, v0


def break_even(tab, v0, c, Eb):
    out = {}
    ps = sorted({p for s in tab.values() for p in s})
    for p in ps:
        best, who = -np.inf, None
        for s, d in tab.items():
            if p not in d or d[p]['lost'] > TARGET:
                continue
            H = (max(0.0, d[p]['verif'] - v0) * VER_EQ + d[p]['rec']) * Eb
            e = (c * Eb - H - c * IM_DATA) / (c * N_DP * d[p]['k'] * (1 + ALPHA))
            if e > best:
                best, who = e, s
        out[p] = (best if who else np.nan, who)
    return out


def main():
    res = {'target_ppm': TARGET, 'alpha': ALPHA}
    for genome in ['bfragilis', 'chr21']:
        runs, c, gates = load(genome)
        tab, v0 = summarise(runs, gates)
        g = res[genome] = {'candidates_per_read': c, 'v0': v0, 'schemes': {s: {str(p): v for p, v in d.items()} for s, d in tab.items()},
                           'break_even_fJ': {}}
        print(f'\n{genome}: {c:.2f} candidates/read, fault-free verif {v0:.3f}/read, loss target {TARGET:.0f} ppm')
        print('  lost ppm by scheme: ' + '; '.join(f"{s}: " + ', '.join(f"{p:.0e}={d[p]['lost']:.0f}" for p in sorted(d)) for s, d in tab.items()))
        for b, (lo, hi) in BASE.items():
            be_lo, be_hi = break_even(tab, v0, c, lo), break_even(tab, v0, c, hi)
            g['break_even_fJ'][b] = {str(p): (be_lo[p][0] * 1e15, be_hi[p][0] * 1e15, be_hi[p][1]) for p in be_lo}
            print(f'  {b:34s} ' + '  '.join(f"{p:.0e}: {be_lo[p][0]*1e15:5.2f}-{be_hi[p][0]*1e15:5.2f} ({(be_hi[p][1] or 'none')[:12]})" for p in be_lo))
    json.dump(res, open('results/a5/crossover.json', 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()

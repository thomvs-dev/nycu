"""A9 (2026-12-06): sensitivity of early rejection to read error rate and threshold (chr21), and of the per-candidate
energy (systolic early-reject filter + SRAM / RRAM / DRAM reference words) to memory energy per bit (x0.5, x2).
usage (from s1_read_mapping/): python3 src/a9_sensitivity.py <genome> <reads> <tag>"""
import sys, os, json, numpy as np
sys.path.insert(0, 'src')
import realreads as rr
L, W = 150, 6
OUT = 'results/a9'; os.makedirs(OUT, exist_ok=True)
g, _ = rr.load_genome(sys.argv[1]); nr = int(sys.argv[2]); tag = sys.argv[3]
idx = rr.Index(g, 15, 10)
P = json.load(open('results/a7/power/power_nangate45_bwf_sys3e.json'))
E_ROW = {d: P[d]['energy_per_run_J'] / P[d]['cycles_per_run'] for d in ('zero', 'sdf')}
O_ROWS = P['sdf']['cycles_per_run'] - 30.28
E_FULL = {d: P[d + '_nokill']['energy_per_run_J'] for d in ('zero', 'sdf')}
MEM = {'SRAM': (64, (0.16e-12, 0.954e-12), 0), 'RRAM': (64, (2e-12, 2e-12), 0), 'DRAM': (256, (0.30e-12, 1.51e-12), 909e-12 * 0.047)}


def rows_processed(ro, win, TH, SAT=7):
    n = len(ro); prev = np.full((n, L + W + 1), SAT, np.int16); prev[:, 0:W + 1] = 0; first = np.full(n, L + 1)
    for i in range(1, L + 1):
        cur = np.full((n, L + W + 1), SAT, np.int16)
        if i <= W: cur[:, 0] = min(i, SAT)
        lo, hi = max(1, i - W), min(L + W, i + W)
        for j in range(lo, hi + 1):
            mm = (ro[:, i - 1] != win[:, j - 1]).astype(np.int16)
            d = np.minimum(prev[:, j - 1] + mm, SAT)
            u = prev[:, j] if abs(i - 1 - j) <= W else SAT
            l = cur[:, j - 1] if abs(i - j + 1) <= W else SAT
            cur[:, j] = np.minimum(d, np.minimum(np.minimum(u, l) + 1, SAT))
        band = cur[:, lo:hi + 1] if i > W else cur[:, 0:hi + 1]
        hit = (band.min(1) > TH) & (first > L); first[hit] = i
        prev = cur
    acc = prev[:, L - W:L + W + 1].min(1) <= TH
    return np.where(acc | (first > L), L, first), acc


res = dict(tag=tag, reads=nr, grid={})
for e in (0.002, 0.01, 0.02):
    reads, truth = rr.simulate_reads(g, nr, e, seed=5)
    rows, ro, win, _ = rr.build_candidates(g, reads, truth, idx)
    for TH in (4, 6):     # 3-bit cells saturate at 7, so TH <= 6
        s, acc = rows_processed(ro, win, TH)
        off = (2 * (rows[:, 1] - 3)) % 64
        words = ((off + 2 * np.minimum(s + W, L + W) + 63) // 64).mean()
        ef = (s.mean() + O_ROWS) * E_ROW['sdf']
        r = dict(candidates=len(s), per_read=len(s) / nr, accept=float(acc.mean()), work=float(s.mean() / L),
                 filter_pJ=ef * 1e12, sram_pJ=[(ef + words * 64 * b) * 1e12 for b in MEM['SRAM'][1]],
                 full_sram_pJ=[(E_FULL['sdf'] + 5.84 * 64 * b) * 1e12 for b in MEM['SRAM'][1]])
        res['grid'][f'e{e}_th{TH}'] = r
        print(f'read error {e}, TH {TH}: {len(s)} cand ({len(s)/nr:.1f}/read), accept {acc.mean():.3f}, work {s.mean()/L:.3f}, '
              f'filter {ef*1e12:.0f} pJ, +SRAM {r["sram_pJ"][0]:.0f}-{r["sram_pJ"][1]:.0f} pJ (full {r["full_sram_pJ"][0]:.0f}-{r["full_sram_pJ"][1]:.0f})', flush=True)
# memory energy per bit x0.5 / x2 at the default point (from A8 word counts, SDF filter 218 pJ incl. read 11 pJ)
base = dict(SRAM=(2.2, 64), RRAM=(2.2, 64), DRAM=(1.3, 256))
res['mem_sens'] = {}
for m, (wd, G) in base.items():
    for f in (0.5, 1, 2):
        lo, hi = [(218e-12 + 11e-12 + wd * G * b * f + MEM[m][2] * f) * 1e12 for b in MEM[m][1]]
        res['mem_sens'][f'{m}_x{f}'] = (lo, hi)
        print(f'{m} energy/bit x{f}: {lo:.0f}-{hi:.0f} pJ per candidate')
json.dump(res, open(f'{OUT}/sensitivity_{tag}_{nr}.json', 'w'), indent=1)

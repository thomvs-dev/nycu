"""A9 (2026-12-06): register faults in the CMOS banded filter with and without early rejection.
Each band cell register (3-bit saturating, as bwf_sys3) flips one random bit with probability p per evaluation. The
same fault field is used for both filters; the early filter stops a candidate when every band cell of a row exceeds TH
(computed from the faulty values, as the hardware would). Reports, per p: false rejects of truly accepted candidates
(lost hits), false accepts (extra verifications), and whether early rejection changes them.
usage (from s1_read_mapping/): python3 src/a9_fault_early.py <genome.fna.gz> <reads> <tag>"""
import sys, os, json, numpy as np
sys.path.insert(0, 'src')
import realreads as rr
L, W, TH, SAT = 150, 6, 6, 7
OUT = 'results/a9'; os.makedirs(OUT, exist_ok=True)
gpath, nr, tag = sys.argv[1], int(sys.argv[2]), sys.argv[3]
g, _ = rr.load_genome(gpath)
reads, truth = rr.simulate_reads(g, nr, 0.002, seed=5)
idx = rr.Index(g, 15, 10)
rows, ro, win, _ = rr.build_candidates(g, reads, truth, idx)
n = len(ro)
true_pos = np.array([abs(rows[k, 1] - truth[rows[k, 0]][0]) <= 10 and rows[k, 2] == truth[rows[k, 0]][1] for k in range(n)])


def run(p, seed):
    rng = np.random.default_rng(seed)
    prev = np.full((n, L + W + 1), SAT, np.int16); prev[:, 0:W + 1] = 0
    alive = np.ones(n, bool); killed = np.zeros(n, bool)
    for i in range(1, L + 1):
        cur = np.full((n, L + W + 1), SAT, np.int16)
        if i <= W: cur[:, 0] = min(i, SAT)
        lo, hi = max(1, i - W), min(L + W, i + W)
        for j in range(lo, hi + 1):
            mm = (ro[:, i - 1] != win[:, j - 1]).astype(np.int16)
            d = np.minimum(prev[:, j - 1] + mm, SAT)
            u = prev[:, j] if abs(i - 1 - j) <= W else SAT
            l = cur[:, j - 1] if abs(i - j + 1) <= W else SAT
            v = np.minimum(d, np.minimum(np.minimum(u, l) + 1, SAT))
            f = rng.random(n) < p                                  # same draws for both filters
            if f.any():
                bit = rng.integers(0, 3, f.sum()).astype(np.int16)
                v[f] = v[f] ^ (1 << bit)
            cur[:, j] = v
        band = cur[:, lo:hi + 1] if i > W else cur[:, 0:hi + 1]
        newly = alive & (band.min(1) > TH) & (i <= L - 1)
        killed |= newly; alive &= ~newly
        prev = cur
    fin = prev[:, L - W:L + W + 1].min(1)
    acc_full = fin <= TH
    acc_early = acc_full & ~killed                                 # killed candidates are rejected whatever comes later
    return acc_full, acc_early


ref_full, _ = run(0.0, 0)
res = dict(tag=tag, reads=nr, candidates=n, accepted=int(ref_full.sum()), true_hits_accepted=int((ref_full & true_pos).sum()), p={})
print(f'{tag}: {n} candidates, {ref_full.sum()} accepted, {(ref_full & true_pos).sum()} true hits accepted')
for p in [1e-5, 1e-4, 1e-3, 1e-2]:
    r = {}
    for s in (1, 2):
        af, ae = run(p, s)
        for name, a in (('full', af), ('early', ae)):
            x = r.setdefault(name, dict(false_reject=0, false_reject_true_hit=0, false_accept=0))
            x['false_reject'] += int((ref_full & ~a).sum()); x['false_accept'] += int((~ref_full & a).sum())
            x['false_reject_true_hit'] += int((ref_full & true_pos & ~a).sum())
    res['p'][f'{p:.0e}'] = r
    print(f'  p={p:.0e} (2 seeds): ' + '; '.join(f"{k}: FR {v['false_reject']} (true hits {v['false_reject_true_hit']}), FA {v['false_accept']}" for k, v in r.items()), flush=True)
json.dump(res, open(f'{OUT}/fault_early_{tag}_{nr}.json', 'w'), indent=1)

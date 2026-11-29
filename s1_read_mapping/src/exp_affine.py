"""Step 3: two in-memory stages. Filter (linear, accept <= 6) then affine scoring of accepted candidates;
the read maps to the accepted candidate with the lowest affine score, if that score <= TAFF.
Faults can be injected in the filter, the affine stage, or both; no exact software check."""
import sys, os, json, time; sys.path.insert(0, 'src')
import numpy as np
from realreads import *
import affine
NREADS = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
E = float(sys.argv[2]) if len(sys.argv) > 2 else 0.002
TAFF = 32                      # [assumed] max affine penalty accepted (e.g. 8 mismatches at X = 4)
tag = f"e{E}_n{NREADS}"
t0 = time.time()
g, _ = load_genome('data/genome/bfragilis.fna.gz')
idx = Index(g, 15, 10)
reads, truth = simulate_reads(g, NREADS, E, seed=11)
rows, ro, win, _ = build_candidates(g, reads, truth, idx)
nc = len(rows)
x = pack_inputs(ro, win); xp = f'data/aff_{tag}.bin'; x.tofile(xp)
fref = ref_distance(ro, win, freestart=True)
aref = affine.ref_score(ro, win)
a0 = run_filter('data/netlist_affine.bin', xp, nc, 0, 0, 1)
assert (a0 == aref).all(), "affine netlist != reference"
print(f"{nc} candidates; affine netlist exact; {time.time()-t0:.0f}s", flush=True)
truthpos = np.array([t[0] for t in truth]); truthstr = np.array([t[1] for t in truth])

def mapping(fd, asc):
    acc = (fd <= 6) & (asc <= TAFF)
    best = np.full(NREADS, 999); pos = np.full(NREADS, -1); st = np.full(NREADS, -1)
    for k in np.nonzero(acc)[0]:
        t = rows[k, 0]
        if asc[k] < best[t]: best[t], pos[t], st[t] = asc[k], rows[k, 1], rows[k, 2]
    mapped = pos >= 0
    correct = mapped & (np.abs(pos - truthpos) <= 10) & (st == truthstr)
    return mapped, correct

m0, c0 = mapping(fref, aref)
print(f"fault-free two-stage: mapped {m0.mean():.4%} correct {c0.mean():.4%}", flush=True)
res = dict(tag=tag, nc=nc, ff_mapped=float(m0.mean()), ff_correct=float(c0.mean()), runs=[])
nets = {'none': ('data/netlist_minfirst_semi_free.bin', 'data/netlist_affine.bin'),
        'tmr_all': ('data/netlist_minfirst_semi_tmr_all_free.bin', 'data/netlist_affine_tmr_all.bin')}
for prot, rates in [('none', [1e-7, 1e-6, 7.6e-6, 1e-5, 1e-4]), ('tmr_all', [1e-5, 1e-4])]:
    for p in rates:
        for where in ['filter', 'affine', 'both']:
            fd = run_filter(nets[prot][0], xp, nc, 1, p, 7) if where in ('filter', 'both') else fref
            asc = run_filter(nets[prot][1], xp, nc, 1, p, 8) if where in ('affine', 'both') else aref
            m, c = mapping(fd, asc)
            lost = int((c0 & ~m).sum()); wrong = int((c0 & m & ~c).sum())
            r = dict(prot=prot, p=p, where=where, lost=lost, wrong=wrong, correct=float(c.mean()))
            res['runs'].append(r)
            print(f"{prot:7s} p={p:7.1e} faults in {where:6s}: unmapped-lost {lost:5d} ({lost/NREADS*1e6:7.0f} ppm)  wrong {wrong:5d} ({wrong/NREADS*1e6:7.0f} ppm)", flush=True)
json.dump(res, open(f'out/affine_{tag}.json', 'w'))
print('total', time.time() - t0)

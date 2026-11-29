"""A1.1: S1_results section 10 with DART-PIM's second-stage setting instead of WFA2-style penalties.

Second stage: unit costs (w_sub = w_op = w_ex = 1, gap of length n costs n), eth = 31, 5-bit scores, band +-31
(2 eth + 1 = 63 cells per row) [DART-PIM, arXiv 2411.03832v2]. This is banded edit distance. Two netlists:
  lin   : one-matrix linear cell (netlist.py, B = 5, W = 31)            2.53M gates
  gotoh : three-matrix cell with X = 1, O = 0, E = 1 (affine_param.py)  5.25M gates
Pipeline as in exp_affine.py / diag_ties.py: filter (free-start/free-end, band +-6, accept <= 6) then the second
stage on the same candidates; the read maps to the accepted candidate (filter <= 6 and score <= 31) with the
lowest second-stage score; tie-aware classification against fault-free scores. Faults in both stages.
Extra scheme CONS1: for unit costs the wider-band score can never exceed the filter distance (s <= d when
d < 15); candidates with s > d are re-scored exactly on the host.
usage: python3 src/exp_dartpim.py NREADS E
"""
import sys, json, time; sys.path.insert(0, 'src')
import numpy as np
from realreads import *
import affine_param as ap

NREADS = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
E = float(sys.argv[2]) if len(sys.argv) > 2 else 0.002
W2, TAFF = 31, 31
t0 = time.time()
g, _ = load_genome('data/genome/bfragilis.fna.gz'); idx = Index(g, 15, 10)
reads, truth = simulate_reads(g, NREADS, E, seed=11)
rows, ro, win, _ = build_candidates(g, reads, truth, idx); nc = len(rows)
win2 = np.stack([g[c - 3:c - 3 + L + W2] for c in rows[:, 1]])
xp1 = f'data/dp_f_e{E}_n{NREADS}.bin'; pack_inputs(ro, win).tofile(xp1)
xp2 = f'data/dp_s_e{E}_n{NREADS}.bin'; pack_inputs(ro, win2).tofile(xp2)
fref = ref_distance(ro, win, freestart=True)
sref = ap.ref_score(ro, win2, 1, 0, 1, 5, W2)
NETS = {'lin': 'data/netlist_lin_B5W31.bin', 'gotoh': 'data/netlist_aff_X1O0E1B5W31.bin',
        'lin_tmr': 'data/netlist_lin_B5W31_tmr_all.bin'}
FN, FN_TMR = 'data/netlist_minfirst_semi_free.bin', 'data/netlist_minfirst_semi_tmr_all_free.bin'
assert (run_filter(FN, xp1, nc, 0, 0, 1) == fref).all()
for k, nm in NETS.items():
    assert (run_filter(nm, xp2, nc, 0, 0, 1) == sref).all(), k
print(f"{nc} candidates; filter and all second-stage netlists exact on every window; {time.time()-t0:.0f}s", flush=True)
assert (sref[fref < 15] <= fref[fref < 15]).all()          # bound used by CONS1
tpos = np.array([t[0] for t in truth]); tstr = np.array([t[1] for t in truth])
cand_of = [[] for _ in range(NREADS)]
for k in range(nc): cand_of[rows[k, 0]].append(k)
istrue = np.array([abs(rows[k, 1] - tpos[rows[k, 0]]) <= 10 and rows[k, 2] == tstr[rows[k, 0]] for k in range(nc)])
best_true = np.full(NREADS, 999)
for k in np.nonzero(istrue)[0]: best_true[rows[k, 0]] = min(best_true[rows[k, 0]], sref[k])

def run(fd, sc, scheme=None):
    st = np.zeros(NREADS, np.int8); nres = 0
    for t in range(NREADS):
        acc = [k for k in cand_of[t] if fd[k] <= 6]
        if scheme == 'CONS1':
            bad = [k for k in acc if sc[k] > fd[k]]; nres += len(bad)
            val = {k: (sref[k] if sc[k] > fd[k] else sc[k]) for k in acc}
        else:
            val = {k: sc[k] for k in acc}
        acc = [k for k in acc if val[k] <= TAFF]
        if not acc: continue
        ch = min(acc, key=lambda k: val[k])
        st[t] = 1 if istrue[ch] else (3 if sref[ch] <= best_true[t] else 2)
    return st, nres

st0, _ = run(fref, sref); ok0 = st0 == 1
amb0 = np.mean(st0 == 3)
print(f"fault-free: correct {ok0.mean():.4%}, equal-score repeat {amb0:.4%}, worse {np.mean(st0 == 2):.4%}", flush=True)
res = dict(E=E, nreads=NREADS, nc=nc, ff_correct=float(ok0.mean()), gates={}, runs=[])
for k, nm in NETS.items(): res['gates'][k] = int(np.fromfile(nm, np.int32, 3)[1])
grid = [('lin', p) for p in (1e-6, 7.6e-6, 1e-5, 1e-4)] + [('gotoh', p) for p in (1e-6, 1e-5, 1e-4)] + [('lin_tmr', p) for p in (1e-5, 1e-4)]
for net, p in grid:
    fd = run_filter(FN_TMR if net.endswith('tmr') else FN, xp1, nc, 1, p, 7)
    sc = run_filter(NETS[net], xp2, nc, 1, p, 8)
    for scheme in ([None, 'CONS1'] if not net.endswith('tmr') else [None]):
        st, nres = run(fd, sc, scheme)
        lost, worse, tie = (int((ok0 & (st == v)).sum()) for v in (0, 2, 3))
        r = dict(net=net, p=p, scheme=scheme or 'none', lost_ppm=lost / NREADS * 1e6, worse_ppm=worse / NREADS * 1e6,
                 tie_ppm=tie / NREADS * 1e6, rescores_per_read=nres / NREADS)
        res['runs'].append(r)
        print(f"{net:8s} p={p:7.1e} {r['scheme']:6s}: lost {r['lost_ppm']:7.0f}  worse {r['worse_ppm']:6.0f}  tie {r['tie_ppm']:5.0f} ppm"
              f"  re-scores/read {r['rescores_per_read']:.3f}  {time.time()-t0:.0f}s", flush=True)
json.dump(res, open(f'out/dartpim_e{E}_n{NREADS}.json', 'w'), indent=1)
print('total', time.time() - t0)

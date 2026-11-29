"""Item 1: cheap fixes for silent wrong mappings when both stages run in memory.

After the (faulty) filter and (faulty) affine stage rank the accepted candidates of a read,
re-score only the top-ranked candidates with a checker, and map to the checked result:
  T1(x): re-score the best candidate with checker x; map to it if the re-score <= TAFF,
         otherwise move to the next candidate (at most 3 re-scores per read)
  T2(x): re-score the two best candidates with x; map to the lower re-score if <= TAFF
Checkers x: 'plain' = same unprotected affine netlist re-run (independent faults),
            'tmr'   = full-TMR affine netlist (faulted, voters included),
            'exact' = fault-free host computation (integer reference).
Cost is counted as extra affine-stage gate evaluations per read, relative to the affine stage itself."""
import sys, os, json, time; sys.path.insert(0, 'src')
import numpy as np
from realreads import *
import affine
NREADS = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
E = float(sys.argv[2]) if len(sys.argv) > 2 else 0.002
TAFF = 32
G_AFF, G_TMR = 1337798, 4219143
t0 = time.time()
g, _ = load_genome('data/genome/bfragilis.fna.gz')
idx = Index(g, 15, 10)
reads, truth = simulate_reads(g, NREADS, E, seed=11)
rows, ro, win, _ = build_candidates(g, reads, truth, idx)
nc = len(rows)
xp = f'data/rs_e{E}_n{NREADS}.bin'; pack_inputs(ro, win).tofile(xp)
fref = ref_distance(ro, win, freestart=True); aref = affine.ref_score(ro, win)
tpos = np.array([t[0] for t in truth]); tstr = np.array([t[1] for t in truth])
cand_of = [[] for _ in range(NREADS)]
for k in range(nc): cand_of[rows[k, 0]].append(k)
print(f"{nc} candidates, {time.time()-t0:.0f}s", flush=True)

def is_correct(t, k): return abs(rows[k, 1] - tpos[t]) <= 10 and rows[k, 2] == tstr[t]
istrue = np.array([is_correct(rows[k, 0], k) for k in range(nc)])
best_true = np.full(NREADS, 999)
for k in np.nonzero(istrue)[0]: best_true[rows[k, 0]] = min(best_true[rows[k, 0]], aref[k])

def run(fd, asc, checker=None, scheme=None):
    """returns per-read state 0 unmapped, 1 correct, 2 wrong; and number of re-scores"""
    st = np.zeros(NREADS, np.int8); nres = 0
    for t in range(NREADS):
        acc = sorted([k for k in cand_of[t] if fd[k] <= 6 and asc[k] <= TAFF], key=lambda k: asc[k])
        if not acc and scheme not in ('CONS', 'ALL'): continue
        if scheme is None:
            ch = acc[0]
        elif scheme == 'CONS':
            # cross-stage check: affine score s and linear distance d must satisfy 2d-2 <= s <= 8d+8;
            # candidates failing it are re-scored on the host (exact); then pick the best
            def sc(k):
                return asc[k] if 2 * fd[k] - 2 <= asc[k] <= 8 * fd[k] + 8 else aref[k]
            acc2 = [k for k in cand_of[t] if fd[k] <= 6]
            flagged = [k for k in acc2 if not (2 * fd[k] - 2 <= asc[k] <= 8 * fd[k] + 8)]
            nres += len(flagged)
            acc2 = [k for k in acc2 if sc(k) <= TAFF]
            ch = min(acc2, key=sc) if acc2 else None
        elif scheme == 'ALL':
            # host re-scores every filter-accepted candidate exactly (exact verification design)
            acc2 = [k for k in cand_of[t] if fd[k] <= 6 and aref[k] <= TAFF]
            nres += len([k for k in cand_of[t] if fd[k] <= 6])
            ch = min(acc2, key=lambda k: aref[k]) if acc2 else None
        elif scheme == 'T1':
            ch = None
            for k in acc[:3]:
                nres += 1
                if checker[k] <= TAFF: ch = k; break
        else:  # T2
            top = acc[:2]; nres += len(top)
            k = min(top, key=lambda k: checker[k])
            ch = k if checker[k] <= TAFF else None
        if ch is None: continue
        # 1 correct, 2 genuinely worse alignment reported, 3 equal-score repeat (ambiguous, not an error)
        st[t] = 1 if istrue[ch] else (3 if aref[ch] <= best_true[t] else 2)
    return st, nres

st0, _ = run(fref, aref)
ok0 = st0 == 1
print(f"fault-free: correct {ok0.mean():.4%}, wrong {np.mean(st0 == 2):.4%}", flush=True)
res = dict(E=E, nreads=NREADS, nc=nc, ff_correct=float(ok0.mean()), runs=[])
for p in [1e-6, 7.6e-6, 1e-5, 1e-4]:
    fd = run_filter('data/netlist_minfirst_semi_free.bin', xp, nc, 1, p, 7)
    asc = run_filter('data/netlist_affine.bin', xp, nc, 1, p, 8)
    chk = {'plain': run_filter('data/netlist_affine.bin', xp, nc, 1, p, 9),
           'tmr': run_filter('data/netlist_affine_tmr_all.bin', xp, nc, 1, p, 10),
           'exact': aref}
    acc_per_read = np.mean([sum(1 for k in cand_of[t] if fd[k] <= 6 and asc[k] <= TAFF) for t in range(NREADS)])
    variants = [('none', None, None)] + [(f'{s}-{c}', s, c) for s in ('T1', 'T2') for c in ('plain', 'tmr', 'exact')] + [('CONS-exact', 'CONS', 'exact'), ('ALL-exact', 'ALL', 'exact')]
    for name, s, c in variants:
        st, nres = run(fd, asc, chk[c] if c else None, s)
        lost = int((ok0 & (st == 0)).sum()); wrong = int((ok0 & (st == 2)).sum()); amb = int((ok0 & (st == 3)).sum())
        gper = {'plain': G_AFF, 'tmr': G_TMR, 'exact': 0, None: 0}[c]
        extra = nres / NREADS * gper / (acc_per_read * G_AFF) if gper else 0.0
        r = dict(p=p, scheme=name, lost=lost, wrong=wrong, ambiguous=amb, rescores_per_read=nres / NREADS,
                 extra_affine_work=extra, accepted_per_read=float(acc_per_read))
        res['runs'].append(r)
        print(f"p={p:7.1e} {name:10s} lost {lost/NREADS*1e6:6.0f} ppm  worse {wrong/NREADS*1e6:5.0f} ppm  tie-repeat {amb/NREADS*1e6:4.0f} ppm  "
              f"re-scores/read {nres/NREADS:.3f} extra in-memory affine work {extra:6.1%}", flush=True)
    fdt = run_filter('data/netlist_minfirst_semi_tmr_all_free.bin', xp, nc, 1, p, 11)
    st, _ = run(fdt, chk['tmr'])
    lost = int((ok0 & (st == 0)).sum()); wrong = int((ok0 & (st == 2)).sum()); amb = int((ok0 & (st == 3)).sum())
    res['runs'].append(dict(p=p, scheme='fullTMR-both', lost=lost, wrong=wrong, ambiguous=amb, rescores_per_read=0, extra_affine_work=2.15))
    print(f"p={p:7.1e} fullTMR-both lost {lost/NREADS*1e6:6.0f} ppm  worse {wrong/NREADS*1e6:5.0f} ppm  tie-repeat {amb/NREADS*1e6:4.0f} ppm  (3.15x gates in both stages)", flush=True)
json.dump(res, open(f'out/rescore_e{E}_n{NREADS}.json', 'w'))
print('total', time.time() - t0)

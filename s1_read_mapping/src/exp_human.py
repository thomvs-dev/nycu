"""A1.2: S1_results sections 9-11 on human chromosome 21 (GRCh38, 46,709,983 bp, from nf-core/test-datasets on
GitHub; N runs removed and the 35 ACGT segments >= 1 kb concatenated: 38,037,437 bp, 34 artificial junctions).

Same read model, seeding, filter, verification and second stage as exp_realreads.py / exp_affine.py / exp_rescore.py.
Schemes on the two-stage pipeline: none, CONS-exact (2d-2 <= s <= 8d+8, host re-score of failures), ALL-exact
(host re-scores every filter survivor = section 9 design).
usage: python3 src/exp_human.py NREADS E K W [READ_SEED]   (20,000 reads need about 3 GB; 100,000 do not fit in 7 GB)
"""
import sys, json, time; sys.path.insert(0, 'src')
import numpy as np
from realreads import *
import affine

NREADS = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
E = float(sys.argv[2]) if len(sys.argv) > 2 else 0.002
K, WM = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (15, 10)
RSEED = int(sys.argv[5]) if len(sys.argv) > 5 else 11
TAFF = 32
tag = f"chr21_e{E}_k{K}w{WM}_n{NREADS}_s{RSEED}"
t0 = time.time()
g, nbad = load_genome('data/genome/chr21_acgt.fna.gz')
idx = Index(g, K, WM)
reads, truth = simulate_reads(g, NREADS, E, seed=RSEED)
rows, ro, win, vwin = build_candidates(g, reads, truth, idx); nc = len(rows)
xp = f'data/hs_{tag}.bin'; pack_inputs(ro, win).tofile(xp)
fref = ref_distance(ro, win, freestart=True)
FN = {'none': 'data/netlist_minfirst_semi_free.bin', 'last10': 'data/netlist_minfirst_semi_K10_free.bin',
      'tmr_all': 'data/netlist_minfirst_semi_tmr_all_free.bin'}
assert (run_filter(FN['none'], xp, nc, 0, 0, 1) == fref).all()
ncand = np.bincount(rows[:, 0], minlength=NREADS)
print(f"genome {len(g)} bp (non-ACGT {nbad}); reads {NREADS}; candidates {nc} ({nc/NREADS:.2f}/read, median {np.median(ncand):.0f}, "
      f"p99 {np.percentile(ncand, 99):.0f}, max {ncand.max()}); filter netlist exact; {time.time()-t0:.0f}s", flush=True)
res = dict(tag=tag, nreads=NREADS, e=E, k=K, w=WM, ncand=nc, cand_hist=np.bincount(ncand).tolist(), s9=[], s10=[])

# ---- section 9: filter + exact verification
vdist = infix_distance(ro, vwin)
ideal = map_reads(rows, np.zeros(nc, int), vdist, truth, NREADS)
ff = map_reads(rows, fref, vdist, truth, NREADS)
res.update(ideal=float(ideal['correct'].mean()), ff=float(ff['correct'].mean()), ff_verif=ff['nverif'] / NREADS)
print(f"S9 verify-all correct {ideal['correct'].mean():.4%} (verif/read {ideal['nverif']/NREADS:.2f}); "
      f"fault-free filter correct {ff['correct'].mean():.4%} (verif/read {ff['nverif']/NREADS:.2f})", flush=True)
for net, p in [('none', 1e-6), ('none', 7.6e-6), ('none', 1e-5), ('none', 1e-4), ('last10', 1e-5), ('last10', 1e-4), ('tmr_all', 1e-5), ('tmr_all', 1e-4)]:
    for rep in range(2):
        d = run_filter(FN[net], xp, nc, 1, p, 100 + rep)
        m = map_reads(rows, d, vdist, truth, NREADS)
        lost = int((ff['correct'] & ~m['correct']).sum())
        r = dict(net=net, p=p, rep=rep, lost_ppm=lost / NREADS * 1e6, verif=m['nverif'] / NREADS)
        res['s9'].append(r)
        print(f"S9 {net:7s} p={p:7.1e} rep{rep}: lost {r['lost_ppm']:7.0f} ppm  verif/read {r['verif']:.2f}  {time.time()-t0:.0f}s", flush=True)

# ---- sections 10-11: filter + in-memory affine (WFA2-style penalties as in section 10)
aref = affine.ref_score(ro, win)
assert (run_filter('data/netlist_affine.bin', xp, nc, 0, 0, 1) == aref).all()
tpos = np.array([t[0] for t in truth]); tstr = np.array([t[1] for t in truth])
cand_of = [[] for _ in range(NREADS)]
for k in range(nc): cand_of[rows[k, 0]].append(k)
istrue = np.array([abs(rows[k, 1] - tpos[rows[k, 0]]) <= 10 and rows[k, 2] == tstr[rows[k, 0]] for k in range(nc)])
best_true = np.full(NREADS, 999)
for k in np.nonzero(istrue)[0]: best_true[rows[k, 0]] = min(best_true[rows[k, 0]], aref[k])

def run(fd, asc, scheme=None):
    st = np.zeros(NREADS, np.int8); nres = 0
    for t in range(NREADS):
        acc = [k for k in cand_of[t] if fd[k] <= 6]
        if scheme == 'CONS':
            ok = lambda k: 2 * fd[k] - 2 <= asc[k] <= 8 * fd[k] + 8
            bad = [k for k in acc if not ok(k)]; nres += len(bad)
            val = {k: (asc[k] if ok(k) else aref[k]) for k in acc}
        elif scheme == 'ALL':
            nres += len(acc); val = {k: aref[k] for k in acc}
        else:
            val = {k: asc[k] for k in acc}
        acc = [k for k in acc if val[k] <= TAFF]
        if not acc: continue
        ch = min(acc, key=lambda k: val[k])
        st[t] = 1 if istrue[ch] else (3 if aref[ch] <= best_true[t] else 2)
    return st, nres

st0, _ = run(fref, aref); ok0 = st0 == 1
res.update(s10_ff_correct=float(ok0.mean()), s10_ff_repeat=float(np.mean(st0 == 3)))
print(f"S10 fault-free two-stage: correct {ok0.mean():.4%}, equal-score repeat {np.mean(st0 == 3):.4%}", flush=True)
for p in [1e-6, 7.6e-6, 1e-5, 1e-4]:
    fd = run_filter(FN['none'], xp, nc, 1, p, 7)
    asc = run_filter('data/netlist_affine.bin', xp, nc, 1, p, 8)
    for scheme in ['none', 'CONS', 'ALL']:
        st, nres = run(fd, asc, None if scheme == 'none' else scheme)
        lost, worse, tie = (int((ok0 & (st == v)).sum()) for v in (0, 2, 3))
        r = dict(p=p, scheme=scheme, lost_ppm=lost / NREADS * 1e6, worse_ppm=worse / NREADS * 1e6, tie_ppm=tie / NREADS * 1e6,
                 rescores_per_read=nres / NREADS)
        res['s10'].append(r)
        print(f"S10 p={p:7.1e} {scheme:5s}: lost {r['lost_ppm']:7.0f}  worse {r['worse_ppm']:6.0f}  tie {r['tie_ppm']:5.0f} ppm  "
              f"host re-scores/read {r['rescores_per_read']:.3f}  {time.time()-t0:.0f}s", flush=True)
json.dump(res, open(f'out/human_{tag}.json', 'w'), indent=1)
print('total', time.time() - t0)

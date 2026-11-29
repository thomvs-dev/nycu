"""A0 reproduction, real genome (S1_results sections 9-11), p = 1e-5, 0.2% read error, k15/w10, 100,000 reads.
Seeds as in the original scripts (exp_realreads: filter seeds 100/101; diag_ties/exp_rescore: filter 7, affine 8).
Run from the S1 code root."""
import sys, json, time
sys.path.insert(0, 'src')
import numpy as np
from realreads import *
import affine

NREADS, E, P, TAFF = 100000, 0.002, 1e-5, 32
t0 = time.time(); out = {}
g, _ = load_genome('data/genome/bfragilis.fna.gz')
idx = Index(g, 15, 10)
reads, truth = simulate_reads(g, NREADS, E, seed=11)
rows, ro, win, vwin = build_candidates(g, reads, truth, idx); nc = len(rows)
xp = 'data/repro_rr.bin'; pack_inputs(ro, win).tofile(xp)
fref = ref_distance(ro, win, freestart=True)
d0 = run_filter('data/netlist_minfirst_semi_free.bin', xp, nc, 0, 0, 1)
assert (d0 == fref).all()
print(f"{nc} candidates ({nc/NREADS:.2f}/read; doc 1.65); filter netlist exact on all windows  {time.time()-t0:.0f}s", flush=True)
out['cand_per_read'] = nc / NREADS

# Section 9: filter + exact verification
vdist = infix_distance(ro, vwin)
ff = map_reads(rows, fref, vdist, truth, NREADS)
print(f"S9 fault-free correct {ff['correct'].mean():.2%} (doc 99.40%)", flush=True)
for rep in range(2):
    d = run_filter('data/netlist_minfirst_semi_free.bin', xp, nc, 1, P, 100 + rep)
    m = map_reads(rows, d, vdist, truth, NREADS)
    lost = int((ff['correct'] & ~m['correct']).sum())
    out[f's9_lost_ppm_rep{rep}'] = lost / NREADS * 1e6; out[f's9_verif_rep{rep}'] = m['nverif'] / NREADS
    print(f"S9 1e-5 rep{rep}: lost {lost/NREADS*1e6:.0f} ppm, verif/read {m['nverif']/NREADS:.2f} (doc 200-240 ppm, 1.04)  {time.time()-t0:.0f}s", flush=True)

# Sections 10-11: filter + in-memory affine, tie-aware; CONS-exact fix
aref = affine.ref_score(ro, win)
a0 = run_filter('data/netlist_affine.bin', xp, nc, 0, 0, 1)
assert (a0 == aref).all()
tpos = np.array([t[0] for t in truth]); tstr = np.array([t[1] for t in truth])
cand_of = [[] for _ in range(NREADS)]
for k in range(nc): cand_of[rows[k, 0]].append(k)
istrue = np.array([abs(rows[k, 1] - tpos[rows[k, 0]]) <= 10 and rows[k, 2] == tstr[rows[k, 0]] for k in range(nc)])
best_true = np.full(NREADS, 999)
for k in np.nonzero(istrue)[0]: best_true[rows[k, 0]] = min(best_true[rows[k, 0]], aref[k])

def run(fd, asc, scheme=None):
    st = np.zeros(NREADS, np.int8); nres = 0
    for t in range(NREADS):
        if scheme is None:
            acc = [k for k in cand_of[t] if fd[k] <= 6 and asc[k] <= TAFF]
            if not acc: continue
            ch = min(acc, key=lambda k: asc[k])
        else:  # CONS: 2d-2 <= s <= 8d+8, failing candidates re-scored exactly on the host
            ok = lambda k: 2 * fd[k] - 2 <= asc[k] <= 8 * fd[k] + 8
            sc = lambda k: asc[k] if ok(k) else aref[k]
            acc2 = [k for k in cand_of[t] if fd[k] <= 6]
            nres += sum(1 for k in acc2 if not ok(k))
            acc2 = [k for k in acc2 if sc(k) <= TAFF]
            if not acc2: continue
            ch = min(acc2, key=sc)
        st[t] = 1 if istrue[ch] else (3 if aref[ch] <= best_true[t] else 2)
    return st, nres

st0, _ = run(fref, aref); ok0 = st0 == 1
fd = run_filter('data/netlist_minfirst_semi_free.bin', xp, nc, 1, P, 7)
asc = run_filter('data/netlist_affine.bin', xp, nc, 1, P, 8)
for name, s in [('none', None), ('CONS-exact', 'CONS')]:
    st, nres = run(fd, asc, s)
    lost, worse, tie = [int((ok0 & (st == v)).sum()) * 10 for v in (0, 2, 3)]
    out[f's10_11_{name}'] = dict(lost_ppm=lost, worse_ppm=worse, tie_ppm=tie, rescores_per_read=nres / NREADS)
    print(f"S10/11 {name} 1e-5: lost {lost} / worse {worse} / tie {tie} ppm, re-scores/read {nres/NREADS:.3f}  {time.time()-t0:.0f}s", flush=True)
print("doc: none 1,440 / 340 / 410; CONS-exact 320 / 140, 0.12 re-scores/read")
json.dump(out, open('out/repro_A0_real.json', 'w'), indent=1)
print('total', time.time() - t0)

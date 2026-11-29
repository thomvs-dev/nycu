"""Why do wrong mappings happen? Classify each wrong mapping by what happened to the true candidate,
and test a cheap cross-stage consistency check (affine score vs linear distance)."""
import sys, os, json; sys.path.insert(0, 'src')
import numpy as np
from realreads import *
import affine
NREADS, E, TAFF = 100000, 0.002, 32
g, _ = load_genome('data/genome/bfragilis.fna.gz'); idx = Index(g, 15, 10)
reads, truth = simulate_reads(g, NREADS, E, seed=11)
rows, ro, win, _ = build_candidates(g, reads, truth, idx); nc = len(rows)
xp = f'data/rs_e{E}_n{NREADS}.bin'
fref = ref_distance(ro, win, freestart=True); aref = affine.ref_score(ro, win)
tpos = np.array([t[0] for t in truth]); tstr = np.array([t[1] for t in truth])
istrue = np.array([abs(rows[k,1]-tpos[rows[k,0]]) <= 10 and rows[k,2] == tstr[rows[k,0]] for k in range(nc)])
cand_of = [[] for _ in range(NREADS)]
for k in range(nc): cand_of[rows[k, 0]].append(k)
print("score/distance ratio on fault-free candidates with d<=6, d>0:",
      np.percentile((aref/np.maximum(fref,1))[(fref<=6)&(fref>0)&(aref<=TAFF)], [0, 1, 50, 99, 100]))
def pick(fd, asc, cons=None):
    out = np.full(NREADS, -1)
    for t in range(NREADS):
        acc = [k for k in cand_of[t] if fd[k] <= 6 and asc[k] <= TAFF]
        if cons is not None: acc = [k for k in acc if cons(k)]
        if acc: out[t] = min(acc, key=lambda k: asc[k])
    return out
c0 = pick(fref, aref); ok0 = np.array([c0[t] >= 0 and istrue[c0[t]] for t in range(NREADS)])
for p in [1e-6, 1e-5, 1e-4]:
    fd = run_filter('data/netlist_minfirst_semi_free.bin', xp, nc, 1, p, 7)
    asc = run_filter('data/netlist_affine.bin', xp, nc, 1, p, 8)
    ch = pick(fd, asc)
    cats = {}
    for t in np.nonzero(ok0)[0]:
        if ch[t] < 0 or istrue[ch[t]]: continue
        tk = [k for k in cand_of[t] if istrue[k]]
        k = tk[0]
        if fd[k] > 6: c = 'true rejected by filter fault'
        elif asc[k] > TAFF: c = 'true score pushed above TAFF'
        elif asc[k] > asc[ch[t]] and aref[k] <= aref[ch[t]]: c = 'true score raised above decoy' if asc[k] != aref[k] else 'decoy score lowered below true'
        elif asc[ch[t]] != aref[ch[t]]: c = 'decoy score lowered below true'
        else: c = 'tie / other'
        cats[c] = cats.get(c, 0) + 1
    # consistency check: linear distance d (filter) and affine score s must satisfy 2d <= s <= 8d (+ free-end slack)
    def cons(k): d = fd[k]; s = asc[k]; return 2*d - 2 <= s <= 8*d + 8
    # repair: candidates failing the check are re-scored exactly (host), others keep in-memory scores
    bad = np.array([not cons(k) for k in range(nc)]); asc_fix = asc.copy(); asc_fix[bad] = aref[bad]; fd_fix = fd.copy(); fd_fix[bad] = fref[bad]
    chf = pick(fd_fix, asc_fix)
    wrong_f = int(sum(1 for t in np.nonzero(ok0)[0] if chf[t] >= 0 and not istrue[chf[t]]))
    lost_f = int(sum(1 for t in np.nonzero(ok0)[0] if chf[t] < 0))
    print(f"p={p:.0e} wrong-mapping causes: {cats}")
    print(f"   consistency check flags {bad.mean():.3%} of candidates (fault-free flags {np.mean([not (2*fref[k]-2 <= aref[k] <= 8*fref[k]+8) for k in range(nc)]):.3%}); after exact re-score of flagged: wrong {wrong_f} ({wrong_f*10} ppm), lost {lost_f} ({lost_f*10} ppm)", flush=True)

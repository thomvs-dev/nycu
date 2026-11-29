"""How many 'wrong mappings' are equal-score repeats (ties) rather than genuinely worse alignments?"""
import sys; sys.path.insert(0, 'src')
import numpy as np
from realreads import *
import affine
for E in [0.002, 0.01]:
    NREADS, TAFF = 100000, 32
    g, _ = load_genome('data/genome/bfragilis.fna.gz'); idx = Index(g, 15, 10)
    reads, truth = simulate_reads(g, NREADS, E, seed=11)
    rows, ro, win, _ = build_candidates(g, reads, truth, idx); nc = len(rows)
    xp = f'data/rs_e{E}_n{NREADS}.bin'
    fref = ref_distance(ro, win, freestart=True); aref = affine.ref_score(ro, win)
    tpos = np.array([t[0] for t in truth]); tstr = np.array([t[1] for t in truth])
    istrue = np.array([abs(rows[k,1]-tpos[rows[k,0]]) <= 10 and rows[k,2] == tstr[rows[k,0]] for k in range(nc)])
    cand_of = [[] for _ in range(NREADS)]
    for k in range(nc): cand_of[rows[k, 0]].append(k)
    best_true = np.full(NREADS, 999)
    for k in np.nonzero(istrue)[0]: best_true[rows[k,0]] = min(best_true[rows[k,0]], aref[k])
    # fault-free: reads whose best decoy ties or beats the true location (genuinely ambiguous)
    amb = np.zeros(NREADS, bool)
    for t in range(NREADS):
        dec = [aref[k] for k in cand_of[t] if not istrue[k] and fref[k] <= 6 and aref[k] <= TAFF]
        if dec and min(dec) <= best_true[t]: amb[t] = True
    print(f"E={E}: reads with a decoy scoring <= the true location (fault-free): {amb.mean():.3%}")
    def pick(fd, asc):
        out = np.full(NREADS, -1)
        for t in range(NREADS):
            acc = [k for k in cand_of[t] if fd[k] <= 6 and asc[k] <= TAFF]
            if acc: out[t] = min(acc, key=lambda k: asc[k])
        return out
    c0 = pick(fref, aref)
    ok0 = np.array([c0[t] >= 0 and istrue[c0[t]] for t in range(NREADS)])
    for p in [1e-6, 7.6e-6, 1e-5, 1e-4]:
        fd = run_filter('data/netlist_minfirst_semi_free.bin', xp, nc, 1, p, 7)
        asc = run_filter('data/netlist_affine.bin', xp, nc, 1, p, 8)
        ch = pick(fd, asc)
        tie = worse = 0
        for t in np.nonzero(ok0)[0]:
            if ch[t] < 0 or istrue[ch[t]]: continue
            if aref[ch[t]] <= best_true[t]: tie += 1      # chosen decoy is an equally good (or better) alignment
            else: worse += 1                              # a genuinely worse alignment was reported
        print(f"  p={p:.1e}: wrong mappings {tie+worse} = {tie} equal-score repeats + {worse} genuinely worse ({worse*10} ppm)", flush=True)

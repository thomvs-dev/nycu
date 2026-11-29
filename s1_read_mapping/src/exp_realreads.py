"""Step 2 driver: real genome, simulated reads, seeding, faulty filter, exact verification."""
import sys, os, json, time; sys.path.insert(0, 'src')
import numpy as np
from realreads import *
NREADS = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
E = float(sys.argv[2]) if len(sys.argv) > 2 else 0.002
K, WM = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (15, 10)
tag = f"e{E}_k{K}w{WM}_n{NREADS}"
t0 = time.time()
g, nbad = load_genome('data/genome/bfragilis.fna.gz')
idx = Index(g, K, WM)
reads, truth = simulate_reads(g, NREADS, E, seed=11)
rows, ro, win, vwin = build_candidates(g, reads, truth, idx)
nc = len(rows)
print(f"genome {len(g)} bp (non-ACGT {nbad}); minimizers {len(idx.h)}; reads {NREADS}; candidates {nc} ({nc/NREADS:.2f}/read); {time.time()-t0:.0f}s", flush=True)
x = pack_inputs(ro, win); xp = f'data/rr_{tag}.bin'; x.tofile(xp)
ref = ref_distance(ro, win, freestart=True)
d0 = run_filter('data/netlist_minfirst_semi_free.bin', xp, nc, 0, 0, 1)
assert (d0 == ref).all(), "netlist != integer reference"
vdist = infix_distance(ro, vwin)
print(f"netlist exact on all {nc} windows; verification done {time.time()-t0:.0f}s", flush=True)
# references: ideal (verify every candidate) and fault-free filter
ideal = map_reads(rows, np.zeros(nc, int), vdist, truth, NREADS)
ff = map_reads(rows, ref, vdist, truth, NREADS)
true_mask = np.array([abs(rows[k,1]-truth[rows[k,0]][0])<=10 and rows[k,2]==truth[rows[k,0]][1] for k in range(nc)])
print(f"ideal (verify all): correct {ideal['correct'].mean():.4%} verif/read {ideal['nverif']/NREADS:.2f}")
print(f"fault-free filter : correct {ff['correct'].mean():.4%} verif/read {ff['nverif']/NREADS:.2f}; true candidates {true_mask.sum()} ({true_mask.sum()/NREADS:.3f}/read); decoys {nc-true_mask.sum()}")
print("true-candidate filter distance hist:", np.bincount(ref[true_mask], minlength=16).tolist())
print("decoy filter distance hist        :", np.bincount(ref[~true_mask], minlength=16).tolist())
res = dict(tag=tag, nreads=NREADS, e=E, k=K, w=WM, ncand=nc, ideal=float(ideal['correct'].mean()), ff=float(ff['correct'].mean()),
           ff_verif=ff['nverif']/NREADS, true_hist=np.bincount(ref[true_mask], minlength=16).tolist(),
           decoy_hist=np.bincount(ref[~true_mask], minlength=16).tolist(), runs=[])
nets = {'none': 'data/netlist_minfirst_semi_free.bin', 'last10': 'data/netlist_minfirst_semi_K10_free.bin', 'tmr_all': 'data/netlist_minfirst_semi_tmr_all_free.bin'}
grid = [('none', p) for p in [1e-6, 7.6e-6, 1e-5, 3e-5, 1e-4]] + [('last10', p) for p in [1e-5, 1e-4]] + [('tmr_all', p) for p in [1e-5, 1e-4]]
for net, p in grid:
    for rep in range(2):
        d = run_filter(nets[net], xp, nc, 1, p, 100 + rep)
        m = map_reads(rows, d, vdist, truth, NREADS)
        lost = int((ff['correct'] & ~m['correct']).sum()); wrong = int((m['mapped'] & ~m['correct'] & ff['correct']).sum())
        r = dict(net=net, p=p, rep=rep, correct=float(m['correct'].mean()), lost=lost, wrong=wrong,
                 verif=m['nverif']/NREADS, true_rej=int(((d > TH) & (ref <= TH) & true_mask).sum()),
                 decoy_acc=int(((d <= TH) & (ref > TH) & ~true_mask).sum()))
        res['runs'].append(r)
        print(f"{net:8s} p={p:7.1e} rep{rep}: correct {r['correct']:.4%} lost {lost} ({lost/NREADS*1e6:.0f} ppm) wrong {wrong} verif/read {r['verif']:.2f} trueRej {r['true_rej']} decoyAcc {r['decoy_acc']}", flush=True)
json.dump(res, open(f'out/realreads_{tag}.json', 'w'))
print('total', time.time() - t0)

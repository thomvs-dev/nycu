"""A1.3 on real reads: section 9 pipeline (filter + exact verification) with the checked filter netlist.
Policies for flagged candidates: band10 = host recompute of the banded filter if 7 <= d <= 10; all = every flagged.
Baselines: unprotected, last-10 TMR, full TMR (same reads, same fault seeds 100/101).
usage: python3 src/exp_real_check.py GENOME(bfragilis|chr21) NREADS E [READ_SEED]
"""
import sys, json, time; sys.path.insert(0, 'src')
import numpy as np
from realreads import *

GEN = sys.argv[1]; NREADS = int(sys.argv[2]); E = float(sys.argv[3])
RSEED = int(sys.argv[4]) if len(sys.argv) > 4 else 11
import os
PLIST = [float(x) for x in os.environ.get('PLIST', '1e-6,1e-5,1e-4').split(',')]
OUTSFX = os.environ.get('OUTSFX', '')
path = {'bfragilis': 'data/genome/bfragilis.fna.gz', 'chr21': 'data/genome/chr21_acgt.fna.gz'}[GEN]
tag = f"{GEN}_e{E}_n{NREADS}_s{RSEED}"
t0 = time.time()
g, _ = load_genome(path); idx = Index(g, 15, 10)
reads, truth = simulate_reads(g, NREADS, E, seed=RSEED)
rows, ro, win, vwin = build_candidates(g, reads, truth, idx); nc = len(rows)
xp = f'data/rc_{tag}.bin'; pack_inputs(ro, win).tofile(xp)
fref = ref_distance(ro, win, freestart=True)
NETS = {'none': 'data/netlist_minfirst_semi_free.bin', 'last10': 'data/netlist_minfirst_semi_K10_free.bin',
        'tmr_all': 'data/netlist_minfirst_semi_tmr_all_free.bin', 'check': 'data/netlist_minfirst_semi_free_chk.bin'}
G = {k: int(np.fromfile(v, np.int32, 3)[1]) for k, v in NETS.items()}
r0 = run_filter(NETS['check'], xp, nc, 0, 0, 1)
assert ((r0 & 15) == fref).all() and ((r0 >> 4) == 0).all()
vdist = infix_distance(ro, vwin)
ff = map_reads(rows, fref, vdist, truth, NREADS)
print(f"{GEN}: {nc} candidates ({nc/NREADS:.2f}/read); checked netlist exact, no false flags fault-free; "
      f"fault-free correct {ff['correct'].mean():.4%}; {time.time()-t0:.0f}s", flush=True)
res = dict(tag=tag, nc=nc, gates=G, runs=[])
for p in PLIST:
    for net in NETS:
        for rep in range(2):
            r = run_filter(NETS[net], xp, nc, 1, p, 100 + rep)
            d, f = (r & 15, r >> 4) if net == 'check' else (r, np.zeros(nc, int))
            for pol in (['none'] if net != 'check' else ['band10', 'all']):
                rec = (f == 1) & (((d >= 7) & (d <= 10)) if pol == 'band10' else True)
                dd = np.where(rec, fref, d)
                m = map_reads(rows, dd, vdist, truth, NREADS)
                lost = int((ff['correct'] & ~m['correct']).sum())
                row = dict(p=p, net=net, policy=pol, rep=rep, gates_x=G[net] / G['none'], lost_ppm=lost / NREADS * 1e6,
                           verif=m['nverif'] / NREADS, host_recompute=float(rec.sum()) / NREADS, flagged=float(f.mean()))
                res['runs'].append(row)
                print(f"p={p:7.1e} {net:8s} {pol:6s} rep{rep} x{row['gates_x']:.2f}: lost {row['lost_ppm']:6.0f} ppm  verif/read {row['verif']:.2f}  "
                      f"host filter recomputes/read {row['host_recompute']:.2f}  flagged {row['flagged']:.1%}  {time.time()-t0:.0f}s", flush=True)
json.dump(res, open(f'out/realcheck_{tag}{OUTSFX}.json', 'w'), indent=1)
print('total', time.time() - t0)

"""Step 3/4: per-edit-count distance distributions under faults, for threshold-slack analysis."""
import sys, json; sys.path.insert(0,'src')
from run import *
out={}
cls=[f"true_k{k}" for k in range(7)]+[f"decoy_k{k}" for k in range(7,11)]+["random"]
for nm in ['minfirst','minfirst_K10','minfirst_tmr_all']:
    net=f'data/netlist_{nm}.bin'
    for p in [1e-7,1e-6,1e-5,1e-4]:
        for c in cls:
            n=40000 if c=='random' else 20000
            r=campaign(net,c,n,1,p,seed=61,keep=True)
            d=np.array(r['dist']); ref=np.array(r['ref'])
            out[f'{nm}|{p}|{c}']=dict(hist=np.bincount(d,minlength=16).tolist(),ref_hist=np.bincount(ref,minlength=16).tolist(),n=n)
        print(nm,p,flush=True)
json.dump(out,open('out/e2e.json','w'))

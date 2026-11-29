"""Step 4: gate-level protection schemes (all faults also hit voter gates)."""
import sys, json, subprocess; sys.path.insert(0,'src')
from run import *
names=['minfirst','minfirst_sat_final','minfirst_sat_chain','minfirst_K10','minfirst_sat_final_K10','minfirst_sat_final_K25','minfirst_tmr_all']
base_g=None; out={}
for nm in names:
    net=f'data/netlist_{nm}.bin'
    G=int(np.fromfile(net,np.int32,3)[1]); base_g=base_g or G
    # exactness check
    for c in CLASSES:
        r=campaign(net,c,2000,0,0)
        assert r['dist_unchanged']==2000, (nm,c)
    for c in CLASSES:
        rs=campaign(net,c,50000,2,0,seed=51)
        line=f"{nm:24s} x{G/base_g:4.2f} {c:11s} single {rs['flip_rate'][0]:.3e}"
        out[f'{nm}_single_{c}']=dict(flips=rs['flips'],n=50000,G=G)
        for p in [1e-6,1e-5,1e-4]:
            r=campaign(net,c,20000,1,p,seed=52)
            line+=f" | {p:g}: {r['flip_rate'][0]:7.3%}"
            out[f'{nm}_{p}_{c}']=dict(flips=r['flips'],n=20000,fa=r['false_accept'],fr=r['false_reject'],G=G,mean_faults=r['mean_faults'])
        print(line,flush=True)
json.dump(out,open('out/protect.json','w'))

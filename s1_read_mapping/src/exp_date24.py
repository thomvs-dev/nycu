"""Step 1 of the follow-up: DATE 2024 two-rate fault model on our filter; averaged-score vs decision metrics."""
import sys, json; sys.path.insert(0,'src')
from run import *
net='data/netlist_minfirst.bin'; N=10000
rates=[1e-7,1e-6,1e-5,1e-4,1e-3]
cls=['true_pois05','true_5_6','decoy_7_10','random']
pools={}
for c in cls: pools[c]=instances(c,N,1000+list(CLASSES).index(c))
out={}
for per in ['1','0']:
    for pn in rates:
        for pe in rates:
            rec={}
            for c in cls:
                path,ref=pools[c]
                r=simulate(net,path,N,7,0,int(pn*1e9+pe*1e7)%99991+int(per),{'PN':repr(pn),'PE':repr(pe),'PERIODIC':per})
                rec[c]=dict(d=r[:,0].tolist(),d0=ref.tolist(),ev=float(r[:,1].mean()))
            out[f'{per}|{pn}|{pe}']=rec
            print(per,pn,pe,'events/inst %.2f'%rec['random']['ev'],flush=True)
json.dump(out,open('out/date24_grid.json','w'))

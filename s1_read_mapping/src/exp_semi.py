"""Step 1a redone on the semi-global netlist (free end), indel fraction 0 / 0.1 / 0.3 [assumed]."""
import sys, json; sys.path.insert(0,'src')
from run import *
net='data/netlist_minfirst_semi.bin'; out={}
def show(tag,r):
    print(f"{tag:36s} f/inst {r['mean_faults']:7.3f} ff_acc {r['ff_accept']:.3f} flip {r['flip_rate'][0]:8.4%} [{r['flip_rate'][1]:.4%},{r['flip_rate'][2]:.4%}] FA {r['false_accept']:5d} FR {r['false_reject']:5d}",flush=True)
    r['gates_first']=r['dist']=r['ref']=None
for fr in [0.0,0.1,0.3]:
    for c in CLASSES:
        if c=='random' and fr>0: continue
        r=campaign(net,c,100000,2,0,seed=41,indel_frac=fr,semi=True); show(f"semi indel{fr} single {c}",r); out[f"{fr}_single_{c}"]=r
        for p in [1e-6,1e-5,1e-4]:
            r=campaign(net,c,20000,1,p,seed=42,indel_frac=fr,semi=True); show(f"semi indel{fr} p={p:g} {c}",r); out[f"{fr}_{p}_{c}"]=r
json.dump(out,open('out/semi.json','w'))

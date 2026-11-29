"""Step 1: indels (a), other fault models (b), larger samples (d)."""
import sys, json, time; sys.path.insert(0,'src')
from run import *
net='data/netlist_minfirst.bin'
out={}
N1, N2 = 100000, 20000
rates=[1e-6,1e-5,1e-4]
def show(tag,r):
    print(f"{tag:42s} faults/inst {r['mean_faults']:8.3f} ff_acc {r['ff_accept']:.3f} flip {r['flip_rate'][0]:8.4%} [{r['flip_rate'][1]:.4%},{r['flip_rate'][2]:.4%}] FA {r['false_accept']:5d} FR {r['false_reject']:5d} unchanged {r['unchanged_rate'][0]:.4f}",flush=True)
    r['gates_first']=r['dist']=r['ref']=None
# (a) indels: fraction of edits that are indels [assumed 10%, 30%]
for fr in [0.1,0.3]:
    for c in ['true_0_2','true_5_6','decoy_7_10']:
        r=campaign(net,c,N1,2,0,seed=21,indel_frac=fr); show(f"indel{fr} single {c}",r); out[f"indel{fr}_single_{c}"]=r
        for p in rates:
            r=campaign(net,c,N2,1,p,seed=22,indel_frac=fr); show(f"indel{fr} p={p:g} {c}",r); out[f"indel{fr}_{p}_{c}"]=r
# (b) fault models
for kind,name in [(4,'init_fail_to0'),(5,'eval_fail_to1')]:
    for c in CLASSES:
        r=campaign(net,c,N1,6,0,seed=31,env={'SINGLE_KIND':str(kind)}); show(f"{name} single {c}",r); out[f"{name}_single_{c}"]=r
for mode,name in [(3,'stuck_at'),(4,'init_fail_to0'),(5,'eval_fail_to1')]:
    for p in rates:
        for c in CLASSES:
            r=campaign(net,c,N2,mode,p,seed=32); show(f"{name} p={p:g} {c}",r); out[f"{name}_{p}_{c}"]=r
json.dump(out,open('out/step1.json','w'))

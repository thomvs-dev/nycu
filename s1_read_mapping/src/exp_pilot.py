"""Step 0: reproduce the pilot (substitution-only, transient flips)."""
import sys, json, time; sys.path.insert(0,'src')
from run import *
NL=sys.argv[1] if len(sys.argv)>1 else 'minfirst'
net=f'data/netlist_{NL}.bin'
NS=int(sys.argv[2]) if len(sys.argv)>2 else 50000
NW_=int(sys.argv[3]) if len(sys.argv)>3 else 20000
out={'netlist':NL,'single':{},'sweep':{}}
t=time.time()
for c in CLASSES:
    r=campaign(net,c,NS,2,0,seed=11)
    out['single'][c]=r
    print(f"single {c}: unchanged {r['unchanged_rate'][0]:.4f} flip {r['flips']}/{NS} = {r['flip_rate'][0]:.2e} [{r['flip_rate'][1]:.2e},{r['flip_rate'][2]:.2e}] FA {r['false_accept']} FR {r['false_reject']} ff_acc {r['ff_accept']:.4f}",flush=True)
print('t',time.time()-t)
for p in [1e-7,1e-6,7.6e-6,1e-5,1e-4,2.1e-4,6e-3]:
    for c in CLASSES:
        r=campaign(net,c,NW_,1,p,seed=int(p*1e9)%100000+3)
        r['gates_first']=r['dist']=r['ref']=None
        out['sweep'][f'{p}_{c}']=r
        print(f"p={p:g} {c}: faults/inst {r['mean_faults']:.3f} flip {r['flip_rate'][0]:.4%} [{r['flip_rate'][1]:.4%},{r['flip_rate'][2]:.4%}] FA {r['false_accept']} FR {r['false_reject']}",flush=True)
print('t',time.time()-t)
json.dump(out,open(f'out/pilot_{NL}.json','w'))

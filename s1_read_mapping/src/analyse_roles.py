"""Which gates cause decision flips: per-role and per-row vulnerability from single-fault runs."""
import json, sys, numpy as np, collections
sys.path.insert(0,'src'); import netlist
v=sys.argv[1] if len(sys.argv)>1 else 'minfirst'
nl=netlist.build(variant=v); role=nl['role']; tag=nl['tag']
row=np.array([nl['cell_of'][t][0] if t>=0 else -1 for t in tag])
d=json.load(open(f'out/pilot_{v}.json'))
roles=sorted(set(role)); G=len(role)
print(f"{'role':18s} share  " + "  ".join(f"{c:>12s}" for c in d['single']))
tot={c:0 for c in d['single']}
res={}
for r in roles:
    line=f"{r:18s} {np.mean(role==r):5.1%}"
    for c,x in d['single'].items():
        g=np.array(x['gates_first']); dist=np.array(x['dist']); ref=np.array(x['ref'])
        flip=(dist<=6)!=(ref<=6); m=role[g]==r
        line+=f"  {flip[m].mean():6.2%}({flip[m].sum():4d})"
        res.setdefault(c,{})[r]=(int(flip[m].sum()),int(m.sum()))
    print(line)
print("\nshare of all flips by row block (true_5_6, decoy_7_10, random)")
for lo in range(0,150,25):
    line=f"rows {lo+1:3d}-{lo+25:3d}"
    for c in ['true_5_6','decoy_7_10','random']:
        x=d['single'][c];g=np.array(x['gates_first']);flip=(np.array(x['dist'])<=6)!=(np.array(x['ref'])<=6)
        rr=row[g]; m=(rr>lo)&(rr<=lo+25)
        line+=f"  {flip[m].sum()/max(1,flip.sum()):6.1%}"
    print(line)
json.dump(res,open(f'out/roles_{v}.json','w'))

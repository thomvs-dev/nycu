"""A7 (2026-12-05): per-candidate early rejection in the banded filter. Stops a candidate when every band cell of a row
exceeds the threshold (final distance can only grow). Reports work fraction vs full filter.
usage (from s1_read_mapping/): python3 src/a7_early_reject.py data/genome/<genome>.fna.gz <reads>"""
import sys, os, numpy as np
sys.path.insert(0,'src')
import realreads as rr
from instances import SATV
L,W,TH=150,6,6
g,_=rr.load_genome(sys.argv[1]) if len(sys.argv)>1 else rr.load_genome('data/genome/bfragilis.fna.gz')
nr=int(sys.argv[2]) if len(sys.argv)>2 else 3000
reads,truth=rr.simulate_reads(g,nr,0.002,seed=5)
idx=rr.Index(g,15,10)
rows,ro,win,_=rr.build_candidates(g,reads,truth,idx)
n=len(ro); INF=SATV
prev=np.full((n,L+W+1),INF,np.int32); prev[:,0:W+1]=0
first=np.full(n,L+1)
for i in range(1,L+1):
    cur=np.full((n,L+W+1),INF,np.int32)
    if i<=W: cur[:,0]=min(i,INF)
    for j in range(max(1,i-W),min(L+W,i+W)+1):
        mm=(ro[:,i-1]!=win[:,j-1]).astype(np.int32)
        d=np.minimum(prev[:,j-1]+mm,INF)
        u=prev[:,j] if abs(i-1-j)<=W else INF
        l=cur[:,j-1] if abs(i-j+1)<=W else INF
        cur[:,j]=np.minimum(d,np.minimum(np.minimum(u,l)+1,INF))
    lo,hi=max(1,i-W),min(L+W,i+W)
    bm=cur[:,lo:hi+1].min(1) if i>W else cur[:,0:hi+1].min(1)
    hit=(bm>TH)&(first>L); first[hit]=i
    prev=cur
fin=prev[:,L-W:L+W+1].min(1)
acc=fin<=TH
rej=~acc
work=np.where(rej,first,L)
np.save("results/a7/work_"+os.path.basename(sys.argv[1])[:5]+".npy",work)
print(f"reads {nr} candidates {n} per read {n/nr:.2f} accepted {acc.mean():.3f}")
print(f"rejected: median row of early stop {np.median(first[rej]):.0f}, mean {first[rej].mean():.1f}; mismatch rejected never stopped early: {(first[rej]>L).sum()}")
print(f"work fraction with early stop (rows processed / full): {work.mean()/L:.3f}")
for q in [10,25,50,75,90]: print(f"  p{q} stop row {np.percentile(first[rej],q):.0f}")

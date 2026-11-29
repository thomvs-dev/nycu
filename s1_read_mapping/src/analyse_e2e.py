"""End-to-end read model: mapping loss and verification work vs filter threshold.
Assumptions [assumed]: true-hit edits ~ Poisson(lam) conditioned on k<=6 (mappable reads);
per read, N_RAND random-sequence candidates and N_NEAR near decoys with 7-10 edits (uniform);
exact downstream verification at distance <= 6, so filter false accepts cost only extra verification
and filter false rejects lose the read."""
import json, numpy as np, math
d=json.load(open('out/e2e.json'))
N_RAND, N_NEAR = 1000, 10
def P_le(h,T): h=np.array(h); return h[:T+1].sum()/h.sum()
rows=[]
print(f"{'netlist':18s} {'p':>6s} {'lam':>4s} {'T':>2s} {'lost reads/1e6':>15s} {'verif cand/read':>16s} {'fault-free verif':>16s}")
for nm in ['minfirst','minfirst_K10','minfirst_tmr_all']:
  for p in ['1e-07','1e-06','1e-05','0.0001']:
    for lam in [0.5,2.0]:
      pk=np.array([math.exp(-lam)*lam**k/math.factorial(k) for k in range(7)]); pk/=pk.sum()
      for T in [6,7,8]:
        loss=sum(pk[k]*(1-P_le(d[f'{nm}|{p}|true_k{k}']['hist'],T)) for k in range(7))
        ver=sum(pk[k]*P_le(d[f'{nm}|{p}|true_k{k}']['hist'],T) for k in range(7))
        ver+=N_NEAR/4*sum(P_le(d[f'{nm}|{p}|decoy_k{k}']['hist'],T) for k in range(7,11))
        ver+=N_RAND*P_le(d[f'{nm}|{p}|random']['hist'],T)
        ff=1+N_NEAR/4*sum(P_le(d[f'{nm}|{p}|decoy_k{k}']['ref_hist'],6) for k in range(7,11))
        rows.append(dict(net=nm,p=float(p),lam=lam,T=T,loss_ppm=loss*1e6,verif=ver,ff=ff))
        if lam==0.5 or T==6:
          print(f"{nm:18s} {p:>6s} {lam:4.1f} {T:2d} {loss*1e6:15.0f} {ver:16.3f} {ff:16.3f}")
json.dump(rows,open('out/e2e_model.json','w'))
# resolution note
print("\nsamples per class 20000 (random 40000): a loss of 0 means < ~150 ppm per edit class at 95% (rule of three)")

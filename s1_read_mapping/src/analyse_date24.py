"""Averaged-score metrics (DATE 2024 style) vs decision metrics on the same runs."""
import json, numpy as np
D=json.load(open('out/date24_grid.json'))
rates=[1e-7,1e-6,1e-5,1e-4,1e-3]; NN, NR = 10, 100   # near / random candidates per read [assumed]
rng=np.random.default_rng(3)
def metrics(rec):
    A={c:(np.array(v['d']),np.array(v['d0'])) for c,v in rec.items()}
    # averaged-score metrics over a database of entries: 1 true (Poisson 0.5) : 10 near : 100 random
    w={'true_pois05':1,'decoy_7_10':NN,'random':NR}
    num=den=ratio=mae=chg=0.0
    for c,k in w.items():
        d,d0=A[c]; s,s0=16-d,16-d0
        ratio+=k*np.mean(s/s0); mae+=k*np.mean(np.abs(d-d0))/15; chg+=k*np.mean(d!=d0); den+=k
    lit_loss=abs(1-ratio/den)            # |1 - mean(s/s0)|, their stated metric with s = 16 - d
    nmae=mae/den; changed=chg/den
    # decisions
    dt,dt0=A['true_pois05']; d56,_=A['true_5_6']; dn,dn0=A['decoy_7_10']; dr,dr0=A['random']
    fr=np.mean(dt>6); fr56=np.mean(d56>6)
    fa_r=np.mean(dr<=6); fa_n=np.mean(dn<=6)
    verif=(1-fr)+NN*fa_n+NR*fa_r
    # best match: read fails if true rejected or any decoy scores <= true (wrong or tied best match)
    G=4000; ti=rng.integers(0,len(dt),G); ni=rng.integers(0,len(dn),(G,NN)); ri=rng.integers(0,len(dr),(G,NR))
    best_dec=np.minimum(dn[ni].min(1),dr[ri].min(1))
    bm_fail=np.mean((dt[ti]>6)|(best_dec<=dt[ti]))
    best_dec0=np.minimum(dn0[ni].min(1),dr0[ri].min(1)); bm_fail0=np.mean((dt0[ti]>6)|(best_dec0<=dt0[ti]))
    return dict(lit_loss=lit_loss,nmae=nmae,changed=changed,fr=fr,fr56=fr56,fa_r=fa_r,fa_n=fa_n,verif=verif,bm=bm_fail,bm0=bm_fail0,ev=rec['random']['ev'])
res={}
for k,rec in D.items(): res[k]=metrics(rec)
json.dump(res,open('out/date24_metrics.json','w'))
for per,name in [('1','PERIODIC (their injection)'),('0','POISSON (independent per gate)')]:
    print(f"\n=== {name}; rows P_err-write, cols P_no-write ===")
    for key,lab,fmt in [('ev','events per candidate','{:8.2f}'),('lit_loss','averaged score loss |1-mean(s/s0)|','{:8.2%}'),('nmae','averaged |d-d0|/15','{:8.2%}'),('changed','entries with changed score','{:8.2%}'),
                        ('fr','true hits rejected (lambda=0.5)','{:8.3%}'),('fr56','true 5-6 edits rejected','{:8.2%}'),('fa_r','random decoy accepted','{:8.3%}'),('verif','verifications per read','{:8.2f}'),('bm','best-match failure per read','{:8.3%}')]:
        print(f"-- {lab}")
        print('      Pe\\Pn '+''.join(f'{p:>9.0e}' for p in rates))
        for pe in rates:
            print(f'{pe:>11.0e} '+''.join(fmt.format(res[f"{per}|{pn}|{pe}"][key]).rjust(9) for pn in rates))
print('\nfault-free best-match failure:', res['0|1e-07|1e-07']['bm0'])

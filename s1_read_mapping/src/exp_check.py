"""A1.3: concurrent error detection (ECC-style) for the in-memory filter, compared with TMR.

Netlist minfirst + check (netlist.py check=True): per DP cell, D must equal Dg or (mm' and Dg+1), Dg = diagonal
predecessor, mm' an independently recomputed mismatch bit. One flag bit (OR over cells) is output above the
4-bit distance. All checker gates are faulted like the datapath. Policy: a flagged candidate is recomputed
exactly on the host (its distance becomes the integer reference); unflagged candidates use the in-memory value.

Parts: (1) exactness and zero false flags fault-free; (2) single-fault outcome breakdown; (3) rate sweep per class;
(4) end-to-end model of section 6 (lambda 0.5 / 2, 1,000 random + 10 near candidates, T = 6).
"""
import sys, json, math, time; sys.path.insert(0, 'src')
from run import *
import numpy as np, netlist

NETC = 'data/netlist_minfirst_chk.bin'
t0 = time.time(); out = {}
G0 = 426008; GC = int(np.fromfile(NETC, np.int32, 3)[1])
role = np.array(netlist.build(check=True)['role'])
is_chk = np.array([r.startswith('check') for r in role])
print(f"gates {GC} ({GC/G0:.3f}x base); checker gates {is_chk.sum()} ({is_chk.mean():.1%})", flush=True)
out['gates'] = GC; out['overhead'] = GC / G0

def runc(cls, n, mode, p, seed, env=None):
    path, ref = instances(cls, n, 1000 + list(CLASSES).index(cls))
    r = simulate(NETC, path, n, mode, p, seed, env)
    return r[:, 0] & 15, r[:, 0] >> 4, r[:, 1], r[:, 2], ref

# (1) exactness
for c in CLASSES:
    d, f, _, _, ref = runc(c, 2000, 0, 0, 1)
    assert (d == ref).all() and (f == 0).all(), c
print("fault-free: distance exact and flag 0 on 2,000 instances of every class", flush=True)

# (2) single faults
out['single'] = {}
for c in ['true_0_2', 'true_5_6', 'decoy_7_10', 'random']:
    d, f, _, gate, ref = runc(c, 100000, 2, 0, 11)
    acc0, acc = ref <= 6, d <= 6
    det = f == 1; chg = d != ref
    res = dict(masked=float(np.mean(~det & ~chg)), detected=float(np.mean(det)),
               detected_and_changed=float(np.mean(det & chg)), silent_change=float(np.mean(~det & chg)),
               silent_flip=float(np.mean(~det & (acc != acc0))), false_flag=float(np.mean(det & ~chg)),
               flips_unprotected_equiv=float(np.mean(acc != acc0)),
               silent_flip_in_checker=float(np.mean(~det & (acc != acc0) & is_chk[gate])))
    out['single'][c] = res
    print(f"single {c:10s}: masked {res['masked']:.2%}  flagged {res['detected']:.2%} (of which value wrong {res['detected_and_changed']:.2%}, "
          f"false flag {res['false_flag']:.2%})  silent value change {res['silent_change']:.3%}  silent decision flip {res['silent_flip']:.4%}  {time.time()-t0:.0f}s", flush=True)

# (3) sweep: decision flips after host recompute of flagged candidates, and host-work fraction
out['sweep'] = {}
for p in [1e-6, 1e-5, 1e-4]:
    for c in ['true_0_2', 'true_5_6', 'decoy_7_10', 'random']:
        d, f, nf, _, ref = runc(c, 20000, 1, p, 52)
        dd = np.where(f == 1, ref, d)
        flip = np.mean((dd <= 6) != (ref <= 6))
        out['sweep'][f'{p}|{c}'] = dict(flip=float(flip), flagged=float(f.mean()), faults=float(nf.mean()))
        print(f"p={p:g} {c:10s}: faults/inst {nf.mean():6.2f}  flagged {f.mean():7.3%}  decision flips after recompute {flip:7.3%}", flush=True)

# (4) end-to-end model, same instance sets and seeds as exp_e2e.py (seed 61)
cls = [f"true_k{k}" for k in range(7)] + [f"decoy_k{k}" for k in range(7, 11)] + ["random"]
out['e2e'] = []
for p in [1e-7, 1e-6, 1e-5, 1e-4]:
    H, FL = {}, {}
    for c in cls:
        n = 40000 if c == 'random' else 20000
        d, f, _, _, ref = runc(c, n, 1, p, 61)
        H[c] = np.bincount(np.where(f == 1, ref, d), minlength=16); FL[c] = f.mean()
    P = lambda h, T: h[:T + 1].sum() / h.sum()
    for lam in [0.5, 2.0]:
        pk = np.array([math.exp(-lam) * lam**k / math.factorial(k) for k in range(7)]); pk /= pk.sum()
        T = 6
        loss = sum(pk[k] * (1 - P(H[f'true_k{k}'], T)) for k in range(7))
        ver = sum(pk[k] * P(H[f'true_k{k}'], T) for k in range(7)) + 10 / 4 * sum(P(H[f'decoy_k{k}'], T) for k in range(7, 11)) + 1000 * P(H['random'], T)
        host = sum(pk[k] * FL[f'true_k{k}'] for k in range(7)) + 10 / 4 * sum(FL[f'decoy_k{k}'] for k in range(7, 11)) + 1000 * FL['random']
        out['e2e'].append(dict(p=p, lam=lam, T=T, loss_ppm=loss * 1e6, verif=ver, host_recompute=host))
        print(f"e2e p={p:g} lam={lam}: lost {loss*1e6:6.0f} ppm  verifications/read {ver:6.2f}  host recomputes/read {host:6.2f}", flush=True)
json.dump(out, open('out/check.json', 'w'), indent=1)
print('total', time.time() - t0)

"""A1.3 follow-up: recompute policies for the checked filter, end-to-end model of section 6 (same seeds).

Exact verification follows the filter, so a flagged candidate with d <= 6 costs nothing extra (it is verified
anyway) and a filter false accept costs one verification. A true hit is lost only if its in-memory distance is
> 6 and it is not recomputed. Policies for flagged candidates:
  all     : recompute every flagged candidate on the host
  band(R) : recompute flagged candidates with 7 <= d <= R
Host recompute = banded 150 x 13 filter DP (about 1/13 the cells of one 150 x 170 verification).
Baselines (unprotected, last-10 TMR, full TMR) are recomputed here with the same seeds.
"""
import sys, json, math; sys.path.insert(0, 'src')
from run import *
import numpy as np

cls = [f"true_k{k}" for k in range(7)] + [f"decoy_k{k}" for k in range(7, 11)] + ["random"]
NETS = {'none': 'data/netlist_minfirst.bin', 'last10': 'data/netlist_minfirst_K10.bin',
        'tmr_all': 'data/netlist_minfirst_tmr_all.bin', 'check': 'data/netlist_minfirst_chk.bin', 'check_K10': 'data/netlist_minfirst_K10_chk.bin'}
G = {k: int(np.fromfile(v, np.int32, 3)[1]) for k, v in NETS.items()}
out = []
for p in [1e-6, 1e-5, 1e-4]:
    A = {}
    for net, path in NETS.items():
        for c in cls:
            n = 40000 if c == 'random' else 20000
            ip, ref = instances(c, n, 1000 + list(CLASSES).index(c))
            r = simulate(path, ip, n, 1, p, 61)
            A[(net, c)] = (r[:, 0] & 15, r[:, 0] >> 4, ref)
    for lam in [0.5, 2.0]:
        pk = np.array([math.exp(-lam) * lam**k / math.factorial(k) for k in range(7)]); pk /= pk.sum()
        wts = {f'true_k{k}': pk[k] for k in range(7)}
        wts.update({f'decoy_k{k}': 10 / 4 for k in range(7, 11)}); wts['random'] = 1000
        for net in NETS:
            pols = [('none', None)] if not net.startswith('check') else [('all', 99), ('band8', 8), ('band10', 10), ('band15', 15)]
            for pol, R in pols:
                loss = ver = host = 0.0
                for c in cls:
                    d, f, ref = A[(net, c)]
                    rec = (f == 1) & (d >= 7) & (d <= R) if R is not None else np.zeros(len(d), bool)
                    if pol == 'all': rec = f == 1
                    dd = np.where(rec, ref, d)
                    acc = dd <= 6
                    if c.startswith('true'): loss += wts[c] * np.mean(~acc)
                    ver += wts[c] * np.mean(acc); host += wts[c] * np.mean(rec)
                row = dict(p=p, lam=lam, net=net, policy=pol, gates_x=G[net] / G['none'], loss_ppm=loss * 1e6, verif=ver, host_recompute=host)
                out.append(row)
                print(f"p={p:g} lam={lam} {net:8s} {pol:6s} x{row['gates_x']:.2f}: lost {loss*1e6:6.0f} ppm  verif/read {ver:6.2f}  host filter recomputes/read {host:7.2f}", flush=True)
json.dump(out, open('out/check_policy.json', 'w'), indent=1)
